"""Reviewed taxonomy annotations, separate from observations and native weights."""

import json
from importlib.resources import files
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

REVIEWED = json.loads(
    files("thesis_agents").joinpath("data/mitre-taxonomy-plack-v1.json").read_text()
)
Text = Annotated[str, Field(min_length=1, max_length=4096)]
SHA256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class AnnotationModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SourceIdentity(AnnotationModel):
    source_url: Text
    source_sha256: SHA256


class DefensiveMapping(SourceIdentity):
    technique_uri: Text
    technique_id: Text
    name: Text
    release: Text
    mapping_method: Literal["operator-reviewed"]
    rationale: Text

    @model_validator(mode="after")
    def official_identity(self):
        vocabulary = REVIEWED["d3fend"]
        identity = {key: getattr(self, key) for key in ("technique_uri", "technique_id", "name")}
        if identity not in vocabulary["techniques"].values() or any(
            getattr(self, key) != vocabulary[key]
            for key in ("release", "source_url", "source_sha256")
        ):
            raise ValueError("D3FEND annotation differs from the reviewed vocabulary")
        return self


class AttackHypothesis(SourceIdentity):
    technique_id: Text
    name: Text
    catalog_release: Text
    version: Text
    relation: Literal["contextual-hypothesis"]
    observed: Literal[False]
    rationale: Text

    @field_validator("observed", mode="before")
    @classmethod
    def explicitly_false(cls, value):
        if value is not False:
            raise ValueError("A contextual hypothesis requires observed=false")
        return value

    @model_validator(mode="after")
    def documented_hypothesis(self):
        vocabulary = REVIEWED["attack"]
        identity = vocabulary["techniques"].get(self.technique_id)
        if (
            identity is None
            or self.catalog_release != vocabulary["catalog_release"]
            or any(getattr(self, key) != value for key, value in identity.items())
        ):
            raise ValueError("ATT&CK hypothesis differs from the reviewed technique")
        return self


class TaxonomyAnnotations(AnnotationModel):
    contract: Literal["taxonomy-annotations-v1"]
    cve_id: Literal["CVE-2025-40923"]
    effect: Literal["annotation-only"]
    case_source: SourceIdentity
    d3fend: DefensiveMapping
    attack_hypotheses: list[AttackHypothesis] = Field(max_length=1)

    @model_validator(mode="after")
    def case_identity(self):
        if self.case_source.model_dump() != {
            key: REVIEWED["case"][key] for key in ("source_url", "source_sha256")
        }:
            raise ValueError("Taxonomy case source differs from reviewed advisory")
        return self
