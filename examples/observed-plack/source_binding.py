"""Validate captured OTel/SBOM/CTI sources before rebinding semantic contexts.

Offline checks only: no acquisition, model, reasoner or backend connections.
Historical source bytes and acquisition times are preserved, never relabelled.
"""

import hashlib
import importlib.util
import json
from pathlib import Path

from services.otel_gateway.server import attributes, read_snapshot
from thesis_agents.execution_profiles import RealSources
from thesis_agents.mcp.client import digest
from thesis_agents.schemas import RuntimeEvidence, VulnerabilityReport
from thesis_agents.schemas.supply_chain import SupplyChainQuery, SupplyChainSnapshot
from thesis_agents.schemas.supply_chain import countermeasure_context as project_supply_chain
from thesis_agents.schemas.telemetry_source import TelemetryInput, TelemetrySnapshot
from thesis_agents.tools.cti_mcp import AssessmentResponse, map_assessment
from thesis_agents.tools.telemetry_http import evidence_from_snapshot

PROJECT = Path(__file__).resolve().parent
DATASET_SHA256 = "e3566009408385c7aea7901a9e6499132f0ae4bb07ccbd80d22e2171e5f7990c"


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "plack_binding_inventory", PROJECT / "integrate_sources.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(path):
    return json.loads(path.read_bytes())


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_files(root, files):
    for name, expected in files.items():
        path = (root / name).resolve()
        if not path.is_relative_to(root.resolve()) or sha256(path) != expected:
            raise ValueError("Source integration digest/path mismatch")


def validate_export(path, report, report_hash):
    records = []
    for line in path.read_bytes().splitlines():
        for resource in json.loads(line)["resourceLogs"]:
            attrs = attributes(resource["resource"]["attributes"])
            expected = {
                "service.name": report["service_name"],
                "service.instance.id": report["service_instance_id"],
                "thesis.software.name": report["software"]["package"],
                "thesis.software.version": report["software"]["version"],
                "costa.native_report.sha256": report_hash,
                "costa.loaded_module.sha256": report["software"]["loaded_module"]["sha256"],
                "costa.plack.mode": report["mode"],
                "costa.observation.origin": "external-python-sdk-observer-of-perl-report",
                "telemetry.sdk.version": "1.44.0",
            }
            if any(attrs.get(k) != v for k, v in expected.items()):
                raise ValueError("OTel export differs from native report identity/provenance")
            records.extend(r for scope in resource["scopeLogs"] for r in scope["logRecords"])
    if len(records) != len(report["requests"]) or len(records) != 6:
        raise ValueError("Expected six correlated native/SDK requests")
    for index, (record, request) in enumerate(zip(records, report["requests"], strict=True)):
        attrs = {a["key"]: next(iter(a["value"].values())) for a in record["attributes"]}
        if (
            attrs.get("costa.native_report.pointer") != f"/requests/{index}"
            or int(attrs.get("http.response.status_code", 0)) != request["status"]
            or int(attrs.get("costa.session.visit", 0)) != request["visit"]
            or int(record["timeUnixNano"]) != request["observed_time_unix_nano"]
            or int(record["observedTimeUnixNano"]) < report["finished_time_unix_nano"]
        ):
            raise ValueError("OTel event is not correlated with the native request")


def validate_session(folder, source, policy):
    """Recompute projections from preserved snapshots; do not trust passed flags."""
    runtime = RuntimeEvidence.model_validate_json((folder / "runtime_evidence.json").read_bytes())
    telemetry = TelemetrySnapshot.model_validate_json(
        (folder / "telemetry_snapshot.json").read_bytes()
    )
    parsed = read_snapshot(
        source / "baseline/otel.ndjson",
        telemetry.query,
        source_id="plack-sdk-baseline",
        acquisition="sdk-file",
    )
    if telemetry.model_dump(exclude={"acquired_at"}) != parsed.model_dump(exclude={"acquired_at"}):
        raise ValueError("Captured telemetry snapshot differs from the source export")
    if runtime != evidence_from_snapshot(telemetry):
        raise ValueError("Runtime evidence differs from its telemetry snapshot")
    input_ = TelemetryInput.model_validate_json((folder / "input.json").read_bytes())
    expected_input = TelemetryInput.model_validate_json(
        (source / "baseline/telemetry-input.json").read_bytes()
    )
    expected_input.prohibited_actions = [] if policy.upgrade_permitted else ["upgrade"]
    if input_ != expected_input or telemetry.query != input_.query():
        raise ValueError("Captured input differs from source selector or tenant policy")
    if read(folder / "tenant-policy.json") != policy.model_dump(mode="json"):
        raise ValueError("Captured tenant policy differs from configured policy")
    profiles = RealSources.model_validate_json((folder / "sources-profile.json").read_bytes())
    if (
        profiles.vulnerability_adapter != "cve2owl-v1"
        or profiles.cti_dataset_sha256 != DATASET_SHA256
        or profiles.telemetry.source_id != telemetry.source_id
        or profiles.telemetry.acquisition != telemetry.acquisition
        or profiles.countermeasure_input.sbom_sha256 != sha256(source / "sbom.cdx.json")
    ):
        raise ValueError("Captured source profile differs from the pinned sources")
    response = AssessmentResponse.model_validate_json((folder / "cti_assessment.json").read_bytes())
    mapped = map_assessment(response, runtime.software[0])
    expected_report = VulnerabilityReport(
        asset_id=runtime.service_name,
        lookup_status=mapped.status,
        vulnerabilities=mapped.vulnerabilities,
        cti=mapped.cti,
    )
    report = VulnerabilityReport.model_validate_json(
        (folder / "vulnerability_report.json").read_bytes()
    )
    if (
        report != expected_report
        or response.backend_kind != "real"
        or (response.dataset.sha256 != DATASET_SHA256 or response.dataset.kind != "real")
    ):
        raise ValueError("CTI report differs from its runtime-bound real assessment")
    supply = SupplyChainSnapshot.model_validate_json(
        (folder / "supply_chain_snapshot.json").read_bytes()
    )
    if (
        supply.query
        != SupplyChainQuery(service_name=runtime.service_name, software=runtime.software[0])
        or supply.source_sha256 != sha256(source / "sbom.cdx.json")
        or supply.document != read(source / "sbom.cdx.json")
        or supply.source_id != profiles.countermeasure_input.source_id
        or supply.sbom_kind != "provided"
        or supply.osv_kind != "unsupported"
        or profiles.countermeasure_input.expected_kind != supply.osv_kind
        or read(folder / "countermeasure_context.json")
        != project_supply_chain(supply, report).model_dump(mode="json")
    ):
        raise ValueError("Supply chain context differs from the observed runtime and SBOM")
    return {
        "runtime": runtime,
        "telemetry": telemetry,
        "supply_chain": supply,
        "runtime_sha256": sha256(folder / "runtime_evidence.json"),
        "cti_sha256": sha256(folder / "cti_assessment.json"),
        "folder": folder,
    }


def load_sources(source, check, workload, cti, policies):
    source, check, workload = source.resolve(), check.resolve(), workload.resolve()
    if workload != source / "workload":
        raise ValueError("Source integration must reference the exact supplied native workload")
    manifest = read(source / "source-manifest.json")
    if manifest["contract"] != "plack-otel-sbom-sources-v1":
        raise ValueError("Unsupported source integration contract")
    verify_files(source, manifest["files"])
    helper = load_helper()
    generated, critical, _ = helper.generate_sbom(workload, source / "bom-1.6.schema.json")
    if generated["components"] != read(source / "sbom.cdx.json")["components"] or (
        critical != manifest["critical_module_bindings"]
        or manifest["workload_manifest_sha256"] != sha256(workload / "source_manifest.json")
    ):
        raise ValueError("SBOM differs from the verified installation and loaded modules")
    baseline = read(workload / "baseline.json")
    for mode in ("baseline", "workaround"):
        report_path = workload / f"{mode}.json"
        validate_export(source / mode / "otel.ndjson", read(report_path), sha256(report_path))
    verification = read(check / "verification.json")
    if verification["source_manifest_sha256"] != sha256(source / "source-manifest.json"):
        raise ValueError("Source check belongs to another integration bundle")
    tenants = {}
    for policy in policies.tenants:
        folder = check / "baseline" / policy.tenant_id
        tenant = validate_session(folder, source, policy)
        if tenant["telemetry"].query.service_instance_id != baseline["service_instance_id"]:
            raise ValueError("Tenant snapshot does not describe the native baseline instance")
        tenants[policy.tenant_id] = tenant
    first, second = tenants.values()
    if first["telemetry"].observations != second["telemetry"].observations or (
        first["telemetry"].query != second["telemetry"].query
        or first["runtime"].software != second["runtime"].software
        or first["cti_sha256"] != second["cti_sha256"]
    ):
        raise ValueError("Tenants must share the same baseline observations and selector")
    if cti.resolve() != first["folder"] / "cti_assessment.json":
        raise ValueError("CTI input must be the first tenant's captured baseline assessment")
    return {"source": source, "check": check, "tenants": tenants, "manifest": manifest}


def workload_fingerprint(workload):
    """Scope for local preflight reuse, not complete host or native binary equivalence."""
    workload = workload.resolve()
    load_helper().verify_installation(workload)
    manifest = read(workload / "source_manifest.json")
    report = read(workload / "baseline.json")
    if sha256(report["perl"]["executable"]) != manifest["perl_executable_sha256"]:
        raise ValueError("Perl executable differs from the captured runtime")
    return {
        "perl": report["perl"],
        "perl_executable_sha256": manifest["perl_executable_sha256"],
        "dependency_lock_sha256": sha256(workload / "cpan-lock.json"),
        "application_sha256": report["configuration"]["application_module"]["sha256"],
        "observer_sha256": report["configuration"]["observer_script"]["sha256"],
        "package": report["software"]["package"],
        "version": report["software"]["version"],
        "plack_version": report["software"]["plack_version"],
        "loaded_modules": {
            m["module"]: {k: m[k] for k in ("sha256", "size_bytes")}
            for m in report["loaded_modules"]
        },
    }


def qualify_upgrade_reference(reference, workload, evidence, evidence_path):
    old, current = workload_fingerprint(reference), workload_fingerprint(workload)
    if old != current:
        raise ValueError("Upgrade reference is not equivalent to this workload's preflight scope")
    if evidence["application_module_sha256"] != current["application_sha256"] or (
        evidence["reference_manifest_sha256"] != sha256(reference / "source_manifest.json")
    ):
        raise ValueError("Upgrade evidence is not bound to the declared original reference")
    return {
        "contract": "plack-upgrade-preflight-reuse-v1",
        "status": "verified-scoped-equivalence",
        "reference_manifest_sha256": sha256(reference / "source_manifest.json"),
        "reference_observation_sha256": sha256(reference / "baseline.json"),
        "target_manifest_sha256": sha256(workload / "source_manifest.json"),
        "target_observation_sha256": sha256(workload / "baseline.json"),
        "upgrade_evidence_sha256": sha256(evidence_path),
        "fingerprint": current,
        "fingerprint_sha256": digest(current),
        "target_runtime_version": current["version"],
        "upgrade_executed_on_target": False,
        "limitations": [
            "Reuse of a local compatibility preflight for this exact scoped fingerprint.",
            "Compiled extensions, OS inventory and live deployment are not attested.",
            "No upgrade or configuration change applied to the target baseline instance.",
            "Original upgrade snapshots and reference identities remain separate.",
        ],
    }


def grounding_axioms(context, tenant):
    """Provenance links only; no new inferred mitigation or KG equivalence."""
    links = {
        "groundedInRuntimeEvidence": [
            "urn:costa:runtime-evidence:" + evidence_id
            for evidence_id in tenant["runtime"].telemetry.evidence_ids
        ],
        "usesTelemetrySnapshot": [
            "urn:sha256:" + digest(tenant["telemetry"].model_dump(mode="json"))
        ],
        "usesSupplyChainSnapshot": [
            "urn:sha256:" + digest(tenant["supply_chain"].model_dump(mode="json"))
        ],
    }
    axioms = []
    for relation, targets in links.items():
        axioms.append(f"Declaration(ObjectProperty(p:{relation}))")
        for iri in targets:
            axioms.extend(
                [
                    f"Declaration(NamedIndividual(<{iri}>))",
                    f"ObjectPropertyAssertion(p:{relation} p:{context} <{iri}>)",
                ]
            )
    return axioms
