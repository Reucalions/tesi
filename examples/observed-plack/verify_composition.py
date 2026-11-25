"""Independently verify saved composition outcomes and their native input lineage."""

import argparse
import json
from pathlib import Path

from thesis_agents.strategic.composition import (
    NativeCompositionAssessment,
    composition_provenance,
    file_digest,
)
from thesis_agents.strategic.finalization_session import NativeStrategicFinalization


def verify(tenant_a, tenant_b, assessment, readback, output):
    results = {}
    for tenant, root in [("tenant-a", tenant_a), ("tenant-b", tenant_b)]:
        native = NativeStrategicFinalization.model_validate_json(
            (root / "artifacts/finalization/native_strategic_finalization.json").read_bytes()
        )
        path = assessment / tenant / "native_predefined_composition.json"
        current = NativeCompositionAssessment.model_validate_json(path.read_bytes())
        second_path = readback / tenant / "native_predefined_composition.json"
        second = NativeCompositionAssessment.model_validate_json(second_path.read_bytes())
        assert current == second and path.read_bytes() == second_path.read_bytes()
        assert current.inputs.native_finalization == native.results[0]
        assert (
            current.inputs.runtime_evidence_json
            == (root / "artifacts/sources/runtime_evidence.json").read_text()
        )
        assert current.inputs.plan_json == (assessment / "plan.json").read_text()
        assert current.inputs.compatibility.model_dump(mode="json") == json.loads(
            (assessment / "compatibility.json").read_bytes()
        )
        for directory in [assessment, readback]:
            assert json.loads((directory / tenant / "provenance.json").read_bytes()) == (
                composition_provenance(current)
            )
        manifest = json.loads((root / "manifest.json").read_bytes())
        dag = json.loads((root / "artifacts/dag.json").read_bytes())
        assert manifest["llm_requests"] == 0 and manifest["status"] == "dry_run_completed"
        assert len(dag["nodes"]) == 8 and all(
            row["status"] == "completed" for row in dag["nodes"].values()
        )
        events = [
            json.loads(line)
            for line in (root / "artifacts/controller-events.jsonl").read_text().splitlines()
        ]
        calls = [row for row in events if row["event"] == "tool_completed"]
        assert len(calls) == 26 and sum(r["tool"] == "get_context" for r in calls) == 8
        assert all(row["inference"] == "not_performed" for row in events)
        outcome = current.outcome
        if tenant == "tenant-a":
            assert outcome.status == "accepted" and outcome.acceptable_prefix_length == 2
        else:
            assert outcome.status == "rejected" and outcome.acceptable_prefix_length == 1
            assert not outcome.whole_plan_acceptable and outcome.expected_final_state is None
            assert outcome.first_blocking_step == 2 and outcome.steps[1].prohibited_action
        results[tenant] = dict(
            run_id=native.run_id,
            assessment_id=current.assessment_id,
            native_finalization=native.results[0].record.finalization_id,
            native_commit=native.results[0].commit.model_dump(),
            composition_status=outcome.status,
            whole_plan_acceptable=outcome.whole_plan_acceptable,
            acceptable_prefix_length=outcome.acceptable_prefix_length,
            repeated_assessment_exact=True,
            completed_native_nodes=8,
            controller_calls=26,
            llm_requests=0,
            elapsed_native_seconds=manifest["elapsed_seconds"],
            artifact_sha256=file_digest(path),
        )
    summary = dict(
        status="passed",
        results=results,
        expected_order=["configure_sid_generator", "upgrade"],
        plan_version="1.0.0",
        compatibility_scope="reused_local_preflight_same_application",
        provenance_scope="local_artifact_linked_to_verified_fabric_finalization",
        composition_ledger_publication="not_performed",
        action_execution="not_performed",
        comparison_scope="separate_composition_smoke",
    )
    output.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ["tenant-a", "tenant-b", "assessment", "readback", "output"]:
        parser.add_argument("--" + name, type=Path, required=True)
    verify(**vars(parser.parse_args()))
