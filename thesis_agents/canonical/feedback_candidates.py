"""Immutable feedback is source input; consumer validity is always recomputed."""

from typing import Literal

from pydantic import Field, model_validator

from thesis_agents.canonical.registry_candidates import (
    CamelRegistryCaseCandidates,
    RegistryCaseCandidates,
)
from thesis_agents.mcp.strategy_feedback import FeedbackResponse, StrategyFeedback


def verify_candidate_feedback(versions, records):
    if not versions:
        raise ValueError("Feedback requires a retrieved registry version")
    ids = [r.feedback_id for r in records]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate feedback identity")
    references = [v.reference for v in versions]
    for record in records:
        if record.target not in references:
            raise ValueError("Feedback targets another immutable registry version")


class FeedbackRegistryCandidates(RegistryCaseCandidates):
    contract: Literal["feedback-registry-case-candidates-v1"]
    producer: Literal["StrategyFeedbackTool"]
    feedback_records: list[StrategyFeedback] = Field(min_length=1, max_length=256)

    @model_validator(mode="after")
    def bound_feedback(self):
        verify_candidate_feedback(self.registry_versions, self.feedback_records)
        return self


class CamelFeedbackRegistryCandidates(CamelRegistryCaseCandidates):
    contract: Literal["camel-feedback-registry-case-candidates-v1"]
    feedback_records: list[StrategyFeedback] = Field(min_length=1, max_length=256)

    @model_validator(mode="after")
    def bound_feedback(self):
        verify_candidate_feedback(self.registry_versions, self.feedback_records)
        return self


def materialize_feedback_catalog(catalog, feedback_responses, consumer_msp, destination):
    import hashlib
    import json

    from thesis_agents.canonical.camel_catalog import CaseCatalogSettings

    catalog.load_candidates()
    versions = catalog.load_registry_versions()
    records = [FeedbackResponse.model_validate(r).record for r in feedback_responses]
    if not records or any(r.author_msp != consumer_msp for r in records):
        raise ValueError("Feedback must come from this consumer's finalized validation")
    verify_candidate_feedback(versions, records)
    data = json.loads(catalog.path.read_bytes())
    data["feedback_records"] = [
        r.model_dump(mode="json") for r in sorted(records, key=lambda r: r.feedback_id)
    ]
    data["origin"] = "shared-strategy-feedback-v1"
    destination.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    result = CaseCatalogSettings(
        path=destination.resolve(), sha256=hashlib.sha256(destination.read_bytes()).hexdigest()
    )
    result.load_candidates()
    return result
