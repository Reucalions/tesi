"""Verify all comparative artifacts and read their native receipts via new MCP sessions."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WORKSPACE / "examples/observed-plack"))

from run_native import load_environment  # noqa: E402
from verify_baseline import verify_one as verify_deterministic  # noqa: E402
from verify_communities import verify_one as verify_camel  # noqa: E402

from thesis_agents.execution_profiles import RealExecutionProfile  # noqa: E402
from thesis_agents.mcp.client import MCPToolError  # noqa: E402
from thesis_agents.mcp.finalization_contracts import FinalizationResponse  # noqa: E402
from thesis_agents.mcp.shared_client import SharedServicesClient  # noqa: E402
from thesis_agents.strategic.finalization_session import NativeStrategicFinalization  # noqa: E402
from thesis_agents.strategic.validation_session import load_ranking_checkpoint  # noqa: E402


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(root, bundle, output):
    output.mkdir(exist_ok=False)
    protocol, campaign = [read(root / name) for name in ["protocol.json", "campaign.json"]]
    assert sha(root / "protocol.json") == read(root / "protocol-digest.json")["sha256"]
    accepted = {row["slot_id"]: row["attempt"] for row in campaign["accepted"]}
    slots = protocol["schedule"]
    assert len(slots) == len(campaign["results"]) == 12
    slots = [s for s in slots if s["slot_id"] in accepted]
    run_paths = {s["slot_id"]: root / "runs" / accepted[s["slot_id"]] for s in slots}
    camel_paths = {
        (s["tenant"], s["repetition"]): run_paths[s["slot_id"]]
        for s in slots
        if s["mode"] == "camel"
    }
    results, finalizations, identities, agent_ids, memories, communities = (
        {},
        {},
        {},
        set(),
        set(),
        set(),
    )
    source_snapshot = None
    events = [
        json.loads(line) for line in (root / "campaign-events.jsonl").read_text().splitlines()
    ]
    starts = {r["attempt"]: r for r in events if r["event"] == "attempt_started"}
    process_identities = set()
    for slot in slots:
        name = accepted[slot["slot_id"]]
        run = run_paths[slot["slot_id"]]
        msp = "Org1MSP" if slot["tenant"] == "tenant-a" else "Org2MSP"
        if slot["mode"] == "camel":
            proof = verify_camel(run, bundle, msp)
            assert not agent_ids.intersection(proof["agent_ids"])
            assert not memories.intersection(proof["memory_ids"])
            assert proof["community_id"] not in communities
            agent_ids.update(proof["agent_ids"])
            memories.update(proof["memory_ids"])
            communities.add(proof["community_id"])
        else:
            reference = camel_paths.get((slot["tenant"], slot["repetition"])) or next(
                path for (tenant, _), path in camel_paths.items() if tenant == slot["tenant"]
            )
            proof = verify_deterministic(run, reference, bundle, msp)
            proof["camel_reference_same_repetition"] = (
                slot["tenant"],
                slot["repetition"],
            ) in camel_paths
        current_snapshot = read(run / "source-snapshot.json")["files"]
        if source_snapshot is None:
            source_snapshot = current_snapshot
        assert current_snapshot == source_snapshot
        assert all(
            protocol["source_files"][name] == digest for name, digest in current_snapshot.items()
        )
        observed = read(run / "metrics/summary.json")
        manifest = read(run / "manifest.json")
        dag = read(run / "artifacts/dag.json")
        assert observed["scope"] == "comparative_replication"
        assert observed["tenant"] == msp and observed["mode"] == slot["mode"]
        assert observed["run_id"] == proof["run_id"] and observed["status"] == "completed"
        assert {p["phase"] for p in observed["phases"]} == {"preflight"} | set(dag["nodes"])
        assert all(
            p["duration_seconds"] > 0 and p["status"] == "completed" for p in observed["phases"]
        )
        assert observed["tool_calls"] == proof["tool_calls"]
        assert observed["llm_calls"] == proof["llm_requests"]
        if slot["mode"] == "camel":
            assert observed["llm_tokens"] == proof["token_usage"]
        assert observed["transport_retries"] is None
        assert observed["memory"]["samples"] > 0
        assert observed["memory"]["sampled_peak_tree_rss_bytes"] > 0
        raw_metrics = [
            json.loads(line) for line in (run / "metrics/events.jsonl").read_text().splitlines()
        ]
        first_phase = min(
            r["elapsed_seconds"] for r in raw_metrics if r["event"] == "phase_started"
        )
        last_phase = max(
            r["elapsed_seconds"] for r in raw_metrics if r["event"] == "phase_finished"
        )
        peers = set(raw_metrics[0]["config"]["fabric_endpoints"])
        boundary_peers = {
            label: {
                r["peer"]
                for r in raw_metrics
                if r["event"] == "fabric_sample" and condition(r["elapsed_seconds"])
            }
            for label, condition in [
                ("before", lambda at, boundary=first_phase: at < boundary),
                ("after", lambda at, boundary=last_phase: at > boundary),
            ]
        }
        fabric_boundaries = dict(
            all_peers_before_and_after=all(v == peers for v in boundary_peers.values()),
            peers_before=sorted(boundary_peers["before"]),
            peers_after=sorted(boundary_peers["after"]),
            intermediate_sampling_errors=sum(
                r["event"] == "fabric_sample_error" for r in raw_metrics
            ),
        )
        for relative, digest in observed["source_digests"].items():
            assert sha(run / relative) == digest
        assert (
            manifest["metrics_config_sha256"]
            == protocol["source_files"]["config/plack/metrics.json"]
        )
        process = starts[name]
        key = (process["pid"], process["process_created"])
        assert proof["process_id"] == process["pid"] and key not in process_identities
        process_identities.add(key)
        ranking, _, _ = load_ranking_checkpoint(run / "artifacts/strategic")
        final = NativeStrategicFinalization.model_validate_json(
            (run / "artifacts/finalization/native_strategic_finalization.json").read_bytes()
        )
        for row in final.results:
            assert row.record.document.tenant_id == msp
        for field, values in [
            ("run", [proof["run_id"]]),
            ("decision", [r.ranking.decision_id for r in ranking.results]),
            ("graph", [r.ranking.annotated_graph_key for r in ranking.results]),
            ("finalization", [r.record.finalization_id for r in final.results]),
            ("transaction", [r.commit.transaction_id for r in final.results]),
        ]:
            previous = identities.setdefault(field, set())
            assert None not in values and not previous.intersection(values)
            previous.update(values)
        results[slot["slot_id"]] = dict(
            attempt=name,
            **slot,
            proof=proof,
            expected_choice_conforms=all(
                row.record.document.recommendation.selected_strategy_id
                == protocol["expected_choices"][slot["tenant"]]
                for row in final.results
            ),
            observed_retries=observed["phase_retries"],
            observed_recoveries=observed["phase_recoveries"],
            collection_errors=observed["collection_errors"],
            fabric_boundaries=fabric_boundaries,
        )
        finalizations[slot["slot_id"]] = final
    failed_proofs = {}
    for event in events:
        if event["event"] != "attempt_finished" or event["status"] == "completed":
            continue
        name = event["attempt"]
        run = root / "runs" / name
        current_snapshot = read(run / "source-snapshot.json")["files"]
        assert current_snapshot == source_snapshot
        assert all(sha(run / "source-code" / p) == h for p, h in current_snapshot.items())
        observed = read(run / "metrics/summary.json")
        assert observed["status"] == "failed" and observed["scope"] == "comparative_replication"
        assert observed["run_id"] not in identities["run"]
        identities["run"].add(observed["run_id"])
        process = starts[name]
        key = (process["pid"], process["process_created"])
        assert key not in process_identities
        process_identities.add(key)
        for relative, digest in observed["source_digests"].items():
            assert sha(run / relative) == digest
        if observed["mode"] == "deterministic":
            controller_events = [
                json.loads(line)
                for line in (run / "artifacts/controller-events.jsonl").read_text().splitlines()
            ]
            assert {e["pid"] for e in controller_events} == {process["pid"]}
            assert {e["run_id"] for e in controller_events} == {observed["run_id"]}
            assert observed["llm_calls"] == 0 and not (run / "llm").exists()
            failed_proofs[name] = dict(
                run_id=observed["run_id"],
                mode="deterministic",
                status="failed",
                tool_calls=observed["tool_calls"],
                llm_calls=0,
                actual_source_snapshot_verified=True,
                isolated_identity_verified=True,
                action_execution="not_performed",
            )
            continue
        agent_events = [
            json.loads(line) for line in (run / "agent-events.jsonl").read_text().splitlines()
        ]
        assert {e["tenant_id"] for e in agent_events} == {observed["tenant"]}
        assert {e["pid"] for e in agent_events} == {process["pid"]}
        created = [e for e in agent_events if e["event"] == "agent_created"]
        own_agents, own_memories = [{e[k] for e in created} for k in ["agent_id", "memory_id"]]
        own_communities = {e["community_id"] for e in created}
        assert not agent_ids.intersection(own_agents) and not memories.intersection(own_memories)
        assert not communities.intersection(own_communities)
        assert all(e["memory_shared"] is False for e in created)
        agent_ids.update(own_agents)
        memories.update(own_memories)
        communities.update(own_communities)
        requests = [read(p) for p in (run / "llm").rglob("*.json")]
        management_agents = {r["agent_id"] for r in requests} - own_agents
        assert not agent_ids.intersection(management_agents)
        agent_ids.update(management_agents)
        assert len(requests) == observed["llm_calls"]
        assert (
            len([e for e in agent_events if e["event"] == "agent_tool_call"])
            == observed["tool_calls"]
        )
        usage = {k: 0 for k in ["prompt_tokens", "completion_tokens", "total_tokens"]}
        for request in requests:
            assert request["model"] == protocol["model"]["name"]
            for key in usage:
                usage[key] += request.get("response", {}).get("usage", {}).get(key, 0)
        unknown_usage = sum(not request.get("response", {}).get("usage") for request in requests)
        if observed["llm_tokens"] is None:
            assert unknown_usage > 0 and observed["llm_errors"] > 0
        else:
            assert usage == observed["llm_tokens"] and unknown_usage == 0
        failed_proofs[name] = dict(
            run_id=observed["run_id"],
            status="failed",
            tool_calls=observed["tool_calls"],
            llm_calls=observed["llm_calls"],
            token_usage=usage,
            token_counts_complete=unknown_usage == 0,
            llm_usage_unknown_calls=unknown_usage,
            phase_errors=observed["phase_errors"],
            phase_retries=observed["phase_retries"],
            actual_source_snapshot_verified=True,
            isolated_identity_verified=True,
            action_execution="not_performed",
        )
    # Independent sessions run only after collection, so their traffic is outside run windows.
    load_environment(Path(protocol["profiles"]))
    audit, originals = [], {}
    try:
        for slot in slots:
            label = slot["slot_id"]
            run = run_paths[label]
            profile = RealExecutionProfile.load(run / "artifacts/real-profile.json")
            ranking, _, _ = load_ranking_checkpoint(run / "artifacts/strategic")
            with SharedServicesClient(
                profile.shared,
                finalization=True,
                audit=audit.append,
                stderr_path=output / (label + ".stderr.log"),
            ) as client:
                for row in ranking.results:
                    assert client.get_decision(row.ranking.decision_id) == row.decision_readback
                    assert client.get_provenance(row.ranking.decision_id) == row.provenance_readback
                for row in finalizations[label].results:
                    assert (
                        client.get_finalization(
                            row.record.document.ranking_decision_id, row.record.finalization_id
                        )
                        == row
                    )
                    assert client.finalize_recommendation(row.record.document_json) == row
                    originals[slot["tenant"]] = row
            results[label]["independent_native_readback"] = True
            results[label]["idempotent_original_commit"] = True
        cross = {}
        for tenant, foreign in [("tenant-a", "tenant-b"), ("tenant-b", "tenant-a")]:
            matching = next(s for s in slots if s["tenant"] == tenant)
            profile = RealExecutionProfile.load(
                run_paths[matching["slot_id"]] / "artifacts/real-profile.json"
            )
            with SharedServicesClient(
                profile.shared,
                finalization=True,
                audit=audit.append,
                stderr_path=output / (tenant + "-foreign.stderr.log"),
            ) as client:
                try:
                    client.finalize_recommendation(originals[foreign].record.document_json)
                except MCPToolError as error:
                    assert error.code == "ACCESS_DENIED"
                    cross[tenant] = error.code
                else:
                    raise AssertionError("Cross-tenant finalization accepted")
        interrupted_readbacks = {}
        for event in events:
            if event["event"] != "attempt_finished" or event["status"] == "completed":
                continue
            path = root / "runs" / event["attempt"]
            receipt = (
                path / "artifacts/finalization/native/CVE-2025-40923/finalize_recommendation.json"
            )
            if not receipt.exists():
                continue
            original = FinalizationResponse.model_validate_json(receipt.read_bytes())
            profile = RealExecutionProfile.load(path / "artifacts/real-profile.json")
            with SharedServicesClient(
                profile.shared,
                finalization=True,
                audit=audit.append,
                stderr_path=output / (event["attempt"] + "-interrupted.stderr.log"),
            ) as client:
                assert (
                    client.get_finalization(
                        original.record.document.ranking_decision_id,
                        original.record.finalization_id,
                    )
                    == original
                )
            interrupted_readbacks[event["attempt"]] = dict(
                commit=original.commit.model_dump(),
                exact_native_receipt_readback=True,
                workflow_status="failed_preserved_without_reclassification",
            )
        report = dict(
            status="passed",
            observed_slots=12,
            completed_runs=len(accepted),
            results=results,
            failed_attempt_proofs=failed_proofs,
            failed_attempts_verified=len(failed_proofs),
            conforming_completed_choices=sum(
                r["expected_choice_conforms"] for r in results.values()
            ),
            isolated_process_identities=len(process_identities),
            camel_communities=len(communities),
            source_snapshots_identical=True,
            same_execution_sources_across_runs=True,
            isolation_verified=True,
            same_profiles_catalog_graphs_scores_and_outcomes=True,
            independent_native_readbacks=len(accepted),
            interrupted_attempt_native_readbacks=interrupted_readbacks,
            independent_readbacks=len(accepted),
            cross_tenant_refusals=cross,
            unique_identities={k: len(v) for k, v in identities.items()},
            action_execution="not_performed",
            privacy_scope="application_not_peer_administrator",
        )
        (output / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps({k: v for k, v in report.items() if k != "results"}))
    finally:
        (output / "mcp-audit.json").write_text(json.dumps(audit, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ["root", "bundle", "output"]:
        parser.add_argument("--" + name, type=Path, required=True)
    verify(**vars(parser.parse_args()))
