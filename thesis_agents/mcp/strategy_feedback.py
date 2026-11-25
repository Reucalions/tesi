"""Version-bound consumer outcomes and explicit authority for requalification."""

import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from thesis_agents.mcp.client import MCPClient, MCPError
from thesis_agents.mcp.finalization_contracts import (
    CommitReceipt,
    FeedbackReference,
    RegistryReference,
    strict_json,
)
from thesis_agents.mcp.shared_contracts import WireModel
from thesis_agents.mcp.strategy_registry import StrategyResponse


class FeedbackOutcome(WireModel):
    semantic_status: Literal["accepted", "rejected"]
    operational_status: Literal["accepted", "rejected", "requires_prerequisites", "requires_review"]
    effective_status: Literal["accepted", "rejected", "requires_prerequisites", "requires_review"]
    disposition: Literal["selected", "lower_ranked_acceptable", "not_acceptable"]
    prohibited_action: bool
    missing_capabilities: list[str]
    unassessed_constraints: list[str]

    @model_validator(mode="after")
    def consistent(self):
        effective = "rejected" if self.semantic_status == "rejected" else self.operational_status
        if (
            self.effective_status != effective
            or (self.disposition in {"selected", "lower_ranked_acceptable"})
            != (effective == "accepted")
            or (self.prohibited_action and self.operational_status != "rejected")
        ):
            raise ValueError("Feedback contains inconsistent recorded outcomes")
        return self


class StrategyFeedback(WireModel):
    contract: Literal["shared-strategy-feedback-v1"]
    feedback_id: str = Field(pattern=r"^FB_[a-f0-9]{64}$")
    author_msp: str = Field(pattern=r"^[A-Za-z0-9_-]{1,100}$")
    target_json: str = Field(min_length=1, max_length=8192)
    target_sha256: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    consumer_finalization_id: str = Field(pattern=r"^FIN_[a-f0-9]{64}$")
    consumer_document_sha256: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    outcome_json: str = Field(min_length=1, max_length=262144)
    outcome_sha256: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    observation_kind: Literal["native-revalidation-dry-run"]
    action_execution: Literal["not_performed"]
    transaction_id: str = Field(min_length=1)

    @property
    def target(self):
        return RegistryReference.model_validate(strict_json(self.target_json))

    @property
    def outcome(self):
        return FeedbackOutcome.model_validate(strict_json(self.outcome_json))

    @property
    def reference(self):
        return FeedbackReference(
            feedback_id=self.feedback_id,
            target_sha256=self.target_sha256,
            outcome_sha256=self.outcome_sha256,
            transaction_id=self.transaction_id,
        )

    @property
    def key(self):
        target = self.target
        return (
            f"strategy-feedback-index:{target.cve_id}:{target.owner_msp}:"
            f"{target.strategy_id}:{target.version}:{self.feedback_id}"
        )

    @model_validator(mode="after")
    def verify_record(self):
        for raw, sha in [
            (self.target_json, self.target_sha256),
            (self.outcome_json, self.outcome_sha256),
        ]:
            if sha != "sha256:" + hashlib.sha256(raw.encode()).hexdigest():
                raise ValueError("Feedback content digest mismatch")
        target = self.target
        _ = self.outcome
        key = f"strategy:{target.cve_id}:{target.owner_msp}:{target.strategy_id}:{target.version}"
        identity = self.author_msp + "\x00" + self.consumer_finalization_id + "\x00" + key
        if self.feedback_id != "FB_" + hashlib.sha256(identity.encode()).hexdigest():
            raise ValueError("Feedback identity differs from original consumer/version")
        return self


class FeedbackResponse(WireModel):
    contract: Literal["shared-feedback-response-v1"]
    record: StrategyFeedback
    commit: CommitReceipt
    ledger_readback_verified: Literal[True]
    action_execution: Literal["not_performed"]

    @model_validator(mode="after")
    def correlate(self):
        if self.commit.transaction_id != self.record.transaction_id:
            raise ValueError("Feedback commit differs from its record")
        return self


class FeedbackPage(WireModel):
    contract: Literal["shared-feedback-search-v1"]
    items: list[StrategyFeedback] = Field(max_length=50)
    next_bookmark: str = Field(max_length=600)


class StrategyFeedbackClient:
    """Read authority by default; recording and derived publication are independent."""

    def __init__(self, profile, *, record=False, derive=False, audit=None, stderr_path=None):
        self.profile, self.can_record, self.can_derive = profile, record, derive
        snapshot = json.loads(
            (Path(__file__).parents[1] / "data/shared-strategy-feedback-v1.json").read_bytes()
        )
        allowed = {"get_strategy_feedback", "search_strategy_feedback"}
        if record:
            allowed.add("record_strategy_feedback")
        if derive:
            allowed.add("publish_derived_strategy_version")
        self.client = MCPClient(
            profile.connection,
            contracts={
                name: (row["input"], row["output"])
                for name, row in snapshot.items()
                if name in allowed
            },
            audit=audit,
            stderr_path=stderr_path,
        )

    def __enter__(self):
        self.client.__enter__()
        if self.client.server_info["name"] != self.profile.server_name:
            self.client.__exit__(None, None, None)
            raise MCPError("Unexpected feedback bridge")
        return self

    def __exit__(self, *exc):
        return self.client.__exit__(*exc)

    def _call(self, action, arguments, verify):
        def parse(envelope):
            if (
                set(envelope) != {"ok", "action", "payload"}
                or envelope["ok"] is not True
                or envelope["action"] != action
            ):
                raise ValueError("Feedback envelope mismatch")
            return verify(envelope["payload"])

        return self.client.call_tool(action, arguments, parse)

    def record_strategy_feedback(
        self,
        decision_id: str,
        finalization_id: str,
        owner_msp: str,
        cve_id: str,
        strategy_id: str,
        version: str,
    ) -> dict:
        """Record backend-derived dry-run outcomes for a version used by this consumer."""
        if not self.can_record:
            raise MCPError("Feedback recording capability is disabled")

        def verify(payload):
            result = FeedbackResponse.model_validate(payload)
            target = result.record.target
            if result.record.consumer_finalization_id != finalization_id or (
                target.owner_msp,
                target.cve_id,
                target.strategy_id,
                target.version,
            ) != (owner_msp, cve_id, strategy_id, version):
                raise ValueError("Feedback differs from requested consumer/version")
            return result.model_dump(mode="json")

        return self._call(
            "record_strategy_feedback",
            dict(
                decision_id=decision_id,
                finalization_id=finalization_id,
                owner_msp=owner_msp,
                cve_id=cve_id,
                strategy_id=strategy_id,
                version=version,
            ),
            verify,
        )

    def get_strategy_feedback(self, feedback_id: str) -> dict:
        """Read an immutable feedback record with its verified original publication commit."""

        def verify(payload):
            result = FeedbackResponse.model_validate(payload)
            if result.record.feedback_id != feedback_id:
                raise ValueError("Retrieved feedback identity differs")
            return result.model_dump(mode="json")

        return self._call("get_strategy_feedback", dict(feedback_id=feedback_id), verify)

    def search_strategy_feedback(
        self,
        owner_msp: str,
        cve_id: str,
        strategy_id: str,
        version: str,
        page_size: int,
        bookmark: str,
    ) -> dict:
        """Search a bounded page of feedback for an exact immutable registry version."""

        def verify(payload):
            result = FeedbackPage.model_validate(payload)
            keys = [r.key for r in result.items]
            if (
                len(keys) > page_size
                or keys != sorted(set(keys))
                or any(k <= bookmark for k in keys)
                or any(
                    (r.target.owner_msp, r.target.cve_id, r.target.strategy_id, r.target.version)
                    != (owner_msp, cve_id, strategy_id, version)
                    for r in result.items
                )
                or (
                    result.next_bookmark
                    and (not keys or result.next_bookmark != keys[-1] or len(keys) != page_size)
                )
            ):
                raise ValueError("Feedback search scope, order or continuation differs")
            return result.model_dump(mode="json")

        return self._call(
            "search_strategy_feedback",
            dict(
                owner_msp=owner_msp,
                cve_id=cve_id,
                strategy_id=strategy_id,
                version=version,
                page_size=page_size,
                bookmark=bookmark,
            ),
            verify,
        )

    def publish_derived_strategy_version(
        self,
        decision_id: str,
        finalization_id: str,
        strategy_id: str,
        version: str,
        feedback_id: str,
    ) -> dict:
        """Publish a consumer requalification after a fresh feedback-linked native run."""
        if not self.can_derive:
            raise MCPError("Derived publication capability is disabled")

        def verify(payload):
            result = StrategyResponse.model_validate(payload)
            record = result.record
            if (
                record.source_finalization_id != finalization_id
                or record.strategy_id != strategy_id
                or record.version != version
                or record.derivation is None
                or record.derivation.feedback_id != feedback_id
            ):
                raise ValueError("Derived strategy differs from requested lineage")
            return result.model_dump(mode="json")

        return self._call(
            "publish_derived_strategy_version",
            dict(
                decision_id=decision_id,
                finalization_id=finalization_id,
                strategy_id=strategy_id,
                version=version,
                feedback_id=feedback_id,
            ),
            verify,
        )
