"""Bind observed Plack evidence to canonical remedies and declared tenant policies.

This is an offline source/configuration compiler. It never calls Fabric, a
reasoner, CAMEL or a model and does not publish agent-produced artifacts.
"""

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator

from thesis_agents.canonical.contracts import CandidateBinding
from thesis_agents.execution_profiles import ValidationScope
from thesis_agents.mcp.client import digest
from thesis_agents.mcp.operational_contracts import POLICY_V2_DIGEST, POLICY_V2_ID
from thesis_agents.schemas import SoftwareObservation
from thesis_agents.schemas.countermeasure import SID_GENERATOR_REQUIREMENTS
from thesis_agents.strategic.contracts import NativeRankingSettings
from thesis_agents.tools.cti_mcp import AssessmentResponse, map_assessment

PROJECT = Path(__file__).resolve().parent
CVE = "CVE-2025-40923"
KG = "https://swot.sisinflab.poliba.it/cve#"
NS = "urn:costa:plack:validation:v1#"
PROJECTION_SHA256 = "1fa6d8d62c376b1cff51200b7576e8272856e2368ed558b39be4ddbc061d5874"
DATASET_SHA256 = "e3566009408385c7aea7901a9e6499132f0ae4bb07ccbd80d22e2171e5f7990c"
SOURCE_KG_SHA256 = "0ffa87d0ff610cd7860dc3cae4bd84e65ab223569ba19ef2f4240fba6da59350"
TECHNICAL = tuple(SID_GENERATOR_REQUIREMENTS[1:])
UNVERIFIED_UPGRADE = ("package_upgrade", "upgrade_compatibility_verified")
POLICY_FIELDS = (
    "upgrade_permitted",
    "configuration_change_permitted",
    "maintenance_window",
    "controlled_restart_permitted",
)
REMEDIES = {
    "S_PLACK_UPGRADE": {
        "action": "upgrade",
        "suffix": "Solutions",
        "profile": "UpgradeRequest",
        "requirements": ("upgrade_permitted", "maintenance_window", *UNVERIFIED_UPGRADE),
        "description": (
            "Upgrade Plack::Middleware::Session to >=0.35; "
            "exact target and compatibility pending verification"
        ),
        "constraints": [],
    },
    "S_PLACK_SECURE_SID": {
        "action": "configure_sid_generator",
        "suffix": "Workarounds",
        "profile": "SecureSidGeneratorRequest",
        "requirements": (*SID_GENERATOR_REQUIREMENTS, "controlled_restart_permitted"),
        "description": (
            "Override sid_generator with system entropy; "
            "activate through a controlled fresh process"
        ),
        "constraints": ["fresh_process_activation_requires_permission"],
    },
}


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TenantPolicy(Model):
    tenant_id: Annotated[str, Field(pattern=r"^[a-z][a-z0-9_-]*$")]
    msp_id: Annotated[str, Field(min_length=1)]
    upgrade_permitted: StrictBool | None
    configuration_change_permitted: StrictBool | None
    maintenance_window: StrictBool | None
    controlled_restart_permitted: StrictBool | None
    policy_source: Annotated[str, Field(min_length=1)]


class TenantPolicies(Model):
    contract: Literal["plack-demo-tenant-policies-v1"]
    scope: Annotated[str, Field(min_length=1)]
    tenants: list[TenantPolicy] = Field(min_length=2, max_length=2)

    @model_validator(mode="after")
    def separate_identities(self):
        for field in ("tenant_id", "msp_id"):
            if len({getattr(row, field) for row in self.tenants}) != 2:
                raise ValueError(f"Two distinct {field} values are required")
        return self


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def verify_files(root, files):
    root = root.resolve()
    for name, expected in files.items():
        path = (root / name).resolve()
        if not path.is_relative_to(root) or sha256(path) != expected:
            raise ValueError(f"Source digest/path differs: {name}")


def load_observations(workload, cti, *, observed_software=None):
    workload = workload.resolve()
    manifest = json.loads((workload / "source_manifest.json").read_text())
    if manifest["status"] != "local-preflight-validated":
        raise ValueError("A validated workload execution is required")
    verify_files(workload, manifest["files"])
    spec = importlib.util.spec_from_file_location("plack_observed_verifier", PROJECT / "prepare.py")
    verifier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verifier)
    lock = json.loads((workload / "cpan-lock.json").read_text())
    reports = {}
    for mode in ("baseline", "workaround"):
        report = json.loads((workload / f"{mode}.json").read_text())
        execution = manifest["executions"][mode]
        verifier.inspect_report(report, workload, lock, execution["start"], execution["end"], mode)
        reports[mode] = report
    if reports["baseline"]["software"] != reports["workaround"]["software"]:
        raise ValueError("Preflight must retain the same observed component")
    if reports["baseline"]["service_instance_id"] == reports["workaround"]["service_instance_id"]:
        raise ValueError("Preflight requires a separate process instance")
    tap = (workload / "generator-tests.tap").read_text()
    if (
        re.search(r"^not ok", tap, re.M)
        or not re.search(r"^1\.\.19$", tap, re.M)
        or len(re.findall(r"^ok \d+", tap, re.M)) != 19
    ):
        raise ValueError("Expected the captured 19 successful generator/fault tests")
    caps = json.loads((workload / "capabilities.json").read_text())
    if (
        set(caps["verified_preflight_capabilities"]) != set(TECHNICAL)
        or caps["configuration_change_permitted"]["status"] != "unknown"
    ):
        raise ValueError("Observed facts must not manufacture tenant permissions")
    response = AssessmentResponse.model_validate_json(cti.read_bytes())
    report = reports["baseline"]
    native = SoftwareObservation(
        package=report["software"]["package"],
        version=report["software"]["version"],
        evidence_id="plack-baseline-" + sha256(workload / "baseline.json")[:16],
    )
    observed = native if observed_software is None else observed_software
    if (observed.package, observed.version) != (native.package, native.version):
        raise ValueError("OTel and native software identities differ")
    mapped = map_assessment(response, observed)
    if (
        response.backend_kind != "real"
        or response.dataset.kind != "real"
        or response.dataset.sha256 != DATASET_SHA256
        or (observed_software is None and response.software.vendor != "MIYAGAWA")
        or len(mapped.cti.identities) != 1
        or mapped.cti.identities[0].vendor != "MIYAGAWA"
        or mapped.status != "matched"
        or {v.cve_id for v in mapped.vulnerabilities} != {CVE}
    ):
        raise ValueError("CTI scope differs from the observed Plack case and fixed real dataset")
    return report, caps, response


def binding_rows():
    return [
        {
            **CandidateBinding(
                cve_id=CVE,
                strategy_id=strategy,
                ontology_individual=f"{CVE}_Containers_Cna_{spec['suffix']}",
            ).model_dump(),
            "canonical_remedy_iri": KG + f"{CVE}_Containers_Cna_{spec['suffix']}",
            "countermeasure_iri": NS + spec["profile"],
            "expected_action": spec["action"],
        }
        for strategy, spec in REMEDIES.items()
    ]


def load_upgrade_evidence(path, workload):
    """Accept only byte-verified, reference-bound local evidence for the exact upgrade."""
    path, workload = path.resolve(), workload.resolve()
    data = json.loads(path.read_text())
    if (
        data["contract"] != "plack-local-upgrade-evidence-v1"
        or data["status"] != "verified-local-preflight"
        or (data["source_version"], data["target_version"]) != ("0.34", "0.36")
        or set(data["capabilities"]) != set(UNVERIFIED_UPGRADE)
        or data["same_install_prefix"] is not True
        or data["default_system_entropy_used"] is not True
        or data["activation"] != "fresh-process-start"
    ):
        raise ValueError("Upgrade evidence does not describe the fixed local compatibility check")
    verify_files(path.parent, data["files"])
    reference = json.loads((workload / "source_manifest.json").read_text())
    if (
        data["reference_manifest_sha256"] != sha256(workload / "source_manifest.json")
        or data["reference_observation_sha256"] != sha256(workload / "baseline.json")
        or data["application_module_sha256"]
        != reference["files"]["application/lib/ObservedPlack.pm"]
    ):
        raise ValueError("Upgrade preflight belongs to a different observed application")
    prefix = Path(data["installation_prefix"])
    for phase, version, lock_name, tap_name, count in [
        ("before", "0.34", "cpan-lock.json", "generator-tests.tap", 19),
        ("after", "0.36", "cpan-upgrade-lock.json", "upgrade-tests.tap", 8),
    ]:
        lock = json.loads((path.parent / "sources" / lock_name).read_text())
        if sha256(path.parent / "sources" / lock_name) != sha256(PROJECT / lock_name):
            raise ValueError("Upgrade lock differs from the pinned case distributions")
        command = data["install_commands"][phase]
        if command[command.index("--local-lib-contained") + 1] != str(prefix):
            raise ValueError("Compatibility check did not use the same installation prefix")
        report = json.loads((path.parent / phase / "baseline.json").read_text())
        if report["software"]["version"] != version or report["perl"] != reference["perl"]:
            raise ValueError("Upgrade report runtime/version differs from the reference")
        for module, field in [
            ("Plack/Middleware/Session.pm", "loaded_module"),
            ("Plack/Session/State.pm", "state_module"),
        ]:
            identity = report["software"][field]
            relative = Path(identity["path"]).relative_to(prefix)
            snapshot = path.parent / phase / "installed-snapshot" / relative
            if (
                identity["sha256"] != lock["verified_module_sources"][module]
                or sha256(snapshot) != identity["sha256"]
            ):
                raise ValueError("Upgrade snapshot differs from the captured loaded module")
        tap = (path.parent / phase / tap_name).read_text()
        if (
            re.search(r"^not ok", tap, re.M)
            or not re.search(rf"^1\.\.{count}$", tap, re.M)
            or len(re.findall(r"^ok \d+", tap, re.M)) != count
        ):
            raise ValueError("Upgrade test evidence is incomplete")
    return data


def context_facts(
    policy, *, upgrade_verified=False, upgrade_origin="observed-local-upgrade-preflight"
):
    return {
        **{name: {"value": True, "origin": "observed-local-preflight"} for name in TECHNICAL},
        **{
            name: {
                "value": True if upgrade_verified else None,
                "origin": upgrade_origin if upgrade_verified else "not-observed",
            }
            for name in UNVERIFIED_UPGRADE
        },
        **{
            name: {"value": getattr(policy, name), "origin": "declared-demo-policy"}
            for name in POLICY_FIELDS
        },
    }


def concept(capability):
    return "p:" + "".join(word.capitalize() for word in capability.split("_"))


def contextual_ontology(projection, policy, instance_id, facts, *, grounding=()):
    """Append action profiles and one tenant context; keep original class assertions intact."""
    if not projection.endswith(")\n") or projection.count("Ontology(<") != 1:
        raise ValueError("Expected the pinned Functional Syntax projection")
    context = "Context_" + policy.tenant_id.replace("-", "_")
    body = ["Declaration(Class(p:PlackSession034ForCVE202540923))"]
    body += [f"Declaration(Class({concept(name)}))" for name in sorted(facts)]
    body += [
        "Declaration(ObjectProperty(p:validatesCanonicalRemedy))",
        "Declaration(ObjectProperty(p:describesObservedInstance))",
    ]
    for row, spec in zip(binding_rows(), REMEDIES.values(), strict=True):
        name = "p:" + spec["profile"]
        requirements = " ".join(concept(capability) for capability in spec["requirements"])
        body += [
            f"Declaration(NamedIndividual({name}))",
            f"ClassAssertion(ObjectIntersectionOf(p:PlackSession034ForCVE202540923 "
            f"{requirements}) {name})",
            f"ObjectPropertyAssertion(p:validatesCanonicalRemedy {name} "
            f"<{row['canonical_remedy_iri']}>)",
        ]
    values = ["p:PlackSession034ForCVE202540923"]
    for name, fact in sorted(facts.items()):
        if fact["value"] is not None:
            value = concept(name)
            values.append(value if fact["value"] else f"ObjectComplementOf({value})")
    instance = "urn:costa:observed-instance:" + instance_id
    body += [
        f"Declaration(NamedIndividual(p:{context}))",
        f"Declaration(NamedIndividual(<{instance}>))",
        f"ClassAssertion(ObjectIntersectionOf({' '.join(values)}) p:{context})",
        f"ObjectPropertyAssertion(p:describesObservedInstance p:{context} <{instance}>)",
    ]
    body += list(grounding)
    prefix = f"Prefix(p:=<{NS}>)\n"
    ontology = projection[:-2] + "\n" + "\n".join(body) + "\n)\n"
    ontology = re.sub(
        r"Ontology\(<[^>]+>", f"Ontology(<urn:costa:plack:{policy.tenant_id}:v1>", ontology, count=1
    )
    return prefix + ontology, NS + context


def validation_scope(policy, facts, asset_iri, ontology_key, policy_digest):
    prohibited = []
    if policy.upgrade_permitted is False:
        prohibited.append("upgrade")
    if policy.configuration_change_permitted is False:
        prohibited.append("configure_sid_generator")
    return ValidationScope(
        ontology_key=ontology_key,
        asset_iri=asset_iri,
        bindings=[
            {k: value for k, value in row.items() if k != "canonical_remedy_iri"}
            for row in binding_rows()
        ],
        available_capabilities=sorted(
            name for name, fact in facts.items() if fact["value"] is True
        ),
        prohibited_actions=prohibited,
        constraint_mappings=[
            {
                "strategy_id": "S_PLACK_SECURE_SID",
                "constraint": "fresh_process_activation_requires_permission",
                "required_capabilities": ["controlled_restart_permitted"],
            }
        ],
        policy_source=f"{policy.policy_source} Policy-file sha256:{policy_digest}",
        policy_id=POLICY_V2_ID,
        policy_digest=POLICY_V2_DIGEST,
    )


def source_verifier():
    spec = importlib.util.spec_from_file_location(
        "plack_source_binding", PROJECT / "source_binding.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare(
    workload,
    cti,
    projection,
    policies,
    output,
    upgrade_evidence=None,
    source_integration=None,
    source_check=None,
    upgrade_reference=None,
):
    # All source checks happen before a new bundle is created.
    if bool(source_integration) != bool(source_check):
        raise ValueError("Both source-integration and source-check are required")
    if upgrade_reference and (not source_integration or not upgrade_evidence):
        raise ValueError("An upgrade reference requires source rebinding and upgrade evidence")
    policy_set = TenantPolicies.model_validate_json(policies.read_bytes())
    source_data, reuse, verifier = None, None, None
    if source_integration:
        verifier = source_verifier()
        source_data = verifier.load_sources(
            source_integration, source_check, workload, cti, policy_set
        )
    first_tenant = next(iter(source_data["tenants"].values())) if source_data else None
    observed, caps, response = load_observations(
        workload,
        cti,
        observed_software=first_tenant["runtime"].software[0] if first_tenant else None,
    )
    if sha256(projection) != PROJECTION_SHA256:
        raise ValueError("Ranking projection differs from the verified original KG projection")
    if source_data and upgrade_evidence and not upgrade_reference:
        raise ValueError("Reusing upgrade evidence requires its explicit original reference")
    upgrade = (
        load_upgrade_evidence(upgrade_evidence, upgrade_reference or workload)
        if upgrade_evidence
        else None
    )
    if source_data and upgrade is not None:
        reuse = verifier.qualify_upgrade_reference(
            upgrade_reference, workload, upgrade, upgrade_evidence
        )
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    sources = output / "sources"
    sources.mkdir()
    captured_workload = sources / "workload"
    captured_workload.mkdir()
    shutil.copyfile(projection, output / "ranking-ontology.owl")
    shutil.copyfile(policies, sources / "tenant-policies.json")
    shutil.copyfile(cti, sources / "cti-response.json")
    workload_manifest = json.loads((workload / "source_manifest.json").read_text())
    for name in ["source_manifest.json", *workload_manifest["files"]]:
        destination = captured_workload / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(workload / name, destination)
    shutil.copyfile(PROJECT / "prepare_scenario.py", sources / "prepare_scenario.py")
    if source_data:
        shutil.copyfile(PROJECT / "source_binding.py", sources / "source_binding.py")
        for name in ["source-manifest.json", *source_data["manifest"]["files"]]:
            destination = sources / "source-integration" / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source_integration / name, destination)
        for policy in policy_set.tenants:
            origin = source_data["tenants"][policy.tenant_id]["folder"]
            shutil.copytree(origin, sources / "source-sessions" / policy.tenant_id)
        shutil.copyfile(source_check / "verification.json", sources / "source-check.json")
    if upgrade is not None:
        for name in [upgrade_evidence.name, *upgrade["files"]]:
            destination = sources / "upgrade" / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(upgrade_evidence.parent / name, destination)
    if reuse is not None:
        write_json(sources / "upgrade-reuse.json", reuse)
        reference_manifest = json.loads((upgrade_reference / "source_manifest.json").read_text())
        for name in ["source_manifest.json", *reference_manifest["files"]]:
            destination = sources / "upgrade-reference" / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(upgrade_reference / name, destination)
    bindings = binding_rows()
    write_json(output / "bindings.json", bindings)
    catalog = [
        {
            "id": name,
            "action": spec["action"],
            "description": (
                "Upgrade Plack::Middleware::Session to 0.36; verified local preflight"
                if upgrade is not None and spec["action"] == "upgrade"
                else spec["description"]
            ),
            "addressed_vulnerabilities": [CVE],
            "prerequisites": list(spec["requirements"]),
            "constraints": spec["constraints"],
            "target_version": "0.36"
            if upgrade is not None and spec["action"] == "upgrade"
            else None,
        }
        for name, spec in REMEDIES.items()
    ]
    write_json(
        output / "candidate-catalog.json",
        {
            "kind": "operator-defined-case-catalog-v1",
            "candidates": catalog,
            "numeric_ranking_weights": "not-assigned",
            "producer": "scenario-preparation",
        },
    )
    snapshot_material = {
        "dataset_sha256": response.dataset.sha256,
        "ranking_ontology_sha256": sha256(projection),
        "catalog_sha256": sha256(output / "candidate-catalog.json"),
        "bindings_sha256": sha256(output / "bindings.json"),
    }
    snapshot_digest = digest(snapshot_material)
    snapshot_id = "urn:costa:plack:snapshot:v1:" + snapshot_digest[:16]
    write_json(
        output / "shared-knowledge.json",
        {
            "snapshot_id": snapshot_id,
            "snapshot_digest": "sha256:" + snapshot_digest,
            "material": snapshot_material,
            "published": False,
        },
    )
    for policy in policy_set.tenants:
        target = output / policy.tenant_id
        target.mkdir()
        facts = context_facts(
            policy,
            upgrade_verified=upgrade is not None,
            upgrade_origin="reused-local-upgrade-preflight"
            if reuse
            else "observed-local-upgrade-preflight",
        )
        tenant_source = source_data["tenants"][policy.tenant_id] if source_data else None
        grounding = (
            verifier.grounding_axioms(
                "Context_" + policy.tenant_id.replace("-", "_"), tenant_source
            )
            if tenant_source
            else []
        )
        ontology, asset_iri = contextual_ontology(
            projection.read_text(),
            policy,
            observed["service_instance_id"],
            facts,
            grounding=grounding,
        )
        (target / "validation-ontology.owl").write_text(ontology)
        ontology_digest = sha256(target / "validation-ontology.owl")
        ontology_key = f"costa-plack-{policy.tenant_id}-{ontology_digest[:16]}"
        scope = validation_scope(policy, facts, asset_iri, ontology_key, sha256(policies))
        write_json(target / "validation-scope.json", scope.model_dump(mode="json"))
        ranking = NativeRankingSettings(
            tenant_id=policy.msp_id,
            knowledge_snapshot_id=snapshot_id,
            knowledge_snapshot_digest="sha256:" + snapshot_digest,
            ontology_digest="sha256:" + sha256(projection),
        )
        write_json(target / "ranking-profile.json", ranking.model_dump(mode="json"))
        runtime_binding = {}
        if tenant_source:
            for original, name in [
                ("input.json", "telemetry-input.json"),
                ("runtime_evidence.json", "runtime-evidence.json"),
            ]:
                shutil.copyfile(tenant_source["folder"] / original, target / name)
            runtime_binding = {
                "source_integration_manifest_sha256": sha256(
                    source_integration / "source-manifest.json"
                ),
                "runtime_evidence_sha256": tenant_source["runtime_sha256"],
                "software_evidence_id": tenant_source["runtime"].software[0].evidence_id,
                "telemetry_evidence_ids": tenant_source["runtime"].telemetry.evidence_ids,
                "telemetry_snapshot_sha256": digest(
                    tenant_source["telemetry"].model_dump(mode="json")
                ),
                "supply_chain_snapshot_sha256": digest(
                    tenant_source["supply_chain"].model_dump(mode="json")
                ),
                "cti_assessment_sha256": tenant_source["cti_sha256"],
                "sbom_sha256": sha256(source_integration / "sbom.cdx.json"),
                "osv_kind": "unsupported",
                "acquisition": "captured-sdk-file",
                "technical_capabilities_from_telemetry": False,
                "source_evidence": [
                    f"../sources/source-sessions/{policy.tenant_id}/{name}"
                    for name in (
                        "telemetry_snapshot.json",
                        "runtime_evidence.json",
                        "cti_assessment.json",
                        "supply_chain_snapshot.json",
                        "countermeasure_context.json",
                    )
                ],
            }
        write_json(
            target / "context-provenance.json",
            {
                "tenant_id": policy.tenant_id,
                "msp_id": policy.msp_id,
                "scope": "local-demonstrator-preflight; policy is declared, not observed",
                "observed_service_instance_id": observed["service_instance_id"],
                "observation_sha256": sha256(workload / "baseline.json"),
                "preflight_sha256": sha256(workload / "workaround.json"),
                "policy_file_sha256": sha256(policies),
                "facts": facts,
                "technical_evidence": {
                    **{
                        capability: ["../sources/workload/" + ref for ref in references]
                        for capability, references in caps["evidence"].items()
                    },
                    **{
                        capability: ["../sources/upgrade/" + upgrade_evidence.name]
                        + (["../sources/upgrade-reuse.json"] if reuse else [])
                        for capability in UNVERIFIED_UPGRADE
                        if upgrade is not None
                    },
                },
                "technical_limitations": caps["limitations"],
                "upgrade_limitations": upgrade["limitations"] if upgrade is not None else [],
                **({"upgrade_reuse": reuse} if reuse else {}),
                **runtime_binding,
                "validation_ontology_sha256": ontology_digest,
                "ontology_key": ontology_key,
                "execution_profile_status": "sources bound; endpoints/deployment/ranking pending"
                if source_data
                else "awaiting source gateways, deployment and ranking",
            },
        )
    write_json(
        output / "manifest.json",
        {
            "contract": "plack-context-bindings-v2" if source_data else "plack-context-bindings-v1",
            "cve_id": CVE,
            "source_workload": str(workload.resolve()),
            "source_manifest_sha256": sha256(workload / "source_manifest.json"),
            "observed_instance": observed["service_instance_id"],
            "shared_snapshot_id": snapshot_id,
            "tenants": [policy.tenant_id for policy in policy_set.tenants],
            "policy_id": POLICY_V2_ID,
            "policy_digest": POLICY_V2_DIGEST,
            "iri_binding_origin": "operator_configuration",
            "ranking_projection_unchanged": True,
            "projection_origin": {
                "source_kg_sha256": SOURCE_KG_SHA256,
                "source_projection_sha256": PROJECTION_SHA256,
                "mode": "reuse of previously verified complete source-KG projection",
            },
            "mcp_operational_schema_version_required": 2,
            "upgrade_preflight_sha256": sha256(upgrade_evidence) if upgrade else None,
            **(
                {
                    "source_integration_manifest_sha256": sha256(
                        source_integration / "source-manifest.json"
                    ),
                    "source_check_sha256": sha256(source_check / "verification.json"),
                    "runtime_evidence_ids": first_tenant["runtime"].telemetry.evidence_ids,
                    "upgrade_reuse_sha256": sha256(sources / "upgrade-reuse.json")
                    if reuse
                    else None,
                    "acquisition_scope": "captured observations; no new execution or acquisition",
                    "active_source_endpoints_verified": False,
                }
                if source_data
                else {}
            ),
            "semantic_results": "not-evaluated",
            "fabric_access": "none; runtime continues through SharedServicesClient/MCP/SaaS",
            "deployment_verified": False,
            "action_execution": "not_performed",
            "files": {
                p.relative_to(output).as_posix(): sha256(p)
                for p in sorted(output.rglob("*"))
                if p.is_file()
            },
        },
    )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("workload", "cti", "projection", "policies", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--upgrade-evidence", type=Path)
    parser.add_argument("--source-integration", type=Path)
    parser.add_argument("--source-check", type=Path)
    parser.add_argument("--upgrade-reference", type=Path)
    print(prepare(**vars(parser.parse_args())))
