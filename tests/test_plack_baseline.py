"""Baseline control contracts; all backends in these unit tests are explicit fixtures."""

import json
from types import SimpleNamespace

import pytest
import test_native_finalization as finalization_tests
import test_plack_communities as community_tests
from test_plack_communities import FixtureLookup, publish_sources

from thesis_agents.canonical.contracts import CandidateBinding
from thesis_agents.execution_runtime import run_real
from thesis_agents.orchestration.deterministic import DeterministicController
from thesis_agents.orchestration.native_dag import NativeArtifactDAG
from thesis_agents.plack_baseline import PlackBaselineSourceSession
from thesis_agents.strategic.finalization_session import NativeFinalizationSession

canonical_prepared = finalization_tests.canonical_prepared
ranked = finalization_tests.ranked
selected = finalization_tests.selected
session = community_tests.session


@pytest.fixture
def baseline(session, tmp_path):
    original = session
    profile = SimpleNamespace(
        candidate_catalog=original.catalog,
        preparation_scope=SimpleNamespace(
            bindings=[CandidateBinding.model_validate(b) for b in original._bindings]
        ),
    )
    source = PlackBaselineSourceSession(original.case, tmp_path / "baseline-sources", profile)
    source.vulnerability_tool = FixtureLookup()
    return source


def test_baseline_publishes_the_same_catalog_with_truthful_origin_and_no_review(baseline):
    publish_sources(baseline)
    row = baseline.publish_catalog()
    assert row["inference"] == "not_performed"
    assert row["producer"] == "OperatorCaseCatalog"
    assert row["contract"] == "operator-case-candidates-v1"
    assert "reviews" not in row
    assert baseline._require_strategic_inputs()[2].strategies == baseline.catalog.load_candidates()
    assert baseline.publish_catalog() == row
    assert baseline.get_context()["mode"] == "deterministic"
    assert (
        baseline.get_context()["artifact_producers"]["candidate_strategies"]
        == "OperatorCaseCatalog"
    )
    with pytest.raises(ValueError, match="reviews"):
        baseline.publish_catalog_reviews([])


@pytest.mark.parametrize("fault", ["missing", "catalog", "finding"])
def test_baseline_cannot_bypass_catalog_or_confirmed_finding_checks(baseline, fault):
    if fault != "missing":
        publish_sources(baseline)
    if fault == "catalog":
        baseline.catalog.path.write_text("{}")
    elif fault == "finding":
        baseline._artifacts["vulnerability_report"].vulnerabilities.clear()
    with pytest.raises(ValueError):
        baseline.publish_catalog()
    assert not (baseline.output_dir / "candidate_strategies.json").exists()


@pytest.mark.parametrize("option", ["factory", "model", "workflow", "catalog"])
def test_baseline_rejects_inference_or_unfrozen_configuration_before_any_io(tmp_path, option):
    profile = SimpleNamespace(candidate_catalog=object())
    kwargs = dict(inference_mode="deterministic")
    if option == "factory":
        kwargs["backend_factory"] = lambda: pytest.fail("Model factory called")
    elif option == "model":
        kwargs["model"] = "forbidden-model"
    elif option == "workflow":
        kwargs["workflow"] = "auto"
    else:
        profile.candidate_catalog = None
    with pytest.raises(ValueError):
        run_real(profile, None, tmp_path / "out", **kwargs)
    assert not (tmp_path / "out").exists()


def test_failed_acquisition_blocks_descendants_without_retry_or_fallback(tmp_path):
    def fail():
        raise RuntimeError("Explicit source fixture unavailable")

    source = SimpleNamespace(get_context=lambda: {}, collect_runtime_evidence=fail)
    controller = DeterministicController(tmp_path, "run-fixture")
    dag = NativeArtifactDAG(
        tmp_path, run_id="run-fixture", workflow="pipeline", inference_mode="deterministic"
    )
    checks = [(s, lambda: None) for s in ["telemetry", "vulnerability", "countermeasure"]]
    with pytest.raises(RuntimeError, match="unavailable"):
        controller.sources(source, dag, checks)
    assert dag.state["nodes"]["telemetry"]["status"] == "failed"
    assert all(n["status"] == "blocked" for s, n in dag.state["nodes"].items() if s != "telemetry")
    rows = [json.loads(x) for x in controller.path.read_text().splitlines()]
    assert [e["tool"] for e in rows if e["event"] == "tool_started"] == [
        "get_context",
        "collect_runtime_evidence",
    ]
    assert rows[-1]["event"] == "tool_failed"


def test_controller_rejects_operations_outside_its_stage_before_invocation(tmp_path):
    controller = DeterministicController(tmp_path, "run-fixture")
    session = SimpleNamespace(get_context=lambda: {}, next_operation=lambda: {"tool": "unsafe"})
    with pytest.raises(ValueError, match="outside"):
        controller.finish("ranking", session)
    assert not hasattr(session, "unsafe")


@pytest.mark.parametrize("fault", [None, "readback"])
def test_native_finalization_uses_real_session_guards_without_inference(
    selected, tmp_path, monkeypatch, fault
):
    from thesis_agents.orchestration.chat_agent import ArtifactChatAgent

    def forbidden(*args, **kwargs):
        pytest.fail("No CAMEL agent may be constructed by the baseline")

    monkeypatch.setattr(ArtifactChatAgent, "__init__", forbidden)
    selection, backend = selected
    backend.fault = fault
    session = NativeFinalizationSession(selection.output_dir, tmp_path / "finalized", backend)
    controller = DeterministicController(tmp_path, session.recommendation.run_id)
    if fault:
        with pytest.raises(ValueError):
            controller.finish("finalization", session)
        assert not (session.output_dir / "native_strategic_finalization.json").exists()
    else:
        result = controller.finish("finalization", session)
        assert result.shared_finalization == "completed"
        assert backend.calls == ["finalize", "read", "finalize", "read"]
        assert controller.finish("finalization", session) == result
