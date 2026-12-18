"""Contratti wire v1 congelati prima dell'adapter cve2owl: non estenderli implicitamente."""

# Lookup and report contracts published by VulnerabilityAgent. CVEs refer to original evidence by
# ID; the report neither embeds nor replaces RuntimeEvidence for downstream agents.
from typing import Annotated, Literal

from pydantic import Field, StrictBool, model_validator

from thesis_agents.schemas.base import Identifier, Message, Text, UnitScore, require_unique
from thesis_agents.schemas.telemetry import SoftwareObservation


class RuntimeEvidence(Message):
    """Schema wire storico: i nuovi metadati OTEL richiedono un altro contratto."""

    service_name: Identifier
    software: list[SoftwareObservation] = Field(min_length=1)
    endpoint_exposed: StrictBool
    deserialization_observed: StrictBool
    observations: list[Text]

    @model_validator(mode="after")
    def unique_evidence(self):
        require_unique([s.evidence_id for s in self.software], "evidence IDs")
        return self


class VulnerabilityFinding(Message):
    # The regex checks CVE identifier syntax, not whether the identifier exists.
    cve_id: Annotated[str, Field(pattern=r"^CVE-\d{4}-\d{4,}$")]
    package: Text
    observed_version: Text
    cvss: Annotated[float, Field(ge=0, le=10, allow_inf_nan=False)]
    # CVSS uses a 0..10 scale; confidence uses 0..1. CWE identifies weakness categories. Mock values
    # are fixtures, not live measurements.
    cwe: list[Text]
    confidence: UnitScore
    evidence_ids: list[Identifier] = Field(min_length=1)
    # Observation references and source metadata explain where the finding came from.
    source: Text


class LookupResult(Message):
    # Backend response before report publication. 'unsupported' means the mock does not cover this
    # case, not that the software has no CVEs.
    status: Literal["matched", "unsupported"]
    vulnerabilities: list[VulnerabilityFinding]


class VulnerabilityReport(Message):
    # Public agent output adds service identity to the lookup response. Findings remain those
    # returned by the tool and checked by ArtifactSession.
    asset_id: Identifier
    lookup_status: Literal["matched", "unsupported"]
    vulnerabilities: list[VulnerabilityFinding]

    @model_validator(mode="after")
    def check_findings(self):
        # Reject duplicate CVEs and contradictory states: matched requires at least one finding,
        # while unsupported requires an empty list.
        require_unique([v.cve_id for v in self.vulnerabilities], "CVE IDs")
        if (self.lookup_status == "matched") != bool(self.vulnerabilities):
            raise ValueError("Matched reports require findings; unsupported reports must be empty")
        return self


class DecisionContext(Message):
    evidence: RuntimeEvidence
    vulnerabilities: VulnerabilityReport
    available_capabilities: list[Text]
    prohibited_actions: list[Text]


class CountermeasureCandidate(Message):
    """The legacy semantic-validation-v1 wire retains its four action categories."""

    id: Identifier
    action: Literal["upgrade", "isolate", "block_deployment", "monitor"]
    description: Text
    addressed_vulnerabilities: list[Text] = Field(min_length=1)
    security_benefit: UnitScore
    operational_impact: UnitScore
    prerequisites: list[Text]
    constraints: list[Text]
    rationale: Text


def legacy_payload(value):
    """Rimuove solo estensioni assenti; rifiuta nuove evidenze nel wire v1."""
    data = value.model_dump(mode="json") if hasattr(value, "model_dump") else dict(value)
    if "evidence" in data:
        evidence = dict(data["evidence"])
        if evidence.get("telemetry") is not None:
            raise ValueError("Il contratto MCP v1 non rappresenta il contesto OpenTelemetry")
        evidence.pop("telemetry", None)
        data["evidence"] = evidence
    report = data.get("vulnerabilities") if "evidence" in data else data
    if isinstance(report, dict) and "cti" in report:
        if report["cti"] is not None:
            raise ValueError("Il contratto MCP v1 non rappresenta il contesto cve2owl")
        del report["cti"]
    if isinstance(report, dict) and "package_assessment" in report:
        if report["package_assessment"] is not None:
            raise ValueError("Il contratto MCP v1 non rappresenta la valutazione Ubuntu")
        del report["package_assessment"]
    return data
