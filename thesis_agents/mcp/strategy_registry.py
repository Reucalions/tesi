"""Bounded registry authority: public templates require fresh consumer validation."""

import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from thesis_agents.mcp.client import MCPClient, MCPError
from thesis_agents.mcp.finalization_contracts import CommitReceipt, RegistryReference
from thesis_agents.mcp.shared_contracts import WireModel
from thesis_agents.mcp.taxonomy_contracts import TaxonomyAnnotations


class StrategyTemplate(WireModel):
    action: Literal["upgrade", "isolate", "block_deployment", "monitor", "configure_sid_generator"]
    prerequisites: list[str]
    constraints: list[str]
    countermeasure_iri: str = Field(min_length=1)
    ontology_individual: str = Field(min_length=1)
    taxonomy_annotations: TaxonomyAnnotations | None


class StrategyDerivation(WireModel):
    parent_json: str = Field(min_length=1, max_length=8192)
    feedback_id: str = Field(pattern=r"^FB_[a-f0-9]{64}$")
    feedback_transaction_id: str = Field(min_length=1)
    adaptation_kind: Literal["consumer-requalification"]
    content_change: Literal["none"]

    @property
    def parent(self):
        return RegistryReference.model_validate_json(self.parent_json)


class StrategyVersion(WireModel):
    contract: Literal["shared-strategy-version-v1"]
    owner_msp: str = Field(pattern=r"^[A-Za-z0-9_-]{1,100}$")
    cve_id: str = Field(pattern=r"^CVE-[0-9]{4}-[0-9]{4,}$")
    strategy_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,100}$")
    version: str = Field(pattern=r"^[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}$")
    visibility: Literal["consortium"]
    qualification: Literal["selected-validated", "validated-alternative"]
    content_json: str = Field(min_length=1, max_length=262144)
    content_sha256: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    source_finalization_id: str = Field(pattern=r"^FIN_[a-f0-9]{64}$")
    source_document_sha256: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    transaction_id: str = Field(min_length=1)
    derivation: StrategyDerivation | None = Field(default=None, exclude_if=lambda v: v is None)

    @model_validator(mode="after")
    def verify_content(self):
        if (
            self.content_sha256
            != "sha256:" + hashlib.sha256(self.content_json.encode()).hexdigest()
        ):
            raise ValueError("Strategy template digest mismatch")
        StrategyTemplate.model_validate_json(self.content_json)
        if self.derivation:
            parent = self.derivation.parent
            if (
                parent.strategy_id != self.strategy_id
                or parent.cve_id != self.cve_id
                or parent.content_sha256 != self.content_sha256
                or (parent.owner_msp, parent.version) == (self.owner_msp, self.version)
            ):
                raise ValueError("Derived version differs from its immutable parent template")
        return self

    @property
    def template(self):
        return StrategyTemplate.model_validate_json(self.content_json)

    @property
    def reference(self):
        return RegistryReference(
            owner_msp=self.owner_msp,
            cve_id=self.cve_id,
            strategy_id=self.strategy_id,
            version=self.version,
            content_sha256=self.content_sha256,
            source_finalization_id=self.source_finalization_id,
            publication_transaction_id=self.transaction_id,
        )

    @property
    def key(self):
        return f"strategy:{self.cve_id}:{self.owner_msp}:{self.strategy_id}:{self.version}"


class StrategyResponse(WireModel):
    contract: Literal["shared-strategy-response-v1"]
    record: StrategyVersion
    commit: CommitReceipt
    ledger_readback_verified: Literal[True]
    action_execution: Literal["not_performed"]

    @model_validator(mode="after")
    def same_transaction(self):
        if self.record.transaction_id != self.commit.transaction_id:
            raise ValueError("Strategy publication commit differs")
        return self


class StrategyPage(WireModel):
    contract: Literal["shared-strategy-search-v1"]
    items: list[StrategyVersion] = Field(max_length=50)
    next_bookmark: str = Field(max_length=400)


class StrategyRegistryClient:
    """Separate MCP authority; publication requires an explicit capability."""

    def __init__(self, profile, *, publish=False, audit=None, stderr_path=None):
        self.profile = profile
        self.can_publish = publish
        snapshot = json.loads(
            (Path(__file__).parents[1] / "data/shared-strategy-registry-v1.json").read_bytes()
        )
        self.client = MCPClient(
            profile.connection,
            contracts={
                name: (row["input"], row["output"])
                for name, row in snapshot.items()
                if publish or name != "publish_strategy_version"
            },
            audit=audit,
            stderr_path=stderr_path,
        )

    def __enter__(self):
        self.client.__enter__()
        if self.client.server_info["name"] != self.profile.server_name:
            self.client.__exit__(None, None, None)
            raise MCPError("Unexpected registry bridge")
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
                raise ValueError("Strategy registry envelope mismatch")
            return verify(envelope["payload"])

        return self.client.call_tool(action, arguments, parse)

    def publish_strategy_version(
        self, decision_id: str, finalization_id: str, strategy_id: str, version: str
    ) -> dict:
        """Publish a candidate from an owned, finalized native validation.

        Args:
            decision_id (str): Source ranking decision.
            finalization_id (str): Source finalized recommendation.
            strategy_id (str): Accepted candidate in that recommendation.
            version (str): Immutable semantic version.

        Returns:
            dict: Verified version, publication commit and source references.
        """
        if not self.can_publish:
            raise MCPError("Registry publication capability is disabled")

        def verify(payload):
            result = StrategyResponse.model_validate(payload)
            if (
                result.record.source_finalization_id,
                result.record.strategy_id,
                result.record.version,
            ) != (finalization_id, strategy_id, version):
                raise ValueError("Published strategy differs from request")
            return result.model_dump(mode="json")

        return self._call(
            "publish_strategy_version",
            dict(
                decision_id=decision_id,
                finalization_id=finalization_id,
                strategy_id=strategy_id,
                version=version,
            ),
            verify,
        )

    def get_strategy_version(
        self, owner_msp: str, cve_id: str, strategy_id: str, version: str
    ) -> dict:
        """Read an exact consortium template; its validation belongs to the source tenant.

        Args:
            owner_msp (str): Publishing organization.
            cve_id (str): Qualified CVE.
            strategy_id (str): Strategy identifier.
            version (str): Exact immutable version.

        Returns:
            dict: Template and verified publication receipt, requiring fresh validation.
        """

        def verify(payload):
            result = StrategyResponse.model_validate(payload)
            r = result.record
            if (r.owner_msp, r.cve_id, r.strategy_id, r.version) != (
                owner_msp,
                cve_id,
                strategy_id,
                version,
            ):
                raise ValueError("Retrieved strategy identity differs")
            return result.model_dump(mode="json")

        return self._call(
            "get_strategy_version",
            dict(owner_msp=owner_msp, cve_id=cve_id, strategy_id=strategy_id, version=version),
            verify,
        )

    def search_strategy_versions(self, cve_id: str, page_size: int, bookmark: str) -> dict:
        """Search a bounded CVE page; no scores or consumer acceptance are inherited.

        Args:
            cve_id (str): CVE scope.
            page_size (int): Maximum 1 to 50 entries.
            bookmark (str): Previous continuation bookmark, or empty for the first page.

        Returns:
            dict: Qualified public versions and continuation bookmark.
        """

        def verify(payload):
            result = StrategyPage.model_validate(payload)
            keys = [r.key for r in result.items]
            if (
                len(keys) > page_size
                or keys != sorted(set(keys))
                or any(r.cve_id != cve_id for r in result.items)
                or any(k <= bookmark for k in keys)
                or (
                    result.next_bookmark
                    and (not keys or result.next_bookmark != keys[-1] or len(keys) != page_size)
                )
            ):
                raise ValueError("Registry page scope, order or continuation differs")
            return result.model_dump(mode="json")

        return self._call(
            "search_strategy_versions",
            dict(cve_id=cve_id, page_size=page_size, bookmark=bookmark),
            verify,
        )
