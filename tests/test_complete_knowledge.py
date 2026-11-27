"""Whole-source preservation, domain boundaries and real MCP/CAMEL tool dispatch."""

import json
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from thesis_agents.knowledge.acquire import canonical, sha256, snapshot_id, verify_sources
from thesis_agents.knowledge.agent_tools import CURRENT_KNOWLEDGE, KnowledgeTools, connect_knowledge
from thesis_agents.knowledge.client import KnowledgeClient, KnowledgeProfile
from thesis_agents.knowledge.contracts import DefensesQuery, ReadQuery, RelationsQuery, SearchQuery
from thesis_agents.knowledge.index import KnowledgeStore, build_index
from thesis_agents.mcp.client import MCPError
from thesis_agents.mcp.settings import MCPStdioSettings

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def snapshot(tmp_path):
    root = tmp_path / "snapshot"
    root.mkdir()
    lock = {
        "contract": "mitre-datasets-v1",
        "index_schema": 1,
        "attack_commit": "test-only",
        "sources": [],
    }

    def source(name, kind, domain, raw):
        (root / name).write_bytes(raw)
        lock["sources"].append(
            {
                "file": name,
                "format": kind,
                "domain": domain,
                "release": "test-only",
                "url": f"https://example.invalid/{name}",
                "sha256": sha256(raw),
                "size_bytes": len(raw),
            }
        )

    for domain, title in (
        ("enterprise", "Public Application"),
        ("mobile", "Mobile Behavior"),
        ("ics", "Industrial Behavior"),
    ):
        objects = [
            {
                "type": "attack-pattern",
                "id": "attack-pattern--one",
                "name": title,
                "description": "Α complete original description " * 30,
                "external_references": [{"source_name": "mitre-attack", "external_id": "T1190"}],
                "custom_nested": {"preserve": ["everything", 42]},
            },
            {
                "type": "attack-pattern",
                "id": "attack-pattern--inactive",
                "name": "Old Behavior",
                "revoked": True,
            },
            {
                "type": "course-of-action",
                "id": "course-of-action--two",
                "name": "Defense",
                "external_references": [{"source_name": "mitre-attack", "external_id": "T1190"}],
            },
            {
                "type": "relationship",
                "id": "relationship--three",
                "source_ref": "course-of-action--two",
                "target_ref": "attack-pattern--one",
                "relationship_type": "mitigates",
            },
        ]
        source(
            f"{domain}.json",
            "stix",
            domain,
            canonical({"type": "bundle", "id": "bundle--" + domain, "objects": objects}),
        )
    source(
        "d3fend.ttl",
        "turtle",
        "d3fend",
        b"""
        @prefix d: <http://d3fend.mitre.org/ontologies/d3fend.owl#> .
        @prefix r: <http://www.w3.org/2000/01/rdf-schema#> .
        @prefix o: <http://www.w3.org/2002/07/owl#> .
        d:SoftwareUpdate a o:Class; r:label "Software Update"@en;
          d:d3fend-id "D3-SU"; r:subClassOf [a o:Restriction; o:onProperty d:updates] .
    """,
    )
    rows = [
        {
            "off_tech_id": {"type": "literal", "value": "T1190"},
            "framework_key": {"type": "literal", "value": "enterprise"},
            "def_tech": {"type": "uri", "value": "https://example.invalid/Defense"},
            "query_def_tech_label": {"type": "literal", "value": "Software Update"},
            "extra_binding": {"type": "literal", "value": "preserved"},
        }
    ]
    source(
        "mappings.json",
        "sparql-json",
        "d3fend",
        canonical({"head": {"vars": list(rows[0])}, "results": {"bindings": rows}}),
    )
    (root / "lock.json").write_bytes(canonical(lock))
    build_index(root, lock)
    return root, lock


def profile(root, lock, **kwargs):
    return KnowledgeProfile(
        connection=MCPStdioSettings(
            command=sys.executable,
            args=("-m", "thesis_agents.knowledge.server", "--snapshot", str(root)),
            cwd=str(ROOT),
            expected_kind="real",
            timeout_seconds=15,
        ),
        snapshot_id=snapshot_id(lock),
        **kwargs,
    )


def read_all(store, identifier, **kwargs):
    chunks, offset = [], 0
    while True:
        reply = store.read(ReadQuery(identifier=identifier, offset=offset, limit=73, **kwargs))
        chunks.append(reply.content)
        if reply.next_offset is None:
            break
        offset = reply.next_offset
    raw = "".join(chunks)
    assert sha256(raw.encode()) == reply.record_sha256
    assert len(raw) == reply.total
    return json.loads(raw)


def test_all_domains_full_payload_and_deterministic_pages(snapshot):
    root, lock = snapshot
    store = KnowledgeStore(root, snapshot_id(lock))
    original = json.loads((root / "enterprise.json").read_bytes())["objects"][0]
    assert read_all(store, "T1190", catalog="attack", domain="enterprise") == original
    assert store.search(SearchQuery(query="Behavior", catalog="attack")).total == 2
    assert store.search(SearchQuery(query="Behavior", include_inactive=True)).total == 5
    first = store.search(SearchQuery(query="Behavior", limit=1))
    second = store.search(SearchQuery(query="Behavior", limit=1, offset=first.next_offset))
    assert first.items != second.items
    assert first.next_offset == 1 and second.next_offset is None
    with pytest.raises(ValueError, match="ambiguous"):
        store.read(ReadQuery(identifier="T1190"))
    assert read_all(store, "T1190", catalog="attack", domain="ics")["name"] == "Industrial Behavior"


def test_relations_rdf_blank_nodes_and_published_inference(snapshot):
    root, _ = snapshot
    store = KnowledgeStore(root)
    relation = store.relations(
        RelationsQuery(
            identifier="T1190", catalog="attack", domain="enterprise", direction="incoming"
        )
    )
    assert relation.total == 1 and relation.items[0]["predicate"] == "mitigates"
    rdf = read_all(store, "D3-SU", catalog="d3fend")
    blank = next(t["object"]["value"] for t in rdf["triples"] if t["object"]["type"] == "bnode")
    assert read_all(store, "_:" + blank, catalog="d3fend")["triples"]
    result = store.defenses(DefensesQuery(attack_id="T1190"))
    assert result.total == 1 and result.items[0]["applicability"] == "not-assessed"
    assert store.defenses(DefensesQuery(attack_id="T1190", domain="mobile")).total == 0
    mapping = read_all(store, result.items[0]["mapping_id"], catalog="d3fend")
    assert mapping["extra_binding"]["value"] == "preserved"
    with pytest.raises(ValueError, match="Unknown"):
        store.defenses(DefensesQuery(attack_id="T9999"))


def test_snapshot_integrity_and_read_only_sqlite(snapshot):
    root, lock = snapshot
    store = KnowledgeStore(root)
    with store.connect() as db, pytest.raises(sqlite3.OperationalError):
        db.execute("DELETE FROM records")
    with pytest.raises(ValueError, match="identity"):
        KnowledgeStore(root, "sha256:" + "0" * 64)
    (root / "enterprise.json").write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="integrity"):
        verify_sources(root, lock)
    with pytest.raises(ValueError, match="integrity"):
        KnowledgeStore(root)


def test_index_rebuild_is_deterministic_and_preserves_counts(snapshot, tmp_path):
    root, lock = snapshot
    import shutil

    copy = tmp_path / "copy"
    shutil.copytree(root, copy, ignore=shutil.ignore_patterns("catalog.sqlite3", "manifest.json"))
    rebuilt = build_index(copy, lock)
    assert rebuilt == json.loads((root / "manifest.json").read_bytes())


def test_real_stdio_discovery_calls_and_wrong_pin(snapshot, tmp_path):
    root, lock = snapshot
    events = []
    with KnowledgeClient(profile(root, lock), audit=events.append) as client:
        result = client.call("taxonomy_search", SearchQuery(query="Application"))
        assert result.items[0]["external_id"] == "T1190"
        assert client.call("taxonomy_defenses", DefensesQuery(attack_id="T1190")).total == 1
        assert client.call("taxonomy_read", ReadQuery(identifier="D3-SU")).content
        assert client.call("taxonomy_relations", RelationsQuery(identifier="D3-SU")).items
    assert events[0]["server"]["name"] == "thesis-mitre-knowledge"
    assert all(e["status"] == "validated" for e in events if e["event"] == "tool_call")
    wrong = profile(root, lock).model_copy(update={"snapshot_id": "sha256:" + "0" * 64})
    with pytest.raises(MCPError):
        with KnowledgeClient(wrong):
            pytest.fail("Wrong dataset was accepted")


def test_camel_role_registration_phase_budget_and_clone(snapshot, tmp_path):
    from camel.messages import BaseMessage
    from camel.models.stub_model import StubModel
    from camel.types import ModelType

    from thesis_agents.orchestration.chat_agent import ArtifactChatAgent

    root, lock = snapshot
    audit_root = tmp_path / "run"
    audit_root.mkdir()
    (audit_root / "execution.json").write_text(json.dumps({"run_id": "tenant-a-test"}))
    config = profile(root, lock, max_calls_per_agent=2)
    with connect_knowledge(config, audit_root):
        binding = CURRENT_KNOWLEDGE.get()
        agent = ArtifactChatAgent(
            system_message=BaseMessage.make_assistant_message(
                role_name="VulnerabilityAgent", content="Read reference data"
            ),
            model=StubModel(ModelType.STUB),
            tools=[],
            max_iteration=5,
        )
        names = {s["function"]["name"] for s in agent._get_full_tool_schemas()}
        assert names == {
            "taxonomy_status",
            "taxonomy_search",
            "taxonomy_read",
            "taxonomy_relations",
            "taxonomy_defenses",
        }
        reply = agent._knowledge_tools.taxonomy_search("Application", "attack", "enterprise")
        assert reply["items"][0]["external_id"] == "T1190"
        clone = agent.clone()
        assert clone._knowledge_tools.remaining == 2
        assert clone._knowledge_tools is not agent._knowledge_tools
        assert clone._clone_options["max_iteration"] == 5
        agent._knowledge_tools.taxonomy_status()
        assert agent._get_full_tool_schemas() == []
        with pytest.raises(ValueError, match="budget"):
            agent._knowledge_tools.taxonomy_status()
        tools = KnowledgeTools(binding, "CountermeasureAgent")
        assert tools.taxonomy_defenses("T1190")["items"][0]["applicability"] == "not-assessed"
        for role in ("TelemetryAgent", "Coordinator"):
            other = ArtifactChatAgent(
                system_message=BaseMessage.make_assistant_message(
                    role_name=role, content="No taxonomy tools"
                ),
                model=StubModel(ModelType.STUB),
            )
            assert other._knowledge_tools is None
        policy = SimpleNamespace(next_tool=lambda: "get_context")
        clone.tool_policy = policy
        assert not clone._knowledge_allowed("taxonomy_read")
        policy.next_tool = lambda: "rank_remediations"
        assert clone._knowledge_allowed("taxonomy_read")
        policy.next_tool = lambda: None
        assert not clone._knowledge_allowed("taxonomy_read")
    assert CURRENT_KNOWLEDGE.get() is None
    events = [
        json.loads(line)
        for line in (audit_root / "knowledge_events.jsonl").read_text().splitlines()
    ]
    assert any(e["event"] == "agent_knowledge_lookup" for e in events)
    assert all(e["run_id"] == "tenant-a-test" for e in events)


def test_camel_executes_remote_reference_tool_from_model_tool_call(snapshot, tmp_path):
    from camel.messages import BaseMessage
    from camel.models.stub_model import StubModel
    from camel.types import ModelType
    from test_camel_integration import ScriptedToolModel

    from thesis_agents.orchestration.chat_agent import ArtifactChatAgent

    class ReferenceModel(StubModel):
        def __init__(self):
            super().__init__(ModelType.STUB)
            self.called = False

        @property
        def token_limit(self):
            return 32768

        def _run(self, messages, response_format=None, tools=None):
            if not self.called:
                self.called = True
                names = {t["function"]["name"] for t in tools}
                assert "taxonomy_read" in names
                return ScriptedToolModel._completion(
                    tool_calls=[
                        {
                            "id": "reference-call",
                            "type": "function",
                            "function": {
                                "name": "taxonomy_read",
                                "arguments": json.dumps(
                                    {
                                        "identifier": "T1190",
                                        "catalog": "attack",
                                        "domain": "enterprise",
                                    }
                                ),
                            },
                        }
                    ]
                )
            assert "custom_nested" in str(messages)
            return ScriptedToolModel._completion(content="Reference retrieved through MCP.")

    root, lock = snapshot
    run = tmp_path / "camel-dispatch"
    run.mkdir()
    with connect_knowledge(profile(root, lock), run, "scripted-inference-only"):
        agent = ArtifactChatAgent(
            system_message=BaseMessage.make_assistant_message(
                role_name="CountermeasureAgent", content="Read the requested reference."
            ),
            model=ReferenceModel(),
            tools=[],
        )
        response = agent.step("Read ATT&CK T1190.")
        assert "Reference retrieved" in response.msg.content
    events = [json.loads(x) for x in (run / "knowledge_events.jsonl").read_text().splitlines()]
    assert any(
        e.get("tool") == "taxonomy_read" and e.get("role") == "CountermeasureAgent" for e in events
    )


@pytest.mark.mcp_http
def test_http_shared_read_only_service_and_exact_snapshot(snapshot, tmp_path):
    import socket
    import subprocess
    import time

    import httpx

    from thesis_agents.mcp.settings import MCPSettings

    root, lock = snapshot
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    with (tmp_path / "server.log").open("w+") as log:
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "thesis_agents.knowledge.server",
                "--snapshot",
                str(root),
                "--transport",
                "streamable-http",
                "--port",
                str(port),
            ],
            cwd=ROOT,
            stdout=log,
            stderr=log,
        )
        try:
            url = f"http://127.0.0.1:{port}/mcp"
            deadline = time.monotonic() + 10
            with httpx.Client(trust_env=False, timeout=0.2) as http:
                while time.monotonic() < deadline:
                    if process.poll() is not None:
                        log.seek(0)
                        pytest.fail(log.read())
                    try:
                        http.get(url)
                        break
                    except httpx.HTTPError:
                        time.sleep(0.02)
                else:
                    pytest.fail("Informational HTTP server did not start")
            config = KnowledgeProfile(
                connection=MCPSettings(url=url, expected_kind="real"), snapshot_id=snapshot_id(lock)
            )
            index_before = sha256((root / "catalog.sqlite3").read_bytes())
            for _ in range(2):
                with KnowledgeClient(config) as client:
                    assert (
                        client.call("taxonomy_defenses", DefensesQuery(attack_id="T1190")).total
                        == 1
                    )
            assert sha256((root / "catalog.sqlite3").read_bytes()) == index_before
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


def test_legacy_profiles_serialize_unchanged_and_real_run_preserves_existing_output(tmp_path):
    from thesis_agents.execution_profiles import RealExecutionProfile
    from thesis_agents.execution_runtime import run_real

    assert RealExecutionProfile.model_fields["knowledge"].default is None
    root = tmp_path / "existing"
    root.mkdir()
    sentinel = root / "previous.txt"
    sentinel.write_text("previous result")
    with pytest.raises(FileExistsError):
        run_real(SimpleNamespace(knowledge=object()), None, root, lambda: None)
    assert list(root.iterdir()) == [sentinel]
    assert sentinel.read_text() == "previous result"
