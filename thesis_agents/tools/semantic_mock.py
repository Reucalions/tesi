# Local validator based on available capabilities and explicit policies. It does not interpret
# ontologies, descriptions, or natural-language constraints; accepted means only these bounded
# checks passed. This module neither implements Tiny-ME nor executes the proposed countermeasure.
from thesis_agents.schemas import (
    CountermeasureCandidate,
    DecisionContext,
    SemanticValidationResult,
)
from thesis_agents.schemas.countermeasure import SID_GENERATOR_REQUIREMENTS

# Tool-defined requirements cannot be bypassed by omitting capabilities from a proposal. Upgrades
# also require a maintenance window.
REQUIRED_CAPABILITIES = {
    "upgrade": {"maintenance_window", "package_upgrade"},
    "isolate": {"network_isolation"},
    "block_deployment": {"deployment_control"},
    "monitor": {"monitoring"},
    "configure_sid_generator": set(SID_GENERATOR_REQUIREMENTS),
}


class MockSemanticTool:
    """Capability/policy checks only; does not implement Tiny-ME reasoning."""

    def validate_countermeasure(
        self, strategy: CountermeasureCandidate, context: DecisionContext
    ) -> SemanticValidationResult:
        # Combine mandatory action requirements with extra candidate prerequisites. Set difference
        # identifies missing capabilities.
        required = REQUIRED_CAPABILITIES[strategy.action] | set(strategy.prerequisites)
        missing = sorted(required - set(context.available_capabilities))
        conflicts = []
        # A feasible action may still be prohibited by scenario policy.
        if strategy.action in context.prohibited_actions:
            conflicts.append(f"Action prohibited by scenario: {strategy.action}")
        known_cves = {v.cve_id for v in context.vulnerabilities.vulnerabilities}
        # Recheck report linkage even though the session validates candidates, so the function
        # remains useful when called independently.
        if not set(strategy.addressed_vulnerabilities) <= known_cves:
            conflicts.append("Strategy references a vulnerability absent from the report")
        valid = not missing and not conflicts
        # The result schema checks consistency of flags, status, and lists. Explanation and backend
        # identify the simulated nature of this check.
        return SemanticValidationResult(
            strategy_id=strategy.id,
            valid=valid,
            status="accepted" if valid else "rejected",
            missing_requirements=missing,
            conflicts=conflicts,
            explanation=(
                "Local fixture requirements satisfied; this is not a Tiny-ME proof."
                if valid
                else "Local fixture requirements or policy not satisfied."
            ),
            backend="capability-policy-mock-v1",
        )
