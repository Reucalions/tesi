"""Publish the fresh consumer requalification and verify immutable lineage over MCP."""

import argparse
import json
from pathlib import Path

from run_native import load_environment

from thesis_agents.execution_profiles import RealExecutionProfile
from thesis_agents.mcp.client import MCPToolError
from thesis_agents.mcp.shared_client import SharedServicesClient
from thesis_agents.mcp.strategy_feedback import FeedbackResponse, StrategyFeedbackClient
from thesis_agents.mcp.strategy_registry import StrategyRegistryClient, StrategyResponse
from thesis_agents.strategic.finalization_session import NativeStrategicFinalization


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cycle", type=Path, required=True)
    parser.add_argument("--consumer", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--readback-of", type=Path)
    parser.add_argument("--derived-version", default="1.0.1")
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(exist_ok=False)
    profiles = args.cycle / "profiles"
    load_environment(profiles)
    configured = {
        tenant: RealExecutionProfile.load(profiles / tenant / "profile.json")
        for tenant in ["tenant-a", "tenant-b"]
    }
    fresh = NativeStrategicFinalization.model_validate_json(
        (args.consumer / "artifacts/finalization/native_strategic_finalization.json").read_bytes()
    ).results[0]
    document = fresh.record.document
    assert (
        document.tenant_id == "Org2MSP"
        and document.recommendation.selected_strategy_id == "S_PLACK_SECURE_SID"
    )
    records = [
        FeedbackResponse.model_validate(row)
        for row in json.loads((args.cycle / "feedback-records.json").read_bytes())
    ]
    feedback = {row.record.target.strategy_id: row.record for row in records}
    assert {r.feedback_id for r in document.feedback_sources} == {
        r.record.feedback_id for r in records
    }
    assert all(
        row.record.consumer_finalization_id != fresh.record.finalization_id for row in records
    )
    original = json.loads((args.cycle / "original-publications.json").read_bytes())
    events, refusals = [], {}
    try:
        for label, tenant, strategy, expected in [
            ("foreign_requalification", "tenant-a", "S_PLACK_SECURE_SID", "ACCESS_DENIED"),
            (
                "rejected_candidate_requalification",
                "tenant-b",
                "S_PLACK_UPGRADE",
                "INVALID_REQUEST",
            ),
        ]:
            with StrategyFeedbackClient(
                configured[tenant].shared,
                derive=True,
                audit=events.append,
                stderr_path=root / (label + ".stderr.log"),
            ) as client:
                try:
                    client.publish_derived_strategy_version(
                        document.ranking_decision_id,
                        fresh.record.finalization_id,
                        strategy,
                        args.derived_version,
                        feedback[strategy].feedback_id,
                    )
                except MCPToolError as error:
                    assert error.code == expected
                    refusals[label] = error.code
                else:
                    raise AssertionError("Foreign or rejected requalification accepted")
        selected = feedback["S_PLACK_SECURE_SID"]
        with StrategyFeedbackClient(
            configured["tenant-b"].shared,
            derive=True,
            audit=events.append,
            stderr_path=root / "publish-derived.stderr.log",
        ) as client:
            arguments = dict(
                decision_id=document.ranking_decision_id,
                finalization_id=fresh.record.finalization_id,
                strategy_id="S_PLACK_SECURE_SID",
                version=args.derived_version,
                feedback_id=selected.feedback_id,
            )
            published = client.publish_derived_strategy_version(**arguments)
            if args.readback_of:
                assert published == json.loads(args.readback_of.read_bytes())
            assert client.publish_derived_strategy_version(**arguments) == published
        result = StrategyResponse.model_validate(published)
        assert result.record.owner_msp == "Org2MSP"
        assert result.record.qualification == "selected-validated"
        assert result.record.derivation.parent == selected.target
        assert result.record.derivation.content_change == "none"
        assert result.record.content_sha256 == selected.target.content_sha256
        save(root / "derived-version.json", published)
        for tenant in ["tenant-a", "tenant-b"]:
            with StrategyRegistryClient(
                configured[tenant].shared,
                audit=events.append,
                stderr_path=root / (tenant + "-registry.stderr.log"),
            ) as client:
                assert (
                    client.get_strategy_version(
                        "Org2MSP", "CVE-2025-40923", "S_PLACK_SECURE_SID", args.derived_version
                    )
                    == published
                )
                for parent in original:
                    r = parent["record"]
                    assert (
                        client.get_strategy_version(
                            r["owner_msp"], r["cve_id"], r["strategy_id"], r["version"]
                        )
                        == parent
                    )
            with StrategyFeedbackClient(
                configured[tenant].shared,
                audit=events.append,
                stderr_path=root / (tenant + "-feedback.stderr.log"),
            ) as client:
                for row in records:
                    assert client.get_strategy_feedback(row.record.feedback_id) == row.model_dump(
                        mode="json"
                    )
        with SharedServicesClient(
            configured["tenant-b"].shared,
            finalization=True,
            audit=events.append,
            stderr_path=root / "consumer-finalization.stderr.log",
        ) as client:
            assert (
                client.get_finalization(document.ranking_decision_id, fresh.record.finalization_id)
                == fresh
            )
            assert client.finalize_recommendation(fresh.record.document_json) == fresh
        verification = dict(
            contract="plack-feedback-publication-verification-v1",
            status="passed",
            source_feedback_records=2,
            new_finalization_id=fresh.record.finalization_id,
            requalified_owner="Org2MSP",
            requalified_strategy="S_PLACK_SECURE_SID",
            version=result.record.version,
            parent_owner="Org1MSP",
            parent_version="1.0.0",
            content_change="none",
            derived_commit=result.commit.model_dump(),
            publication_idempotent=True,
            finalization_idempotent=True,
            original_versions_unchanged=True,
            exact_readbacks_both_tenants=True,
            expected_refusals=refusals,
            action_execution="not_performed",
        )
        save(root / "verification.json", verification)
        print(json.dumps(verification))
    finally:
        save(root / "mcp-events.json", events)


if __name__ == "__main__":
    main()
