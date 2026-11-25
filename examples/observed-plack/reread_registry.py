"""Read public versions and the consumer's finalized reuse through fresh MCP sessions."""

import argparse
import json
from pathlib import Path

from run_native import load_environment

from thesis_agents.execution_profiles import RealExecutionProfile
from thesis_agents.mcp.client import MCPToolError
from thesis_agents.mcp.shared_client import SharedServicesClient
from thesis_agents.mcp.strategy_registry import StrategyRegistryClient
from thesis_agents.strategic.finalization_session import NativeStrategicFinalization


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--consumer", type=Path, required=True)
    parser.add_argument("--other-source-a", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(exist_ok=False)
    profiles = args.registry / "profiles"
    load_environment(profiles)
    publications = json.loads((args.registry / "a-publications.json").read_bytes())
    events, results = [], {}
    try:
        for tenant in ["tenant-a", "tenant-b"]:
            profile = RealExecutionProfile.load(profiles / tenant / "profile.json")
            with StrategyRegistryClient(
                profile.shared,
                publish=tenant == "tenant-a",
                audit=events.append,
                stderr_path=root / (tenant + "-registry.stderr.log"),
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
                if tenant == "tenant-a":
                    source = json.loads((args.registry / "tenant-a-source.json").read_bytes())
                    document = json.loads(source["record"]["document_json"])
                    for original in publications:
                        assert (
                            client.publish_strategy_version(
                                document["ranking_decision_id"],
                                source["record"]["finalization_id"],
                                original["record"]["strategy_id"],
                                original["record"]["version"],
                            )
                            == original
                        )
                    other = NativeStrategicFinalization.model_validate_json(
                        (
                            args.other_source_a
                            / "artifacts/finalization/native_strategic_finalization.json"
                        ).read_bytes()
                    ).results[0]
                    try:
                        client.publish_strategy_version(
                            other.record.document.ranking_decision_id,
                            other.record.finalization_id,
                            "S_PLACK_UPGRADE",
                            "1.0.0",
                        )
                    except MCPToolError as error:
                        assert error.code == "FINALIZATION_CONFLICT"
                        results["immutable_version_conflict"] = error.code
                    else:
                        raise AssertionError("Existing version overwritten from another source")
                results[tenant + "_exact_readbacks"] = len(publications)
        profile = RealExecutionProfile.load(profiles / "tenant-b/profile.json")
        final = NativeStrategicFinalization.model_validate_json(
            (
                args.consumer / "artifacts/finalization/native_strategic_finalization.json"
            ).read_bytes()
        ).results[0]
        with SharedServicesClient(
            profile.shared,
            finalization=True,
            audit=events.append,
            stderr_path=root / "tenant-b-finalization.stderr.log",
        ) as client:
            assert (
                client.get_finalization(
                    final.record.document.ranking_decision_id, final.record.finalization_id
                )
                == final
            )
            assert client.finalize_recommendation(final.record.document_json) == final
        results.update(
            consumer_finalization_and_provenance_exact=True,
            original_publication_commits_preserved=True,
            publication_idempotent=True,
            consumer_finalization_idempotent=True,
            action_execution="not_performed",
        )
        (root / "verification.json").write_text(json.dumps(results, indent=2) + "\n")
        print(json.dumps(results))
    finally:
        (root / "mcp-events.json").write_text(json.dumps(events, indent=2) + "\n")


if __name__ == "__main__":
    main()
