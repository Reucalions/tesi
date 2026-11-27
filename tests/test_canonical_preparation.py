"""Checkpoint completo su processo esterno, CAMEL programmato e topologia dichiarata."""

import copy
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
from canonical_fixture import make_case

from thesis_agents.canonical.contracts import PreparationRequest
from thesis_agents.canonical.session import PreparationSession

DEFAULT_REPO = Path("/Users/reucalion/Desktop/agent-based-cti-argumentation-pipeline")


@pytest.fixture
def canonical_case(tmp_path):
    source = (
        Path(os.environ.get("CANONICAL_GENERATOR_ROOT", DEFAULT_REPO)) / "app/semantic_preparation"
    )
    if not source.is_dir():
        pytest.skip("Install the pinned generator on external costa-thesis for process integration")
    repository = tmp_path / "repository"
    target = repository / "app/semantic_preparation"
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__"))
    subprocess.run(
        ["git", "init", "-b", "costa-thesis", str(repository)], check=True, capture_output=True
    )
    return make_case(tmp_path / "case", repository)


def test_external_generator_checkpoint_preserves_scope_and_native_ids(canonical_case, tmp_path):
    source, request, settings = canonical_case
    before = {p.name: p.read_bytes() for p in source.glob("*.json")}
    session = PreparationSession(source, tmp_path / "prepared", request, settings)
    result = session.prepare_argumentation()
    artifact = session.assert_complete()
    assert artifact.backend_weights == "not_computed" and artifact.deployment_verified is False
    graph = artifact.graphs[0]
    assert graph.topology == "bottalico-directed-ring-v1"
    assert len(graph.ranking_request.graph.nodes) == 5
    assert len(graph.ranking_request.graph.edges) == 8
    assert {n.id for n in graph.ranking_request.graph.nodes if n.type == "strategy"} == {
        b.ontology_individual for b in request.bindings
    }
    assert {b.strategy_id for b in request.bindings} != {
        b.ontology_individual for b in request.bindings
    }
    assert {edge.origin for edge in graph.edge_sources} == {
        "kg_remediation",
        "generator_comparison_ring",
    }
    assert all(edge.polarity == "deferred_to_shared_reasoner" for edge in graph.edge_sources)
    assert session.prepare_argumentation() == result
    assert len((session.output_dir / "preparation_events.jsonl").read_text().splitlines()) == 1
    assert before == {p.name: p.read_bytes() for p in source.glob("*.json")}
    assert not (session.output_dir / "ranking.json").exists()
    exported = session.output_dir / "ranking-requests" / f"{graph.cve_id}.json"
    assert json.loads(exported.read_text()) == graph.ranking_request.wire_payload()


@pytest.mark.parametrize(
    "file", ["aln_ontology.owl", "observed_assets.owl", "canonical_preparation.json"]
)
def test_published_artifact_mutation_is_detected(canonical_case, tmp_path, file):
    source, request, settings = canonical_case
    session = PreparationSession(source, tmp_path / "prepared", request, settings)
    session.prepare_argumentation()
    path = session.output_dir / file
    path.write_text(
        path.read_text().replace(
            '"backend_weights": "not_computed"', '"backend_weights": "invented"'
        )
        if file.endswith(".json")
        else "changed"
    )
    with pytest.raises(ValueError):
        session.assert_complete()


def test_multiple_cves_remain_separate_native_requests(canonical_case, tmp_path):
    source, request, settings = canonical_case
    old, new = "CVE-2021-44228", "CVE-2021-99999"
    report_path = source / "vulnerability_report.json"
    report = json.loads(report_path.read_text())
    extra = copy.deepcopy(report["vulnerabilities"][0])
    extra["cve_id"] = new
    report["vulnerabilities"].append(extra)
    report_path.write_text(json.dumps(report))
    candidate_path = source / "candidate_strategies.json"
    candidates = json.loads(candidate_path.read_text())
    for candidate in candidates["strategies"]:
        candidate["addressed_vulnerabilities"].append(new)
    candidate_path.write_text(json.dumps(candidates))
    payload = request.model_dump(mode="json")
    entry = payload["assessments"]["results"][0]["matches"][0]["affected_entries"][0]
    duplicate = json.loads(json.dumps(entry).replace(old, new))
    payload["assessments"]["results"][0]["matches"][0]["affected_entries"].append(duplicate)
    payload["bindings"] += json.loads(json.dumps(payload["bindings"]).replace(old, new))
    for name in ("vulnerability_report", "candidate_strategies"):
        payload["input_digests"][name] = hashlib.sha256(
            (source / f"{name}.json").read_bytes()
        ).hexdigest()
    lines = settings.source_ontology.read_text().splitlines()
    body = [line for line in lines if not line.startswith(("Prefix", "Ontology")) and line != ")"]
    settings.source_ontology.write_text(
        "\n".join(lines[:-1] + [line.replace(old, new) for line in body] + [")"]) + "\n"
    )
    settings.source_ontology_sha256 = hashlib.sha256(
        settings.source_ontology.read_bytes()
    ).hexdigest()
    session = PreparationSession(
        source, tmp_path / "prepared", PreparationRequest.model_validate(payload), settings
    )
    session.prepare_argumentation()
    assert [g.cve_id for g in session.assert_complete().graphs] == [old, new]


def test_timeout_kills_generator_and_preserves_failure(canonical_case, tmp_path):
    source, request, settings = canonical_case
    package = settings.repository / "app/semantic_preparation"
    pid_path = tmp_path / "generator.pid"
    runner = package / "runner.py"
    runner.write_text(
        "import os,time\nfrom pathlib import Path\n"
        + f"Path({str(pid_path)!r}).write_text(str(os.getpid()))\ntime.sleep(20)\n"
    )
    manifest_path = package / "installation-manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["files"]["runner.py"] = hashlib.sha256(runner.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest))
    settings.generator_manifest_sha256 = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    settings.timeout_seconds = 0.3
    session = PreparationSession(source, tmp_path / "prepared", request, settings)
    with pytest.raises(RuntimeError, match="timed out"):
        session.prepare_argumentation()
    with pytest.raises(ProcessLookupError):
        os.kill(int(pid_path.read_text()), 0)
    assert not (session.output_dir / "canonical_preparation.json").exists()
