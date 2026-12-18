# Strategy contracts and context passed to semantic validation. Candidates belong to the generative
# CAMEL layer and carry neither an authoritative ranking nor a semantic-validity decision yet.
from typing import Literal

from pydantic import Field, model_validator

from .base import Identifier, Message, Text, UnitScore, require_unique
from .telemetry import RuntimeEvidence
from .verification import VerificationRequest
from .vulnerability import VulnerabilityReport

# Closed vocabulary: the mock maps requirements to these categories. The free-text description
# separately specifies the proposed action in this case.
Action = Literal["upgrade", "isolate", "block_deployment", "monitor", "configure_sid_generator"]

SID_GENERATOR_REQUIREMENTS = (
    "configuration_change_permitted",
    "sid_generator_override_supported",
    "system_entropy_available",
    "secure_generator_implementation_verified",
    "configuration_activation_verified",
)


class CountermeasureCandidate(Message):
    # Stable ID links the proposal, arguments, ranking, validation, and decision.
    id: Identifier
    action: Action
    description: Text
    addressed_vulnerabilities: list[Text] = Field(min_length=1)
    # The session checks CVE membership in the report because this requires comparing artifacts,
    # which an isolated model cannot do.
    security_benefit: UnitScore
    operational_impact: UnitScore
    # Proposal estimates or fixture values, not the ranking result.
    prerequisites: list[Text]
    constraints: list[Text]
    # prerequisites holds capability names for automatic comparison. constraints holds textual
    # caveats that the mock does not interpret semantically.
    rationale: Text


class CandidateStrategies(Message):
    # Limit the example to eight alternatives. The schema allows an empty set; the session permits
    # it only when no usable finding exists.
    strategies: list[CountermeasureCandidate] = Field(max_length=8)
    verification_requests: list[VerificationRequest] = Field(
        default_factory=list, max_length=4, exclude_if=lambda value: not value
    )

    @model_validator(mode="after")
    def unique_strategies(self):
        # Duplicate IDs would make StrategicAgent's selection ambiguous.
        require_unique([s.id for s in self.strategies], "strategy IDs")
        require_unique([r.id for r in self.verification_requests], "verification request IDs")
        require_unique([r.kind for r in self.verification_requests], "verification request kinds")
        return self


class NonPackageCandidateStrategies(CandidateStrategies):
    """Publication view: package checks cannot be requested without Ubuntu evidence."""

    verification_requests: list[VerificationRequest] = Field(
        default_factory=list, max_length=0, exclude_if=lambda value: not value
    )


class DecisionContext(Message):
    # Context for one semantic check, not a replacement artifact. The strategy is a separate tool
    # argument. Evidence and report remain distinct models alongside input capabilities and
    # policies.
    evidence: RuntimeEvidence
    vulnerabilities: VulnerabilityReport
    available_capabilities: list[Text]
    prohibited_actions: list[Text]
