"""A bounded two-action dry-run plan over verified native component assessments.

Native semantic/operational assessments concern the individual actions. This
evaluator checks the declared order and state transitions separately; predicted
effects never grant capabilities, permissions or new observed software facts.
"""

import hashlib
from pathlib import Path
from typing import Literal

from pydantic import Field, StrictBool, model_validator

from thesis_agents.mcp.finalization_contracts import (
    FinalizationResponse,
    raw_digest,
    strict_json,
)
from thesis_agents.mcp.operational_contracts import Status
from thesis_agents.mcp.shared_contracts import Digest, WireModel
from thesis_agents.schemas.base import Text
from thesis_agents.schemas.telemetry import RuntimeEvidence


def file_digest(path):
    with Path(path).open("rb") as stream:
        return "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()


class PlackState(WireModel):
    session_version: Literal["0.34", "0.36"]
    sid_generator: Literal["library_default", "secure_override"]


class CompositionStep(WireModel):
    position: int = Field(strict=True, ge=1, le=2)
    strategy_id: Literal["S_PLACK_SECURE_SID", "S_PLACK_UPGRADE"]
    action: Literal["configure_sid_generator", "upgrade"]
    depends_on: list[int] = Field(max_length=1)
    requires_state: PlackState
    expected_state: PlackState
    compatibility_requirement: Literal["none", "same_application_override_across_upgrade"]


class CompositionPlan(WireModel):
    contract: Literal["predefined-plack-composition-v1"]
    plan_id: Literal["PLACK_SECURE_SID_THEN_UPGRADE"]
    version: Literal["1.0.0"]
    cve_id: Literal["CVE-2025-40923"]
    purpose: Text
    initial_state: PlackState
    steps: list[CompositionStep] = Field(min_length=2, max_length=2)
    effects_scope: Literal["hypothetical_after_successful_authorized_activation"]
    session_continuity_across_restart: Literal["not_verified"]
    action_execution: Literal["not_performed"]

    @model_validator(mode="after")
    def bounded_plan(self):
        # Version 1 supports this one reviewed plan, not arbitrary permutations.
        initial = PlackState(session_version="0.34", sid_generator="library_default")
        protected = PlackState(session_version="0.34", sid_generator="secure_override")
        upgraded = PlackState(session_version="0.36", sid_generator="secure_override")
        a, b = self.steps
        if (
            self.initial_state != initial
            or (a.position, a.strategy_id, a.action, a.depends_on)
            != (1, "S_PLACK_SECURE_SID", "configure_sid_generator", [])
            or (b.position, b.strategy_id, b.action, b.depends_on)
            != (2, "S_PLACK_UPGRADE", "upgrade", [1])
            or a.requires_state != initial
            or a.expected_state != protected
            or b.requires_state != protected
            or b.expected_state != upgraded
            or a.compatibility_requirement != "none"
            or b.compatibility_requirement != "same_application_override_across_upgrade"
        ):
            raise ValueError("Unsupported order, action, dependency or state effect for plan v1")
        return self


class LocalCompositionCompatibility(WireModel):
    contract: Literal["plack-composition-compatibility-v1"]
    bundle_manifest_sha256: Digest
    upgrade_evidence_sha256: Digest
    observed_baseline_sha256: Digest
    before_workaround_sha256: Digest
    after_workaround_sha256: Digest
    application_module_sha256: Digest
    observed_instance: Text
    telemetry_source_sha256: Digest
    before_version: Literal["0.34"] = "0.34"
    after_version: Literal["0.36"] = "0.36"
    same_application: Literal[True] = True
    override_active_before_and_after: Literal[True] = True
    same_install_prefix: Literal[True] = True
    fresh_process_activation: Literal[True] = True
    checked_session_requests: Literal[12] = 12
    scope: Literal["reused_local_preflight_same_application"] = (
        "reused_local_preflight_same_application"
    )
    session_continuity_across_restart: Literal["not_verified"] = "not_verified"
    action_execution: Literal["not_performed"] = "not_performed"


def load_composition_compatibility(bundle, expected_manifest_digest, telemetry_digest):
    """Check existing frozen bytes; never execute or overwrite historical scripts."""
    bundle = Path(bundle).resolve()
    manifest_path = bundle / "manifest.json"
    if file_digest(manifest_path) != expected_manifest_digest:
        raise ValueError("Composition bundle manifest changed")
    manifest = strict_json(manifest_path.read_text())
    for name, digest in manifest["files"].items():
        path = (bundle / name).resolve()
        if not path.is_relative_to(bundle) or file_digest(path) != "sha256:" + digest:
            raise ValueError("Composition bundle file changed or escaped its root")
    telemetry_path = bundle / "sources/source-integration/baseline/otel.ndjson"
    if file_digest(telemetry_path) != telemetry_digest:
        raise ValueError("Compatibility telemetry source differs from the frozen bundle")
    upgrade_root = bundle / "sources/upgrade"
    proof_path = upgrade_root / "upgrade-evidence.json"
    proof = strict_json(proof_path.read_text())
    if (
        file_digest(proof_path) != "sha256:" + manifest["upgrade_preflight_sha256"]
        or proof["contract"] != "plack-local-upgrade-evidence-v1"
        or proof["status"] != "verified-local-preflight"
        or not proof["same_install_prefix"]
        or (proof["source_version"], proof["target_version"]) != ("0.34", "0.36")
    ):
        raise ValueError("No verified local upgrade with a preserved installation prefix")
    for name, digest in proof["files"].items():
        path = (upgrade_root / name).resolve()
        if not path.is_relative_to(upgrade_root) or file_digest(path) != "sha256:" + digest:
            raise ValueError("Upgrade compatibility evidence changed")
    baseline_path = bundle / "sources/workload/baseline.json"
    baseline = strict_json(baseline_path.read_text())
    expected_app = proof["application_module_sha256"]
    if (
        baseline["software"]["version"] != "0.34"
        or baseline["mode"] != "baseline"
        or baseline["generator_calls"]
        or baseline["service_instance_id"] != manifest["observed_instance"]
        or baseline["configuration"]["application_module"]["sha256"] != expected_app
        or baseline["perl"] != proof["perl"]
    ):
        raise ValueError("Upgrade preflight is not bound to the observed application/runtime")
    reports = []
    for phase, version in [("before", "0.34"), ("after", "0.36")]:
        path = upgrade_root / phase / "workaround.json"
        report = strict_json(path.read_text())
        requests = report["requests"]
        calls = report["generator_calls"]
        if (
            report["mode"] != "workaround"
            or report["software"]["version"] != version
            or report["configuration"]["application_module"]["sha256"] != expected_app
            or report["configuration"]["activation"] != "fresh-process-start"
            or report["perl"] != baseline["perl"]
            or len(requests) != 6
            or len(calls) != 3
            or len(set(calls)) != 3
            or any(row["status"] != 200 for row in requests)
        ):
            raise ValueError("Secure override compatibility is not established in both versions")
        for index in range(3):
            first, second = requests[index * 2 : index * 2 + 2]
            if (
                (first["session"], first["visit"], second["session"], second["visit"])
                != (index + 1, 1, index + 1, 2)
                or first["sid_sha256"] != second["sid_sha256"]
                or calls[index] != first["sid_sha256"]
            ):
                raise ValueError("Override callback/cookie roundtrip evidence differs")
        reports.append(path)
    return LocalCompositionCompatibility(
        contract="plack-composition-compatibility-v1",
        bundle_manifest_sha256=expected_manifest_digest,
        upgrade_evidence_sha256=file_digest(proof_path),
        observed_baseline_sha256=file_digest(baseline_path),
        before_workaround_sha256=file_digest(reports[0]),
        after_workaround_sha256=file_digest(reports[1]),
        application_module_sha256="sha256:" + expected_app,
        observed_instance=baseline["service_instance_id"],
        telemetry_source_sha256=telemetry_digest,
    )


class CompositionInputs(WireModel):
    plan_json: str
    runtime_evidence_json: str
    native_finalization: FinalizationResponse
    compatibility: LocalCompositionCompatibility | None

    @property
    def plan(self):
        return CompositionPlan.model_validate(strict_json(self.plan_json))

    @property
    def runtime(self):
        return RuntimeEvidence.model_validate(strict_json(self.runtime_evidence_json))

    @property
    def assessment_id(self):
        return "CMP_" + raw_digest(self.model_dump_json())[7:]

    @model_validator(mode="after")
    def correlate(self):
        plan, runtime, doc = self.plan, self.runtime, self.native_finalization.record.document
        observed = [(s.package, s.version) for s in runtime.software]
        if (
            doc.recommendation.cve_id != plan.cve_id
            or doc.source_digests["runtime_evidence"] != raw_digest(self.runtime_evidence_json)
            or observed != [("Plack::Middleware::Session", plan.initial_state.session_version)]
            or runtime.telemetry is None
            or {c.validation.strategy_id for c in doc.recommendation.candidates}
            != {s.strategy_id for s in plan.steps}
        ):
            raise ValueError("Composition plan differs from finalized evidence/CVE/candidates")
        for step in plan.steps:
            row = next(
                c
                for c in doc.recommendation.candidates
                if c.validation.strategy_id == step.strategy_id
            )
            if row.validation.request.operational_context.action != step.action:
                raise ValueError("Composition action differs from native component assessment")
        if self.compatibility and (
            self.compatibility.observed_instance != runtime.telemetry.query.service_instance_id
            or self.compatibility.telemetry_source_sha256
            != "sha256:" + runtime.telemetry.source_sha256
        ):
            raise ValueError("Compatibility evidence belongs to another observed application")
        return self


class CompositionStepAssessment(WireModel):
    position: int
    strategy_id: str
    native_semantic_status: str
    native_operational_status: Status
    native_effective_status: Status
    prohibited_action: StrictBool
    missing_capabilities: list[Text]
    required_capabilities: list[Text]
    status: Literal[
        "accepted",
        "rejected",
        "requires_prerequisites",
        "requires_review",
        "blocked_by_previous_step",
    ]
    reason_codes: list[Text]
    state_before: PlackState
    expected_state_after: PlackState | None


class CompositionOutcome(WireModel):
    status: Status
    whole_plan_acceptable: StrictBool
    acceptable_prefix_length: int = Field(strict=True, ge=0, le=2)
    first_blocking_step: int | None
    steps: list[CompositionStepAssessment]
    expected_final_state: PlackState | None
    action_execution: Literal["not_performed"] = "not_performed"
    effects_scope: Literal["hypothetical_after_successful_authorized_activation"] = (
        "hypothetical_after_successful_authorized_activation"
    )


def evaluate_composition(inputs: CompositionInputs):
    """Combine native eligibility with explicit dependency and transition checks."""
    inputs = CompositionInputs.model_validate(inputs.model_dump())
    plan, doc = inputs.plan, inputs.native_finalization.record.document
    rows = {r.validation.strategy_id: r for r in doc.recommendation.candidates}
    state, result, prefix, blocking, overall = plan.initial_state, [], 0, None, "accepted"
    for step in plan.steps:
        row = rows[step.strategy_id]
        response = row.validation.response
        operational = response.operational
        reasons = []
        status = response.effective_status
        if blocking is not None:
            status, reasons = "blocked_by_previous_step", ["previous_step_not_acceptable"]
        else:
            if response.status != "accepted":
                reasons.append("native_semantic_not_accepted")
            if operational.prohibited_action:
                reasons.append("policy_prohibits_action")
            if operational.missing_capabilities:
                reasons.append("native_missing_capabilities")
            if operational.unassessed_constraints:
                reasons.append("native_unassessed_constraints")
            if state != step.requires_state:
                status = "rejected"
                reasons.append("incompatible_preceding_state")
            if step.position == 1 and inputs.compatibility is None:
                reasons.append("observed_generator_configuration_not_verified")
                if status == "accepted":
                    status = "requires_review"
            if step.compatibility_requirement != "none" and inputs.compatibility is None:
                reasons.append("override_upgrade_compatibility_not_verified")
                if status == "accepted":
                    status = "requires_review"
            if status != "accepted":
                blocking, overall = step.position, status
        after = step.expected_state if status == "accepted" else None
        result.append(
            CompositionStepAssessment(
                position=step.position,
                strategy_id=step.strategy_id,
                native_semantic_status=response.status,
                native_operational_status=operational.status,
                native_effective_status=response.effective_status,
                prohibited_action=operational.prohibited_action,
                missing_capabilities=operational.missing_capabilities,
                required_capabilities=operational.required_capabilities,
                status=status,
                reason_codes=reasons,
                state_before=state,
                expected_state_after=after,
            )
        )
        if after is not None:
            state, prefix = after, prefix + 1
    return CompositionOutcome(
        status=overall,
        whole_plan_acceptable=blocking is None,
        acceptable_prefix_length=prefix,
        first_blocking_step=blocking,
        steps=result,
        expected_final_state=state if blocking is None else None,
    )


class NativeCompositionAssessment(WireModel):
    contract: Literal["native-predefined-composition-assessment-v1"] = (
        "native-predefined-composition-assessment-v1"
    )
    assessment_id: Text
    inputs: CompositionInputs
    outcome: CompositionOutcome
    evaluator: Literal["framework_predefined_composition_v1"] = (
        "framework_predefined_composition_v1"
    )
    native_reasoning_scope: Literal["individual_actions_in_original_tenant_context"] = (
        "individual_actions_in_original_tenant_context"
    )
    provenance_scope: Literal["local_artifact_linked_to_verified_fabric_finalization"] = (
        "local_artifact_linked_to_verified_fabric_finalization"
    )
    composition_ledger_publication: Literal["not_performed"] = "not_performed"
    action_execution: Literal["not_performed"] = "not_performed"

    @model_validator(mode="after")
    def verified_result(self):
        if self.assessment_id != self.inputs.assessment_id or self.outcome != evaluate_composition(
            self.inputs
        ):
            raise ValueError("Composition outcome differs from native inputs or state transitions")
        return self


def composition_provenance(assessment: NativeCompositionAssessment):
    """Local PROV-O link; does not claim a separate composition commit on Fabric."""
    inputs = assessment.inputs
    native = inputs.native_finalization
    record = native.record
    entity = f"urn:cti:composition:{assessment.assessment_id}"
    parent = f"urn:cti:recommendation:{record.finalization_id}"
    return {
        "contract": "local-composition-provenance-v1",
        "entities": [
            {
                "id": entity,
                "type": "prov:Entity",
                "attributes": {
                    "assessment_sha256": raw_digest(assessment.model_dump_json()),
                    "plan_sha256": raw_digest(inputs.plan_json),
                    "runtime_evidence_sha256": raw_digest(inputs.runtime_evidence_json),
                    "compatibility_sha256": raw_digest(inputs.compatibility.model_dump_json())
                    if inputs.compatibility
                    else None,
                    "tenant_id": record.tenant_id,
                    "run_id": record.document.run_id,
                    "action_execution": "not_performed",
                    "composition_ledger_publication": "not_performed",
                },
            },
            {
                "id": parent,
                "type": "prov:Entity",
                "attributes": {
                    "document_sha256": record.document_sha256,
                    "transaction_id": record.transaction_id,
                    "block_number": native.commit.block_number,
                },
            },
        ],
        "relations": [{"subject": entity, "predicate": "prov:wasDerivedFrom", "object": parent}],
    }
