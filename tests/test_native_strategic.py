"""Strategic nativo: checkpoint reale, stdio effettivo, SaaS e inferenza simulati."""

import copy
import json

import pytest
from canonical_fixture import make_case
from test_mcp_stdio import assert_child_stopped, stdio_settings

from thesis_agents.canonical.contracts import PreparationRequest
from thesis_agents.canonical.preparation import (
    ExternalPreparationTool,
    bytes_digest,
    canonical_artifact,
)
from thesis_agents.canonical.session import PreparationSession
from thesis_agents.mcp.client import MCPError
from thesis_agents.mcp.shared_client import SharedMCPProfile, SharedServicesClient
from thesis_agents.strategic.contracts import NativeRankingSettings
from thesis_agents.strategic.session import NativeStrategicSession


@pytest.fixture
def prepared(tmp_path, monkeypatch, request):
    candidate_count = getattr(request, "param", 4)
    # Only generation is stubbed here: external process integration has its own tests.
    repository = tmp_path / "repository"
    package = repository / "app/semantic_preparation"
    package.mkdir(parents=True)
    (package / "installation-manifest.json").write_text('{"fixture":true}')
    source, request, profile = make_case(tmp_path / "case", repository)
    old, new = "CVE-2021-44228", "CVE-2021-99999"
    report_path = source / "vulnerability_report.json"
    report = json.loads(report_path.read_bytes())
    extra = copy.deepcopy(report["vulnerabilities"][0])
    extra["cve_id"] = new
    report["vulnerabilities"].append(extra)
    report_path.write_text(json.dumps(report))
    candidate_path = source / "candidate_strategies.json"
    candidates = json.loads(candidate_path.read_bytes())
    candidates["strategies"] = candidates["strategies"][:candidate_count]
    for candidate in candidates["strategies"]:
        candidate["addressed_vulnerabilities"].append(new)
    candidate_path.write_text(json.dumps(candidates))
    payload = request.model_dump(mode="json")
    entries = payload["assessments"]["results"][0]["matches"][0]["affected_entries"]
    entries.append(json.loads(json.dumps(entries[0]).replace(old, new)))
    payload["bindings"] += json.loads(json.dumps(payload["bindings"]).replace(old, new))
    selected_ids = {candidate["id"] for candidate in candidates["strategies"]}
    payload["bindings"] = [b for b in payload["bindings"] if b["strategy_id"] in selected_ids]
    for name in ("vulnerability_report", "candidate_strategies"):
        payload["input_digests"][name] = bytes_digest((source / f"{name}.json").read_bytes())
    request = PreparationRequest.model_validate(payload)
    raw = {
        "graphs": {},
        "observed_assets_owl": "Synthetic observed assets\n",
        "aln_ontology": "Synthetic ALN\n",
        "source_ontology_sha256": profile.source_ontology_sha256,
        "generator_manifest_sha256": profile.generator_manifest_sha256,
    }
    for cve in (old, new):
        names = sorted(b.ontology_individual for b in request.bindings if b.cve_id == cve)
        raw["graphs"][cve] = {
            "nodes": [{"id": cve, "type": "vulnerability"}]
            + [{"id": name, "type": "strategy"} for name in names],
            "edges": [{"from": cve, "to": name} for name in names]
            + (
                [{"from": a, "to": b} for a, b in zip(names, names[1:] + names[:1], strict=True)]
                if len(names) > 1
                else []
            ),
        }
    monkeypatch.setattr(
        ExternalPreparationTool,
        "prepare",
        lambda self, request, output: canonical_artifact(request, profile, raw),
    )
    session = PreparationSession(source, tmp_path / "prepared", request, profile)
    session.prepare_argumentation()
    return session.output_dir


def settings():
    return NativeRankingSettings(
        tenant_id="fixture",
        knowledge_snapshot_id="urn:inspection:canonical-fixture",
        knowledge_snapshot_digest="sha256:" + "b" * 64,
        ontology_digest="sha256:" + "a" * 64,
    )


def connection(tmp_path, fault="none"):
    return SharedServicesClient(
        SharedMCPProfile(connection=stdio_settings(tmp_path, kind="shared", fault=fault))
    )


def complete(session):
    session.get_context()
    while operation := session.next_operation():
        operation = dict(operation)
        getattr(session, operation.pop("tool"))(**operation)
    return session.assert_complete()


def test_multiple_cves_native_scores_exact_ids_and_readbacks(prepared, tmp_path):
    original = {str(p): p.read_bytes() for p in prepared.rglob("*") if p.is_file()}
    client = connection(tmp_path)
    session = NativeStrategicSession(prepared, tmp_path / "strategic", settings(), client)
    with client:
        result = complete(session)
        assert session.publish_native_ranking() == result.model_dump(mode="json", by_alias=True)
    assert [r.cve_id for r in result.results] == ["CVE-2021-44228", "CVE-2021-99999"]
    assert len({r.ranking.decision_id for r in result.results}) == 2
    for row in result.results:
        assert [r.score for r in row.ranking.ranked_strategies] == [10, 5, 10 / 3, 2.5]
        assert {b.strategy_id for b in row.bindings} != {
            b.ontology_individual for b in row.bindings
        }
        assert row.decision_readback.ranked_strategies == row.ranking.ranked_strategies
        assert row.provenance_readback.slsa_assurance == row.ranking.slsa_assurance
    assert result.backend_kind == "mock" and result.deployment_verified is False
    assert result.recommendation == result.semantic_validation == "pending"
    assert not (session.output_dir / "final_decision.json").exists()
    assert original == {str(p): p.read_bytes() for p in prepared.rglob("*") if p.is_file()}
    assert_child_stopped(tmp_path / "child.pid")


@pytest.mark.parametrize("fault", ["tied-scores", "negative-scores"])
def test_ties_follow_kg_ids_and_negative_scores_are_preserved(prepared, tmp_path, fault):
    client = connection(tmp_path, fault)
    session = NativeStrategicSession(prepared, tmp_path / "strategic", settings(), client)
    with client:
        artifact = complete(session)
    for result in artifact.results:
        rows = result.ranking.ranked_strategies
        assert [row.id for row in rows] == sorted(row.id for row in rows)
        expected = [7.5] * 4 if fault == "tied-scores" else [-1, -2, -3, -4]
        assert [row.score for row in rows] == expected


@pytest.mark.parametrize(
    "fault",
    [
        "wrong-cve",
        "wrong-candidate",
        "wrong-digest",
        "wrong-snapshot",
        "bad-score",
        "read-status",
        "read-snapshot",
        "read-assurance",
        "duplicate-decision",
        "tool-error",
        "disconnect",
        "timeout",
    ],
)
def test_remote_error_is_failure_not_abstention(prepared, tmp_path, fault):
    client = connection(tmp_path, fault)
    if fault == "timeout":
        client.profile = client.profile.model_copy(
            update={
                "connection": client.profile.connection.model_copy(update={"timeout_seconds": 1})
            }
        )
        client.client.settings = client.profile.connection
    session = NativeStrategicSession(prepared, tmp_path / "strategic", settings(), client)
    with client:
        with pytest.raises(MCPError):
            complete(session)
    assert session._failed
    assert not (session.output_dir / "native_strategic_ranking.json").exists()
    assert not (session.output_dir / "final_decision.json").exists()
    assert_child_stopped(tmp_path / "child.pid")
