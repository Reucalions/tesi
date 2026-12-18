# Observed-data contracts: static input and separate TelemetryAgent output. Transformation changes
# structure, not software/version/exposure facts. OpenTelemetry input retains its source snapshot
# separately.
from pydantic import Field, StrictBool, model_validator

from .base import Identifier, Message, Text, require_unique
from .telemetry_source import TelemetryInput, TelemetryReference


class StaticTelemetry(Message):
    # One service and one package form the prototype's minimal case.
    service_name: Identifier
    package_name: Text
    package_version: Text
    endpoint_exposed: StrictBool
    # StrictBool rejects strings such as 'false': facts must be JSON Booleans.
    deserialization_observed: StrictBool
    available_capabilities: list[Text] = Field(default_factory=list)
    # Capabilities are operational prerequisites; prohibited actions express scenario policy.
    # default_factory creates fresh lists for each instance rather than shared lists.
    prohibited_actions: list[Text] = Field(default_factory=list)


class SoftwareObservation(Message):
    # Bind software identity and version to an evidence_id, which lookup findings retain as a
    # reference to the observation.
    package: Text
    version: Text
    evidence_id: Identifier


class RuntimeEvidence(Message):
    # TelemetryAgent artifact remains available independently of the KG report. The schema supports
    # multiple observations; ArtifactSession limits this case to one.
    service_name: Identifier
    software: list[SoftwareObservation] = Field(min_length=1)
    endpoint_exposed: StrictBool | None
    deserialization_observed: StrictBool | None
    observations: list[Text]
    telemetry: TelemetryReference | None = None
    # observations adds descriptive notes; Pydantic does not establish their truth.

    @model_validator(mode="after")
    def unique_evidence(self):
        # The 'after' validator runs after individual field checks. Two observations cannot reuse
        # the same evidence reference.
        require_unique([s.evidence_id for s in self.software], "evidence IDs")
        return self


class StaticRuntimeEvidence(RuntimeEvidence):
    """Contratto di pubblicazione statico; l'artefatto salvato resta RuntimeEvidence."""

    endpoint_exposed: StrictBool
    deserialization_observed: StrictBool
    telemetry: None = None


class OTelRuntimeEvidence(RuntimeEvidence):
    """Pubblicazione OTel: riferimento obbligatorio, identico al dato acquisito."""

    telemetry: TelemetryReference


def runtime_publication_schema(case):
    return OTelRuntimeEvidence if isinstance(case, TelemetryInput) else StaticRuntimeEvidence
