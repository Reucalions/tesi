# Domain-rule tests independent of LLM inference. Explicit fixtures and temporary directories
# exercise successful paths and invalid generated output. Tests that alter _artifacts intentionally
# simulate corruption; this is not a supported API for agents or application code.
import hashlib
import json

import pytest
from pydantic import ValidationError

from thesis_agents.fixtures import fixture_candidates, fixture_evidence, run_fixtures
from thesis_agents.orchestration.artifacts import ARTIFACT_SCHEMAS, ArtifactSession, json_payload
from thesis_agents.schemas import (
    CandidateStrategies,
    ProvenanceRecord,
    SemanticValidationReport,
    StaticTelemetry,
)


def prepare(session):
    # Prepare a session through ranking without selecting a strategy. Tests share this checkpoint
    # when exercising validation and decision logic.
    session.publish_runtime_evidence(json_payload(fixture_evidence(session)))
    report = session.lookup_vulnerabilities()
    session.publish_vulnerability_report(json_payload(report))
    session.publish_candidate_strategies(json_payload(fixture_candidates(["CVE-2021-44228"])))
    session.build_argumentation_graph()
    session.rank_graph()


def test_full_fixture_run_and_provenance_hashes(session):
    # Check the complete contract: expected strategy, eight valid JSON outputs, file digests, and
    # activity references. Provenance must explicitly identify fixtures.
    decision = run_fixtures(session)
    assert decision.selected_strategy_id == "S_UPGRADE"
    assert decision.ranking[0].score == 0.875
    for name, schema in ARTIFACT_SCHEMAS.items():
        schema.model_validate_json((session.output_dir / f"{name}.json").read_text())
    provenance = session.require("provenance", ProvenanceRecord)
    assert provenance.mode == "fixtures"
    assert all(agent.startswith("fixture:") for agent in provenance.agents)
    assert len(provenance.entities) == 8  # Seven domain outputs plus the input.
    entities = {e.id for e in provenance.entities}
    for entity in provenance.entities:
        assert (
            hashlib.sha256((session.output_dir / entity.filename).read_bytes()).hexdigest()
            == entity.sha256
        )
    for activity in provenance.activities:
        assert set(activity.used + activity.generated) <= entities
    assert session.record_provenance()["stored"]


def test_rejected_best_candidate_falls_back(case, tmp_path):
    # A missing upgrade prerequisite leaves its benefit unchanged: it still ranks first but fails
    # validation. The next candidate is then checked and selected.
    case.available_capabilities.remove("maintenance_window")
    session = ArtifactSession(case, tmp_path, mode="fixtures")
    decision = run_fixtures(session)
    assert decision.selected_strategy_id == "S_ISOLATE"
    attempts = session.require("semantic_validation", SemanticValidationReport).validations
    assert [(v.strategy_id, v.valid) for v in attempts] == [
        ("S_UPGRADE", False),
        ("S_ISOLATE", True),
    ]
    assert attempts[0].missing_requirements == ["maintenance_window"]


def test_all_candidates_rejected(case, tmp_path):
    # Missing capabilities must not produce an arbitrary selection. Retain all four rejected
    # attempts to explain no_valid_strategy.
    case.available_capabilities = []
    session = ArtifactSession(case, tmp_path, mode="fixtures")
    result = run_fixtures(session)
    assert result.status == "no_valid_strategy"
    assert result.selected_strategy_id is None
    assert len(session.require("semantic_validation", SemanticValidationReport).validations) == 4


def test_unknown_version_is_inconclusive_not_safe(case, tmp_path):
    # A version outside fixture coverage must yield insufficient_evidence, an empty ranking, and no
    # selected validation, rather than a safety claim.
    case.package_version = "99.0.0"
    session = ArtifactSession(case, tmp_path, mode="fixtures")
    result = run_fixtures(session)
    assert result.status == "insufficient_evidence"
    assert result.ranking == []
    assert result.semantic_validation is None
    assert session.require("candidate_strategies", CandidateStrategies).strategies == []


def test_input_rejects_extra_fields_and_string_booleans(case):
    # Check strict contracts: strings must not silently become Boolean facts, and unknown fields
    # must not be ignored.
    for changes in ({"endpoint_exposed": "false"}, {"unrecognized": True}):
        with pytest.raises(ValidationError):
            StaticTelemetry.model_validate(case.model_dump() | changes)


def test_llm_cannot_bypass_backend_prerequisites(case, tmp_path):
    # Removing candidate prerequisites must not remove mandatory backend requirements: upgrading
    # still needs a maintenance window.
    case.available_capabilities.remove("maintenance_window")
    session = ArtifactSession(case, tmp_path, mode="fixtures")
    session.publish_runtime_evidence(json_payload(fixture_evidence(session)))
    session.publish_vulnerability_report(json_payload(session.lookup_vulnerabilities()))
    candidates = fixture_candidates(["CVE-2021-44228"])
    candidates.strategies[0].prerequisites = []
    session.publish_candidate_strategies(json_payload(candidates))
    session.build_argumentation_graph()
    session.rank_graph()
    assert session.validate_countermeasure("S_UPGRADE")["valid"] is False


def test_publication_immutable_and_output_not_overwritten(session):
    # Check identical retries, rejection of changed publications, and protection of a used
    # directory. The first publication remains authoritative.
    evidence = fixture_evidence(session)
    payload = evidence.model_dump_json()
    session.publish_runtime_evidence(payload)
    assert session.publish_runtime_evidence(payload) == json.loads(payload)
    evidence.observations = ["Changed observation"]
    with pytest.raises(ValueError, match="immutable"):
        session.publish_runtime_evidence(evidence.model_dump_json())
    with pytest.raises(ValueError, match="must be empty"):
        ArtifactSession(session.case, session.output_dir)


def test_fake_success_without_provenance_is_not_complete(session):
    # An existing decision does not establish completion; provenance is also required. The final
    # check must not rely on the last output alone.
    prepare(session)
    session.validate_countermeasure("S_UPGRADE")
    session.publish_final_decision("S_UPGRADE", "Grounded in local tool outputs")
    with pytest.raises(ValueError, match="provenance"):
        session.assert_complete()
