"""IRI/policy nei tool reali CAMEL/stdio; SaaS simulato, nessuna prova Tiny-ME live."""

import json

import pytest
import test_native_strategic as native_tests
from test_mcp_stdio import assert_child_stopped
from test_native_strategic import complete, connection, settings

from thesis_agents.canonical.preparation import bytes_digest
from thesis_agents.mcp.client import MCPError
from thesis_agents.mcp.operational_contracts import ACTION_REQUIREMENTS
from thesis_agents.strategic.session import NativeStrategicSession
from thesis_agents.strategic.validation_contracts import ValidationProfile
from thesis_agents.strategic.validation_session import NativeValidationSession

canonical_prepared = native_tests.prepared


@pytest.fixture
def ranked(canonical_prepared, tmp_path):
    client = connection(tmp_path)
    session = NativeStrategicSession(canonical_prepared, tmp_path / "ranked", settings(), client)
    with client:
        complete(session)
    (tmp_path / "child.pid").unlink()
    return session.output_dir


def profile_for(directory):
    ranking = json.loads((directory / "native_strategic_ranking.json").read_bytes())
    candidates = json.loads(
        (directory / "preparation/inputs/candidate_strategies.json").read_bytes()
    )
    mappings = [
        {
            "strategy_id": candidate["id"],
            "constraint": constraint,
            "required_capabilities": [f"approved_{candidate['id']}"],
        }
        for candidate in candidates["strategies"]
        for constraint in candidate["constraints"]
    ]
    capabilities = set(cap for caps in ACTION_REQUIREMENTS.values() for cap in caps)
    capabilities |= {
        cap for candidate in candidates["strategies"] for cap in candidate["prerequisites"]
    }
    capabilities |= {cap for m in mappings for cap in m["required_capabilities"]}
    return ValidationProfile(
        run_id=ranking["run_id"],
        asset_id=ranking["asset_id"],
        ranking_sha256=bytes_digest((directory / "native_strategic_ranking.json").read_bytes()),
        ontology_key="fixture-tbox",
        asset_iri="urn:test:asset",
        bindings=[
            {**binding, "countermeasure_iri": "urn:test:" + binding["ontology_individual"]}
            for result in ranking["results"]
            for binding in result["bindings"]
        ],
        available_capabilities=sorted(capabilities),
        prohibited_actions=[],
        constraint_mappings=mappings,
        policy_source="Synthetic operator policy; not telemetry",
    )


def validate_all(session):
    session.get_context()
    while operation := session.next_operation():
        arguments = dict(operation)
        getattr(session, arguments.pop("tool"))(**arguments)
    return session.assert_complete()


def test_complete_native_validation_preserves_context_iris_and_sources(ranked, tmp_path):
    client = connection(tmp_path)
    profile = profile_for(ranked)
    session = NativeValidationSession(ranked, tmp_path / "validated", profile, client)
    with client:
        artifact = validate_all(session)
        assert session.publish_native_validation() == artifact.model_dump(
            mode="json", by_alias=True
        )
    assert len(artifact.attempts) == 8
    ranking = json.loads((ranked / "native_strategic_ranking.json").read_bytes())
    assert [(a.cve_id, a.ontology_individual) for a in artifact.attempts] == [
        (r["cve_id"], row["id"])
        for r in ranking["results"]
        for row in r["ranking"]["rankedStrategies"]
    ]
    for attempt in artifact.attempts:
        context = attempt.request.operational_context
        assert attempt.response.status == attempt.response.effective_status == "accepted"
        assert attempt.response.operational.evaluator == "saas_operational_policy"
        assert attempt.response.reasoning.resource_iri == profile.asset_iri
        assert attempt.request.countermeasure_iri.endswith(attempt.ontology_individual)
        assert context.run_id == artifact.run_id and context.asset_id == artifact.asset_id
        assert context.constraints and context.constraint_mappings
    assert artifact.recommendation == artifact.shared_finalization == "pending"
    assert artifact.deployment_verified is False and artifact.action_execution == "not_performed"
    assert_child_stopped(tmp_path / "child.pid")


@pytest.mark.parametrize(
    "scenario,status",
    [
        ("missing", "requires_prerequisites"),
        ("prohibited", "rejected"),
        ("unmapped", "requires_review"),
    ],
)
def test_operational_verdict_cannot_be_overridden_by_native_acceptance(
    ranked, tmp_path, scenario, status
):
    profile = profile_for(ranked)
    if scenario == "missing":
        profile.available_capabilities = []
    if scenario == "prohibited":
        profile.prohibited_actions = list(ACTION_REQUIREMENTS)
    if scenario == "unmapped":
        profile.constraint_mappings = []
    client = connection(tmp_path)
    session = NativeValidationSession(ranked, tmp_path / "validated", profile, client)
    with client:
        artifact = validate_all(session)
    assert all(a.response.status == "accepted" and a.response.valid for a in artifact.attempts)
    assert {a.response.effective_status for a in artifact.attempts} == {status}


@pytest.mark.parametrize(
    "fault",
    [
        "operational-omitted",
        "operational-false-acceptance",
        "operational-digest",
        "wrong-iri",
        "wrong-ontology",
        "tool-error",
        "disconnect",
        "false-acceptance",
    ],
)
def test_inconsistent_backend_or_error_never_publishes_or_falls_back(ranked, tmp_path, fault):
    profile = profile_for(ranked)
    profile.available_capabilities = []
    client = connection(tmp_path, fault)
    session = NativeValidationSession(ranked, tmp_path / "validated", profile, client)
    with client:
        with pytest.raises(MCPError):
            validate_all(session)
        assert session._failed and session.next_operation() is None
        with pytest.raises(ValueError):
            session.publish_native_validation()
    assert not (session.output_dir / "native_strategic_validation.json").exists()
    assert list((session.output_dir / "attempts").rglob("*.request.json"))
    assert_child_stopped(tmp_path / "child.pid")
