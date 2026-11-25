"""Offline boundaries; recorded native receipts are fixtures, not new commits."""

import json
from pathlib import Path

import pytest

from thesis_agents.mcp.finalization_contracts import FinalizationResponse
from thesis_agents.mcp.shared_client import SharedMCPProfile
from thesis_agents.strategic.composition import (
    CompositionInputs,
    CompositionPlan,
    LocalCompositionCompatibility,
    NativeCompositionAssessment,
    composition_provenance,
    evaluate_composition,
    file_digest,
    load_composition_compatibility,
)
from thesis_agents.strategic.composition_session import NativeCompositionSession
from thesis_agents.strategic.finalization_session import NativeStrategicFinalization

FIXTURES = Path(__file__).parent / "fixtures/plack_composition"
PLAN = Path(__file__).parents[1] / "config/plack/composition-plan.json"


@pytest.fixture(params=["a", "b"])
def inputs(request):
    tenant = request.param
    source = FIXTURES / f"source-{tenant}.json"
    runtime = (FIXTURES / f"runtime-{tenant}.json").read_text()
    telemetry = json.loads(runtime)["telemetry"]
    compatibility = LocalCompositionCompatibility(
        contract="plack-composition-compatibility-v1",
        **{
            field: "sha256:" + "a" * 64
            for field in [
                "bundle_manifest_sha256",
                "upgrade_evidence_sha256",
                "observed_baseline_sha256",
                "before_workaround_sha256",
                "after_workaround_sha256",
                "application_module_sha256",
            ]
        },
        observed_instance=telemetry["query"]["service_instance_id"],
        telemetry_source_sha256="sha256:" + telemetry["source_sha256"],
    )
    return CompositionInputs(
        plan_json=PLAN.read_text(),
        runtime_evidence_json=runtime,
        native_finalization=FinalizationResponse.model_validate_json(source.read_bytes()),
        compatibility=compatibility,
    )


def test_whole_sequence_distinguishes_tenant_permission_from_prefix(inputs):
    outcome = evaluate_composition(inputs)
    tenant = inputs.native_finalization.record.tenant_id
    if tenant == "Org1MSP":
        assert outcome.status == "accepted" and outcome.whole_plan_acceptable
        assert outcome.acceptable_prefix_length == 2
        assert outcome.expected_final_state.session_version == "0.36"
        assert outcome.expected_final_state.sid_generator == "secure_override"
    else:
        assert outcome.status == "rejected" and not outcome.whole_plan_acceptable
        assert outcome.acceptable_prefix_length == 1 and outcome.first_blocking_step == 2
        assert outcome.expected_final_state is None
        assert outcome.steps[1].prohibited_action
        assert outcome.steps[1].missing_capabilities == ["upgrade_permitted"]
        assert "policy_prohibits_action" in outcome.steps[1].reason_codes
        assert inputs.native_finalization.record.document.recommendation.selected_strategy_id == (
            "S_PLACK_SECURE_SID"
        )


def test_predicted_effects_do_not_modify_observations_policy_or_native_order(inputs):
    original = inputs.model_dump_json()
    result = evaluate_composition(inputs)
    assert inputs.model_dump_json() == original
    assert inputs.runtime.software[0].version == "0.34"
    native = inputs.native_finalization.record.document.recommendation.candidates
    assert native[0].validation.strategy_id == "S_PLACK_UPGRADE"
    assert result.steps[0].strategy_id == "S_PLACK_SECURE_SID"
    assert result.steps[0].expected_state_after.session_version == "0.34"
    assert result.action_execution == "not_performed"


def test_missing_configuration_evidence_blocks_dependent_step(inputs):
    payload = inputs.model_dump()
    payload["compatibility"] = None
    outcome = evaluate_composition(CompositionInputs.model_validate(payload))
    assert outcome.status == "requires_review" and not outcome.whole_plan_acceptable
    assert outcome.acceptable_prefix_length == 0 and outcome.first_blocking_step == 1
    assert outcome.steps[1].status == "blocked_by_previous_step"
    assert outcome.steps[1].expected_state_after is None


@pytest.mark.parametrize(
    "corruption", ["reverse", "dependency", "erase_override", "action", "execution"]
)
def test_plan_refuses_unsupported_order_effects_or_execution(corruption):
    payload = json.loads(PLAN.read_bytes())
    if corruption == "reverse":
        payload["steps"].reverse()
    elif corruption == "dependency":
        payload["steps"][1]["depends_on"] = []
    elif corruption == "erase_override":
        payload["steps"][1]["expected_state"]["sid_generator"] = "library_default"
    elif corruption == "action":
        payload["steps"][0]["action"] = "isolate"
    else:
        payload["action_execution"] = "performed"
    with pytest.raises(ValueError):
        CompositionPlan.model_validate(payload)


def test_recomputed_assessment_rejects_forged_whole_plan_result(inputs):
    assessment = NativeCompositionAssessment(
        assessment_id=inputs.assessment_id, inputs=inputs, outcome=evaluate_composition(inputs)
    )
    payload = assessment.model_dump()
    payload["outcome"]["acceptable_prefix_length"] = (
        (payload["outcome"]["acceptable_prefix_length"] + 1) % 3
    )
    with pytest.raises(ValueError, match="outcome differs"):
        NativeCompositionAssessment.model_validate(payload)
    provenance = composition_provenance(assessment)
    assert provenance["entities"][1]["attributes"]["transaction_id"] == (
        inputs.native_finalization.record.transaction_id
    )
    assert (
        provenance["entities"][0]["attributes"]["composition_ledger_publication"] == "not_performed"
    )


@pytest.mark.parametrize("corruption", ["instance", "source", "runtime_bytes"])
def test_composition_rejects_unrelated_or_changed_evidence(inputs, corruption):
    payload = inputs.model_dump()
    if corruption == "instance":
        payload["compatibility"]["observed_instance"] = "another-process"
    elif corruption == "source":
        payload["compatibility"]["telemetry_source_sha256"] = "sha256:" + "f" * 64
    else:
        payload["runtime_evidence_json"] += "\n"
    with pytest.raises(ValueError):
        CompositionInputs.model_validate(payload)


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


@pytest.fixture
def bundle(tmp_path):
    root = tmp_path / "bundle"
    app = "c" * 64
    perl = {"version": "fixture-perl", "os": "fixture"}
    baseline = dict(
        software={"version": "0.34"},
        mode="baseline",
        generator_calls=[],
        service_instance_id="fixture-instance",
        perl=perl,
        configuration={"application_module": {"sha256": app}},
    )
    write(root / "sources/workload/baseline.json", baseline)
    for phase, version in [("before", "0.34"), ("after", "0.36")]:
        requests = []
        for session in range(1, 4):
            requests.extend(
                dict(session=session, visit=visit, sid_sha256=str(session), status=200)
                for visit in [1, 2]
            )
        report = dict(
            software={"version": version},
            mode="workaround",
            perl=perl,
            generator_calls=["1", "2", "3"],
            requests=requests,
            configuration={
                "application_module": {"sha256": app},
                "activation": "fresh-process-start",
            },
        )
        write(root / f"sources/upgrade/{phase}/workaround.json", report)
    write(root / "sources/source-integration/baseline/otel.ndjson", {"fixture": True})
    return root


def pin_bundle(root):
    upgrade = root / "sources/upgrade"
    files = {
        str(p.relative_to(upgrade)): file_digest(p)[7:]
        for p in upgrade.rglob("*.json")
        if p.name != "upgrade-evidence.json"
    }
    proof = dict(
        contract="plack-local-upgrade-evidence-v1",
        status="verified-local-preflight",
        same_install_prefix=True,
        source_version="0.34",
        target_version="0.36",
        application_module_sha256="c" * 64,
        perl={"version": "fixture-perl", "os": "fixture"},
        files=files,
    )
    write(upgrade / "upgrade-evidence.json", proof)
    manifest = dict(
        upgrade_preflight_sha256=file_digest(upgrade / "upgrade-evidence.json")[7:],
        observed_instance="fixture-instance",
        files={
            str(p.relative_to(root)): file_digest(p)[7:]
            for p in root.rglob("*")
            if p.is_file() and p.name != "manifest.json"
        },
    )
    write(root / "manifest.json", manifest)
    return file_digest(root / "manifest.json"), file_digest(
        root / "sources/source-integration/baseline/otel.ndjson"
    )


def test_local_compatibility_checks_override_both_versions_and_roundtrips(bundle):
    pin, telemetry = pin_bundle(bundle)
    proof = load_composition_compatibility(bundle, pin, telemetry)
    assert proof.checked_session_requests == 12 and proof.override_active_before_and_after
    assert proof.session_continuity_across_restart == "not_verified"
    assert proof.scope == "reused_local_preflight_same_application"


@pytest.mark.parametrize(
    "corruption", ["wrong_app", "callback", "cookie", "version", "source_digest"]
)
def test_hashed_but_incompatible_transition_is_rejected(bundle, corruption):
    path = bundle / "sources/upgrade/after/workaround.json"
    report = json.loads(path.read_bytes())
    if corruption == "wrong_app":
        report["configuration"]["application_module"]["sha256"] = "d" * 64
    elif corruption == "callback":
        report["generator_calls"] = []
    elif corruption == "cookie":
        report["requests"][1]["sid_sha256"] = "changed"
    elif corruption == "version":
        report["software"]["version"] = "0.34"
    write(path, report)
    pin, telemetry = pin_bundle(bundle)
    with pytest.raises(ValueError):
        load_composition_compatibility(
            bundle, pin, "sha256:" + "d" * 64 if corruption == "source_digest" else telemetry
        )


@pytest.fixture
def session(inputs, tmp_path, monkeypatch):
    native = inputs.native_finalization
    source = tmp_path / "input"
    source.mkdir()
    final = NativeStrategicFinalization(
        run_id=native.record.document.run_id,
        asset_id=native.record.document.asset_id,
        backend_kind="real",
        results=[native],
    )
    (source / "final.json").write_text(final.model_dump_json(by_alias=True))
    (source / "runtime.json").write_text(inputs.runtime_evidence_json)
    (source / "plan.json").write_text(inputs.plan_json)
    (source / "compatibility.json").write_text(inputs.compatibility.model_dump_json())
    calls = []

    class Client:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def get_finalization(self, decision_id, finalization_id):
            calls.append((decision_id, finalization_id))
            return native.model_copy(deep=True)

    monkeypatch.setattr("thesis_agents.strategic.composition_session.SharedServicesClient", Client)
    profile = SharedMCPProfile.model_validate(
        dict(
            connection=dict(
                transport="mcp-stdio",
                command="fixture",
                args=[],
                expected_kind="real",
            )
        )
    )
    result = NativeCompositionSession(
        native_finalization=source / "final.json",
        runtime_evidence=source / "runtime.json",
        plan=source / "plan.json",
        plan_sha256=file_digest(source / "plan.json"),
        compatibility=source / "compatibility.json",
        compatibility_sha256=file_digest(source / "compatibility.json"),
        shared_profile=profile,
        tenant_id=native.record.tenant_id,
        output=tmp_path / "output",
    )
    return result, source, calls


def test_session_requires_exact_readback_and_freezes_assessment_provenance(session):
    result, _, calls = session
    assert result.get_context()["next_operation"] == {"tool": "reread_native_finalization"}
    result.reread_native_finalization()
    result.assess_predefined_composition()
    result.assert_complete()
    assert len(calls) == 1 and result.next_operation() is None
    path = result.output / "provenance.json"
    payload = json.loads(path.read_bytes())
    payload["relations"] = []
    write(path, payload)
    with pytest.raises(ValueError, match="provenance changed"):
        result.assert_complete()


def test_missing_readback_latches_failure_without_publication(session):
    result, _, calls = session
    with pytest.raises(ValueError, match="prior MCP readback"):
        result.assess_predefined_composition()
    assert result.next_operation() is None and not calls
    assert not (result.output / "native_predefined_composition.json").exists()


def test_changed_input_cannot_be_published_after_readback(session):
    result, source, calls = session
    result.reread_native_finalization()
    with (source / "plan.json").open("a") as stream:
        stream.write("\n")
    with pytest.raises(ValueError, match="input changed"):
        result.assess_predefined_composition()
    assert len(calls) == 1 and result.next_operation() is None


def test_mismatched_native_readback_latches_failure(session, monkeypatch):
    result, _, _ = session
    monkeypatch.setattr(
        "thesis_agents.strategic.composition_session.SharedServicesClient.get_finalization",
        lambda *args: None,
    )
    with pytest.raises(ValueError, match="readback differs"):
        result.reread_native_finalization()
    assert result.next_operation() is None
