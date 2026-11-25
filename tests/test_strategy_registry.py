"""Registry contracts and consumer binding; these tests do not attest deployment."""

import copy
import hashlib
import json
import sys
from pathlib import Path

import pytest

from thesis_agents.canonical.camel_catalog import CaseCatalogSettings
from thesis_agents.canonical.contracts import PreparationArtifact
from thesis_agents.canonical.registry_candidates import (
    CamelRegistryCaseCandidates,
    RegistryCaseCandidates,
)
from thesis_agents.canonical.registry_catalog import materialize_registry_catalog
from thesis_agents.execution_profiles import PreparationScope, ValidationScope
from thesis_agents.mcp.client import MCPError
from thesis_agents.mcp.finalization_contracts import FinalizationDocument
from thesis_agents.mcp.shared_client import SharedMCPProfile
from thesis_agents.mcp.shared_contracts import WireModel
from thesis_agents.mcp.strategy_registry import (
    StrategyRegistryClient,
    StrategyResponse,
    StrategyVersion,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures/strategy_registry"


def test_prepared_artifact_preserves_registry_origin():
    payload = json.loads((FIXTURES / "prepared.json").read_bytes())
    payload["assessment_origin"] = "tool_findings_with_shared_strategy_registry"
    artifact = PreparationArtifact.model_validate(payload)
    assert artifact.assessment_origin == "tool_findings_with_shared_strategy_registry"


@pytest.fixture
def source():
    return json.loads((FIXTURES / "source.json").read_bytes())


@pytest.fixture
def versions(source):
    document = json.loads(source["record"]["document_json"])
    result = []
    for row in document["recommendation"]["candidates"]:
        request = row["validation"]["request"]
        context = request["operational_context"]
        content = json.dumps(
            dict(
                action=context["action"],
                prerequisites=context["prerequisites"],
                constraints=context["constraints"],
                countermeasure_iri=request["countermeasure_iri"],
                ontology_individual=row["ranking"]["id"],
                taxonomy_annotations=row["ranking"]["taxonomyAnnotations"],
            )
        )
        record = dict(
            contract="shared-strategy-version-v1",
            owner_msp="Org1MSP",
            cve_id="CVE-2025-40923",
            strategy_id=row["validation"]["strategy_id"],
            version="1.0.0",
            visibility="consortium",
            qualification="selected-validated"
            if row["disposition"] == "selected"
            else "validated-alternative",
            content_json=content,
            content_sha256="sha256:" + hashlib.sha256(content.encode()).hexdigest(),
            source_finalization_id=source["record"]["finalization_id"],
            source_document_sha256=source["record"]["document_sha256"],
            transaction_id="fixture-publication-" + row["validation"]["strategy_id"],
        )
        result.append(
            dict(
                contract="shared-strategy-response-v1",
                record=record,
                commit=dict(
                    transaction_id=record["transaction_id"],
                    block_number="1",
                    validation_code=0,
                    successful=True,
                ),
                ledger_readback_verified=True,
                action_execution="not_performed",
            )
        )
    return result


class RegistryProfileFixture(WireModel):
    candidate_catalog: CaseCatalogSettings
    preparation_scope: PreparationScope
    validation: ValidationScope
    shared: SharedMCPProfile


@pytest.fixture
def profile(tmp_path):
    path = tmp_path / "case-catalog.json"
    path.write_bytes((FIXTURES / "catalog.json").read_bytes())
    scope = json.loads((FIXTURES / "consumer-scope.json").read_bytes())
    return RegistryProfileFixture.model_validate(
        {
            **scope,
            "candidate_catalog": {
                "path": path,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            },
            "shared": {
                "version": 1,
                "contract": "shared-saas-v1",
                "server_name": "mcp-semantic-cti-saas",
                "connection": {
                    "transport": "mcp-stdio",
                    "command": sys.executable,
                    "args": [],
                    "expected_kind": "real",
                },
            },
        }
    )


def test_materialization_preserves_consumer_policy_and_binds_remote_templates(
    tmp_path, profile, versions
):
    before = profile.model_dump(mode="json")
    settings = materialize_registry_catalog(
        profile.candidate_catalog, versions, profile, tmp_path / "registry.json"
    )
    assert profile.model_dump(mode="json") == before
    assert profile.validation.prohibited_actions == ["upgrade"]
    candidates = settings.load_candidates()
    artifact = RegistryCaseCandidates(
        contract="registry-case-candidates-v1",
        producer="StrategyRegistryTool",
        catalog_sha256=settings.sha256,
        strategies=candidates,
        inference="not_performed",
        numeric_ranking_weights="not-assigned",
        registry_versions=[StrategyVersion.model_validate(r["record"]) for r in versions],
    )
    assert {v.owner_msp for v in artifact.registry_versions} == {"Org1MSP"}
    assert artifact.registry_versions[1].qualification == "validated-alternative"
    assert all(v.transaction_id.startswith("fixture-") for v in artifact.registry_versions)
    assert "available_capabilities" not in artifact.registry_versions[0].content_json
    camel = CamelRegistryCaseCandidates.model_validate(
        {
            **artifact.model_dump(mode="json"),
            "contract": "camel-registry-case-candidates-v1",
            "producer": "CountermeasureAgent",
            "inference": "camel",
            "reviews": [
                {"strategy_id": c.id, "rationale": "Review of retrieved requirements"}
                for c in candidates
            ],
        }
    )
    assert camel.registry_versions == artifact.registry_versions


@pytest.mark.parametrize("change", ["missing", "duplicate", "binding", "iri", "taxonomy"])
def test_reuse_rejects_missing_or_different_scope(tmp_path, profile, versions, change):
    rows = copy.deepcopy(versions)
    if change == "missing":
        rows.pop()
    elif change == "duplicate":
        rows[1] = rows[0]
    else:
        content = json.loads(rows[0]["record"]["content_json"])
        if change == "binding":
            content["ontology_individual"] = "OTHER"
        elif change == "iri":
            content["countermeasure_iri"] = "urn:other"
        else:
            content["taxonomy_annotations"] = None
        raw = json.dumps(content)
        rows[0]["record"].update(
            content_json=raw, content_sha256="sha256:" + hashlib.sha256(raw.encode()).hexdigest()
        )
    with pytest.raises(ValueError):
        materialize_registry_catalog(
            profile.candidate_catalog, rows, profile, tmp_path / "bad.json"
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("content_json", "{}"),
        ("qualification", "applied"),
        ("version", "latest"),
        ("visibility", "private"),
    ],
)
def test_record_rejects_corrupt_or_ambiguous_version(versions, field, value):
    row = copy.deepcopy(versions[0]["record"])
    row[field] = value
    with pytest.raises(ValueError):
        StrategyVersion.model_validate(row)


def test_receipt_must_match_publication(versions):
    row = copy.deepcopy(versions[0])
    row["commit"]["transaction_id"] = "foreign"
    with pytest.raises(ValueError, match="commit differs"):
        StrategyResponse.model_validate(row)


def test_client_has_no_publication_authority_by_default(profile):
    client = StrategyRegistryClient(profile.shared)
    assert "publish_strategy_version" not in client.client.contracts
    with pytest.raises(MCPError, match="disabled"):
        client.publish_strategy_version("decision", "finalization", "strategy", "1.0.0")


def test_client_checks_exact_identity_and_envelope(profile, versions):
    client = StrategyRegistryClient(profile.shared)
    client.client.call_tool = lambda name, args, parse: parse(
        {"ok": True, "action": name, "payload": versions[0]}
    )
    result = client.get_strategy_version("Org1MSP", "CVE-2025-40923", "S_PLACK_UPGRADE", "1.0.0")
    assert result == versions[0]
    with pytest.raises(ValueError, match="identity differs"):
        client.get_strategy_version("Org2MSP", "CVE-2025-40923", "S_PLACK_UPGRADE", "1.0.0")


@pytest.mark.parametrize("corruption", ["cve", "duplicate", "order", "bookmark"])
def test_search_rejects_cross_scope_duplicates_and_bad_continuation(profile, versions, corruption):
    records = sorted([r["record"] for r in versions], key=lambda r: r["strategy_id"])
    payload = dict(contract="shared-strategy-search-v1", items=records, next_bookmark="")
    if corruption == "cve":
        records[0]["cve_id"] = "CVE-2020-0001"
    elif corruption == "duplicate":
        payload["items"] = [records[0], records[0]]
    elif corruption == "order":
        payload["items"] = list(reversed(records))
    else:
        payload["next_bookmark"] = "strategy:CVE-2025-40923:foreign"
    client = StrategyRegistryClient(profile.shared)
    client.client.call_tool = lambda name, args, parse: parse(
        {"ok": True, "action": name, "payload": payload}
    )
    with pytest.raises(ValueError, match="page scope"):
        client.search_strategy_versions("CVE-2025-40923", 2, "")


def test_finalization_binds_all_reused_versions(source, versions):
    doc = json.loads(source["record"]["document_json"])
    refs = [StrategyVersion.model_validate(r["record"]).reference for r in versions]
    doc["registry_sources"] = [r.model_dump() for r in refs]
    parsed = FinalizationDocument.model_validate(doc)
    assert parsed.registry_sources == refs
    doc["registry_sources"].pop()
    with pytest.raises(ValueError, match="cover"):
        FinalizationDocument.model_validate(doc)
