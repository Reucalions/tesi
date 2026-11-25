"""Explicit MCP readback -> local composition assessment over immutable sources."""

import json
from pathlib import Path
from threading import RLock

from thesis_agents.mcp.shared_client import SharedMCPProfile, SharedServicesClient
from thesis_agents.strategic.composition import (
    CompositionInputs,
    CompositionPlan,
    LocalCompositionCompatibility,
    NativeCompositionAssessment,
    composition_provenance,
    evaluate_composition,
    file_digest,
)
from thesis_agents.strategic.finalization_session import NativeStrategicFinalization


class NativeCompositionSession:
    """A separate operator/tool phase; it leaves the comparative eight-node DAG intact."""

    def __init__(
        self,
        *,
        native_finalization,
        runtime_evidence,
        plan,
        plan_sha256,
        compatibility,
        compatibility_sha256,
        shared_profile: SharedMCPProfile,
        tenant_id,
        output,
        audit=None,
    ):
        self._lock = RLock()
        self._failed, self._verified, self._artifact = False, False, None
        self.output = Path(output)
        self.profile = SharedMCPProfile.model_validate(shared_profile.model_dump())
        if self.profile.connection.expected_kind != "real":
            raise ValueError("Composition smoke requires real native backends")
        paths = {
            "native_finalization.json": Path(native_finalization),
            "runtime_evidence.json": Path(runtime_evidence),
            "plan.json": Path(plan),
        }
        if file_digest(paths["plan.json"]) != plan_sha256:
            raise ValueError("Composition plan digest differs")
        if compatibility is not None:
            paths["compatibility.json"] = Path(compatibility)
            if file_digest(paths["compatibility.json"]) != compatibility_sha256:
                raise ValueError("Composition compatibility digest differs")
        elif compatibility_sha256 is not None:
            raise ValueError("Compatibility digest without evidence")
        self._paths, self._raw = paths, {name: path.read_bytes() for name, path in paths.items()}
        final = NativeStrategicFinalization.model_validate_json(
            self._raw["native_finalization.json"]
        )
        if final.backend_kind != "real" or len(final.results) != 1:
            raise ValueError("Exactly one real native finalization required")
        self._native = final.results[0]
        if self._native.record.tenant_id != tenant_id:
            raise ValueError("Composition source belongs to another tenant")
        inputs = CompositionInputs(
            plan_json=self._raw["plan.json"].decode(),
            runtime_evidence_json=self._raw["runtime_evidence.json"].decode(),
            native_finalization=self._native,
            compatibility=LocalCompositionCompatibility.model_validate_json(
                self._raw["compatibility.json"]
            )
            if compatibility is not None
            else None,
        )
        self._expected = NativeCompositionAssessment(
            assessment_id=inputs.assessment_id,
            inputs=inputs,
            outcome=evaluate_composition(inputs),
        )
        self.audit = audit
        self.output.mkdir(exist_ok=False, parents=True)
        (self.output / "sources").mkdir()
        for name, raw in self._raw.items():
            (self.output / "sources" / name).write_bytes(raw)
        self._check()

    def _check(self):
        if self._failed:
            raise ValueError("Composition session has failed")
        for name, raw in self._raw.items():
            if (
                self._paths[name].read_bytes() != raw
                or (self.output / "sources" / name).read_bytes() != raw
            ):
                raise ValueError("Composition input changed")
        NativeCompositionAssessment.model_validate(self._expected.model_dump())

    def next_operation(self):
        if self._failed or self._artifact is not None:
            return None
        return {
            "tool": "reread_native_finalization"
            if not self._verified
            else "assess_predefined_composition"
        }

    def get_context(self) -> dict:
        """Return fixed order, native assessments and hypothetical state effects."""
        with self._lock:
            self._check()
            return {
                "plan": CompositionPlan.model_validate_json(self._raw["plan.json"]).model_dump(),
                "native_finalization": self._native.model_dump(mode="json", by_alias=True),
                "native_component_readback_verified": self._verified,
                "composition_ledger_publication": "not_performed",
                "action_execution": "not_performed",
                "next_operation": self.next_operation(),
            }

    def reread_native_finalization(self) -> dict:
        """Require an exact current MCP readback of the original tenant record and receipt."""
        with self._lock:
            try:
                self._check()
                if self.next_operation() != {"tool": "reread_native_finalization"}:
                    raise ValueError("Composition readback outside its fixed phase")
                record = self._native.record
                with SharedServicesClient(
                    self.profile,
                    finalization=True,
                    audit=self.audit,
                    stderr_path=self.output / "native-readback.stderr.log",
                ) as client:
                    readback = client.get_finalization(
                        record.document.ranking_decision_id, record.finalization_id
                    )
                if readback != self._native:
                    raise ValueError("Composition native readback differs from source")
                self._verified = True
                return dict(
                    finalization_id=record.finalization_id,
                    transaction_id=record.transaction_id,
                    exact_native_readback=True,
                    action_execution="not_performed",
                )
            except BaseException:
                self._failed = True
                raise

    def assess_predefined_composition(self) -> dict:
        """Publish the whole-plan assessment; never apply either action."""
        with self._lock:
            try:
                self._check()
                if self.next_operation() != {"tool": "assess_predefined_composition"}:
                    raise ValueError("Composition assessment requires prior MCP readback")
                self._artifact = self._expected.model_copy(deep=True)
                with (self.output / "native_predefined_composition.json").open("x") as stream:
                    stream.write(self._artifact.model_dump_json(indent=2, by_alias=True) + "\n")
                with (self.output / "provenance.json").open("x") as stream:
                    stream.write(
                        json.dumps(composition_provenance(self._artifact), indent=2) + "\n"
                    )
                return self.assert_complete().model_dump(mode="json", by_alias=True)
            except BaseException:
                self._failed = True
                raise

    def assert_complete(self):
        with self._lock:
            self._check()
            if self._artifact is None or not self._verified:
                raise ValueError("Composition assessment incomplete")
            stored = NativeCompositionAssessment.model_validate_json(
                (self.output / "native_predefined_composition.json").read_bytes()
            )
            if (
                stored != self._expected
                or stored != self._artifact
                or json.loads((self.output / "provenance.json").read_bytes())
                != composition_provenance(stored)
            ):
                raise ValueError("Composition artifact or provenance changed")
            return stored.model_copy(deep=True)
