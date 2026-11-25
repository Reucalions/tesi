"""Reviewed metadata boundaries; synthetic native scores are never experimental results."""

import importlib.util
from pathlib import Path

import pytest
from pydantic import ValidationError

from thesis_agents.canonical.contracts import (
    CandidateBinding,
    PreparationArtifact,
    PreparationRequest,
)
from thesis_agents.canonical.preparation import (
    PreparationSettings,
    bytes_digest,
    canonical_artifact,
    generator_request,
)
from thesis_agents.mcp.shared_client import SharedMCPProfile, SharedServicesClient
from thesis_agents.mcp.shared_contracts import RankRemediationsRequest, shared_contracts
from thesis_agents.mcp.taxonomy_contracts import REVIEWED, TaxonomyAnnotations

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "annotate_plack", ROOT / "examples/observed-plack/annotate_scenario.py"
)
ANNOTATE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ANNOTATE)


def mapping(action="upgrade"):
    return ANNOTATE.annotations(action).model_dump(mode="json")


@pytest.mark.parametrize(
    "action,identifier",
    [
        ("upgrade", "D3-SU"),
        ("configure_sid_generator", "D3-ACH"),
    ],
)
def test_reviewed_case_mapping_is_explicit_and_does_not_claim_attack_observation(
    action, identifier
):
    data = mapping(action)
    assert data["d3fend"]["technique_id"] == identifier
    assert data["d3fend"]["mapping_method"] == "operator-reviewed"
    assert data["effect"] == "annotation-only"
    assert data["attack_hypotheses"][0]["observed"] is False


@pytest.mark.parametrize(
    "field,value",
    [
        ("technique_id", "D3-CH"),
        ("technique_uri", "urn:unreviewed:SoftwareUpdate"),
        ("release", "v0.9.3"),
        ("source_sha256", "a" * 64),
        ("source_url", "https://example.test/not-mitre"),
        ("confidence", 0.99),
    ],
)
def test_unreviewed_or_conflicting_defensive_identity_is_rejected(field, value):
    data = mapping()
    data["d3fend"][field] = value
    with pytest.raises(ValidationError):
        TaxonomyAnnotations.model_validate(data)


@pytest.mark.parametrize(
    "field,value",
    [
        ("observed", True),
        ("relation", "observed-attack"),
        ("technique_id", "T1539"),
        ("version", "0"),
        ("catalog_release", "latest"),
        ("evidence_ids", ["otel:synthetic"]),
    ],
)
def test_hypotheses_cannot_be_promoted_to_observed_attacks(field, value):
    data = mapping()
    data["attack_hypotheses"][0][field] = value
    with pytest.raises(ValidationError):
        TaxonomyAnnotations.model_validate(data)


def request():
    return RankRemediationsRequest(
        cve_id="CVE-2025-40923",
        candidates=[
            {
                "id": "KG_REMEDY",
                "name": "KG_REMEDY",
                "description": "Reviewed test candidate",
                "d3fend_technique": mapping()["d3fend"]["technique_uri"],
                "taxonomy_annotations": mapping(),
            }
        ],
    )


def test_annotation_transport_requires_explicit_discovery_opt_in():
    old = shared_contracts(2)
    extended = shared_contracts(2, 1)
    assert old["validate_countermeasure"] == extended["validate_countermeasure"]
    assert old["rank_remediations"] != extended["rank_remediations"]
    assert (
        "taxonomy_annotations"
        not in old["rank_remediations"][0]["properties"]["candidates"]["items"]["properties"]
    )
    profile = SharedMCPProfile(connection={"command": "not-started", "expected_kind": "mock"})
    with pytest.raises(ValueError, match="taxonomy MCP schema"):
        SharedServicesClient(profile).rank_remediations(request())


def test_unannotated_binding_preserves_its_legacy_serialization():
    legacy = {
        "cve_id": "CVE-2025-40923",
        "strategy_id": "S_UPGRADE",
        "ontology_individual": "CVE-2025-40923_Containers_Cna_Solutions",
    }
    assert CandidateBinding.model_validate(legacy).model_dump() == legacy


def test_metadata_is_included_in_equivalent_rest_request_and_digest():
    native = request()
    rest = native.rest_payload()
    assert rest["candidates"][0]["taxonomyAnnotations"] == mapping()
    assert "taxonomy_annotations" not in rest["candidates"][0]
    changed = native.model_dump()
    changed["candidates"][0]["taxonomy_annotations"]["d3fend"]["rationale"] += " Reviewed."
    from thesis_agents.mcp.client import digest

    assert digest(rest) != digest(RankRemediationsRequest.model_validate(changed).rest_payload())


def test_candidate_must_match_its_annotation_and_cve():
    data = request().model_dump()
    data["candidates"][0]["d3fend_technique"] = "d3f:Other"
    with pytest.raises(ValidationError):
        RankRemediationsRequest.model_validate(data)
    data = request().model_dump()
    data["cve_id"] = "CVE-2021-44228"
    with pytest.raises(ValidationError):
        RankRemediationsRequest.model_validate(data)


def test_canonical_metadata_preserves_kg_identity_topology_and_upstream_request(tmp_path):
    """Synthetic graph; verifies the real canonical adapter, without native reasoning."""
    cve = "CVE-2025-40923"
    binding = {"cve_id": cve, "strategy_id": "S_LOCAL", "ontology_individual": "KG_REMEDY"}
    base = PreparationRequest.model_validate(
        {
            "run_id": "synthetic-metadata",
            "asset_id": "synthetic-asset",
            "input_digests": {
                n: "0" * 64
                for n in ("runtime_evidence", "vulnerability_report", "candidate_strategies")
            },
            "assessments": {
                "results": [
                    {
                        "asset": {"product": "synthetic", "version": "1"},
                        "matches": [
                            {
                                "confidence": "high",
                                "affected_entries": [
                                    {
                                        "cve_id": cve,
                                        "affected_iri": "AFFECTED",
                                        "vulnerability_status": "vulnerable",
                                        "version_rules": [
                                            {
                                                "evaluated": True,
                                                "matched_asset_version": True,
                                                "vulnerability_status": "vulnerable",
                                                "version_iri": "VERSION",
                                            }
                                        ],
                                    }
                                ],
                            }
                        ],
                    }
                ]
            },
            "bindings": [binding],
        }
    )
    annotated = base.model_dump(exclude_none=True)
    annotated["bindings"][0].update(description="Operator-reviewed", taxonomy_annotations=mapping())
    annotated = PreparationRequest.model_validate(annotated)
    settings = PreparationSettings(
        repository=tmp_path,
        python=tmp_path / "python",
        source_ontology=tmp_path / "source.owl",
        source_ontology_sha256="1" * 64,
        generator_manifest_sha256="2" * 64,
        knowledge_snapshot_id="urn:synthetic:metadata",
    )
    raw = {
        "graphs": {
            cve: {
                "nodes": [
                    {"id": cve, "type": "vulnerability"},
                    {"id": "KG_REMEDY", "type": "strategy"},
                ],
                "edges": [{"from": cve, "to": "KG_REMEDY"}],
            }
        },
        "observed_assets_owl": "synthetic-observed",
        "aln_ontology": "synthetic-aln",
        "source_ontology_sha256": "1" * 64,
        "generator_manifest_sha256": "2" * 64,
    }
    plain, _ = canonical_artifact(base, settings, raw)
    enriched, _ = canonical_artifact(annotated, settings, raw)
    assert generator_request(annotated) == generator_request(base)
    before, after = (a.graphs[0].ranking_request for a in (plain, enriched))
    assert before.graph == after.graph
    assert enriched.aln_ontology_sha256 == plain.aln_ontology_sha256
    assert enriched.request_sha256 != plain.request_sha256
    assert after.candidates[0].id == "KG_REMEDY"
    assert after.candidates[0].taxonomy_annotations == annotated.bindings[0].taxonomy_annotations
    tampered = enriched.model_dump()
    tampered["graphs"][0]["ranking_request"]["candidates"][0]["taxonomy_annotations"] = None
    with pytest.raises(ValidationError, match="reviewed binding"):
        PreparationArtifact.model_validate(tampered)


def test_official_pinned_ontology_confirms_every_embedded_profile():
    path = ROOT / "output/plack-taxonomy-20261121/sources/d3fend.ttl"
    if not path.exists():
        pytest.skip("Official source capture is an external audit artifact")
    from rdflib import OWL, RDFS, Graph, Namespace, URIRef

    assert bytes_digest(path.read_bytes()) == REVIEWED["d3fend"]["source_sha256"]
    graph = Graph().parse(path, format="turtle")
    namespace = Namespace("http://d3fend.mitre.org/ontologies/d3fend.owl#")
    assert str(graph.value(URIRef(str(namespace)[:-1]), OWL.versionInfo)) == "1.6.0"
    for profile in REVIEWED["d3fend"]["techniques"].values():
        uri = URIRef(profile["technique_uri"])
        assert str(graph.value(uri, namespace["d3fend-id"])) == profile["technique_id"]
        assert str(graph.value(uri, RDFS.label)) == profile["name"]
