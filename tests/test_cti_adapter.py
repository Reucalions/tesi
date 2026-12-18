"""Mapping conservativo di risposte catturate; nessun backend o LLM live."""

from pathlib import Path

import pytest

from thesis_agents.mcp.client import digest
from thesis_agents.mcp.cti_contracts import AssessmentResponse
from thesis_agents.schemas import SoftwareObservation
from thesis_agents.tools.cti_mcp import map_assessment

DATA = Path(__file__).parent / "data/cti"


def captured(name):
    response = AssessmentResponse.model_validate_json((DATA / f"{name}.json").read_text())
    query = response.software
    observed = SoftwareObservation(
        package=query.product, version=query.version, evidence_id=query.evidence_id
    )
    return response, observed


@pytest.mark.parametrize(
    "name,status,identity,coverage",
    [
        ("runtime-package", "ambiguous", "ambiguous", "none"),
        ("canonical-log4j2", "not_evaluable", "resolved", "none"),
        ("affected-range", "ambiguous", "ambiguous", "partial"),
        ("outside-range", "ambiguous", "ambiguous", "partial"),
        ("unknown-version", "not_evaluable", "resolved", "none"),
        ("absent-product", "no_match", "no_match", "none"),
        ("core-negative", "no_findings", "resolved", "complete"),
    ],
)
def test_inconclusive_or_negative_results_never_become_findings(name, status, identity, coverage):
    response, observed = captured(name)
    result = map_assessment(response, observed)
    assert (result.status, result.cti.identity_status, result.cti.rule_coverage) == (
        status,
        identity,
        coverage,
    )
    assert result.vulnerabilities == []
    assert result.cti.observed_software == observed
    assert result.cti.response_sha256 == digest(response.model_dump(mode="json"))


def test_positive_findings_preserve_observation_and_do_not_invent_metadata():
    response, observed = captured("canonical-log4j-core")
    result = map_assessment(response, observed)
    assert result.status == "matched"
    assert {f.cve_id for f in result.vulnerabilities} == {
        "CVE-2025-68161",
        "CVE-2026-34477",
        "CVE-2026-34480",
    }
    for finding in result.vulnerabilities:
        assert (finding.package, finding.observed_version) == (observed.package, observed.version)
        assert finding.evidence_ids == [observed.evidence_id]
        assert finding.cvss is None and finding.confidence is None and finding.cwe == []
    assert result.cti.missing_metadata == ["cvss", "cwe", "numeric_confidence"]
    assert len(result.cti.assessments) == 4  # Include the CVE assessed as not vulnerable as well.
