"""Check the MITRE explanation against sealed evidence without contacting services."""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

from fonti import source_label, source_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
KNOWLEDGE = source_path("output/mitre-knowledge-r1")
SMOKE = source_path("output/plack-mitre-smoke-r1")


def load(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    sealed = {}
    for directory in (KNOWLEDGE, SMOKE):
        manifest = load(directory / "artifact-manifest.json")
        assert all(sha(directory / p) == digest for p, digest in manifest.items())
        sealed[source_label(directory)] = len(manifest)

    proof = load(KNOWLEDGE / "verification.json")
    complete = load(KNOWLEDGE / "complete-verification.json")
    rebuild = load(KNOWLEDGE / "rebuild-verification.json")
    snapshot = load(KNOWLEDGE / "snapshot-manifest.json")
    probe = load(KNOWLEDGE / "complete-stdio/verification.json")
    smoke = load(SMOKE / "verification.json")
    knowledge = load(SMOKE / "probe/knowledge.json")
    events = load(SMOKE / "probe/knowledge-mcp-events.json")
    lock = load(ROOT / "thesis_agents/data/mitre-datasets-v1.lock.json")
    profile = load(ROOT / "config/mitre-knowledge.stdio.json")
    assert all(x["status"] == "passed" for x in (proof, complete, rebuild, probe, smoke))
    assert snapshot["lock"] == lock
    assert len(lock["sources"]) == 8
    assert {s["release"] for s in lock["sources"] if s["format"] == "stix"} == {"20.1"}
    assert {s["release"] for s in lock["sources"] if s["domain"] == "d3fend"} == {"1.6.0"}
    assert snapshot["snapshot_id"] == proof["snapshot_id"] == knowledge["snapshot_id"]
    assert rebuild["offline"] and rebuild["manifest_identical"] and rebuild["index_bytes_identical"]
    assert (
        complete["complete_original_stix_records_equal"] and complete["complete_mapping_rows_equal"]
    )
    inventory = complete["inventory"]
    objects = sum(inventory[d]["objects"] for d in ("enterprise", "mobile", "ics"))
    assert objects == proof["complete_stix_records_verified"] == 31975
    assert proof["framework_tests_passed"] == 979
    assert proof["targeted_tests_repeated_after_final_changes"] == 9
    assert len(probe["calls"]) == proof["mcp_complete_data_calls"] == 16
    assert {c["response"]["total"] for c in probe["calls"] if c["tool"] == "taxonomy_defenses"} == {
        27
    }

    content = load(HERE / "contenuto.json")
    tables = {
        b["mitre_table_id"]: b
        for p in content["pages"]
        for b in p["blocks"]
        if "mitre_table_id" in b
    }
    coverage = tables["coverage"]["rows"]

    def fmt(n):
        return f"{n:,}".replace(",", ".")

    for row, domain in zip(coverage[:3], ("enterprise", "mobile", "ics"), strict=True):
        assert row[1] == f"{fmt(inventory[domain]['objects'])} oggetti STIX"
        assert row[2] == f"{fmt(inventory[domain]['kinds']['relationship'])} relazioni STIX"
    assert coverage[3][1] == f"{fmt(inventory['d3fend']['triples'])} triple RDF"
    assert (
        coverage[4][1] == f"{fmt(inventory['d3fend']['published_mapping_rows'])} righe pubblicate"
    )

    source = ROOT / "thesis_agents/knowledge/server.py"
    tree = ast.parse(source.read_text())
    tools = sorted(
        n.name
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.name.startswith("taxonomy_")
    )
    assert sorted(row[0] for row in tables["tools"]["rows"]) == tools
    assert len(tools) == 5
    roles_source = ROOT / "thesis_agents/knowledge/agent_tools.py"
    roles_tree = ast.parse(roles_source.read_text())
    roles = next(
        ast.literal_eval(n.value)
        for n in roles_tree.body
        if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "ROLES" for t in n.targets)
    )
    assert roles == set(proof["camel_real_mcp_dispatch_roles"])
    assert profile["max_calls_per_agent"] == 6

    assert smoke["mcp_calls_validated"] == 17
    assert sum(e["event"] == "tool_call" for e in events) == 7
    assert not smoke["llm_inference"] and not smoke["new_finalization_requested"]
    assert knowledge["explicit_attack_relationships"] == 5
    assert knowledge["published_mapping_rows"] == 23
    assert len(knowledge["published_defense_labels"]) == 9
    assert not knowledge["observed_attack"]
    assert set(knowledge["d3fend_identities_verified"]) == {"D3-SU", "D3-ACH"}
    for row, tenant, selected in zip(
        tables["smoke"]["rows"],
        smoke["tenants"],
        ("S_PLACK_UPGRADE", "S_PLACK_SECURE_SID"),
        strict=True,
    ):
        assert tenant["matches_reference"] and not tenant["llm_inference"]
        assert tenant["canonical_preparation"] == "reused_verified_checkpoint"
        result = tenant["results"][0]
        assert result["selected_strategy_id"] == selected
        a, b = result["candidates"]
        assert a["strategy_id"] == "S_PLACK_UPGRADE" and b["strategy_id"] == "S_PLACK_SECURE_SID"
        assert a["score"] == b["score"] == 0.9803590774536133
        assert a["semantic"] == a["operational"] == a["effective"]
        assert b["semantic"] == b["operational"] == b["effective"] == "accepted"
        label = {"accepted": "Accettato", "rejected": "Rifiutato"}[a["effective"]]
        assert row[1] == f"{label} / {label.lower()}"
    assert all(
        v["full_native_responses_equal_except_acquisition_time_and_context_digest"]
        for v in smoke["detailed_comparison"].values()
    )
    sources = [
        KNOWLEDGE / "artifact-manifest.json",
        SMOKE / "artifact-manifest.json",
        KNOWLEDGE / "verification.json",
        KNOWLEDGE / "complete-verification.json",
        KNOWLEDGE / "snapshot-manifest.json",
        KNOWLEDGE / "rebuild-verification.json",
        KNOWLEDGE / "complete-stdio/verification.json",
        SMOKE / "verification.json",
        SMOKE / "probe/knowledge.json",
        SMOKE / "probe/knowledge-mcp-events.json",
        ROOT / "thesis_agents/data/mitre-datasets-v1.lock.json",
        ROOT / "config/mitre-knowledge.stdio.json",
        source,
        roles_source,
    ]
    result = dict(
        status="passed",
        sealed_artifacts_verified=sealed,
        complete_stix_objects=objects,
        rdf_triples=inventory["d3fend"]["triples"],
        published_mapping_rows=inventory["d3fend"]["published_mapping_rows"],
        tool_names=tools,
        authorized_roles=sorted(roles),
        source_inputs=8,
        mitre_tables_verified=len(tables),
        snapshot_id=snapshot["snapshot_id"],
        offline_rebuild_verified=True,
        integration_probe_calls=16,
        plack_compatibility_calls=17,
        plack_mapping_rows=23,
        plack_defense_labels=9,
        plack_reference_outcomes_preserved=True,
        full_new_camel_workflow_evaluated=False,
        services_contacted=False,
        new_experiments_performed=False,
        sources_sha256={source_label(p): sha(p) for p in sources},
    )
    (HERE / "verifica-mitre.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps({k: v for k, v in result.items() if k != "sources_sha256"}))


if __name__ == "__main__":
    verify()
