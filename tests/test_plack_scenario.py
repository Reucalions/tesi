"""Offline case/binding checks; no simulated result is published as native reasoning."""

import importlib.util
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from thesis_agents.canonical.contracts import CandidateBinding
from thesis_agents.mcp.operational_contracts import POLICY_V2_DIGEST, POLICY_V2_ID
from thesis_agents.strategic.validation_contracts import ValidationBinding, ValidationProfile
from thesis_agents.strategic.validation_session import validation_requests

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def scenario():
    path = ROOT / "examples/observed-plack/prepare_scenario.py"
    spec = importlib.util.spec_from_file_location("plack_scenario", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def policies(scenario):
    return scenario.TenantPolicies.model_validate_json(
        (ROOT / "config/plack/tenant-policies.json").read_bytes()
    )


def test_two_tenants_have_declared_permissions_and_unknown_upgrade_facts(scenario, policies):
    a, b = policies.tenants
    assert a.upgrade_permitted is True and b.upgrade_permitted is False
    for policy in (a, b):
        facts = scenario.context_facts(policy)
        assert facts["configuration_change_permitted"]["origin"] == "declared-demo-policy"
        assert facts["system_entropy_available"]["origin"] == "observed-local-preflight"
        for name in scenario.UNVERIFIED_UPGRADE:
            assert facts[name] == {"value": None, "origin": "not-observed"}


@pytest.mark.parametrize("field", ["tenant_id", "msp_id"])
def test_tenant_identity_collision_is_rejected(scenario, policies, field):
    data = policies.model_dump()
    data["tenants"][1][field] = data["tenants"][0][field]
    with pytest.raises(ValidationError, match="distinct"):
        scenario.TenantPolicies.model_validate(data)


@pytest.mark.parametrize(
    "field",
    [
        "upgrade_permitted",
        "configuration_change_permitted",
        "maintenance_window",
        "controlled_restart_permitted",
    ],
)
def test_policy_booleans_are_strict(scenario, policies, field):
    data = policies.tenants[0].model_dump()
    data[field] = "true"
    with pytest.raises(ValidationError):
        scenario.TenantPolicy.model_validate(data)


@pytest.mark.parametrize("field", ["system_entropy_available", "upgrade_compatibility_verified"])
def test_policy_cannot_grant_technical_evidence(scenario, policies, field):
    data = policies.tenants[0].model_dump()
    data[field] = True
    with pytest.raises(ValidationError, match="Extra inputs"):
        scenario.TenantPolicy.model_validate(data)


@pytest.mark.parametrize("permission", [True, False, None])
def test_semantic_context_preserves_open_world_and_explicit_denial(scenario, policies, permission):
    policy = policies.tenants[0].model_copy(update={"upgrade_permitted": permission})
    original = "Prefix(:=<urn:test#>)\nOntology(<urn:test>\nClassAssertion(:Original :Remedy)\n)\n"
    ontology, asset = scenario.contextual_ontology(
        original, policy, "plack-" + "a" * 32, scenario.context_facts(policy)
    )
    assert "ClassAssertion(:Original :Remedy)" in ontology
    context = next(
        line
        for line in ontology.splitlines()
        if line.startswith("ClassAssertion(ObjectIntersectionOf") and "p:Context_" in line
    )
    assert ("ObjectComplementOf(p:UpgradePermitted)" in context) is (permission is False)
    assert (re.search(r" p:UpgradePermitted(?:\s|\))", context) is not None) is (permission is True)
    assert "p:UpgradeCompatibilityVerified" not in context
    assert "p:PackageUpgrade" not in context
    assert asset == scenario.NS + "Context_tenant_a"
    for row in scenario.binding_rows():
        assert f"<{row['canonical_remedy_iri']}>" in ontology


def test_bindings_keep_canonical_remedies_separate_from_action_profiles(scenario):
    rows = scenario.binding_rows()
    assert {row["ontology_individual"] for row in rows} == {
        scenario.CVE + "_Containers_Cna_Solutions",
        scenario.CVE + "_Containers_Cna_Workarounds",
    }
    assert {row["expected_action"] for row in rows} == {"upgrade", "configure_sid_generator"}
    assert all(row["countermeasure_iri"] != row["canonical_remedy_iri"] for row in rows)


@pytest.fixture
def request_inputs(scenario, policies):
    policy = policies.tenants[0]
    facts = scenario.context_facts(policy)
    scope = scenario.validation_scope(
        policy, facts, scenario.NS + "Context_tenant_a", "test-ontology-key", "a" * 64
    )
    profile = ValidationProfile(
        run_id="test-run",
        asset_id="observed-plack-session",
        ranking_sha256="b" * 64,
        **scope.model_dump(),
    )
    bindings = [
        CandidateBinding.model_validate(
            {name: row[name] for name in ("cve_id", "strategy_id", "ontology_individual")}
        )
        for row in scenario.binding_rows()
    ]
    ranking = SimpleNamespace(
        results=[
            SimpleNamespace(
                cve_id=scenario.CVE,
                ranking=SimpleNamespace(
                    decision_id="test-ranking-id",
                    ranked_strategies=[SimpleNamespace(id=b.ontology_individual) for b in bindings],
                ),
            )
        ]
    )
    preparation = SimpleNamespace(
        bindings=bindings,
        input_digests={
            "runtime_evidence": "c" * 64,
            "candidate_strategies": "d" * 64,
        },
    )
    candidates = [
        {
            "id": strategy,
            "action": spec["action"],
            "prerequisites": list(spec["requirements"]),
            "constraints": spec["constraints"],
        }
        for strategy, spec in scenario.REMEDIES.items()
    ]
    return ranking, preparation, {"candidate_strategies": {"strategies": candidates}}, profile


def test_real_request_builder_carries_case_binding_and_policy(scenario, request_inputs):
    requests = validation_requests(*request_inputs)
    for (_, strategy), request in requests.items():
        context = request.operational_context
        assert request.countermeasure_iri == scenario.NS + scenario.REMEDIES[strategy]["profile"]
        assert context.policy_id == POLICY_V2_ID and context.policy_digest == POLICY_V2_DIGEST
        assert context.ontology_individual.startswith(scenario.CVE + "_Containers_Cna_")
        assert "upgrade_compatibility_verified" not in context.available_capabilities
        assert "expected_action" not in request.model_dump_json()


@pytest.mark.parametrize(
    "strategy,wrong_action",
    [
        ("S_PLACK_UPGRADE", "configure_sid_generator"),
        ("S_PLACK_SECURE_SID", "upgrade"),
    ],
)
def test_candidate_cannot_use_another_actions_semantic_profile(
    request_inputs, strategy, wrong_action
):
    candidate = next(
        row
        for row in request_inputs[2]["candidate_strategies"]["strategies"]
        if row["id"] == strategy
    )
    candidate["action"] = wrong_action
    with pytest.raises(ValueError, match="action differs"):
        validation_requests(*request_inputs)


def test_candidate_cannot_drop_restart_constraint(request_inputs):
    request_inputs[2]["candidate_strategies"]["strategies"][1]["constraints"] = []
    with pytest.raises(ValueError, match="Constraint mapping differs"):
        validation_requests(*request_inputs)


def test_legacy_binding_serialization_is_unchanged():
    raw = {
        "cve_id": "CVE-2025-40923",
        "strategy_id": "S_OLD",
        "ontology_individual": "OldRemedy",
        "countermeasure_iri": "urn:test:remedy",
    }
    binding = ValidationBinding.model_validate(raw)
    assert binding.model_dump() == raw
    assert json.loads(binding.model_dump_json()) == raw


@pytest.mark.parametrize("fault", ["tamper", "traversal"])
def test_source_hash_and_path_must_be_valid(scenario, tmp_path, fault):
    source = tmp_path / "source.json"
    source.write_text("actual source")
    if fault == "tamper":
        files = {"source.json": "a" * 64}
    else:
        files = {"../outside.json": "a" * 64}
    with pytest.raises(ValueError, match="digest/path differs"):
        scenario.verify_files(tmp_path, files)


@pytest.fixture
def upgrade_capture(scenario, tmp_path, monkeypatch):
    root, reference, pins = (tmp_path / name for name in ("upgrade", "reference", "pins"))
    for path in (root / "sources", reference, pins):
        path.mkdir(parents=True)

    def write(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))

    prefix = tmp_path / "installation"
    runtime = {"version": "test-runtime"}
    write(
        reference / "source_manifest.json",
        {
            "files": {"application/lib/ObservedPlack.pm": "a" * 64},
            "perl": runtime,
        },
    )
    write(reference / "baseline.json", {"test_fixture": True})
    for phase, version, lockname, tapname, count in [
        ("before", "0.34", "cpan-lock.json", "generator-tests.tap", 19),
        ("after", "0.36", "cpan-upgrade-lock.json", "upgrade-tests.tap", 8),
    ]:
        software = {"version": version}
        lock = {"verified_module_sources": {}}
        for module, field in [
            ("Plack/Middleware/Session.pm", "loaded_module"),
            ("Plack/Session/State.pm", "state_module"),
        ]:
            relative = Path("lib/perl5") / module
            snapshot = root / phase / "installed-snapshot" / relative
            snapshot.parent.mkdir(parents=True, exist_ok=True)
            snapshot.write_text("test fixture source " + version + module)
            digest = scenario.sha256(snapshot)
            software[field] = {"path": str(prefix / relative), "sha256": digest}
            lock["verified_module_sources"][module] = digest
        write(root / "sources" / lockname, lock)
        write(pins / lockname, lock)
        write(root / phase / "baseline.json", {"software": software, "perl": runtime})
        (root / phase / tapname).write_text(
            "\n".join([f"ok {n} - fixture" for n in range(1, count + 1)] + [f"1..{count}"]) + "\n"
        )
    monkeypatch.setattr(scenario, "PROJECT", pins)
    payload = {
        "contract": "plack-local-upgrade-evidence-v1",
        "status": "verified-local-preflight",
        "source_version": "0.34",
        "target_version": "0.36",
        "capabilities": list(scenario.UNVERIFIED_UPGRADE),
        "same_install_prefix": True,
        "default_system_entropy_used": True,
        "activation": "fresh-process-start",
        "reference_manifest_sha256": scenario.sha256(reference / "source_manifest.json"),
        "reference_observation_sha256": scenario.sha256(reference / "baseline.json"),
        "application_module_sha256": "a" * 64,
        "installation_prefix": str(prefix),
        "install_commands": {
            phase: ["perl", "cpanm", "--local-lib-contained", str(prefix)]
            for phase in ("before", "after")
        },
        "files": {
            p.relative_to(root).as_posix(): scenario.sha256(p)
            for p in root.rglob("*")
            if p.is_file()
        },
    }
    path = root / "upgrade-evidence.json"
    write(path, payload)
    return path, reference, payload


def test_qualified_upgrade_evidence_enables_only_technical_facts(
    scenario, policies, upgrade_capture
):
    path, reference, _ = upgrade_capture
    result = scenario.load_upgrade_evidence(path, reference)
    assert result["target_version"] == "0.36"
    for policy in policies.tenants:
        facts = scenario.context_facts(policy, upgrade_verified=True)
        for name in scenario.UNVERIFIED_UPGRADE:
            assert facts[name] == {"value": True, "origin": "observed-local-upgrade-preflight"}
        assert facts["upgrade_permitted"]["value"] is policy.upgrade_permitted
    assert policies.tenants[1].upgrade_permitted is False


@pytest.mark.parametrize(
    "fault",
    [
        "contract",
        "version",
        "permission",
        "reference",
        "tamper",
        "lock",
        "tap",
        "runtime",
        "prefix",
    ],
)
def test_unqualified_upgrade_evidence_is_rejected(scenario, upgrade_capture, fault):
    path, reference, payload = upgrade_capture
    root = path.parent
    modified = None
    if fault == "contract":
        payload["contract"] = "unknown"
    elif fault == "version":
        payload["target_version"] = "0.35"
    elif fault == "permission":
        payload["capabilities"] = ["upgrade_permitted"]
    elif fault == "reference":
        payload["reference_observation_sha256"] = "f" * 64
    elif fault == "tamper":
        (root / "before/baseline.json").write_text("changed bytes")
    elif fault == "lock":
        modified = root / "sources/cpan-upgrade-lock.json"
        modified.write_text(modified.read_text() + " ")
    elif fault == "tap":
        modified = root / "after/upgrade-tests.tap"
        modified.write_text("not ok 1\n1..1\n")
    elif fault == "runtime":
        modified = root / "after/baseline.json"
        data = json.loads(modified.read_text())
        data["perl"] = {"version": "other-runtime"}
        modified.write_text(json.dumps(data))
    elif fault == "prefix":
        payload["install_commands"]["after"][-1] += "-different"
    if modified is not None:
        payload["files"][modified.relative_to(root).as_posix()] = scenario.sha256(modified)
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError):
        scenario.load_upgrade_evidence(path, reference)
