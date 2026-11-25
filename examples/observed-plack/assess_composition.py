"""Assess one fixed sequence for A/B against freshly finalized native evaluations."""

import argparse
import json
import shutil
from pathlib import Path

from run_native import load_environment

from thesis_agents.execution_profiles import RealExecutionProfile
from thesis_agents.strategic.composition import (
    file_digest,
    load_composition_compatibility,
)
from thesis_agents.strategic.composition_session import NativeCompositionSession


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tenant-a", type=Path, required=True)
    parser.add_argument("--tenant-b", type=Path, required=True)
    parser.add_argument("--profiles", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--bundle-sha256", required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if file_digest(args.plan) != args.plan_sha256:
        raise ValueError("Composition plan does not match its pinned digest")
    root = args.output.resolve()
    root.mkdir(exist_ok=False)
    load_environment(args.profiles)
    runtime = json.loads((args.tenant_a / "artifacts/sources/runtime_evidence.json").read_bytes())
    compatibility = load_composition_compatibility(
        args.bundle, args.bundle_sha256, "sha256:" + runtime["telemetry"]["source_sha256"]
    )
    compatibility_path = root / "compatibility.json"
    save(compatibility_path, compatibility.model_dump(mode="json"))
    shutil.copy2(args.plan, root / "plan.json")
    results, events = {}, []
    try:
        for tenant, source in [("tenant-a", args.tenant_a), ("tenant-b", args.tenant_b)]:
            profile = RealExecutionProfile.load(source / "artifacts/real-profile.json")
            session = NativeCompositionSession(
                native_finalization=source
                / "artifacts/finalization/native_strategic_finalization.json",
                runtime_evidence=source / "artifacts/sources/runtime_evidence.json",
                plan=args.plan,
                plan_sha256=args.plan_sha256,
                compatibility=compatibility_path,
                compatibility_sha256=file_digest(compatibility_path),
                shared_profile=profile.shared,
                tenant_id=profile.ranking.tenant_id,
                output=root / tenant,
                audit=events.append,
            )
            save(root / (tenant + "-context.json"), session.get_context())
            readback = session.reread_native_finalization()
            session.assess_predefined_composition()
            assessment = session.assert_complete()
            doc = assessment.inputs.native_finalization.record.document
            results[tenant] = dict(
                assessment_id=assessment.assessment_id,
                tenant_id=doc.tenant_id,
                run_id=doc.run_id,
                native_finalization=readback,
                individual_selected_strategy=doc.recommendation.selected_strategy_id,
                outcome=assessment.outcome.model_dump(mode="json"),
                plan_sha256=args.plan_sha256,
                compatibility_sha256=file_digest(compatibility_path),
                provenance_scope=assessment.provenance_scope,
            )
        a, b = results["tenant-a"]["outcome"], results["tenant-b"]["outcome"]
        assert a["status"] == "accepted" and a["whole_plan_acceptable"]
        assert a["acceptable_prefix_length"] == 2
        assert a["expected_final_state"] == dict(
            session_version="0.36", sid_generator="secure_override"
        )
        assert b["status"] == "rejected" and not b["whole_plan_acceptable"]
        assert b["acceptable_prefix_length"] == 1 and b["first_blocking_step"] == 2
        assert b["expected_final_state"] is None
        assert b["steps"][1]["prohibited_action"]
        assert results["tenant-b"]["individual_selected_strategy"] == "S_PLACK_SECURE_SID"
        verification = dict(
            contract="plack-composition-verification-v1",
            status="passed",
            results=results,
            effects_scope="hypothetical_after_successful_authorized_activation",
            compatibility_scope="reused_local_preflight_same_application",
            composition_ledger_publication="not_performed",
            comparison_scope="separate_composition_smoke",
            action_execution="not_performed",
        )
        save(root / "verification.json", verification)
        print(json.dumps(verification))
    finally:
        save(root / "mcp-events.json", events)


if __name__ == "__main__":
    main()
