"""Quick Plack compatibility check: complete MITRE MCP and fresh native decisions.

Reuses verified canonical inputs, executes no inference, preparation or mitigation,
and does not finalize a new workflow on Fabric. Historical runs remain immutable.
"""

import argparse
import json
import os
import time
from pathlib import Path
from uuid import uuid4

from thesis_agents.canonical.preparation import bytes_digest
from thesis_agents.execution_profiles import RealExecutionProfile
from thesis_agents.knowledge.acquire import canonical, sha256
from thesis_agents.knowledge.client import KnowledgeClient, KnowledgeProfile
from thesis_agents.knowledge.contracts import DefensesQuery, ReadQuery, RelationsQuery, SearchQuery
from thesis_agents.mcp.shared_client import SharedServicesClient
from thesis_agents.strategic.selection_contracts import NativeStrategicRecommendation
from thesis_agents.strategic.selection_session import NativeSelectionSession
from thesis_agents.strategic.session import NativeStrategicSession
from thesis_agents.strategic.validation_contracts import ValidationProfile
from thesis_agents.strategic.validation_session import NativeValidationSession


def write(path, value):
    path.write_bytes(canonical(value))


def finish(session):
    session.get_context()
    while operation := session.next_operation():
        arguments = dict(operation)
        getattr(session, arguments.pop("tool"))(**arguments)
    return session.assert_complete()


def file_manifest(directory):
    return {
        str(p.relative_to(directory)): sha256(p.read_bytes())
        for p in sorted(directory.rglob("*"))
        if p.is_file()
    }


def knowledge_probe(profile, output):
    calls = []
    events = []
    with KnowledgeClient(
        profile, audit=events.append, stderr_path=output / "knowledge.stderr.log"
    ) as client:
        calls.append(client.status.model_dump(mode="json"))

        def call(name, request):
            result = client.call(name, request)
            calls.append(
                {
                    "tool": name,
                    "request": request.model_dump(),
                    "response": result.model_dump(mode="json"),
                }
            )
            return result

        result = call(
            "taxonomy_search",
            SearchQuery(
                query="T1606.001",
                catalog="attack",
                domain="enterprise",
                kind="attack-pattern",
                limit=25,
            ),
        )
        assert any(r["external_id"] == "T1606.001" for r in result.items)
        records = {}
        for identifier, catalog, domain in [
            ("T1606.001", "attack", "enterprise"),
            ("D3-SU", "d3fend", "d3fend"),
            ("D3-ACH", "d3fend", "d3fend"),
        ]:
            parts, offset = [], 0
            while True:
                result = call(
                    "taxonomy_read",
                    ReadQuery(
                        identifier=identifier,
                        catalog=catalog,
                        domain=domain,
                        offset=offset,
                        limit=12000,
                    ),
                )
                parts.append(result.content)
                if result.next_offset is None:
                    break
                offset = result.next_offset
            content = "".join(parts)
            assert sha256(content.encode()) == result.record_sha256
            records[identifier] = json.loads(content)
        attack = records["T1606.001"]
        assert attack["name"] == "Web Cookies"
        for identifier, suffix in [
            ("D3-SU", "SoftwareUpdate"),
            ("D3-ACH", "ApplicationConfigurationHardening"),
        ]:
            assert records[identifier]["subject"].endswith("#" + suffix)
            assert any(
                t["predicate"].endswith("#d3fend-id") and t["object"]["value"] == identifier
                for t in records[identifier]["triples"]
            )
        relations = call(
            "taxonomy_relations",
            RelationsQuery(identifier="T1606.001", catalog="attack", domain="enterprise", limit=25),
        )
        mappings, offset = [], 0
        while True:
            result = call(
                "taxonomy_defenses", DefensesQuery(attack_id="T1606.001", limit=25, offset=offset)
            )
            mappings.extend(result.items)
            if result.next_offset is None:
                break
            offset = result.next_offset
        report = {
            "snapshot_id": profile.snapshot_id,
            "attack_technique": attack["name"],
            "attack_technique_version": attack.get("x_mitre_version"),
            "d3fend_identities_verified": ["D3-SU", "D3-ACH"],
            "explicit_attack_relationships": relations.total,
            "published_mapping_rows": len(mappings),
            "published_defense_labels": sorted({m["defense_label"] for m in mappings}),
            "mapping_interpretation": "reference-only-not-runtime-applicability",
            "observed_attack": False,
            "records": records,
            "calls": calls,
        }
    write(output / "knowledge.json", report)
    write(output / "knowledge-mcp-events.json", events)
    return {k: v for k, v in report.items() if k not in ("records", "calls")}


def decision_summary(recommendation):
    return [
        {
            "cve_id": result["cve_id"],
            "outcome": result["outcome"],
            "selected_strategy_id": result["selected_strategy_id"],
            "candidates": [
                {
                    "strategy_id": row["validation"]["strategy_id"],
                    "native_id": row["ranking"]["id"],
                    "rank": row["ranking"]["rank"],
                    "score": row["ranking"]["score"],
                    "taxonomy_annotations": row["ranking"]["taxonomy_annotations"],
                    "semantic": row["validation"]["response"]["status"],
                    "operational": row["validation"]["response"]["operational"]["status"],
                    "effective": row["validation"]["response"]["effective_status"],
                    "disposition": row["disposition"],
                }
                for row in result["candidates"]
            ],
        }
        for result in recommendation["results"]
    ]


def tenant_probe(reference, output):
    profile = RealExecutionProfile.load(reference / "configured-profile.json")
    reference_files = file_manifest(reference)
    write(output / "reference-manifest.json", reference_files)
    events, started = [], time.monotonic()
    expected_raw = NativeStrategicRecommendation.model_validate_json(
        (reference / "artifacts/recommendation/native_strategic_recommendation.json").read_bytes()
    ).model_dump(mode="json")
    expected = decision_summary(expected_raw)
    try:
        with SharedServicesClient(
            profile.shared, audit=events.append, stderr_path=output / "native.stderr.log"
        ) as client:
            ranking_session = NativeStrategicSession(
                reference / "artifacts/preparation", output / "ranking", profile.ranking, client
            )
            ranking = finish(ranking_session)
            scope = ValidationProfile(
                run_id=ranking.run_id,
                asset_id=ranking.asset_id,
                ranking_sha256=bytes_digest(
                    (output / "ranking/native_strategic_ranking.json").read_bytes()
                ),
                **profile.validation.model_dump(),
            )
            validation = NativeValidationSession(
                output / "ranking", output / "validation", scope, client
            )
            finish(validation)
            selection = NativeSelectionSession(output / "validation", output / "selection")
            recommendation = finish(selection)
        actual = decision_summary(recommendation.model_dump(mode="json"))
        assert actual == expected, "Native ranking/validation/selection differs from reference"
        assert reference_files == file_manifest(reference), "Historical reference changed"
        report = {
            "tenant_msp": profile.ranking.tenant_id,
            "reference": str(reference),
            "reference_run_id": ranking.run_id,
            "new_ranking_decision_ids": [r.ranking.decision_id for r in ranking.results],
            "reference_ranking_decision_ids": [
                r["ranking_decision_id"] for r in expected_raw["results"]
            ],
            "native_elapsed_seconds": round(time.monotonic() - started, 6),
            "matches_reference": True,
            "results": actual,
            "source_acquisition": "reused_verified_checkpoint",
            "canonical_preparation": "reused_verified_checkpoint",
            "llm_inference": False,
            "shared_finalization": "not_requested",
            "mitigation_execution": "not_performed",
        }
        assert set(report["new_ranking_decision_ids"]).isdisjoint(
            report["reference_ranking_decision_ids"]
        )
        write(output / "comparison.json", report)
        return report
    finally:
        write(output / "native-mcp-events.json", events)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-a", type=Path, required=True)
    parser.add_argument("--reference-b", type=Path, required=True)
    parser.add_argument("--environment", type=Path, required=True)
    parser.add_argument("--knowledge-profile", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    args.output.mkdir(parents=True, exist_ok=False)
    for line in args.environment.read_text().splitlines():
        if line and not line.startswith("#"):
            key, value = line.split("=", 1)
            os.environ[key] = value
    knowledge = knowledge_probe(KnowledgeProfile.load(args.knowledge_profile), args.output)
    tenants = []
    for tenant, reference in [("tenant-a", args.reference_a), ("tenant-b", args.reference_b)]:
        output = args.output / tenant
        output.mkdir()
        result = tenant_probe(reference.resolve(), output)
        tenants.append(result)
        print(
            json.dumps(
                {
                    "tenant": tenant,
                    "matches_reference": True,
                    "selected": result["results"][0]["selected_strategy_id"],
                }
            ),
            flush=True,
        )
    report = {
        "contract": "plack-mitre-compatibility-probe-v1",
        "check_id": "probe-" + uuid4().hex,
        "status": "passed",
        "knowledge": knowledge,
        "tenants": tenants,
        "scope": "fresh-native-tool-calls-from-verified-canonical-checkpoints",
        "full_camel_workflow": False,
        "full_campaign_repeated": False,
    }
    write(args.output / "verification.json", report)


if __name__ == "__main__":
    main()
