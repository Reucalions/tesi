"""Guarded finalization uses original checkpoints; backend here is explicitly synthetic."""

import json

import pytest
import test_native_selection as selection_tests
from support.finalization_fixture import response_for

from thesis_agents.mcp.client import MCPError
from thesis_agents.mcp.finalization_contracts import FinalizationResponse
from thesis_agents.mcp.shared_client import SharedMCPProfile
from thesis_agents.strategic.finalization_session import NativeFinalizationSession
from thesis_agents.strategic.selection_session import NativeSelectionSession

canonical_prepared = selection_tests.canonical_prepared
ranked = selection_tests.ranked


class BackendFixture:
    finalization_enabled = True

    def __init__(self, selection, checkpoint):
        self.profile = SharedMCPProfile.load(selection / "validation-input/mcp-profile.json")
        self.ranking = checkpoint._checkpoint[2]
        self.records, self.calls = {}, []
        self.fault = None

    def finalize_recommendation(self, raw):
        self.calls.append("finalize")
        if self.fault == "timeout":
            raise MCPError("uncertain fixture submission")
        data = json.loads(raw)
        native = next(
            r.ranking for r in self.ranking.results if r.cve_id == data["recommendation"]["cve_id"]
        )
        response = FinalizationResponse.model_validate(
            response_for(raw, native.slsa_assurance.model_dump(by_alias=True, exclude_none=True))
        )
        self.records[response.record.finalization_id] = response
        return response

    def get_finalization(self, decision_id, finalization_id):
        self.calls.append("read")
        response = self.records[finalization_id].model_copy(deep=True)
        assert response.record.document.ranking_decision_id == decision_id
        if self.fault == "readback":
            response.commit.block_number = "43"
        return response


@pytest.fixture
def selected(ranked, tmp_path):
    directory, _ = selection_tests.validated_case(ranked, tmp_path)
    selection = NativeSelectionSession(directory, tmp_path / "selection")
    selection.publish_native_recommendation()
    return selection, BackendFixture(selection.output_dir, selection)


def finish(session):
    session.get_context()
    while operation := session.next_operation():
        getattr(session, operation["tool"])()
    return session.assert_complete()


def test_per_cve_finalization_keeps_original_checkpoint_and_all_producer_hashes(selected, tmp_path):
    selection, backend = selected
    before = {str(p): p.read_bytes() for p in selection.output_dir.rglob("*") if p.is_file()}
    session = NativeFinalizationSession(selection.output_dir, tmp_path / "finalized", backend)
    result = finish(session)
    assert len(result.results) == 2
    assert backend.calls == ["finalize", "read", "finalize", "read"]
    assert [
        r.record.document.recommendation for r in result.results
    ] == selection.assert_complete().results
    assert all(len(r.record.document.source_digests) == 8 for r in result.results)
    assert result.shared_finalization == "completed" and result.deployment_verified is False
    assert result.verification_scope == "backend_reported_commit_and_readback"
    assert before == {
        str(p): p.read_bytes() for p in selection.output_dir.rglob("*") if p.is_file()
    }


@pytest.mark.parametrize("fault", ["timeout", "readback"])
def test_technical_failure_is_latched_without_automatic_retry_or_publication(
    selected, tmp_path, fault
):
    selection, backend = selected
    backend.fault = fault
    session = NativeFinalizationSession(selection.output_dir, tmp_path / "failed", backend)
    with pytest.raises((ValueError, MCPError)):
        finish(session)
    assert session._failed and session.next_operation() is None
    with pytest.raises(ValueError):
        session.finalize_recommendation()
    assert backend.calls.count("finalize") == 1
    assert not (session.output_dir / "native_strategic_finalization.json").exists()
    assert list((session.output_dir / "native").rglob("document.json"))


@pytest.mark.parametrize(
    "tamper", ["digest", "commit", "transaction", "source", "choice", "dangling", "disconnected"]
)
def test_contract_refuses_altered_backend_records_even_when_hashes_are_recomputed(
    selected, tmp_path, tamper
):
    from thesis_agents.mcp.finalization_contracts import raw_digest

    selection, backend = selected
    session = NativeFinalizationSession(selection.output_dir, tmp_path / "finalized", backend)
    payload = finish(session).results[0].model_dump(mode="json", by_alias=True)
    if tamper == "digest":
        payload["record"]["document_sha256"] = "sha256:" + "0" * 64
    elif tamper == "commit":
        payload["commit"]["successful"] = False
    elif tamper == "transaction":
        payload["commit"]["transaction_id"] = "foreign"
    else:
        prov = json.loads(payload["record"]["provenance_json"])
        if tamper == "source":
            next(e for e in prov["entities"] if e.get("attributes", {}).get("artifact_name"))[
                "attributes"
            ]["sha256"] = "sha256:" + "0" * 64
        elif tamper == "choice":
            prov["entities"][0]["attributes"]["selected_strategy_id"] = "S_ISOLATE"
        elif tamper == "dangling":
            prov["relations"][0]["object"] = "urn:foreign"
        else:
            prov["relations"] = [
                r
                for r in prov["relations"]
                if not r["object"].startswith("urn:cti:fixture:validation")
            ]
        payload["record"]["provenance_json"] = json.dumps(prov)
        payload["record"]["provenance_sha256"] = raw_digest(payload["record"]["provenance_json"])
    with pytest.raises(ValueError):
        FinalizationResponse.model_validate(payload)
