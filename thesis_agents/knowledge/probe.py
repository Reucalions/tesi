"""Repeatable, offline MCP smoke on multiple ATT&CK domains, without LLM/Fabric."""

import argparse
import json
from pathlib import Path

from thesis_agents.knowledge.acquire import canonical, sha256
from thesis_agents.knowledge.client import KnowledgeClient, KnowledgeProfile
from thesis_agents.knowledge.contracts import DefensesQuery, ReadQuery, RelationsQuery, SearchQuery


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Verify complete MITRE MCP snapshot without inference"
    )
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    profile = KnowledgeProfile.load(args.profile)
    args.output.mkdir(parents=True, exist_ok=False)
    calls = []

    def save(name, query, result):
        calls.append(
            {
                "tool": name,
                "query": query.model_dump() if query else {},
                "response": result.model_dump(mode="json"),
            }
        )

    with KnowledgeClient(profile) as client:
        save("taxonomy_status", None, client.status)
        for domain in ("enterprise", "mobile", "ics"):
            query = SearchQuery(
                query="application" if domain != "ics" else "control",
                catalog="attack",
                domain=domain,
                kind="attack-pattern",
                limit=3,
            )
            result = client.call("taxonomy_search", query)
            if not result.items:
                raise ValueError("Complete domain is not searchable: " + domain)
            save("taxonomy_search", query, result)
            identifier = result.items[0]["id"]
            query = ReadQuery(identifier=identifier, catalog="attack", domain=domain)
            save("taxonomy_read", query, client.call("taxonomy_read", query))
            relations = RelationsQuery(identifier=identifier, catalog="attack", domain=domain)
            save("taxonomy_relations", relations, client.call("taxonomy_relations", relations))
        for identifier in ("D3-SU", "D3-NTF"):
            read = ReadQuery(identifier=identifier, catalog="d3fend", domain="d3fend")
            save("taxonomy_read", read, client.call("taxonomy_read", read))
        query = DefensesQuery(attack_id="T1190", limit=25)
        first = client.call("taxonomy_defenses", query)
        if not first.items:
            raise ValueError("Published mappings unavailable for smoke technique T1190")
        save("taxonomy_defenses", query, first)
        offset = first.next_offset
        while offset is not None:
            query = query.model_copy(update={"offset": offset})
            result = client.call("taxonomy_defenses", query)
            save("taxonomy_defenses", query, result)
            offset = result.next_offset
        read = ReadQuery(identifier=first.items[0]["mapping_id"], catalog="d3fend", limit=2000)
        parts, offset = [], 0
        while True:
            query = read.model_copy(update={"offset": offset})
            result = client.call("taxonomy_read", query)
            save("taxonomy_read", query, result)
            parts.append(result.content)
            if result.next_offset is None:
                break
            offset = result.next_offset
        if sha256("".join(parts).encode()) != result.record_sha256:
            raise ValueError("Complete record could not be reconstructed")
    report = {
        "contract": "mitre-knowledge-smoke-v1",
        "snapshot_id": profile.snapshot_id,
        "status": "passed",
        "calls": calls,
        "llm_inference": False,
        "fabric_access": False,
        "attacks_observed": False,
        "countermeasure_execution": False,
    }
    (args.output / "verification.json").write_bytes(canonical(report))
    print(json.dumps({"status": "passed", "calls": len(calls), "snapshot_id": profile.snapshot_id}))


if __name__ == "__main__":
    main()
