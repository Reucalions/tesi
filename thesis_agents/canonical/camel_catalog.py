"""Bounded CAMEL review of the frozen Plack catalog, without numerical estimates."""

import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator

from thesis_agents.canonical.case_candidates import CaseCandidate, CaseCandidates
from thesis_agents.mcp.shared_contracts import WireModel
from thesis_agents.schemas.base import Text, require_unique


class CatalogReview(WireModel):
    strategy_id: Literal["S_PLACK_UPGRADE", "S_PLACK_SECURE_SID"]
    rationale: Text


class CamelCaseCandidates(CaseCandidates):
    contract: Literal["camel-case-candidates-v1"]
    producer: Literal["CountermeasureAgent"]
    inference: Literal["camel"]
    reviews: list[CatalogReview] = Field(min_length=2, max_length=2)

    @model_validator(mode="after")
    def complete_reviews(self):
        require_unique([r.strategy_id for r in self.reviews], "catalog review strategy IDs")
        if {r.strategy_id for r in self.reviews} != {c.id for c in self.strategies}:
            raise ValueError("Review every configured candidate exactly once")
        return self


class CaseCatalogSettings(WireModel):
    path: Path
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    @field_validator("path")
    @classmethod
    def absolute(cls, value):
        if not value.is_absolute():
            raise ValueError("Catalog must be configured by absolute path")
        return value

    def load_candidates(self):
        raw = self.path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != self.sha256:
            raise ValueError("Frozen catalog digest mismatch")
        catalog = json.loads(raw)
        if (
            catalog.get("kind") != "operator-defined-case-catalog-v1"
            or catalog.get("numeric_ranking_weights") != "not-assigned"
        ):
            raise ValueError("Expected the fixed operator Plack catalog without assigned weights")
        candidates = [
            CaseCandidate.model_validate(
                {
                    **{
                        k: row[k]
                        for k in (
                            "id",
                            "action",
                            "description",
                            "addressed_vulnerabilities",
                            "prerequisites",
                            "constraints",
                        )
                    },
                    "rationale": row["taxonomy_annotations"]["d3fend"]["rationale"],
                }
            )
            for row in catalog["candidates"]
        ]
        CaseCandidates(
            contract="operator-case-candidates-v1",
            producer="OperatorCaseCatalog",
            catalog_sha256=self.sha256,
            strategies=candidates,
            inference="not_performed",
            numeric_ranking_weights="not-assigned",
        )
        versions = self.load_registry_versions()
        if versions:
            from thesis_agents.canonical.registry_candidates import verify_registry_candidates

            verify_registry_candidates(candidates, versions)
        feedback = self.load_feedback_records()
        if feedback:
            from thesis_agents.canonical.feedback_candidates import verify_candidate_feedback

            verify_candidate_feedback(versions, feedback)
        return candidates

    def load_registry_versions(self):
        from thesis_agents.mcp.strategy_registry import StrategyVersion

        raw = self.path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != self.sha256:
            raise ValueError("Frozen registry catalog digest mismatch")
        return [
            StrategyVersion.model_validate(v) for v in json.loads(raw).get("registry_versions", [])
        ]

    def load_feedback_records(self):
        from thesis_agents.mcp.strategy_feedback import StrategyFeedback

        raw = self.path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != self.sha256:
            raise ValueError("Frozen feedback catalog digest mismatch")
        return [
            StrategyFeedback.model_validate(v) for v in json.loads(raw).get("feedback_records", [])
        ]
