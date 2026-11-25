"""Audited fixed controller over the same source and native session boundaries as CAMEL."""

import json
import os
import time
from datetime import UTC, datetime
from uuid import uuid4

from pydantic import BaseModel

from thesis_agents.mcp.client import digest
from thesis_agents.observability.metrics import record_controller_call
from thesis_agents.schemas import RuntimeEvidence, VulnerabilityReport

STAGE_TOOLS = {
    "preparation": {"prepare_argumentation"},
    "ranking": {"rank_remediations", "get_decision", "get_provenance", "publish_native_ranking"},
    "validation": {"validate_countermeasure", "publish_native_validation"},
    "recommendation": {"publish_native_recommendation"},
    "finalization": {"finalize_recommendation", "read_finalization", "publish_native_finalization"},
}
SOURCE_TOOLS = {
    "telemetry": {"collect_runtime_evidence", "publish_runtime_evidence"},
    "vulnerability": {"lookup_vulnerabilities", "publish_acquired_vulnerability_report"},
    "countermeasure": {"collect_countermeasure_context", "publish_catalog"},
}


class DeterministicController:
    policy = "fixed-plack-tool-sequence-v1"

    def __init__(self, root, run_id):
        self.path = root / "controller-events.jsonl"
        self.run_id = run_id
        self.controller_id = "controller-" + uuid4().hex

    def record(self, event, **details):
        with self.path.open("a") as stream:
            stream.write(
                json.dumps(
                    dict(
                        event=event,
                        run_id=self.run_id,
                        controller_id=self.controller_id,
                        pid=os.getpid(),
                        at=datetime.now(UTC).isoformat(),
                        policy=self.policy,
                        inference="not_performed",
                        invoker="deterministic-controller",
                        **details,
                    )
                )
                + "\n"
            )
        if event in {"tool_completed", "tool_failed"}:
            record_controller_call(
                details["stage"],
                details["tool"],
                details["elapsed_seconds"],
                "completed" if event == "tool_completed" else "failed",
            )

    def call(self, stage, session, name, **arguments):
        allowed = STAGE_TOOLS.get(stage, SOURCE_TOOLS.get(stage, set())) | {"get_context"}
        if name not in allowed:
            raise ValueError("Tool outside the fixed deterministic stage policy")
        started = time.monotonic()
        fields = dict(stage=stage, tool=name, arguments_sha256=digest(arguments))
        self.record("tool_started", **fields)
        try:
            result = getattr(session, name)(**arguments)
            payload = (
                result.model_dump(mode="json", by_alias=True)
                if isinstance(result, BaseModel)
                else result
            )
            self.record(
                "tool_completed",
                **fields,
                result_sha256=digest(payload),
                elapsed_seconds=time.monotonic() - started,
            )
            return result
        except BaseException as exc:
            self.record(
                "tool_failed",
                **fields,
                error_type=type(exc).__name__,
                elapsed_seconds=time.monotonic() - started,
            )
            raise

    def sources(self, session, dag, checks):
        validators = dict(checks)

        def telemetry():
            self.call("telemetry", session, "get_context")
            evidence = self.call("telemetry", session, "collect_runtime_evidence")
            self.call(
                "telemetry", session, "publish_runtime_evidence", payload=json.dumps(evidence)
            )

        def vulnerability():
            self.call("vulnerability", session, "get_context")
            self.call("vulnerability", session, "lookup_vulnerabilities")
            self.call("vulnerability", session, "publish_acquired_vulnerability_report")

        def countermeasure():
            self.call("countermeasure", session, "get_context")
            self.call("countermeasure", session, "collect_countermeasure_context")
            self.call("countermeasure", session, "publish_catalog")

        for stage, operation in [
            ("telemetry", telemetry),
            ("vulnerability", vulnerability),
            ("countermeasure", countermeasure),
        ]:
            dag.execute(stage, operation, validators[stage])
        return (
            session.require("runtime_evidence", RuntimeEvidence),
            session.require("vulnerability_report", VulnerabilityReport),
            session.require(
                "candidate_strategies", session.artifact_schema("candidate_strategies")
            ),
        )

    def finish(self, stage, session):
        if stage not in STAGE_TOOLS:
            raise ValueError("Unknown deterministic stage")
        self.call(stage, session, "get_context")
        if stage == "preparation":
            self.call(stage, session, "prepare_argumentation")
            return session.assert_complete()
        for _ in range(64):
            operation = session.next_operation()
            if operation is None:
                return session.assert_complete()
            arguments = dict(operation)
            self.call(stage, session, arguments.pop("tool"), **arguments)
        raise RuntimeError("Deterministic stage exceeded its bounded operation count")
