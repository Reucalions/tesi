"""Verify the complete version -> feedback -> fresh native run -> derived version chain."""

import argparse
import hashlib
import json
from pathlib import Path

from thesis_agents.canonical.feedback_candidates import FeedbackRegistryCandidates
from thesis_agents.mcp.strategy_feedback import FeedbackResponse
from thesis_agents.mcp.strategy_registry import StrategyResponse
from thesis_agents.strategic.finalization_session import NativeStrategicFinalization


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cycle", type=Path, required=True)
    parser.add_argument("--consumer", type=Path, required=True)
    parser.add_argument("--publication", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    records = [
        FeedbackResponse.model_validate(row)
        for row in json.loads((args.cycle / "feedback-records.json").read_bytes())
    ]
    old = json.loads((args.cycle / "source-consumer-finalization.json").read_bytes())
    old_document = json.loads(old["record"]["document_json"])
    run = args.consumer / "artifacts"
    final = NativeStrategicFinalization.model_validate_json(
        (run / "finalization/native_strategic_finalization.json").read_bytes()
    ).results[0]
    document = final.record.document
    candidates_path = run / "sources/candidate_strategies.json"
    candidates = FeedbackRegistryCandidates.model_validate_json(candidates_path.read_bytes())
    derived = StrategyResponse.model_validate_json(
        (args.publication / "derived-version.json").read_bytes()
    )
    assert (
        document.tenant_id == "Org2MSP"
        and document.recommendation.selected_strategy_id == "S_PLACK_SECURE_SID"
    )
    assert document.run_id != old_document["run_id"]
    assert document.ranking_decision_id != old_document["ranking_decision_id"]
    old_rows = {
        r["validation"]["strategy_id"]: r for r in old_document["recommendation"]["candidates"]
    }
    for row in document.recommendation.candidates:
        previous = old_rows[row.validation.strategy_id]
        assert row.ranking.score == previous["ranking"]["score"]
        assert (
            row.validation.response.effective_status
            == previous["validation"]["response"]["effectiveStatus"]
        )
        context = row.validation.request.operational_context
        old_context = previous["validation"]["request"]["operational_context"]
        assert context.available_capabilities == old_context["available_capabilities"]
        assert context.prohibited_actions == old_context["prohibited_actions"]
        assert context.policy_digest == old_context["policy_digest"]
    assert final.record.finalization_id != old["record"]["finalization_id"]
    assert {r.feedback_id for r in document.feedback_sources} == {
        r.record.feedback_id for r in records
    }
    assert {r.feedback_id for r in candidates.feedback_records} == {
        r.record.feedback_id for r in records
    }
    assert document.registry_sources == [v.reference for v in candidates.registry_versions]
    assert (
        document.source_digests["candidate_strategies"]
        == "sha256:" + hashlib.sha256(candidates_path.read_bytes()).hexdigest()
    )
    before_rows = {
        r["validation"]["strategy_id"]: r for r in old_document["recommendation"]["candidates"]
    }
    after_rows = {r.validation.strategy_id: r for r in document.recommendation.candidates}
    assert set(before_rows) == set(after_rows) == {"S_PLACK_UPGRADE", "S_PLACK_SECURE_SID"}
    for identity, row in after_rows.items():
        old_row = before_rows[identity]
        assert (
            row.ranking.id == old_row["ranking"]["id"]
            and row.ranking.score == old_row["ranking"]["score"]
        )
        assert (
            row.validation.response.effective_status
            == old_row["validation"]["response"]["effectiveStatus"]
        )
        assert row.validation.request.operational_context.prohibited_actions == ["upgrade"]
    assert after_rows["S_PLACK_UPGRADE"].validation.response.effective_status == "rejected"
    assert after_rows["S_PLACK_SECURE_SID"].validation.response.effective_status == "accepted"
    assert derived.record.owner_msp == "Org2MSP" and derived.record.version == "1.0.1"
    assert derived.record.source_finalization_id == final.record.finalization_id
    selected = next(
        r.record for r in records if r.record.target.strategy_id == "S_PLACK_SECURE_SID"
    )
    assert derived.record.derivation.parent == selected.target
    assert derived.record.derivation.feedback_id == selected.feedback_id
    assert derived.record.derivation.feedback_transaction_id == selected.transaction_id
    assert derived.record.derivation.content_change == "none"
    parents = json.loads((args.cycle / "original-publications.json").read_bytes())
    parent = next(
        r["record"] for r in parents if r["record"]["strategy_id"] == "S_PLACK_SECURE_SID"
    )
    assert derived.record.content_json == parent["content_json"]
    assert derived.record.content_sha256 == parent["content_sha256"]
    feedback_blocks = [int(r.commit.block_number) for r in records]
    assert int(old["commit"]["block_number"]) < min(feedback_blocks)
    assert max(feedback_blocks) < int(final.commit.block_number) < int(derived.commit.block_number)
    dag = json.loads((run / "dag.json").read_bytes())
    assert len(dag["nodes"]) == 8 and all(n["status"] == "completed" for n in dag["nodes"].values())
    events = [
        json.loads(line) for line in (run / "controller-events.jsonl").read_text().splitlines()
    ]
    completed = [r for r in events if r["event"] == "tool_completed"]
    assert (
        len(events) == 52
        and len(completed) == 26
        and sum(r["tool"] == "get_context" for r in completed) == 8
    )
    assert all(r["inference"] == "not_performed" for r in events)
    manifest = json.loads((args.consumer / "manifest.json").read_bytes())
    assert manifest["contract"] == "plack-feedback-revalidation-v1"
    assert manifest["llm_requests"] == 0 and manifest["status"] == "dry_run_completed"
    verification = dict(
        contract="plack-feedback-cycle-verification-v1",
        status="passed",
        feedback_author="Org2MSP",
        original_owner="Org1MSP",
        feedback_records=2,
        feedback_blocks=feedback_blocks,
        fresh_consumer_run=document.run_id,
        fresh_native_ranking_and_validations=True,
        completed_dag_nodes=8,
        controller_tool_calls=26,
        context_reads=8,
        llm_requests=0,
        original_consumer_finalization=old["record"]["finalization_id"],
        new_consumer_finalization=final.record.finalization_id,
        new_finalization_commit=final.commit.model_dump(),
        derived_version=f"Org2MSP:S_PLACK_SECURE_SID:{derived.record.version}",
        derived_commit=derived.commit.model_dump(),
        feedback_bound_in_candidates_finalization_and_prov=True,
        template_content_unchanged=True,
        consumer_policy_outcomes_unchanged=True,
        action_execution="not_performed",
        comparison_scope="separate_feedback_cycle",
    )
    args.output.write_text(json.dumps(verification, indent=2) + "\n")
    print(json.dumps(verification))


if __name__ == "__main__":
    main()
