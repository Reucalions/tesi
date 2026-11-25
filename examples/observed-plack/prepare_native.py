"""Prepare two operator-driven native checkpoints from the frozen Plack source bundle."""

import argparse
import hashlib
import json
from pathlib import Path

from thesis_agents.canonical.case_candidates import CaseCandidates
from thesis_agents.canonical.contracts import PreparationRequest
from thesis_agents.canonical.preparation import PreparationSettings
from thesis_agents.canonical.session import PreparationSession


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(bundle, repository, python, source_ontology, output, tenant):
    bundle = bundle.resolve()
    manifest = json.loads((bundle / "manifest.json").read_bytes())
    if manifest["contract"] != "plack-context-bindings-v3" or tenant not in manifest["tenants"]:
        raise ValueError("Expected the taxonomy-annotated Plack bundle and a configured tenant")
    for name, expected in manifest["files"].items():
        p = (bundle / name).resolve()
        if not p.is_relative_to(bundle) or sha(p) != expected:
            raise ValueError("Source bundle path or digest mismatch")
    catalog = json.loads((bundle / "candidate-catalog.json").read_bytes())
    candidates = CaseCandidates.model_validate(
        {
            "contract": "operator-case-candidates-v1",
            "producer": "OperatorCaseCatalog",
            "catalog_sha256": sha(bundle / "candidate-catalog.json"),
            "inference": "not_performed",
            "numeric_ranking_weights": "not-assigned",
            "strategies": [
                {
                    **{
                        k: row[k]
                        for k in (
                            "id",
                            "action",
                            "description",
                            "addressed_vulnerabilities",
                            "prerequisites",
                            "constraints",
                        )
                    },
                    "rationale": row["taxonomy_annotations"]["d3fend"]["rationale"],
                }
                for row in catalog["candidates"]
            ],
        }
    )
    source = bundle / f"sources/source-sessions/{tenant}"
    assessment = json.loads((source / "cti_assessment.json").read_bytes())["assessment"]
    rows = []
    for result in assessment["results"]:
        matches = []
        for match in result["matches"]:
            entries = [
                {
                    **{k: entry[k] for k in ("cve_id", "affected_iri", "vulnerability_status")},
                    "version_rules": [
                        {
                            k: rule[k]
                            for k in (
                                "evaluated",
                                "matched_asset_version",
                                "vulnerability_status",
                                "version_iri",
                            )
                        }
                        for rule in entry["version_rules"]
                        if rule["evaluated"]
                        and rule["matched_asset_version"]
                        and rule["vulnerability_status"] == "vulnerable"
                    ],
                }
                for entry in match["affected_entries"]
                if entry["vulnerability_status"] == "vulnerable"
            ]
            if entries:
                matches.append({"confidence": match["confidence"], "affected_entries": entries})
        if matches:
            rows.append({"asset": result["asset"], "matches": matches})
    raw_inputs = {
        "runtime_evidence": (bundle / tenant / "runtime-evidence.json").read_bytes(),
        "vulnerability_report": (source / "vulnerability_report.json").read_bytes(),
        "candidate_strategies": (candidates.model_dump_json(indent=2) + "\n").encode(),
    }
    runtime = json.loads(raw_inputs["runtime_evidence"])
    output.mkdir(parents=True, exist_ok=False)
    inputs = output / "source-inputs"
    inputs.mkdir()
    for name, raw in raw_inputs.items():
        (inputs / f"{name}.json").write_bytes(raw)
    request = PreparationRequest.model_validate(
        {
            "run_id": "plack-native-" + tenant,
            "asset_id": runtime["service_name"],
            "candidate_origin": "operator-case-catalog",
            "input_digests": {
                name: hashlib.sha256(raw).hexdigest() for name, raw in raw_inputs.items()
            },
            "assessments": {"results": rows},
            "bindings": json.loads((bundle / "canonical-bindings.json").read_bytes()),
        }
    )
    settings = PreparationSettings(
        repository=repository.resolve(),
        python=python.absolute(),
        source_ontology=source_ontology.resolve(),
        source_ontology_sha256="0ffa87d0ff610cd7860dc3cae4bd84e65ab223569ba19ef2f4240fba6da59350",
        generator_manifest_sha256=sha(
            repository / "app/semantic_preparation/installation-manifest.json"
        ),
        knowledge_snapshot_id=manifest["shared_snapshot_id"],
        ranking_ontology_version="/usr/src/app/plack-bundle/ranking-ontology.owl",
        timeout_seconds=1800,
    )
    session = PreparationSession(inputs, output / "preparation", request, settings)
    session.prepare_argumentation()
    prepared = session.assert_complete()
    if prepared.aln_ontology_sha256 != sha(bundle / "ranking-ontology.owl"):
        raise ValueError("Fresh source projection differs from the frozen ranking ontology")
    return prepared


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bundle", "repository", "python", "source-ontology", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--tenant", choices=("tenant-a", "tenant-b"), required=True)
    args = parser.parse_args()
    result = prepare(**vars(args))
    print(
        json.dumps(
            {
                "run_id": result.run_id,
                "origin": result.assessment_origin,
                "aln_sha256": result.aln_ontology_sha256,
            }
        )
    )
