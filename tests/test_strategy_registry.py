"""Registry contracts and consumer binding; these tests do not attest deployment."""

import copy
import hashlib
import json
import sys
from pathlib import Path

import pytest

from thesis_agents.canonical.camel_catalog import CaseCatalogSettings
from thesis_agents.canonical.registry_candidates import (
    CamelRegistryCaseCandidates,
    RegistryCaseCandidates,
)
from thesis_agents.canonical.registry_catalog import materialize_registry_catalog
from thesis_agents.execution_profiles import PreparationScope, ValidationScope
from thesis_agents.mcp.shared_client import SharedMCPProfile
from thesis_agents.mcp.shared_contracts import WireModel
from thesis_agents.mcp.strategy_registry import (
    StrategyVersion,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures/strategy_registry"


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
