"""Compare fresh deterministic native runs with frozen, verified CAMEL case executions."""

import argparse
import hashlib
import json
from pathlib import Path

from verify_communities import read
from verify_communities import verify_one as verify_camel

from thesis_agents.canonical.case_candidates import CaseCandidates
from thesis_agents.canonical.session import load_prepared_checkpoint
from thesis_agents.execution_profiles import RealExecutionProfile
from thesis_agents.mcp.shared_contracts import verify_taxonomy_provenance
from thesis_agents.orchestration.deterministic import SOURCE_TOOLS, STAGE_TOOLS
from thesis_agents.schemas import RuntimeEvidence, VulnerabilityReport
from thesis_agents.schemas.supply_chain import SupplyChainSnapshot
from thesis_agents.strategic.finalization_session import (
    NativeStrategicFinalization,
    load_selection_checkpoint,
)
from thesis_agents.strategic.validation_session import load_ranking_checkpoint


def response_facts(response):
    facts = response.model_dump(mode="json", by_alias=True)
    # Fresh acquisition/run/decision identifiers change context digests and timestamps.
    # All actual semantic and operational outcomes must still match.
    facts.pop("timestamp")
    facts["operational"].pop("context_digest")
    return facts


def verify_one(root, reference, bundle, tenant_msp):
    camel = verify_camel(reference, bundle, tenant_msp)
    run, old = root / "artifacts", reference / "artifacts"
    manifest, execution, dag = [
        read(p) for p in [root / "manifest.json", run / "execution.json", run / "dag.json"]
    ]
    assert manifest["contract"] == "plack-deterministic-baseline-v1"
    assert manifest["status"] == execution["status"] == "dry_run_completed"
    assert manifest["run_id"] == execution["run_id"] == dag["run_id"]
    assert execution["inference_mode"] == "deterministic"
    assert manifest["inference"] == "not_performed"
    assert manifest["llm_requests"] == execution["llm_requests"] == 0
    assert manifest["model"] is execution["model"] is None
    assert manifest["conversational_memory"] == "not_created"
    assert not (root / "llm").exists() and not (root / "agent-events.jsonl").exists()
    assert dag["scheduler"] == "deterministic-artifact-controller"
    assert len(dag["nodes"]) == 8 and all(n["status"] == "completed" for n in dag["nodes"].values())
    assert execution["action_execution"] == "not_performed"
    assert execution["shared_finalization"] == "completed"
    profile = RealExecutionProfile.load(run / "real-profile.json")
    assert profile == RealExecutionProfile.load(old / "real-profile.json")
    assert manifest["tenant_msp"] == profile.ranking.tenant_id == tenant_msp
    assert read(run / "input.json") == read(old / "input.json")
    for name in ["profile", "input"]:
        p = root / f"configured-{name}.json"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == manifest[f"source_{name}_sha256"]
    assert read(root / "configured-profile.json") == read(run / "real-profile.json")
    assert read(root / "configured-input.json") == read(run / "input.json")
    evidence, old_evidence = [
        RuntimeEvidence.model_validate_json((r / "sources/runtime_evidence.json").read_bytes())
        for r in [run, old]
    ]
    assert evidence.software == old_evidence.software
    assert evidence.telemetry.source_sha256 == old_evidence.telemetry.source_sha256
    assert evidence.telemetry.evidence_ids == old_evidence.telemetry.evidence_ids
    assert evidence.telemetry.query == old_evidence.telemetry.query
    assert (evidence.endpoint_exposed, evidence.deserialization_observed) == (
        old_evidence.endpoint_exposed,
        old_evidence.deserialization_observed,
    )
    report, old_report = [
        VulnerabilityReport.model_validate_json(
            (r / "sources/vulnerability_report.json").read_bytes()
        )
        for r in [run, old]
    ]
    assert report.vulnerabilities == old_report.vulnerabilities
    assert report.lookup_status == old_report.lookup_status
    assert report.cti.dataset_sha256 == old_report.cti.dataset_sha256
    supply, old_supply = [
        SupplyChainSnapshot.model_validate_json(
            (r / "sources/supply_chain_snapshot.json").read_bytes()
        )
        for r in [run, old]
    ]
    for field in ["query", "binding", "source_sha256", "document_sha256", "osv_kind", "pages"]:
        assert getattr(supply, field) == getattr(old_supply, field), field
    candidates = CaseCandidates.model_validate_json(
        (run / "sources/candidate_strategies.json").read_bytes()
    )
    assert candidates.strategies == profile.candidate_catalog.load_candidates()
    assert candidates.catalog_sha256 == camel["catalog_sha256"] == manifest["catalog_sha256"]
    prep, _ = load_prepared_checkpoint(run / "preparation")
    old_prep, _ = load_prepared_checkpoint(old / "preparation")
    assert prep.assessment_origin == "tool_findings_with_operator_case_catalog"
    assert prep.source_ontology_sha256 == old_prep.source_ontology_sha256
    assert prep.generator_manifest_sha256 == old_prep.generator_manifest_sha256
    assert prep.aln_ontology_sha256 == old_prep.aln_ontology_sha256
    assert prep.bindings == old_prep.bindings and prep.graphs == old_prep.graphs
    ranking, _, _ = load_ranking_checkpoint(run / "strategic")
    old_ranking, _, _ = load_ranking_checkpoint(old / "strategic")
    assert ranking.settings == old_ranking.settings
    assert ranking.backend_kind == "real"
    for row, before in zip(ranking.results, old_ranking.results, strict=True):
        assert row.ranking.ranked_strategies == before.ranking.ranked_strategies
        assert row.ranking.decision_id != before.ranking.decision_id
    recommendation, _ = load_selection_checkpoint(run / "recommendation")
    old_recommendation, _ = load_selection_checkpoint(old / "recommendation")
    assert recommendation.selection_policy == old_recommendation.selection_policy
    comparisons = []
    for row, before in zip(recommendation.results, old_recommendation.results, strict=True):
        assert (row.cve_id, row.outcome, row.selected_strategy_id) == (
            before.cve_id,
            before.outcome,
            before.selected_strategy_id,
        )
        statuses = []
        for candidate, old_candidate in zip(row.candidates, before.candidates, strict=True):
            assert candidate.ranking == old_candidate.ranking
            assert candidate.disposition == old_candidate.disposition
            assert response_facts(candidate.validation.response) == response_facts(
                old_candidate.validation.response
            )
            statuses.append(
                dict(
                    strategy_id=candidate.validation.strategy_id,
                    semantic=candidate.validation.response.status,
                    operational=candidate.validation.response.operational.status,
                    effective=candidate.validation.response.effective_status,
                )
            )
        comparisons.append(
            dict(
                cve_id=row.cve_id,
                selected_strategy_id=row.selected_strategy_id,
                validation=statuses,
            )
        )
    finalized = NativeStrategicFinalization.model_validate_json(
        (run / "finalization/native_strategic_finalization.json").read_bytes()
    )
    assert (
        prep.run_id
        == ranking.run_id
        == recommendation.run_id
        == finalized.run_id
        == manifest["run_id"]
    )
    assert finalized.backend_kind == "real"
    for response in finalized.results:
        assert response.commit.successful and response.commit.validation_code == 0
        assert response.record.document.tenant_id == tenant_msp
        assert response.record.document.recommendation in recommendation.results
        verify_taxonomy_provenance(
            [c.ranking for c in response.record.document.recommendation.candidates],
            response.record.provenance,
        )
    events = [json.loads(x) for x in (run / "controller-events.jsonl").read_text().splitlines()]
    assert {e["run_id"] for e in events} == {manifest["run_id"]}
    assert {e["inference"] for e in events} == {"not_performed"}
    assert {e["invoker"] for e in events} == {"deterministic-controller"}
    assert {e["policy"] for e in events} == {manifest["controller_policy"]}
    assert len({e["controller_id"] for e in events}) == len({e["pid"] for e in events}) == 1
    assert not any(e["event"] == "tool_failed" for e in events)
    completed = [e for e in events if e["event"] == "tool_completed"]
    started = [e for e in events if e["event"] == "tool_started"]
    assert len(completed) == len(started) == 26
    for start, end in zip(started, completed, strict=True):
        assert (start["stage"], start["tool"], start["arguments_sha256"]) == (
            end["stage"],
            end["tool"],
            end["arguments_sha256"],
        )
        assert end["elapsed_seconds"] >= 0
        assert end["tool"] in (STAGE_TOOLS | SOURCE_TOOLS)[end["stage"]] | {"get_context"}
    assert sum(e["tool"] == "get_context" for e in completed) == 8
    snapshot = read(root / "source-snapshot.json")
    for name, expected in snapshot["files"].items():
        assert hashlib.sha256((root / "source-code" / name).read_bytes()).hexdigest() == expected
    return dict(
        run_id=manifest["run_id"],
        tenant_msp=tenant_msp,
        llm_requests=0,
        controller_id=events[0]["controller_id"],
        process_id=events[0]["pid"],
        artifact_root=str(root.resolve()),
        tool_calls=len(completed),
        contexts=8,
        preparation_origin=prep.assessment_origin,
        original_observed_facts_preserved=True,
        same_profiles_catalog_graphs_and_outcomes=True,
        comparisons=comparisons,
        commit=finalized.results[0].commit.model_dump(),
        finalization_id=finalized.results[0].record.finalization_id,
        camel_reference_run_id=camel["run_id"],
        action_execution="not_performed",
    )


def verify(tenant_a, tenant_b, camel_a, camel_b, bundle, output):
    results = {
        tenant: verify_one(root, reference, bundle, msp)
        for tenant, root, reference, msp in [
            ("tenant-a", tenant_a, camel_a, "Org1MSP"),
            ("tenant-b", tenant_b, camel_b, "Org2MSP"),
        ]
    }
    a, b = results.values()
    for field in ["run_id", "controller_id", "process_id", "artifact_root", "finalization_id"]:
        assert a[field] != b[field]
    output.write_text(
        json.dumps(
            dict(
                status="passed",
                results=results,
                isolation_verified=True,
                scope="integration-comparison-not-replicated-performance-benchmark",
            ),
            indent=2,
        )
        + "\n"
    )
    print(json.dumps(dict(status="passed", results=results)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ["tenant-a", "tenant-b", "camel-a", "camel-b", "bundle", "output"]:
        parser.add_argument("--" + name, type=Path, required=True)
    verify(**vars(parser.parse_args()))
