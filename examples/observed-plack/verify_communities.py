"""Verify completed CAMEL communities from typed artifacts and actual inference/tool traces."""

import argparse
import ast
import hashlib
import json
from pathlib import Path

from camel.societies.workforce.workforce import TASK_AGENT_SYSTEM_MESSAGE

from thesis_agents.canonical.camel_catalog import CamelCaseCandidates
from thesis_agents.canonical.session import load_prepared_checkpoint
from thesis_agents.execution_profiles import RealExecutionProfile, ValidationScope
from thesis_agents.mcp.shared_contracts import verify_taxonomy_provenance
from thesis_agents.schemas import RuntimeEvidence
from thesis_agents.strategic.finalization_session import (
    NativeStrategicFinalization,
    load_selection_checkpoint,
)
from thesis_agents.strategic.validation_session import load_ranking_checkpoint


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).encode()
    ).hexdigest()


def decoded(content):
    if not isinstance(content, str):
        return content
    try:
        return json.loads(content)
    except ValueError:
        try:
            return ast.literal_eval(content)
        except (SyntaxError, ValueError):
            return None


def verify_one(root, frozen, expected_tenant):
    manifest = read(root / "manifest.json")
    run = root / "artifacts"
    execution = read(run / "execution.json")
    dag = read(run / "dag.json")
    profile = RealExecutionProfile.load(run / "real-profile.json")
    frozen_manifest = read(frozen / "manifest.json")
    for name, expected in frozen_manifest["files"].items():
        assert hashlib.sha256((frozen / name).read_bytes()).hexdigest() == expected
    assert profile.ranking.knowledge_snapshot_id == frozen_manifest["shared_snapshot_id"]
    assert profile.ranking.ontology_digest == (
        "sha256:" + frozen_manifest["files"]["ranking-ontology.owl"]
    )
    assert profile.candidate_catalog.sha256 == frozen_manifest["files"]["candidate-catalog.json"]
    assert manifest["status"] == execution["status"] == "dry_run_completed"
    assert manifest["run_id"] == execution["run_id"] == dag["run_id"]
    assert profile.ranking.tenant_id == manifest["tenant_msp"] == expected_tenant
    expected_scope = ValidationScope.model_validate_json(
        (frozen / manifest["tenant"] / "validation-scope.json").read_bytes()
    )
    assert profile.validation == expected_scope
    assert execution["shared_finalization"] == "completed"
    assert all(n["status"] == "completed" for n in dag["nodes"].values())
    assert len(dag["nodes"]) == 8
    assert execution["action_execution"] == "not_performed"
    evidence = RuntimeEvidence.model_validate_json(
        (run / "sources/runtime_evidence.json").read_bytes()
    )
    old = RuntimeEvidence.model_validate_json(
        (frozen / manifest["tenant"] / "runtime-evidence.json").read_bytes()
    )
    assert evidence.software == old.software
    assert evidence.telemetry.source_sha256 == old.telemetry.source_sha256
    assert evidence.telemetry.evidence_ids == old.telemetry.evidence_ids
    assert evidence.telemetry.query == old.telemetry.query
    assert (evidence.endpoint_exposed, evidence.deserialization_observed) == (
        old.endpoint_exposed,
        old.deserialization_observed,
    )
    candidates = CamelCaseCandidates.model_validate_json(
        (run / "sources/candidate_strategies.json").read_bytes()
    )
    assert (
        candidates.catalog_sha256 == manifest["catalog_sha256"] == profile.candidate_catalog.sha256
    )
    assert candidates.strategies == profile.candidate_catalog.load_candidates()
    prep, _ = load_prepared_checkpoint(run / "preparation")
    ranking, _, _ = load_ranking_checkpoint(run / "strategic")
    recommendation, _ = load_selection_checkpoint(run / "recommendation")
    finalized = NativeStrategicFinalization.model_validate_json(
        (run / "finalization/native_strategic_finalization.json").read_bytes()
    )
    assert prep.assessment_origin == "camel_tool_findings_with_case_catalog"
    assert (
        prep.run_id
        == ranking.run_id
        == recommendation.run_id
        == finalized.run_id
        == manifest["run_id"]
    )
    assert (
        prep.knowledge_snapshot_id
        == profile.ranking.knowledge_snapshot_id
        == manifest["knowledge_snapshot_id"]
    )
    assert "sha256:" + prep.aln_ontology_sha256 == profile.ranking.ontology_digest
    for response in finalized.results:
        doc = response.record.document
        assert doc.recommendation == next(
            r for r in recommendation.results if r.cve_id == doc.recommendation.cve_id
        )
        assert response.commit.successful and response.commit.validation_code == 0
        assert doc.tenant_id == expected_tenant
        verify_taxonomy_provenance(
            [c.ranking for c in doc.recommendation.candidates], response.record.provenance
        )
    events = [json.loads(line) for line in (root / "agent-events.jsonl").read_text().splitlines()]
    assert {e["tenant_id"] for e in events} == {expected_tenant}
    assert {e["community_id"] for e in events} == {manifest["community_id"]}
    process_ids = {e["pid"] for e in events}
    assert len(process_ids) == 1
    created = {e["agent_id"]: e for e in events if e["event"] == "agent_created"}
    memory_ids = {e["memory_id"] for e in created.values()}
    assert len(created) == len(memory_ids)
    assert all(
        e["memory_shared"] is False and e["summarize_threshold"] is None for e in created.values()
    )
    tool_events = [e for e in events if e["event"] == "agent_tool_call"]
    contexts = [e for e in tool_events if e["tool"] == "get_context"]
    assert contexts and {e["run_id"] for e in contexts if e["run_id"] is not None} == {
        manifest["run_id"]
    }
    assert manifest["tool_serialization"] == "force-single-authorized-tool-v1"
    assert manifest["max_tokens"] == 4096
    requests = []
    tool_calls = {}
    delivered = set()
    delivered_values = {}
    sdk_management = {}
    usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    for path in sorted((root / "llm").rglob("*.json")):
        row = read(path)
        assert row["model"] == manifest["model"]
        assert "response" in row
        for key in usage:
            usage[key] += row["response"].get("usage", {}).get(key, 0)
        config = row["request"].get("model_config_dict", {})
        assert config.get("max_tokens") == manifest["max_tokens"]
        tools = config.get("tools") or []
        if len(tools) == 1:
            assert config.get("tool_choice") == {
                "type": "function",
                "function": {"name": tools[0]["function"]["name"]},
            }
        messages = row["request"]["messages"]
        if row["agent_id"] not in created:
            # CAMEL 0.2.90 wraps the two management templates in plain ChatAgent,
            # preserving their respective memory but assigning new agent IDs.
            # These SDK-only conversations cannot call domain tools.
            assert not tools
            assert not row["response"]["choices"][0]["message"].get("tool_calls")
            assert [m["role"] for m in messages] == ["system", "user"]
            management_end = "Quality scores are not scientific evidence."
            prefix, separator, suffix = messages[0]["content"].partition(management_end + "\n\n")
            assert separator
            assert prefix.startswith(
                "Coordinate exactly 3 domain roles: TelemetryAgent, "
                "VulnerabilityAgent, CountermeasureAgent."
            )
            if suffix == TASK_AGENT_SYSTEM_MESSAGE:
                role = "SDKTaskPlanner"
            else:
                assert suffix == (
                    "You are coordinating a group of workers. A worker "
                    "can be a group of agents or a single agent. Each worker is "
                    "created to solve a specific kind of task. Your job "
                    "includes assigning tasks to a existing worker, creating "
                    "a new worker for a task, etc."
                )
                role = "SDKCoordinator"
            assert sdk_management.setdefault(row["agent_id"], role) == role
        assert not any("[TRUNCATED]" in str(m.get("content", "")) for m in messages)
        for message in messages:
            if message.get("role") == "tool":
                delivered.add((row["agent_id"], message.get("tool_call_id")))
                value = decoded(message.get("content"))
                key = (row["agent_id"], message.get("tool_call_id"))
                assert delivered_values.setdefault(key, value) == value
                if isinstance(value, dict):
                    if "run_id" in value:
                        assert value["run_id"] == manifest["run_id"]
                    for artifact in value.get("artifacts", {}).values():
                        if isinstance(artifact, dict) and "run_id" in artifact:
                            assert artifact["run_id"] == manifest["run_id"]
        response = row["response"]["choices"][0]["message"]
        for call in response.get("tool_calls") or []:
            tool_calls[(row["agent_id"], call["id"])] = call["function"]
        requests.append(row)
    assert requests and {
        "TelemetryAgent",
        "VulnerabilityAgent",
        "CountermeasureAgent",
        "SemanticPreparationAgent",
        "StrategicAgent",
    } <= {created[r["agent_id"]]["role"] for r in requests if r["agent_id"] in created}
    for event in tool_events:
        assert event["agent_id"] in created
        key = (event["agent_id"], event["call_id"])
        assert key in tool_calls, event
        call = tool_calls[key]
        assert call["name"] == event["tool"]
        assert digest(json.loads(call["arguments"])) == event["arguments_sha256"]
        if event["tool"] == "get_context":
            assert key in delivered_values
            assert digest(delivered_values[key]) == event["result_sha256"]
    review_calls = [e for e in tool_events if e["tool"] == "publish_candidate_strategies"]
    assert review_calls
    accepted = tool_calls[(review_calls[-1]["agent_id"], review_calls[-1]["call_id"])]
    assert json.loads(accepted["arguments"])["reviews"] == [
        r.model_dump() for r in candidates.reviews
    ]
    # Every required phase reads source artifacts via an actual model-requested tool call.
    assert len(contexts) >= 8
    assert {e["tool"] for e in tool_events} >= {
        "collect_runtime_evidence",
        "lookup_vulnerabilities",
        "collect_countermeasure_context",
        "prepare_argumentation",
        "rank_remediations",
        "validate_countermeasure",
        "publish_native_recommendation",
        "finalize_recommendation",
        "read_finalization",
    }
    source_snapshot = read(root / "source-snapshot.json")
    for name, expected in source_snapshot["files"].items():
        assert hashlib.sha256((root / "source-code" / name).read_bytes()).hexdigest() == expected
    return dict(
        run_id=manifest["run_id"],
        community_id=manifest["community_id"],
        process_id=process_ids.pop(),
        artifact_root=str(root.resolve()),
        tenant_msp=expected_tenant,
        agent_ids=sorted(set(created) | set(sdk_management)),
        audited_agent_count=len(created),
        sdk_management_agents=sdk_management,
        memory_ids=sorted(memory_ids),
        llm_requests=len(requests),
        token_usage=usage,
        tool_calls=len(tool_events),
        contexts=len(contexts),
        model_result_deliveries=len(delivered),
        selected_strategy_id=recommendation.results[0].selected_strategy_id,
        commit=finalized.results[0].commit.model_dump(),
        finalization_id=finalized.results[0].record.finalization_id,
        snapshot_id=manifest["knowledge_snapshot_id"],
        catalog_sha256=candidates.catalog_sha256,
        acquired_snapshot_changed=evidence.telemetry.snapshot_sha256
        != old.telemetry.snapshot_sha256,
        original_observed_facts_preserved=True,
        action_execution="not_performed",
    )


def verify(tenant_a, tenant_b, bundle, output):
    result = {
        t: verify_one(path, bundle, msp)
        for t, path, msp in [("tenant-a", tenant_a, "Org1MSP"), ("tenant-b", tenant_b, "Org2MSP")]
    }
    a, b = result.values()
    for field in ("run_id", "community_id", "finalization_id", "process_id", "artifact_root"):
        assert a[field] != b[field]
    for field in ("agent_ids", "memory_ids"):
        assert not set(a[field]) & set(b[field])
    assert a["snapshot_id"] == b["snapshot_id"]
    assert a["catalog_sha256"] == b["catalog_sha256"]
    output.write_text(
        json.dumps(dict(status="passed", communities=result, isolation_verified=True), indent=2)
        + "\n"
    )
    print(
        json.dumps(
            {
                "status": "passed",
                "results": {
                    t: {k: v[k] for k in ["run_id", "selected_strategy_id", "llm_requests"]}
                    for t, v in result.items()
                },
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("tenant-a", "tenant-b", "bundle", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    verify(**vars(parser.parse_args()))
