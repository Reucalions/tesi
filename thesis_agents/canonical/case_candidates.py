"""Operator-defined Plack inputs for a native preflight, without invented scores."""

from typing import Literal

from pydantic import Field, model_validator

from thesis_agents.mcp.shared_contracts import WireModel
from thesis_agents.schemas.base import Identifier, Text
from thesis_agents.schemas.countermeasure import Action


class CaseCandidate(WireModel):
    id: Identifier
    action: Action
    description: Text
    addressed_vulnerabilities: list[Literal["CVE-2025-40923"]] = Field(min_length=1, max_length=1)
    prerequisites: list[Text]
    constraints: list[Text]
    rationale: Text


class CaseCandidates(WireModel):
    contract: Literal["operator-case-candidates-v1"]
    producer: Literal["OperatorCaseCatalog"]
    catalog_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    strategies: list[CaseCandidate] = Field(min_length=2, max_length=2)
    inference: Literal["not_performed"]
    numeric_ranking_weights: Literal["not-assigned"]

    @model_validator(mode="after")
    def fixed_case(self):
        if {row.id: row.action for row in self.strategies} != {
            "S_PLACK_UPGRADE": "upgrade",
            "S_PLACK_SECURE_SID": "configure_sid_generator",
        }:
            raise ValueError("The native preflight requires the two configured Plack remedies")
        return self
