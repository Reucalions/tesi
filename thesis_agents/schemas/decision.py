# Validation outcomes and final decision. Tools must support selection: the model cannot accept a
# rejected strategy. These local checks complement ArtifactSession's cross-artifact checks.
from typing import Literal

from pydantic import Field, StrictBool, model_validator

from .argumentation import RankedStrategy
from .base import Identifier, Message, Text


class SemanticValidationResult(Message):
    # Each attempt concerns one strategy. missing_requirements lists absent capabilities, conflicts
    # lists incompatibilities, and backend identifies the tool.
    strategy_id: Identifier
    valid: StrictBool
    status: Literal["accepted", "rejected"]
    missing_requirements: list[Text]
    conflicts: list[Text]
    explanation: Text
    backend: str

    @model_validator(mode="after")
    def check_status(self):
        # valid and status represent the same outcome and must agree. An accepted result cannot also
        # report conflicts or missing requirements.
        if self.valid != (self.status == "accepted"):
            raise ValueError("Validation status disagrees with valid")
        if self.valid and (self.missing_requirements or self.conflicts):
            raise ValueError("Accepted validation cannot contain conflicts or missing requirements")
        return self


class SemanticValidationReport(Message):
    # Retain every attempted validation, including rejections explaining fallback. The session,
    # rather than this model, enforces ordering and stopping at first acceptance.
    validations: list[SemanticValidationResult]


class ExplanationSource(Message):
    # JSON Pointer to an artifact field, not to an LLM summary.
    artifact: Literal[
        "input",
        "runtime_evidence",
        "vulnerability_report",
        "candidate_strategies",
        "ranking",
        "semantic_validation",
        "countermeasure_context",
    ]
    pointer: str = Field(pattern=r"^(/[^/~]*(~[01][^/~]*)*)*$")
    producer: Text


class ExplanationClaim(Message):
    category: Literal["reported_fact", "estimate", "decision", "limitation"]
    text: Text
    sources: list[ExplanationSource] = Field(min_length=1)


class AgentCommentary(Message):
    # Retain original text without claiming semantic verification.
    text: Text
    verification: Literal["unverified"] = "unverified"


class FinalDecision(Message):
    # selected: an accepted proposal; no_valid_strategy: every alternative rejected;
    # insufficient_evidence: inadequate coverage/identity; no_findings: no finding in the returned
    # and assessed rules. These outcomes do not establish software safety. Selection does not
    # execute the countermeasure.
    status: Literal["selected", "no_valid_strategy", "insufficient_evidence", "no_findings"]
    selected_strategy_id: Identifier | None
    ranking: list[RankedStrategy]
    semantic_validation: SemanticValidationResult | None
    # Copy the full ranking and the selected strategy's validation from tools. All validation
    # attempts remain in semantic_validation.json.
    evidence_ids: list[Identifier]
    # These IDs come from original evidence, not from a KG-report summary.
    explanation: Text
    # Historical JSON remains readable, but legacy text does not become verified.
    explanation_method: Literal["legacy-unverified", "artifact-derived-v1"] = "legacy-unverified"
    explanation_claims: list[ExplanationClaim] = Field(default_factory=list)
    agent_commentary: AgentCommentary | None = None

    @model_validator(mode="after")
    def check_selection(self):
        # Local validation requires an accepted result for the same ranked ID. The session
        # additionally checks that it is the first accepted candidate in order and that every
        # original input exists.
        if self.status == "selected":
            if not self.semantic_validation or not self.semantic_validation.valid:
                raise ValueError("Selection requires accepted semantic validation")
            if self.semantic_validation.strategy_id != self.selected_strategy_id:
                raise ValueError("Selection and validation strategy IDs differ")
            if self.selected_strategy_id not in [r.strategy_id for r in self.ranking]:
                raise ValueError("Selected strategy is absent from ranking")
        elif self.selected_strategy_id is not None or self.semantic_validation is not None:
            raise ValueError("Unselected decisions must not include a selected strategy")
        if self.explanation_method == "artifact-derived-v1":
            if not self.explanation_claims or self.agent_commentary is None:
                raise ValueError(
                    "Derived explanations require claims and separate agent commentary"
                )
            if self.explanation != "\n\n".join(c.text for c in self.explanation_claims):
                raise ValueError("Explanation text must match its source-linked claims")
        elif self.explanation_claims or self.agent_commentary is not None:
            raise ValueError("Legacy explanations cannot claim verified attribution")
        return self
