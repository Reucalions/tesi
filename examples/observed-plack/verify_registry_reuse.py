"""Independent typed and byte-level verification of the A -> registry -> B path."""

import argparse
import hashlib
import json
from pathlib import Path

from thesis_agents.canonical.registry_candidates import RegistryCaseCandidates
from thesis_agents.mcp.strategy_registry import StrategyResponse
from thesis_agents.strategic.finalization_session import NativeStrategicFinalization


def verify(registry, consumer, output):
    publications = [
        StrategyResponse.model_validate(r)
        for r in json.loads((registry / "a-publications.json").read_bytes())
    ]
    retrieved = [
        StrategyResponse.model_validate(r)
        for r in json.loads((registry / "b-retrievals.json").read_bytes())
    ]
    assert {r.record.strategy_id for r in publications} == {"S_PLACK_UPGRADE", "S_PLACK_SECURE_SID"}
    assert sorted(publications, key=lambda r: r.record.key) == sorted(
        retrieved, key=lambda r: r.record.key
    )
    qualification = {r.record.strategy_id: r.record.qualification for r in publications}
    assert qualification == {
        "S_PLACK_UPGRADE": "selected-validated",
        "S_PLACK_SECURE_SID": "validated-alternative",
    }
    run = consumer / "artifacts"
    candidates_path = run / "sources/candidate_strategies.json"
    candidates = RegistryCaseCandidates.model_validate_json(candidates_path.read_bytes())
    assert sorted(candidates.registry_versions, key=lambda r: r.key) == sorted(
        [r.record for r in publications], key=lambda r: r.key
    )
    final = NativeStrategicFinalization.model_validate_json(
        (run / "finalization/native_strategic_finalization.json").read_bytes()
    ).results[0]
    document = final.record.document
    assert document.tenant_id == "Org2MSP"
    assert document.recommendation.selected_strategy_id == "S_PLACK_SECURE_SID"
    assert document.source_digests["candidate_strategies"] == (
        "sha256:" + hashlib.sha256(candidates_path.read_bytes()).hexdigest()
    )
    assert sorted(document.registry_sources, key=lambda r: r.strategy_id) == sorted(
        [r.record.reference for r in publications], key=lambda r: r.strategy_id
    )
    rows = {r.validation.strategy_id: r for r in document.recommendation.candidates}
    assert rows["S_PLACK_UPGRADE"].validation.response.effective_status == "rejected"
    assert rows["S_PLACK_UPGRADE"].validation.response.operational.prohibited_action is True
    assert rows["S_PLACK_SECURE_SID"].validation.response.effective_status == "accepted"
    assert all(
        r.validation.request.operational_context.prohibited_actions == ["upgrade"]
        for r in rows.values()
    )
    assert all(r.record.owner_msp == "Org1MSP" for r in publications)
    assert all(
        r.record.source_finalization_id != final.record.finalization_id for r in publications
    )
    manifest = json.loads((consumer / "manifest.json").read_bytes())
    assert manifest["contract"] == "plack-registry-reuse-v1"
    assert manifest["status"] == "dry_run_completed"
    assert manifest["llm_requests"] == 0 and manifest["inference"] == "not_performed"
    dag = json.loads((run / "dag.json").read_bytes())
    assert len(dag["nodes"]) == 8
    assert all(node["status"] == "completed" for node in dag["nodes"].values())
    events = [
        json.loads(line) for line in (run / "controller-events.jsonl").read_text().splitlines()
    ]
    starts = [r for r in events if r["event"] == "tool_started"]
    completed = [r for r in events if r["event"] == "tool_completed"]
    assert len(starts) == len(completed) == 26
    assert sum(r["tool"] == "get_context" for r in completed) == 8
    assert len(events) == 52 and all(r["inference"] == "not_performed" for r in events)
    assert len({r["controller_id"] for r in events}) == 1
    assert all(r["run_id"] == manifest["run_id"] for r in events)
    result = dict(
        contract="plack-registry-verification-v1",
        publisher="Org1MSP",
        consumer="Org2MSP",
        published_versions=2,
        exact_retrievals=2,
        qualification=qualification,
        source_versions_bound_in_candidate_digest=True,
        source_versions_in_finalization_and_prov=True,
        fresh_consumer_ranking_and_validation=True,
        consumer_upgrade="rejected",
        consumer_selection="S_PLACK_SECURE_SID",
        finalization_id=final.record.finalization_id,
        commit=final.commit.model_dump(),
        mode="deterministic",
        dag_completed_nodes=8,
        controller_tool_calls=26,
        context_reads=8,
        llm_requests=0,
        action_execution="not_performed",
    )
    output.write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--consumer", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.registry, args.consumer, args.output)))


if __name__ == "__main__":
    main()
