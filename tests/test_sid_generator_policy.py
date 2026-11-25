"""Versioned action contracts; test capabilities are declared, never observed."""

import copy

import pytest

from thesis_agents.mcp.client import digest
from thesis_agents.mcp.operational_contracts import (
    ACTION_REQUIREMENTS,
    ACTION_REQUIREMENTS_V2,
    POLICY_DIGEST,
    POLICY_ID,
    POLICY_V2_DIGEST,
    POLICY_V2_ID,
    OperationalAssessment,
    OperationalContext,
    verify_operational_assessment,
)
from thesis_agents.mcp.shared_client import SharedMCPProfile, SharedServicesClient
from thesis_agents.mcp.shared_contracts import ValidateCountermeasureRequest, shared_contracts
from thesis_agents.schemas import CountermeasureCandidate
from thesis_agents.schemas.countermeasure import SID_GENERATOR_REQUIREMENTS
from thesis_agents.strategic.validation_contracts import ValidationProfile

ACTION = "configure_sid_generator"


def context(**update):
    return OperationalContext.model_validate(
        {
            "run_id": "plack-test",
            "asset_id": "declared-target",
            "cve_id": "CVE-2025-40923",
            "strategy_id": "S_SECURE_SID",
            "ranking_decision_id": "test-decision",
            "ontology_individual": "CVE-2025-40923_Containers_Cna_Workarounds",
            "action": ACTION,
            "prerequisites": [],
            "constraints": [],
            "available_capabilities": [],
            "prohibited_actions": [],
            "constraint_mappings": [],
            "evidence_digest": "sha256:" + "a" * 64,
            "candidates_digest": "sha256:" + "b" * 64,
            "policy_source": "declared test policy",
            "policy_id": POLICY_V2_ID,
            "policy_digest": POLICY_V2_DIGEST,
            **update,
        }
    )


def assessment(c, *, status, missing=(), prohibited=False, unassessed=()):
    return OperationalAssessment(
        context_digest="sha256:" + digest(c.model_dump(mode="json")),
        policy_id=c.policy_id,
        policy_digest=c.policy_digest,
        status=status,
        required_capabilities=sorted(SID_GENERATOR_REQUIREMENTS),
        missing_capabilities=sorted(missing),
        prohibited_action=prohibited,
        unassessed_constraints=list(unassessed),
    )


def test_workaround_is_an_explicit_candidate_action():
    c = CountermeasureCandidate(
        id="S_SECURE_SID",
        action=ACTION,
        description="Use a verified system-entropy generator",
        addressed_vulnerabilities=["CVE-2025-40923"],
        security_benefit=0.5,
        operational_impact=0.5,
        prerequisites=[],
        constraints=[],
        rationale="Official workaround",
    )
    assert c.action == ACTION


def test_legacy_semantic_wire_does_not_advertise_the_new_action():
    from thesis_agents.mcp.v1_domain import CountermeasureCandidate as LegacyCandidate

    assert ACTION not in LegacyCandidate.model_json_schema()["properties"]["action"]["enum"]
    assert ACTION in CountermeasureCandidate.model_json_schema()["properties"]["action"]["enum"]


def test_old_policy_and_discovery_are_unchanged_by_default():
    assert POLICY_DIGEST == (
        "sha256:230d299b1f7732d6cf76aeceb14659482f5c32873aecd8e4d32262713dc5c423"
    )
    assert ACTION not in ACTION_REQUIREMENTS
    assert set(ACTION_REQUIREMENTS_V2) == set(ACTION_REQUIREMENTS) | {ACTION}
    assert ACTION_REQUIREMENTS_V2[ACTION] == list(SID_GENERATOR_REQUIREMENTS)
    assert POLICY_V2_DIGEST != POLICY_DIGEST
    legacy = shared_contracts()["validate_countermeasure"][0]
    expanded = shared_contracts(2)["validate_countermeasure"][0]
    assert ACTION not in legacy["properties"]["operational_context"]["properties"]["action"]["enum"]
    assert ACTION in expanded["properties"]["operational_context"]["properties"]["action"]["enum"]
    assert shared_contracts(1) == shared_contracts()


@pytest.mark.parametrize(
    "update",
    [
        {"policy_id": POLICY_ID, "policy_digest": POLICY_DIGEST},
        {"policy_digest": POLICY_DIGEST},
        {"policy_id": "operational-action-policy-v99"},
        {"policy_id": "__proto__"},
        {"action": "unknown"},
        {"prohibited_actions": [ACTION, ACTION]},
    ],
)
def test_unknown_policy_action_or_mismatched_digest_is_rejected(update):
    with pytest.raises(ValueError):
        context(**update)


def test_v1_cannot_prohibit_an_action_outside_its_vocabulary():
    with pytest.raises(ValueError):
        context(
            action="upgrade",
            policy_id=POLICY_ID,
            policy_digest=POLICY_DIGEST,
            prohibited_actions=[ACTION],
        )


@pytest.mark.parametrize("missing", [(), *[(cap,) for cap in SID_GENERATOR_REQUIREMENTS]])
def test_verifies_saas_acceptance_and_every_independent_missing_capability(missing):
    c = context(
        available_capabilities=[cap for cap in SID_GENERATOR_REQUIREMENTS if cap not in missing]
    )
    result = assessment(
        c, status="requires_prerequisites" if missing else "accepted", missing=missing
    )
    verify_operational_assessment(c, result)
    if missing:
        tampered = result.model_copy(update={"status": "accepted", "missing_capabilities": []})
        with pytest.raises(ValueError):
            verify_operational_assessment(c, tampered)


def test_prohibition_and_unmapped_constraints_cannot_be_hidden_by_saas():
    c = context(
        available_capabilities=list(SID_GENERATOR_REQUIREMENTS), prohibited_actions=[ACTION]
    )
    verify_operational_assessment(c, assessment(c, status="rejected", prohibited=True))
    with pytest.raises(ValueError):
        verify_operational_assessment(c, assessment(c, status="accepted"))
    c = context(
        available_capabilities=list(SID_GENERATOR_REQUIREMENTS), constraints=["Restart approval"]
    )
    verify_operational_assessment(
        c, assessment(c, status="requires_review", unassessed=c.constraints)
    )


def test_v2_allows_all_five_prohibitions_and_rejects_response_policy_substitution():
    c = context(prohibited_actions=list(ACTION_REQUIREMENTS_V2))
    result = assessment(c, status="rejected", missing=SID_GENERATOR_REQUIREMENTS, prohibited=True)
    verify_operational_assessment(c, result)
    with pytest.raises(ValueError):
        verify_operational_assessment(c, result.model_copy(update={"policy_id": POLICY_ID}))


def profile(**update):
    return ValidationProfile.model_validate(
        {
            "run_id": "plack-test",
            "asset_id": "declared-target",
            "ranking_sha256": "a" * 64,
            "ontology_key": "declared-test-ontology",
            "asset_iri": "urn:test:asset",
            "bindings": [
                {
                    "cve_id": "CVE-2025-40923",
                    "strategy_id": "S_SECURE_SID",
                    "ontology_individual": "CVE-2025-40923_Containers_Cna_Workarounds",
                    "countermeasure_iri": "urn:test:sid",
                }
            ],
            "available_capabilities": [],
            "prohibited_actions": [],
            "constraint_mappings": [],
            "policy_source": "declared test policy",
            **update,
        }
    )


def test_profile_requires_explicit_matching_v2_and_retains_legacy_serialization():
    old = profile().model_dump()
    assert "policy_id" not in old and "policy_digest" not in old
    new = profile(
        policy_id=POLICY_V2_ID,
        policy_digest=POLICY_V2_DIGEST,
        prohibited_actions=list(ACTION_REQUIREMENTS_V2),
    )
    assert new.model_dump()["policy_id"] == POLICY_V2_ID
    assert new.model_dump()["policy_digest"] == POLICY_V2_DIGEST
    for update in [{"policy_id": POLICY_V2_ID}, {"policy_digest": POLICY_V2_DIGEST}]:
        with pytest.raises(ValueError):
            profile(**update)


def test_client_requires_explicit_v2_discovery_before_sending_the_new_context(tmp_path):
    from thesis_agents.mcp.settings import MCPStdioSettings

    settings = MCPStdioSettings(command="unused-test-command", args=[], expected_kind="real")
    legacy = SharedMCPProfile(connection=settings)
    assert "operational_schema_version" not in legacy.model_dump()
    request = ValidateCountermeasureRequest(
        asset_iri="urn:test:asset",
        countermeasure_iri="urn:test:sid",
        ontology_id="test-ontology",
        operational_context=context(),
    )
    client = SharedServicesClient(legacy, stderr_path=tmp_path / "never-started.log")
    with pytest.raises(ValueError, match="requires MCP schema version 2"):
        client.validate_countermeasure(request)
    assert not (tmp_path / "never-started.log").exists()
    expanded = SharedMCPProfile.model_validate(
        legacy.model_dump() | {"operational_schema_version": 2}
    )
    assert expanded.operational_schema_version == 2


def test_new_mock_action_keeps_the_same_mandatory_capabilities():
    from thesis_agents.tools.semantic_mock import REQUIRED_CAPABILITIES

    assert REQUIRED_CAPABILITIES[ACTION] == set(SID_GENERATOR_REQUIREMENTS)
    original = copy.deepcopy(shared_contracts())
    shared_contracts(2)
    assert shared_contracts() == original
