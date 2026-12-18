# SDK integration tests use actual CAMEL agents and Workforce with a scripted local inference
# backend. They check scheduling, tool calls, and artifact delivery, not model intelligence.
# Production mocks are unchanged to make tests deterministic.
"""Real CAMEL orchestration and tool dispatch, scripted inference ONLY for testing.

This verifies SDK integration without a network call. It is not an LLM evaluation.
"""

import ast
import json
import re
from collections import defaultdict

from camel.models.stub_model import StubModel
from camel.types import ChatCompletion, ModelType

from thesis_agents.fixtures import fixture_candidates, fixture_evidence
from thesis_agents.orchestration.artifacts import ArtifactSession
from thesis_agents.orchestration.workforce import run_camel
from thesis_agents.schemas import (
    CandidateStrategies,
    RankingResult,
    RuntimeEvidence,
    VulnerabilityReport,
)
from thesis_agents.schemas.telemetry_source import TelemetryInput


class ScriptedToolModel(StubModel):
    # Test-only backend with the SDK's synchronous/asynchronous interface. It generates tool
    # requests; ChatAgent executes them against the real session.
    def __init__(self, session):
        # steps stores the next operation per role; tool_calls records requests; received_contexts
        # captures what the model actually receives from CAMEL.
        super().__init__(ModelType.STUB)
        self.session = session
        self.steps = defaultdict(int)
        self.tool_calls = []
        self.received_contexts = {}

    @property
    def token_limit(self):
        # The SDK stub defaults to a tiny window that drops get_context's schemas.
        # Keep tool responses in memory so this test observes the actual handoff.
        return 128_000

    def _run(self, messages, response_format=None, tools=None):
        # Identify roles by their tool lists rather than random UUIDs. Management models have no
        # tools and receive an assignment prompt instead.
        tool_names = {t["function"]["name"] for t in tools or []}
        strategic = "You are StrategicAgent." in str(messages[0].get("content", ""))
        countermeasure = "You are CountermeasureAgent." in str(messages[0].get("content", ""))
        if not tool_names and not strategic and not countermeasure:
            # Extract worker IDs from the SDK-generated prompt instead of hardcoding UUIDs,
            # exercising actual Workforce assignment.
            prompt = messages[-1]["content"]
            workers = dict(re.findall(r"<([^>]+)>:<([A-Za-z]+Agent):", prompt))
            roles = {role: id_ for id_, role in workers.items()}
            tasks = re.findall(r"Task ID: ([^\n]+)\nContent: ([A-Za-z]+Agent):", prompt)
            assert tasks and roles, f"Unexpected management request: {prompt[:160]}"
            payload = {
                "assignments": [
                    {"task_id": task_id, "assignee_id": roles[role], "dependencies": []}
                    for task_id, role in tasks
                ]
            }
            return self._completion(content=json.dumps(payload))

        if "publish_runtime_evidence" in tool_names:
            # Each role calls get_context before its publication tools. Fixed payloads replace only
            # data generation inside the test.
            role = "telemetry"
            if isinstance(self.session.case, TelemetryInput):
                script = [("get_context", {}), ("collect_runtime_evidence", {})]
                if self.session._telemetry_evidence is not None:
                    script.append(
                        (
                            "publish_runtime_evidence",
                            {"payload": self.session._telemetry_evidence.model_dump(mode="json")},
                        )
                    )
            else:
                script = [
                    ("get_context", {}),
                    (
                        "publish_runtime_evidence",
                        {"payload": fixture_evidence(self.session).model_dump(mode="json")},
                    ),
                ]
        elif "publish_vulnerability_report" in tool_names:
            role = "vulnerability"
            script = [("get_context", {}), ("lookup_vulnerabilities", {})]
            if self.session._lookup is not None:
                # Build the report only after lookup executes. The test neither populates the cache
                # nor calls the KG backend directly.
                script.append(
                    (
                        "publish_vulnerability_report",
                        {"payload": self.session._lookup.model_dump(mode="json")},
                    )
                )
                publication = next(
                    tool
                    for tool in tools
                    if tool["function"]["name"] == "publish_vulnerability_report"
                )
                if not publication["function"]["parameters"].get("properties"):
                    script[-1] = ("publish_vulnerability_report", {})
        elif "publish_candidate_strategies" in tool_names or (
            "You are CountermeasureAgent." in str(messages[0].get("content", ""))
        ):
            role = "countermeasure"
            report = self.session.require("vulnerability_report", VulnerabilityReport)
            script = [
                ("get_context", {}),
                (
                    "publish_candidate_strategies",
                    {
                        "payload": fixture_candidates(
                            [v.cve_id for v in report.vulnerabilities]
                        ).model_dump(mode="json")
                    },
                ),
            ]
            if self.session.supply_chain_tool is not None:
                script[1:1] = [("collect_countermeasure_context", {}), ("get_context", {})]
            if report.package_assessment is not None:
                script[1:1] = [("prepare_package_verification", {}), ("get_context", {})]
                context = self.session._package_verification_context
                if context is not None and context.verification_requests:
                    script[-1][1]["payload"]["verification_requests"] = [
                        request.model_dump(mode="json") for request in context.verification_requests
                    ]
        else:
            role = "strategic"
            script = [
                ("get_context", {}),
                ("build_argumentation_graph", {}),
                ("rank_graph", {}),
            ]
            if "ranking" in self.session._artifacts:
                # Use only results of tools already executed by CAMEL: inspect prior attempts and
                # propose the next candidate after rejection.
                ranking = self.session.require("ranking", RankingResult).ranking
                attempts = self.session._validation.validations
                accepted = next((v.strategy_id for v in attempts if v.valid), None)
                script.extend(
                    ("validate_countermeasure", {"strategy_id": v.strategy_id}) for v in attempts
                )
                if accepted is None and len(attempts) < len(ranking):
                    script.append(
                        (
                            "validate_countermeasure",
                            {"strategy_id": ranking[len(attempts)].strategy_id},
                        )
                    )
                script.extend(
                    [
                        (
                            "publish_final_decision",
                            {
                                "selected_strategy_id": accepted,
                                "explanation": "Scripted inference test; real CAMEL tool dispatch.",
                            },
                        ),
                        ("record_provenance", {}),
                    ]
                )
        step = self.steps[role]
        if step == 1 or (
            role == "countermeasure" and self.session.supply_chain_tool is not None and step == 3
        ):
            # Inspect the actual tool response delivered to model memory through CAMEL. Reading
            # session.get_context() directly here would bypass SDK delivery and would not
            # demonstrate that StrategicAgent received all three artifacts.
            context_messages = [message for message in messages if message.get("role") == "tool"]
            assert context_messages, "CAMEL must deliver the get_context tool response"
            context_message = context_messages[-1]
            content = context_message["content"]
            try:
                self.received_contexts[role] = json.loads(content)
            except json.JSONDecodeError:
                # The SDK may render results as Python dictionary representations. literal_eval
                # reads literals without executing code.
                self.received_contexts[role] = ast.literal_eval(content)
        self.steps[role] += 1
        if step >= len(script):
            # A minimal management TaskResult lets CAMEL finish the task. Authoritative outputs were
            # already published through the preceding tools.
            return self._completion(content=json.dumps({"content": "{}", "failed": False}))
        name, arguments = script[step]
        self.tool_calls.append(name)
        return self._completion(
            tool_calls=[
                {
                    "id": f"call-{role}-{step}",
                    "type": "function",
                    "function": {"name": name, "arguments": json.dumps(arguments)},
                }
            ]
        )

    async def _arun(self, messages, response_format=None, tools=None):
        # Asynchronous worker calls use the same deterministic script.
        return self._run(messages, response_format, tools)

    @staticmethod
    def _completion(content=None, tool_calls=None):
        # Construct the ChatCompletion expected by CAMEL. finish_reason distinguishes a tool request
        # from a final response. Token counts and timestamps are synthetic, not actual inference
        # measurements.
        message = {"role": "assistant", "content": content}
        if tool_calls:
            message["tool_calls"] = tool_calls
        return ChatCompletion.model_validate(
            {
                "id": "scripted-test",
                "model": "stub",
                "object": "chat.completion",
                "created": 0,
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "tool_calls" if tool_calls else "stop",
                        "message": message,
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
            }
        )


def test_real_workforce_dispatches_four_agents_and_publishes_artifacts(case, tmp_path):
    # Exercise every worker and compare the three models delivered to StrategicAgent against
    # validated artifacts, including producers and retained evidence.
    session = ArtifactSession(case, tmp_path, mode="camel", model="scripted-test-only")
    backend = ScriptedToolModel(session)
    result = run_camel(session, lambda: backend)
    assert result.selected_strategy_id == "S_UPGRADE"
    assert result.explanation_method == "artifact-derived-v1"
    assert result.agent_commentary.text == "Scripted inference test; real CAMEL tool dispatch."
    assert result.agent_commentary.text not in result.explanation
    producers = {s.producer for c in result.explanation_claims for s in c.sources}
    assert producers == {
        "StaticTelemetry",
        "TelemetryAgent",
        "VulnerabilityAgent",
        "CountermeasureAgent",
        "StrategicAgent",
    }
    assert set(backend.steps) == {"telemetry", "vulnerability", "countermeasure", "strategic"}
    assert backend.tool_calls.count("lookup_vulnerabilities") == 1
    assert backend.tool_calls.count("rank_graph") == 1
    assert backend.tool_calls.count("record_provenance") == 1
    context = backend.received_contexts["strategic"]
    expected = {
        "runtime_evidence": (RuntimeEvidence, "TelemetryAgent"),
        "vulnerability_report": (VulnerabilityReport, "VulnerabilityAgent"),
        "candidate_strategies": (CandidateStrategies, "CountermeasureAgent"),
    }
    for name, (schema, producer) in expected.items():
        assert schema.model_validate(context["artifacts"][name]) == session.require(name, schema)
        assert context["artifact_producers"][name] == producer
    runtime = context["artifacts"]["runtime_evidence"]
    assert runtime == backend.received_contexts["vulnerability"]["artifacts"]["runtime_evidence"]
    assert runtime == backend.received_contexts["countermeasure"]["artifacts"]["runtime_evidence"]
    assert (
        context["artifacts"]["vulnerability_report"]
        == (backend.received_contexts["countermeasure"]["artifacts"]["vulnerability_report"])
    )
    assert result.evidence_ids == [s["evidence_id"] for s in runtime["software"]]


def test_pipeline_retries_missing_publications_without_replacing_evidence(case, tmp_path):
    class EarlyExitModel(ScriptedToolModel):
        stopped_early = 0
        retry_read_context = False

        def _run(self, messages, response_format=None, tools=None):
            names = {t["function"]["name"] for t in tools or []}
            if "publish_final_decision" in names and self.steps["strategic"] == 4:
                if self.stopped_early < 2:
                    self.stopped_early += 1
                    self.before_retry = {
                        p.name: p.read_bytes() for p in self.session.output_dir.glob("*.json")
                    }
                    return self._completion(content='{"content": "Done", "failed": false}')
            if names == {"get_context"} and self.stopped_early == 2 and not self.retry_read_context:
                assert any(
                    "Remaining artifacts: final_decision, provenance" in str(m.get("content"))
                    for m in messages
                )
                self.retry_read_context = True
                return self._completion(
                    tool_calls=[
                        {
                            "id": "retry-context",
                            "type": "function",
                            "function": {"name": "get_context", "arguments": "{}"},
                        }
                    ]
                )
            return super()._run(messages, response_format, tools)

    session = ArtifactSession(case, tmp_path, mode="camel", model="scripted-test-only")
    backend = EarlyExitModel(session)
    result = run_camel(session, lambda: backend)
    assert result.selected_strategy_id == "S_UPGRADE"
    assert backend.retry_read_context
    assert backend.tool_calls.count("rank_graph") == 1
    assert backend.tool_calls.count("record_provenance") == 1
    for name, content in backend.before_retry.items():
        assert (tmp_path / name).read_bytes() == content
