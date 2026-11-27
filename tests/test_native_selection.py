"""Selection from actual MCP stdio validations; inference/services remain synthetic."""

import pytest
import test_operational_validation as validation_tests
from test_native_strategic import connection
from test_operational_validation import profile_for, validate_all

from thesis_agents.mcp.operational_contracts import ACTION_REQUIREMENTS
from thesis_agents.strategic.selection_session import (
    NativeSelectionSession,
)
from thesis_agents.strategic.validation_session import NativeValidationSession

canonical_prepared = validation_tests.canonical_prepared
ranked = validation_tests.ranked


def validated_case(ranked, tmp_path, scenario="accepted"):
    profile = profile_for(ranked)
    fault = "none"
    if scenario == "alternative":
        profile.prohibited_actions = ["upgrade"]
    elif scenario == "semantic-alternative":
        fault = "semantic-first-rejected"
    elif scenario == "independent-cves":
        fault = "semantic-one-cve-rejected"
    elif scenario == "missing":
        profile.available_capabilities = []
    elif scenario == "review":
        profile.constraint_mappings = []
    elif scenario == "rejected":
        profile.prohibited_actions = list(ACTION_REQUIREMENTS)
    elif scenario == "mixed":
        profile.available_capabilities.remove("maintenance_window")
        profile.constraint_mappings = [
            m for m in profile.constraint_mappings if m.strategy_id != "S_ISOLATE"
        ]
        profile.prohibited_actions = ["block_deployment", "monitor"]
    client = connection(tmp_path, fault)
    session = NativeValidationSession(ranked, tmp_path / "validated", profile, client)
    with client:
        artifact = validate_all(session)
    return session.output_dir, artifact


@pytest.mark.parametrize(
    "scenario,selected,outcome",
    [
        ("accepted", "S_UPGRADE", "recommended"),
        ("alternative", "S_ISOLATE", "recommended"),
        ("semantic-alternative", "S_ISOLATE", "recommended"),
        ("missing", None, "requires_prerequisites"),
        ("review", None, "requires_review"),
        ("rejected", None, "no_valid_strategy"),
        ("mixed", None, "requires_review"),
    ],
)
def test_first_effective_acceptance_per_cve_preserves_every_native_outcome(
    ranked, tmp_path, scenario, selected, outcome
):
    directory, validation = validated_case(ranked, tmp_path, scenario)
    original = {str(p): p.read_bytes() for p in directory.rglob("*") if p.is_file()}
    session = NativeSelectionSession(directory, tmp_path / "selection")
    session.get_context()
    publication = session.publish_native_recommendation()
    artifact = session.assert_complete()
    assert publication == session.publish_native_recommendation()
    assert len(artifact.results) == 2
    for result in artifact.results:
        assert result.selected_strategy_id == selected and result.outcome == outcome
        assert [r.ranking.score for r in result.candidates] == [10, 5, 10 / 3, 2.5]
        assert [r.validation for r in result.candidates] == [
            a for a in validation.attempts if a.cve_id == result.cve_id
        ]
        if selected:
            choice = next(r for r in result.candidates if r.disposition == "selected")
            assert choice.validation.strategy_id == selected
            assert choice.validation.response.effective_status == "accepted"
            assert choice.validation.request.countermeasure_iri.endswith(choice.ranking.id)
            assert choice.ranking.id != selected
        else:
            assert all(r.disposition == "not_acceptable" for r in result.candidates)
    assert artifact.shared_finalization == "pending" and artifact.status == "dry_run_completed"
    assert artifact.deployment_verified is False and artifact.action_execution == "not_performed"
    assert artifact.provenance_scope == "local_artifact_lineage"
    assert original == {str(p): p.read_bytes() for p in directory.rglob("*") if p.is_file()}


@pytest.fixture
def validated(ranked, tmp_path):
    return validated_case(ranked, tmp_path)[0]


def test_each_cve_has_its_own_decision_without_promoting_another_cve_winner(ranked, tmp_path):
    directory, _ = validated_case(ranked, tmp_path, "independent-cves")
    session = NativeSelectionSession(directory, tmp_path / "selection")
    session.publish_native_recommendation()
    first, second = session.assert_complete().results
    assert first.cve_id == "CVE-2021-44228" and first.outcome == "no_valid_strategy"
    assert first.selected_strategy_id is None
    assert second.cve_id == "CVE-2021-99999" and second.outcome == "recommended"
    assert second.selected_strategy_id == "S_UPGRADE"
    assert first.ranking_decision_id != second.ranking_decision_id
