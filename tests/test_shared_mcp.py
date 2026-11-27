"""Contratti nativi condivisi su stdio effettivo; server dichiaratamente simulato."""

import pytest
from test_mcp_stdio import assert_child_stopped, stdio_settings

from thesis_agents.mcp.client import MCPError
from thesis_agents.mcp.shared_client import SharedMCPProfile, SharedServicesClient
from thesis_agents.mcp.shared_contracts import (
    RankRemediationsRequest,
    ValidateCountermeasureRequest,
)


def rank_request():
    return RankRemediationsRequest(
        cve_id="CVE-2025-0160",
        candidates=[{"id": "S_PATCH", "name": "Patch"}],
        knowledge_snapshot_id="fixture-snapshot",
    )


def validation_request():
    return ValidateCountermeasureRequest(
        asset_iri="asset", countermeasure_iri="cm-conflict", ontology_id="fixture-tbox"
    )


def client(tmp_path, fault="none", events=None, timeout=5):
    settings = stdio_settings(tmp_path, kind="shared", fault=fault).model_copy(
        update={"timeout_seconds": timeout}
    )
    return SharedServicesClient(
        SharedMCPProfile(connection=settings),
        audit=(events.append if events is not None else None),
        stderr_path=tmp_path / "stderr.log",
    )


def test_native_four_tools_preserve_scores_semantic_rejection_and_readback(tmp_path):
    events = []
    with client(tmp_path, events=events) as connection:
        ranking = connection.rank_remediations(rank_request())
        assert ranking.ranked_strategies[0].score == 10
        assert ranking.slsa_assurance.verified is False
        rejection = connection.validate_countermeasure(validation_request())
        assert rejection.valid is False and rejection.status == "rejected"
        assert rejection.conflict_penalty == 2
        decision = connection.get_decision(ranking.decision_id)
        provenance = connection.get_provenance(ranking.decision_id)
        assert decision.ranked_strategies == ranking.ranked_strategies
        assert provenance.slsa_assurance == ranking.slsa_assurance
    assert [e["tool"] for e in events if e["event"] == "tool_call"] == [
        "rank_remediations",
        "validate_countermeasure",
        "get_decision",
        "get_provenance",
    ]
    assert all(e["status"] == "validated" for e in events if e["event"] == "tool_call")
    assert_child_stopped(tmp_path / "child.pid")


@pytest.mark.parametrize("fault", ["missing", "bad-schema", "wrong-server"])
def test_shared_discovery_and_server_identity_fail_closed(tmp_path, fault):
    with pytest.raises(MCPError):
        with client(tmp_path, fault):
            pytest.fail("Incompatible bridge accepted")
    assert_child_stopped(tmp_path / "child.pid")
