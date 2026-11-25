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
from thesis_agents.mcp.client import MCPError
from thesis_agents.mcp.finalization_contracts import FinalizationDocument
from thesis_agents.mcp.strategy_feedback import (
    FeedbackOutcome,
    FeedbackResponse,
    StrategyFeedback,
    StrategyFeedbackClient,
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


def test_recorded_outcomes_remain_contextual_and_receipt_is_bound(feedback):
    records = [FeedbackResponse.model_validate(r) for r in feedback]
    assert [r.record.outcome.effective_status for r in records] == ["rejected", "accepted"]
    assert all(r.record.author_msp == "Org2MSP" for r in records)
    assert all(r.record.target.owner_msp == "Org1MSP" for r in records)
    row = copy.deepcopy(feedback[0])
    row["commit"]["transaction_id"] = "foreign"
    with pytest.raises(ValueError, match="commit differs"):
        FeedbackResponse.model_validate(row)


@pytest.mark.parametrize("change", ["effective", "selected", "prohibition"])
def test_contradictory_outcomes_cannot_be_promoted(feedback, change):
    outcome = StrategyFeedback.model_validate(feedback[0]["record"]).outcome.model_dump()
    if change == "effective":
        outcome["effective_status"] = "accepted"
    elif change == "selected":
        outcome["disposition"] = "selected"
    else:
        outcome["operational_status"] = "accepted"
    with pytest.raises(ValueError, match="inconsistent"):
        FeedbackOutcome.model_validate(outcome)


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


@pytest.mark.parametrize("change", ["author", "version", "duplicate", "empty"])
def test_materialization_rejects_unbound_feedback(tmp_path, profile, versions, feedback, change):
    registry = materialize_registry_catalog(
        profile.candidate_catalog, versions, profile, tmp_path / "registry.json"
    )
    if change == "author":
        feedback = [
            feedback_for(StrategyResponse.model_validate(v).record, author="Org1MSP")
            for v in versions
        ]
    elif change == "version":
        version = StrategyResponse.model_validate(versions[0]).record.model_copy(
            update={"version": "9.0.0"}
        )
        feedback = [feedback_for(version)]
    elif change == "duplicate":
        feedback = [feedback[0], feedback[0]]
    else:
        feedback = []
    with pytest.raises(ValueError):
        materialize_feedback_catalog(registry, feedback, "Org2MSP", tmp_path / "bad.json")


def test_feedback_authorities_are_independent_and_default_to_read_only(profile):
    client = StrategyFeedbackClient(profile.shared)
    assert set(client.client.contracts) == {"get_strategy_feedback", "search_strategy_feedback"}
    with pytest.raises(MCPError, match="disabled"):
        client.record_strategy_feedback("d", "f", "o", "c", "s", "1.0.0")
    with pytest.raises(MCPError, match="disabled"):
        client.publish_derived_strategy_version("d", "f", "s", "1.0.1", "fb")
    assert (
        "publish_derived_strategy_version"
        not in StrategyFeedbackClient(profile.shared, record=True).client.contracts
    )
    assert (
        "record_strategy_feedback"
        not in StrategyFeedbackClient(profile.shared, derive=True).client.contracts
    )


def test_client_correlates_exact_feedback_and_consumer_request(profile, feedback):
    client = StrategyFeedbackClient(profile.shared, record=True)
    client.client.call_tool = lambda name, args, parse: parse(
        {"ok": True, "action": name, "payload": feedback[0]}
    )
    record = FeedbackResponse.model_validate(feedback[0]).record
    assert client.get_strategy_feedback(record.feedback_id) == feedback[0]
    with pytest.raises(ValueError, match="identity differs"):
        client.get_strategy_feedback("FB_" + "0" * 64)
    with pytest.raises(ValueError, match="requested consumer"):
        client.record_strategy_feedback(
            "d", "FIN_" + "0" * 64, "Org1MSP", "CVE-2025-40923", "S_PLACK_UPGRADE", "1.0.0"
        )


@pytest.mark.parametrize("fault", ["version", "duplicate", "bookmark"])
def test_search_rejects_wrong_scope_or_continuation(profile, feedback, fault):
    record = StrategyFeedback.model_validate(feedback[0]["record"])
    payload = dict(
        contract="shared-feedback-search-v1",
        items=[record.model_dump(mode="json")],
        next_bookmark="",
    )
    version = "1.0.0"
    if fault == "version":
        version = "2.0.0"
    elif fault == "duplicate":
        payload["items"] *= 2
    else:
        payload["next_bookmark"] = "foreign"
    client = StrategyFeedbackClient(profile.shared)
    client.client.call_tool = lambda name, args, parse: parse(
        {"ok": True, "action": name, "payload": payload}
    )
    with pytest.raises(ValueError, match="search scope"):
        client.search_strategy_feedback(
            "Org1MSP", "CVE-2025-40923", "S_PLACK_UPGRADE", version, 2, ""
        )


def test_finalization_requires_versions_and_unique_feedback_references(source, versions, feedback):
    document = json.loads(source["record"]["document_json"])
    refs = [StrategyFeedback.model_validate(r["record"]).reference.model_dump() for r in feedback]
    document["feedback_sources"] = refs
    with pytest.raises(ValueError, match="requires reused"):
        FinalizationDocument.model_validate(document)
    document["registry_sources"] = [
        StrategyResponse.model_validate(v).record.reference.model_dump() for v in versions
    ]
    assert len(FinalizationDocument.model_validate(document).feedback_sources) == 2
    document["feedback_sources"] = [refs[0], refs[0]]
    with pytest.raises(ValueError, match="unique"):
        FinalizationDocument.model_validate(document)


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
