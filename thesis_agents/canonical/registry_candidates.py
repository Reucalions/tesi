"""Source versions remain in the candidate digest used by native finalization."""

from typing import Literal

from pydantic import Field, model_validator

from thesis_agents.canonical.camel_catalog import CamelCaseCandidates
from thesis_agents.canonical.case_candidates import CaseCandidates
from thesis_agents.mcp.strategy_registry import StrategyVersion


def verify_registry_candidates(candidates, versions):
    by_id = {v.strategy_id: v for v in versions}
    if len(by_id) != len(versions) or set(by_id) != {c.id for c in candidates}:
        raise ValueError("Registry versions must cover every candidate exactly once")
    for candidate in candidates:
        version = by_id[candidate.id]
        template = version.template
        if (
            candidate.addressed_vulnerabilities != [version.cve_id]
            or candidate.action != template.action
            or candidate.prerequisites != template.prerequisites
            or candidate.constraints != template.constraints
        ):
            raise ValueError("Candidate differs from retrieved registry template")


class RegistryCaseCandidates(CaseCandidates):
    contract: Literal["registry-case-candidates-v1"]
    producer: Literal["StrategyRegistryTool"]
    registry_versions: list[StrategyVersion] = Field(min_length=2, max_length=2)

    @model_validator(mode="after")
    def qualified_versions(self):
        verify_registry_candidates(self.strategies, self.registry_versions)
        return self


class CamelRegistryCaseCandidates(CamelCaseCandidates):
    contract: Literal["camel-registry-case-candidates-v1"]
    registry_versions: list[StrategyVersion] = Field(min_length=2, max_length=2)

    @model_validator(mode="after")
    def qualified_versions(self):
        verify_registry_candidates(self.strategies, self.registry_versions)
        return self
