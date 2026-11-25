"""Publish A's qualified templates over MCP and materialize B's fresh source input."""

import argparse
import json
import shutil
from pathlib import Path

from run_native import load_environment

from thesis_agents.canonical.registry_catalog import materialize_registry_catalog
from thesis_agents.execution_profiles import RealExecutionProfile
from thesis_agents.mcp.client import MCPToolError
from thesis_agents.mcp.strategy_registry import StrategyRegistryClient
from thesis_agents.strategic.finalization_session import NativeStrategicFinalization


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-a", type=Path, required=True)
    parser.add_argument("--source-b", type=Path, required=True)
    parser.add_argument("--profiles", type=Path, required=True)
    parser.add_argument("--bridge", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(exist_ok=False)
    profiles = root / "profiles"
    profiles.mkdir()
    load_environment(args.profiles)
    shutil.copy2(args.profiles / "services.env", profiles / "services.env")
    configured = {}
    for tenant in ["tenant-a", "tenant-b"]:
        profile = RealExecutionProfile.load(args.profiles / tenant / "profile.json")
        data = profile.model_dump(mode="json")
        data["shared"]["connection"].update(
            args=[str(args.bridge.resolve())], cwd=str(args.bridge.resolve().parents[1])
        )
        profile = RealExecutionProfile.model_validate(data)
        configured[tenant] = profile
        directory = profiles / tenant
        directory.mkdir()
        shutil.copy2(args.profiles / tenant / "input.json", directory / "input.json")
    sources = {}
    for tenant, directory in [("tenant-a", args.source_a), ("tenant-b", args.source_b)]:
        final = NativeStrategicFinalization.model_validate_json(
            (directory / "artifacts/finalization/native_strategic_finalization.json").read_bytes()
        ).results[0]
        sources[tenant] = final
        (root / (tenant + "-source.json")).write_text(final.model_dump_json(indent=2) + "\n")
    events, publications, pages, retrieved, refusals = [], [], [], [], {}
    try:
        a = sources["tenant-a"]
        with StrategyRegistryClient(
            configured["tenant-a"].shared,
            publish=True,
            audit=events.append,
            stderr_path=root / "a-registry.stderr.log",
        ) as client:
            for candidate in a.record.document.recommendation.candidates:
                result = client.publish_strategy_version(
                    a.record.document.ranking_decision_id,
                    a.record.finalization_id,
                    candidate.validation.strategy_id,
                    "1.0.0",
                )
                assert result["record"]["owner_msp"] == "Org1MSP"
                assert (
                    client.publish_strategy_version(
                        a.record.document.ranking_decision_id,
                        a.record.finalization_id,
                        candidate.validation.strategy_id,
                        "1.0.0",
                    )
                    == result
                )
                publications.append(result)
        with StrategyRegistryClient(
            configured["tenant-b"].shared,
            publish=True,
            audit=events.append,
            stderr_path=root / "b-registry.stderr.log",
        ) as client:
            bookmark = ""
            while True:
                page = client.search_strategy_versions("CVE-2025-40923", 1, bookmark)
                pages.append(page)
                for record in page["items"]:
                    if record["owner_msp"] == "Org1MSP" and record["version"] == "1.0.0":
                        retrieved.append(
                            client.get_strategy_version(
                                record["owner_msp"],
                                record["cve_id"],
                                record["strategy_id"],
                                record["version"],
                            )
                        )
                bookmark = page["next_bookmark"]
                if not bookmark:
                    break
                if len(pages) >= 50:
                    raise ValueError("Registry search exceeds bounded demonstration scope")
        b = sources["tenant-b"]
        for label, source, strategy in [
            ("foreign_source", a, "S_PLACK_UPGRADE"),
            ("rejected_candidate", b, "S_PLACK_UPGRADE"),
        ]:
            # MCPClient closes the session after an application failure; each
            # negative probe therefore gets an independent connection.
            with StrategyRegistryClient(
                configured["tenant-b"].shared,
                publish=True,
                audit=events.append,
                stderr_path=root / (label + ".stderr.log"),
            ) as client:
                try:
                    client.publish_strategy_version(
                        source.record.document.ranking_decision_id,
                        source.record.finalization_id,
                        strategy,
                        "1.0.0",
                    )
                except MCPToolError as error:
                    assert error.code in {"ACCESS_DENIED", "INVALID_REQUEST"}
                    refusals[label] = error.code
                else:
                    raise AssertionError("Unqualified publication accepted")
        assert len(retrieved) == 2
        assert {r["record"]["content_sha256"] for r in retrieved} == {
            r["record"]["content_sha256"] for r in publications
        }
        consumer = configured["tenant-b"]
        policy_before = consumer.validation.model_dump(mode="json")
        catalog = materialize_registry_catalog(
            consumer.candidate_catalog, retrieved, consumer, root / "b-registry-catalog.json"
        )
        data = consumer.model_dump(mode="json")
        data["candidate_catalog"] = catalog.model_dump(mode="json")
        configured["tenant-b"] = RealExecutionProfile.model_validate(data)
        assert configured["tenant-b"].validation.model_dump(mode="json") == policy_before
        for tenant, profile in configured.items():
            (profiles / tenant / "profile.json").write_text(
                profile.model_dump_json(indent=2) + "\n"
            )
        for name, value in [
            ("a-publications", publications),
            ("b-search-pages", pages),
            ("b-retrievals", retrieved),
            ("expected-refusals", refusals),
        ]:
            (root / (name + ".json")).write_text(json.dumps(value, indent=2) + "\n")
        print(
            json.dumps(
                dict(
                    published=len(publications),
                    retrieved=len(retrieved),
                    search_pages=len(pages),
                    refusals=refusals,
                    consumer_policy_unchanged=True,
                    action_execution="not_performed",
                )
            )
        )
    finally:
        (root / "mcp-events.json").write_text(json.dumps(events, indent=2) + "\n")


if __name__ == "__main__":
    main()
