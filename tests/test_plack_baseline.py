"""Baseline control contracts; all backends in these unit tests are explicit fixtures."""

from types import SimpleNamespace

import pytest
import test_native_finalization as finalization_tests
import test_plack_communities as community_tests
from test_plack_communities import FixtureLookup

from thesis_agents.canonical.contracts import CandidateBinding
from thesis_agents.orchestration.deterministic import DeterministicController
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
