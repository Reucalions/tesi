# Repeatable demonstration of the same contracts used by CAMEL agents. Proposals here are fixed
# data: procedural control applies only to the non-LLM check and does not replace the prototype's
# multi-agent orchestration.
"""Contract demonstration only. This module does NOT simulate a real CAMEL run."""

from thesis_agents.orchestration.artifacts import ArtifactSession, json_payload
from thesis_agents.schemas import CandidateStrategies, RuntimeEvidence, SoftwareObservation
from thesis_agents.schemas.countermeasure import CountermeasureCandidate


def fixture_evidence(session: ArtifactSession) -> RuntimeEvidence:
    # Copy scenario facts into a typed object, assigning E1 to the software observation. This adds
    # no measurements and does not infer that an exploit ran.
    case = session.case
    return RuntimeEvidence(
        service_name=case.service_name,
        software=[
            SoftwareObservation(
                package=case.package_name, version=case.package_version, evidence_id="E1"
            )
        ],
        endpoint_exposed=case.endpoint_exposed,
        deserialization_observed=case.deserialization_observed,
        observations=["Static fixture input; no live instrumentation or exploit confirmation."],
    )


def fixture_candidates(cves: list[str]) -> CandidateStrategies:
    # Without known CVEs there is no basis for strategies, so return an empty set. Normal CAMEL
    # execution generates candidates through CountermeasureAgent.
    if not cves:
        return CandidateStrategies(strategies=[])
    specs = [
        # Each tuple contains an ID, category, estimated benefit, operational impact, prerequisites,
        # and description. Numbers are test inputs, not empirical measurements.
        (
            "S_UPGRADE",
            "upgrade",
            0.95,
            0.20,
            ["maintenance_window", "package_upgrade"],
            "Upgrade Log4j after verifying vendor remediation and application compatibility.",
        ),
        (
            "S_ISOLATE",
            "isolate",
            0.80,
            0.50,
            ["network_isolation"],
            "Restrict payment-api network reachability as temporary containment.",
        ),
        (
            "S_BLOCK",
            "block_deployment",
            0.65,
            0.40,
            ["deployment_control"],
            "Prevent new deployments with the observed vulnerable package.",
        ),
        (
            "S_MONITOR",
            "monitor",
            0.20,
            0.10,
            ["monitoring"],
            "Increase detection coverage; this does not remediate the package vulnerability.",
        ),
    ]
    return CandidateStrategies(
        # Static data also pass through Pydantic: an inconsistent fixture must fail just like a
        # malformed agent proposal.
        strategies=[
            CountermeasureCandidate(
                id=id_,
                action=action,
                description=description,
                addressed_vulnerabilities=cves,
                security_benefit=benefit,
                operational_impact=impact,
                prerequisites=prerequisites,
                constraints=["Illustrative fixture; assess effects before actual application."],
                rationale="Fixed contract example; scores are not empirical measurements.",
            )
            for id_, action, benefit, impact, prerequisites, description in specs
        ]
    )


def run_fixtures(session: ArtifactSession):
    # The mode check prevents this demonstration from being recorded as a real CAMEL run in
    # provenance.
    if session.mode != "fixtures":
        raise ValueError("Fixture runs must explicitly use mode=fixtures")
    session.publish_runtime_evidence(json_payload(fixture_evidence(session)))
    # Always obtain the report through lookup so the published software/version evidence remains a
    # required dependency.
    report = session.lookup_vulnerabilities()
    session.publish_vulnerability_report(json_payload(report))
    candidates = fixture_candidates([v["cve_id"] for v in report["vulnerabilities"]])
    session.publish_candidate_strategies(json_payload(candidates))
    session.build_argumentation_graph()
    ranking = session.rank_graph()
    # The backend supplies the ranking. Try its first entry, advancing only after rejection. None
    # remains valid when no candidate is acceptable.
    selected = None
    for item in ranking["ranking"]:
        validation = session.validate_countermeasure(item["strategy_id"])
        if validation["valid"]:
            selected = item["strategy_id"]
            break
    session.publish_final_decision(
        selected,
        "Fixture contract run: first accepted ranked strategy, or no selection if none. "
        "All external backends are mocks; no CAMEL/LLM inference or remediation was executed.",
    )
    session.record_provenance()
    # A decision alone is insufficient: every required artifact must exist, and its file must match
    # the validated session object.
    return session.assert_complete()
