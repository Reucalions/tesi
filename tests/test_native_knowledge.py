"""Fail-closed knowledge publication receipts and explicit operator origin."""

import hashlib

import pytest
from pydantic import ValidationError

from thesis_agents.canonical.case_candidates import CaseCandidates
from thesis_agents.mcp.knowledge_client import OntologyPublication


def publication(**update):
    content = "Ontology(<urn:test>)"
    return (
        dict(
            contract="ontology-publication-v1",
            ontology_key="test",
            sha256="sha256:" + hashlib.sha256(content.encode()).hexdigest(),
            size_bytes=len(content.encode()),
            content=content,
            role="ranking",
            disposition="created",
            commit=dict(transaction_id="tx", block_number="10", validation_code=0, successful=True),
        )
        | update
    )


def test_publication_validates_bytes_and_explicit_commit():
    assert OntologyPublication.model_validate(publication()).commit.transaction_id == "tx"
    assert OntologyPublication.model_validate(
        publication(disposition="already-present", commit=None)
    )


@pytest.mark.parametrize(
    "change",
    [
        {"commit": None},
        {"content": "different"},
        {"size_bytes": 0},
        {"sha256": "sha256:" + "0" * 64},
        {"disposition": "already-present"},
        {"commit": dict(transaction_id="tx", block_number="10", validation_code=0, successful=1)},
    ],
)
def test_publication_rejects_unverified_or_inconsistent_receipts(change):
    with pytest.raises(ValidationError):
        OntologyPublication.model_validate(publication(**change))


def case():
    return dict(
        contract="operator-case-candidates-v1",
        producer="OperatorCaseCatalog",
        catalog_sha256="0" * 64,
        inference="not_performed",
        numeric_ranking_weights="not-assigned",
        strategies=[
            dict(
                id=identity,
                action=action,
                description="Case remedy",
                addressed_vulnerabilities=["CVE-2025-40923"],
                prerequisites=[],
                constraints=[],
                rationale="Operator-reviewed catalog",
            )
            for identity, action in [
                ("S_PLACK_UPGRADE", "upgrade"),
                ("S_PLACK_SECURE_SID", "configure_sid_generator"),
            ]
        ],
    )


def test_operator_case_does_not_require_or_accept_invented_scores():
    assert CaseCandidates.model_validate(case()).inference == "not_performed"
    changed = case()
    changed["strategies"][0]["security_benefit"] = 1
    with pytest.raises(ValidationError):
        CaseCandidates.model_validate(changed)


@pytest.mark.parametrize(
    "field,value",
    [
        ("producer", "CountermeasureAgent"),
        ("inference", "performed"),
        ("numeric_ranking_weights", "assigned"),
    ],
)
def test_operator_case_cannot_claim_model_inference(field, value):
    with pytest.raises(ValidationError):
        CaseCandidates.model_validate(case() | {field: value})
