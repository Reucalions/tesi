"""Catalog and isolation contracts; inference/backends are explicit test fixtures."""

import hashlib
import json
from types import SimpleNamespace

import pytest
from camel.models.stub_model import StubModel
from camel.types import ModelType
from test_camel_integration import ScriptedToolModel

from thesis_agents.canonical.camel_catalog import CamelCaseCandidates, CaseCatalogSettings
from thesis_agents.canonical.contracts import CandidateBinding
from thesis_agents.orchestration.chat_agent import ArtifactChatAgent
from thesis_agents.orchestration.community_audit import audit_community
from thesis_agents.orchestration.publication_tools import PublicationTools
from thesis_agents.orchestration.workforce import run_camel_sources
from thesis_agents.plack_catalog_session import PlackCatalogSourceSession
from thesis_agents.schemas import LookupResult, StaticTelemetry, VulnerabilityReport


def catalog():
    return dict(
        kind="operator-defined-case-catalog-v1",
        numeric_ranking_weights="not-assigned",
        candidates=[
            dict(
                id=identity,
                action=action,
                description="Fixed remedy fixture",
                addressed_vulnerabilities=["CVE-2025-40923"],
                prerequisites=["required_capability"],
                constraints=[],
                taxonomy_annotations={"d3fend": {"rationale": "Operator catalog fixture"}},
            )
            for identity, action in [
                ("S_PLACK_UPGRADE", "upgrade"),
                ("S_PLACK_SECURE_SID", "configure_sid_generator"),
            ]
        ],
    )


def reviews():
    return [
        dict(strategy_id=identity, rationale="Synthetic review of fixed prerequisites and policy")
        for identity in ["S_PLACK_UPGRADE", "S_PLACK_SECURE_SID"]
    ]


class FixtureLookup:
    def lookup_vulnerabilities(self, software):
        return LookupResult(
            status="matched",
            vulnerabilities=[
                dict(
                    cve_id="CVE-2025-40923",
                    package=software.package,
                    observed_version=software.version,
                    cvss=1,
                    confidence=1,
                    cwe=[],
                    evidence_ids=[software.evidence_id],
                    source="explicit-unit-test-fixture",
                )
            ],
        )


@pytest.fixture
def session(tmp_path):
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(catalog()))
    settings = CaseCatalogSettings(path=path, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    bindings = [
        CandidateBinding(
            cve_id="CVE-2025-40923", strategy_id=identity, ontology_individual="KG_" + str(index)
        )
        for index, identity in enumerate(["S_PLACK_UPGRADE", "S_PLACK_SECURE_SID"])
    ]
    profile = SimpleNamespace(
        candidate_catalog=settings, preparation_scope=SimpleNamespace(bindings=bindings)
    )
    case = StaticTelemetry(
        service_name="fixture",
        package_name="Plack::Middleware::Session",
        package_version="0.34",
        endpoint_exposed=False,
        deserialization_observed=False,
    )
    session = PlackCatalogSourceSession(
        case, tmp_path / "sources", profile, model="scripted-test-fixture"
    )
    session.vulnerability_tool = FixtureLookup()
    return session


def publish_sources(session):
    from thesis_agents.fixtures import fixture_evidence

    session.publish_runtime_evidence(fixture_evidence(session).model_dump_json())
    session.publish_vulnerability_report(json.dumps(session.lookup_vulnerabilities()))


def test_catalog_publication_preserves_exact_facts_without_numeric_estimates(session):
    publish_sources(session)
    result = session.publish_catalog_reviews(reviews())
    parsed = CamelCaseCandidates.model_validate(result)
    assert parsed.strategies == session.catalog.load_candidates()
    assert parsed.inference == "camel"
    assert all(
        "security_benefit" not in c and "operational_impact" not in c for c in result["strategies"]
    )
    assert session._require_strategic_inputs()[2] == parsed
    assert session.publish_catalog_reviews(reviews()) == result
    changed = reviews()
    changed[0]["rationale"] = "Different review"
    with pytest.raises(ValueError, match="immutable"):
        session.publish_catalog_reviews(changed)


@pytest.mark.parametrize("change", ["duplicate", "unknown", "missing", "new-score"])
def test_invalid_reviews_do_not_publish(session, change):
    publish_sources(session)
    rows = reviews()
    if change == "duplicate":
        rows[1] = rows[0]
    if change == "unknown":
        rows[0]["strategy_id"] = "S_NEW"
    if change == "missing":
        rows.pop()
    if change == "new-score":
        rows[0]["security_benefit"] = 1
    with pytest.raises(ValueError):
        session.publish_catalog_reviews(rows)
    assert not (session.output_dir / "candidate_strategies.json").exists()


def test_catalog_tampering_blocks_context_and_publication(session):
    session.catalog.path.write_text(json.dumps(catalog()) + " ")
    with pytest.raises(ValueError, match="digest"):
        session.get_context()
    with pytest.raises(ValueError, match="digest"):
        session.publish_catalog_reviews(reviews())


def test_missing_or_unconfirmed_sources_cannot_ground_catalog_review(session):
    with pytest.raises(ValueError, match="Missing prerequisite"):
        session.publish_catalog_reviews(reviews())
    publish_sources(session)
    session._artifacts["vulnerability_report"] = VulnerabilityReport(
        asset_id="fixture", lookup_status="unsupported", vulnerabilities=[]
    )
    with pytest.raises(ValueError, match="confirmed Plack"):
        session.publish_catalog_reviews(reviews())


def test_publication_tool_exposes_reviews_only(session):
    tool = PublicationTools(session).resolve("publish_candidate_strategies")
    schema = tool.get_openai_tool_schema()["function"]
    assert schema["name"] == "publish_candidate_strategies"
    assert set(schema["parameters"]["properties"]) == {"reviews"}
    with pytest.raises(ValueError, match="immutable"):
        session.publish_candidate_strategies("{}")


def test_real_camel_source_workforce_uses_the_fixed_catalog(session):
    class Model(ScriptedToolModel):
        def _run(self, messages, response_format=None, tools=None):
            if "You are CountermeasureAgent." in str(messages[0].get("content", "")):
                names = {t["function"]["name"] for t in tools or []}
                if "get_context" in names:
                    name, args = "get_context", {}
                elif "publish_candidate_strategies" in names:
                    name, args = "publish_candidate_strategies", {"reviews": reviews()}
                else:
                    return self._completion(
                        content=json.dumps({"content": "Published catalog review", "failed": False})
                    )
                self.tool_calls.append(name)
                return self._completion(
                    tool_calls=[
                        {
                            "id": "call-" + str(len(self.tool_calls)),
                            "type": "function",
                            "function": {"name": name, "arguments": json.dumps(args)},
                        }
                    ]
                )
            return super()._run(messages, response_format, tools)

    model = Model(session)
    evidence, report, candidates = run_camel_sources(session, lambda: model)
    assert candidates.strategies == session.catalog.load_candidates()
    assert "publish_candidate_strategies" in model.tool_calls
    assert evidence.service_name == report.asset_id == "fixture"


def test_agent_and_clone_memories_are_separate_in_each_community(tmp_path):
    paths = []
    ids = []
    for tenant in ["Org1MSP", "Org2MSP"]:
        root = tmp_path / tenant
        root.mkdir()
        paths.append(root)
        with audit_community(root, tenant) as audit:
            agent = ArtifactChatAgent(
                system_message="Fixture agent", model=StubModel(ModelType.STUB)
            )
            clone = agent.clone()
            assert agent.memory is not clone.memory
            assert len(audit.memories) == 2
            ids.append(audit.community_id)
    assert len(set(ids)) == 2
    events = [
        [json.loads(line) for line in (p / "agent-events.jsonl").read_text().splitlines()]
        for p in paths
    ]
    created = [[e for e in group if e["event"] == "agent_created"] for group in events]
    assert not {e["agent_id"] for e in created[0]} & {e["agent_id"] for e in created[1]}
    assert not {e["memory_id"] for e in created[0]} & {e["memory_id"] for e in created[1]}


@pytest.mark.parametrize("names", [[], ["first"], ["first", "second"]])
def test_phase_backend_forces_only_a_single_authorized_tool_without_mutating_config(names):
    from thesis_agents.orchestration.phase_tool_model import PhaseToolCompatibleModel

    backend = PhaseToolCompatibleModel(
        model_type="local-test",
        api_key="fixture",
        url="http://127.0.0.1:1/v1",
        context_tokens=32768,
        model_config_dict={"max_tokens": 4096},
    )
    tools = [
        {
            "type": "function",
            "function": {"name": name, "parameters": {"type": "object", "properties": {}}},
        }
        for name in names
    ]
    result = backend._prepare_request_config(tools)
    if len(names) == 1:
        assert result["tool_choice"] == {"type": "function", "function": {"name": "first"}}
    else:
        assert "tool_choice" not in result
    assert backend.model_config_dict == {"max_tokens": 4096}
    assert "tool_choice" not in backend._prepare_request_config([])
