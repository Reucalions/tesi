"""Record B's native feedback, let A read it, and pin a fresh consumer input."""

import argparse
import json
import shutil
from pathlib import Path

from run_native import load_environment

from thesis_agents.canonical.feedback_candidates import materialize_feedback_catalog
from thesis_agents.execution_profiles import RealExecutionProfile
from thesis_agents.mcp.client import MCPToolError
from thesis_agents.mcp.strategy_feedback import FeedbackResponse, StrategyFeedbackClient
from thesis_agents.mcp.strategy_registry import StrategyRegistryClient
from thesis_agents.strategic.finalization_session import NativeStrategicFinalization


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def finalization(run):
    return NativeStrategicFinalization.model_validate_json(
        (run / "artifacts/finalization/native_strategic_finalization.json").read_bytes()
    ).results[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--source-consumer", type=Path, required=True)
    parser.add_argument("--source-publisher", type=Path, required=True)
    parser.add_argument("--bridge", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(exist_ok=False)
    profiles = root / "profiles"
    profiles.mkdir()
    load_environment(args.registry / "profiles")
    shutil.copy2(args.registry / "profiles/services.env", profiles / "services.env")
    configured = {}
    for tenant in ["tenant-a", "tenant-b"]:
        data = RealExecutionProfile.load(
            args.registry / "profiles" / tenant / "profile.json"
        ).model_dump(mode="json")
        data["shared"]["connection"].update(
            args=[str(args.bridge.resolve())], cwd=str(args.bridge.resolve().parents[1])
        )
        configured[tenant] = RealExecutionProfile.model_validate(data)
        directory = profiles / tenant
        directory.mkdir()
        shutil.copy2(args.registry / "profiles" / tenant / "input.json", directory / "input.json")
    source = finalization(args.source_consumer)
    publisher_source = finalization(args.source_publisher)
    save(root / "source-consumer-finalization.json", source.model_dump(mode="json"))
    publications = json.loads((args.registry / "a-publications.json").read_bytes())
    save(root / "original-publications.json", publications)
    events, records, seen_by_a, refusals = [], [], [], {}
    try:
        with StrategyFeedbackClient(
            configured["tenant-b"].shared,
            record=True,
            audit=events.append,
            stderr_path=root / "b-feedback-record.stderr.log",
        ) as client:
            for reference in source.record.document.registry_sources:
                arguments = dict(
                    decision_id=source.record.document.ranking_decision_id,
                    finalization_id=source.record.finalization_id,
                    owner_msp=reference.owner_msp,
                    cve_id=reference.cve_id,
                    strategy_id=reference.strategy_id,
                    version=reference.version,
                )
                response = client.record_strategy_feedback(**arguments)
                record = FeedbackResponse.model_validate(response).record
                assert record.author_msp == "Org2MSP" and record.target == reference
                records.append(response)
                save(root / "feedback-records.json", records)
                assert client.record_strategy_feedback(**arguments) == response
                assert client.get_strategy_feedback(record.feedback_id) == response
        assert len(records) == 2
        with StrategyFeedbackClient(
            configured["tenant-a"].shared,
            audit=events.append,
            stderr_path=root / "a-feedback-read.stderr.log",
        ) as client:
            for original in records:
                record = FeedbackResponse.model_validate(original).record
                assert client.get_strategy_feedback(record.feedback_id) == original
                page = client.search_strategy_feedback(
                    record.target.owner_msp,
                    record.target.cve_id,
                    record.target.strategy_id,
                    record.target.version,
                    1,
                    "",
                )
                assert any(row["feedback_id"] == record.feedback_id for row in page["items"])
                seen_by_a.append(original)
        save(root / "publisher-feedback-readbacks.json", seen_by_a)
        first = FeedbackResponse.model_validate(records[0]).record
        probes = [
            (
                "publisher_without_consumption",
                "tenant-a",
                "record",
                dict(
                    decision_id=publisher_source.record.document.ranking_decision_id,
                    finalization_id=publisher_source.record.finalization_id,
                    owner_msp=first.target.owner_msp,
                    cve_id=first.target.cve_id,
                    strategy_id=first.target.strategy_id,
                    version=first.target.version,
                ),
            ),
            (
                "wrong_consumed_version",
                "tenant-b",
                "record",
                dict(
                    decision_id=source.record.document.ranking_decision_id,
                    finalization_id=source.record.finalization_id,
                    owner_msp=first.target.owner_msp,
                    cve_id=first.target.cve_id,
                    strategy_id=first.target.strategy_id,
                    version="9.0.0",
                ),
            ),
            (
                "old_finalization_for_derivation",
                "tenant-b",
                "derive",
                dict(
                    decision_id=source.record.document.ranking_decision_id,
                    finalization_id=source.record.finalization_id,
                    strategy_id=first.target.strategy_id,
                    version="1.0.1",
                    feedback_id=first.feedback_id,
                ),
            ),
        ]
        for label, tenant, authority, arguments in probes:
            # Each expected application failure gets a fresh fail-closed session.
            with StrategyFeedbackClient(
                configured[tenant].shared,
                record=authority == "record",
                derive=authority == "derive",
                audit=events.append,
                stderr_path=root / (label + ".stderr.log"),
            ) as client:
                operation = (
                    client.record_strategy_feedback
                    if authority == "record"
                    else client.publish_derived_strategy_version
                )
                try:
                    operation(**arguments)
                except MCPToolError as error:
                    assert error.code in {"INVALID_REQUEST", "ACCESS_DENIED"}
                    refusals[label] = error.code
                else:
                    raise AssertionError("Invalid feedback/derivation accepted")
        save(root / "expected-refusals.json", refusals)
        with StrategyRegistryClient(
            configured["tenant-b"].shared,
            audit=events.append,
            stderr_path=root / "parent-integrity.stderr.log",
        ) as client:
            for original in publications:
                record = original["record"]
                assert (
                    client.get_strategy_version(
                        record["owner_msp"],
                        record["cve_id"],
                        record["strategy_id"],
                        record["version"],
                    )
                    == original
                )
        consumer = configured["tenant-b"]
        old_policy = consumer.validation.model_dump(mode="json")
        catalog = materialize_feedback_catalog(
            consumer.candidate_catalog,
            records,
            consumer.ranking.tenant_id,
            root / "feedback-catalog.json",
        )
        data = consumer.model_dump(mode="json")
        data["candidate_catalog"] = catalog.model_dump(mode="json")
        configured["tenant-b"] = RealExecutionProfile.model_validate(data)
        assert configured["tenant-b"].validation.model_dump(mode="json") == old_policy
        for tenant, profile in configured.items():
            (profiles / tenant / "profile.json").write_text(
                profile.model_dump_json(indent=2) + "\n"
            )
        summary = dict(
            contract="plack-feedback-preparation-v1",
            status="prepared",
            feedback_records=2,
            publisher_exact_readbacks=2,
            consumer_policy_unchanged=True,
            expected_refusals=refusals,
            comparison_scope="separate_feedback_cycle",
            action_execution="not_performed",
        )
        save(root / "verification.json", summary)
        print(json.dumps(summary))
    finally:
        save(root / "mcp-events.json", events)


if __name__ == "__main__":
    main()
