"""Feedback contracts use synthetic receipts and self-contained Plack payloads."""

import copy
import hashlib
import json

import pytest
import test_strategy_registry as registry_tests

from thesis_agents.canonical.contracts import PreparationArtifact
from thesis_agents.canonical.feedback_candidates import (
    CamelFeedbackRegistryCandidates,
    FeedbackRegistryCandidates,
    materialize_feedback_catalog,
)
from thesis_agents.canonical.registry_catalog import materialize_registry_catalog
from thesis_agents.mcp.strategy_feedback import (
    FeedbackOutcome,
    FeedbackResponse,
    StrategyFeedback,
)
from thesis_agents.mcp.strategy_registry import StrategyResponse

versions = registry_tests.versions
profile = registry_tests.profile
source = registry_tests.source


def raw_sha(raw):
    return "sha256:" + hashlib.sha256(raw.encode()).hexdigest()


def feedback_for(version, author="Org2MSP", consumer="FIN_" + "c" * 64):
    target = version.reference.model_dump_json()
    accepted = version.strategy_id == "S_PLACK_SECURE_SID"
    status = "accepted" if accepted else "rejected"
    outcome = FeedbackOutcome(
        semantic_status=status,
        operational_status=status,
        effective_status=status,
        disposition="selected" if accepted else "not_acceptable",
        prohibited_action=not accepted,
        missing_capabilities=[] if accepted else ["upgrade_permitted"],
        unassessed_constraints=[],
    ).model_dump_json()
    key = f"strategy:{version.cve_id}:{version.owner_msp}:{version.strategy_id}:{version.version}"
    identity = author + "\x00" + consumer + "\x00" + key
    record = StrategyFeedback(
        contract="shared-strategy-feedback-v1",
        feedback_id="FB_" + hashlib.sha256(identity.encode()).hexdigest(),
        author_msp=author,
        target_json=target,
        target_sha256=raw_sha(target),
        consumer_finalization_id=consumer,
        consumer_document_sha256="sha256:" + "d" * 64,
        outcome_json=outcome,
        outcome_sha256=raw_sha(outcome),
        observation_kind="native-revalidation-dry-run",
        action_execution="not_performed",
        transaction_id="fixture-feedback-" + version.strategy_id,
    )
    return FeedbackResponse(
        contract="shared-feedback-response-v1",
        record=record,
        commit=dict(
            transaction_id=record.transaction_id,
            block_number="1",
            validation_code=0,
            successful=True,
        ),
        ledger_readback_verified=True,
        action_execution="not_performed",
    ).model_dump(mode="json")


@pytest.fixture
def feedback(versions):
    return [feedback_for(StrategyResponse.model_validate(v).record) for v in versions]


@pytest.mark.parametrize(
    "field,value",
    [
        ("outcome_json", "{}"),
        ("target_json", "{}"),
        ("author_msp", "Org1MSP"),
        ("feedback_id", "FB_" + "0" * 64),
        ("action_execution", "performed"),
        ("observation_kind", "deployment-success"),
    ],
)
def test_feedback_rejects_corruption_forgery_and_execution_claims(feedback, field, value):
    row = copy.deepcopy(feedback[0]["record"])
    row[field] = value
    with pytest.raises(ValueError):
        StrategyFeedback.model_validate(row)


def test_catalog_uses_feedback_without_changing_policy_or_requirements(
    tmp_path, profile, versions, feedback
):
    original = profile.model_dump(mode="json")
    registry = materialize_registry_catalog(
        profile.candidate_catalog, versions, profile, tmp_path / "registry.json"
    )
    catalog = materialize_feedback_catalog(
        registry, feedback, "Org2MSP", tmp_path / "feedback.json"
    )
    assert profile.model_dump(mode="json") == original
    assert catalog.load_candidates() == registry.load_candidates()
    artifact = FeedbackRegistryCandidates(
        contract="feedback-registry-case-candidates-v1",
        producer="StrategyFeedbackTool",
        catalog_sha256=catalog.sha256,
        strategies=catalog.load_candidates(),
        inference="not_performed",
        numeric_ranking_weights="not-assigned",
        registry_versions=catalog.load_registry_versions(),
        feedback_records=catalog.load_feedback_records(),
    )
    assert artifact.feedback_records[0].target in [v.reference for v in artifact.registry_versions]
    camel = CamelFeedbackRegistryCandidates.model_validate(
        {
            **artifact.model_dump(mode="json"),
            "contract": "camel-feedback-registry-case-candidates-v1",
            "producer": "CountermeasureAgent",
            "inference": "camel",
            "reviews": [
                {
                    "strategy_id": c.id,
                    "rationale": "Review historical outcomes with fresh validation",
                }
                for c in artifact.strategies
            ],
        }
    )
    assert camel.feedback_records == artifact.feedback_records
    payload = json.loads((registry_tests.FIXTURES / "prepared.json").read_bytes())
    payload["assessment_origin"] = "tool_findings_with_shared_strategy_feedback"
    assert (
        PreparationArtifact.model_validate(payload).assessment_origin
        == payload["assessment_origin"]
    )


def test_derived_record_keeps_parent_content_and_tracks_feedback(versions, feedback):
    version = StrategyResponse.model_validate(versions[1]).record
    data = version.model_dump(mode="json")
    data.update(
        owner_msp="Org2MSP",
        version="1.0.1",
        source_finalization_id="FIN_" + "e" * 64,
        derivation=dict(
            parent_json=version.reference.model_dump_json(),
            feedback_id=feedback[1]["record"]["feedback_id"],
            feedback_transaction_id=feedback[1]["record"]["transaction_id"],
            adaptation_kind="consumer-requalification",
            content_change="none",
        ),
    )
    parsed = type(version).model_validate(data)
    assert parsed.content_json == version.content_json
    assert parsed.derivation.parent == version.reference
    data["derivation"]["parent_json"] = StrategyResponse.model_validate(
        versions[0]
    ).record.reference.model_dump_json()
    with pytest.raises(ValueError, match="parent template"):
        type(version).model_validate(data)
