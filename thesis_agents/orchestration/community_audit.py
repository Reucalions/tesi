"""Optional per-process CAMEL audit; never shared domain state or model memory."""

import hashlib
import json
import os
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from uuid import uuid4

_ACTIVE = ContextVar("camel_community_audit", default=None)


class CommunityAudit:
    def __init__(self, output, tenant):
        self.output, self.tenant = output, tenant
        self.community_id = "community-" + uuid4().hex
        self.agents = []
        self.memories = {}
        self.path = output / "agent-events.jsonl"

    def record(self, event, **details):
        with self.path.open("a") as stream:
            stream.write(
                json.dumps(
                    dict(
                        event=event,
                        tenant_id=self.tenant,
                        community_id=self.community_id,
                        pid=os.getpid(),
                        at=datetime.now(UTC).isoformat(),
                        **details,
                    ),
                    default=str,
                )
                + "\n"
            )

    def created(self, agent):
        memory = id(agent.memory)
        if memory in self.memories:
            raise ValueError("CAMEL agents must have distinct memory objects")
        self.memories[memory] = agent.memory  # Retain references to prevent address reuse.
        self.agents.append(agent)
        self.record(
            "agent_created",
            agent_id=agent.agent_id,
            role=agent.role_name,
            memory_id="memory-" + uuid4().hex,
            memory_shared=False,
            summarize_threshold=agent.summarize_threshold,
        )

    def tool(self, agent, name, arguments, result, call_id):
        def digest(value):
            return hashlib.sha256(
                json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).encode()
            ).hexdigest()

        details = dict(
            agent_id=agent.agent_id,
            role=agent.role_name,
            tool=name,
            call_id=call_id,
            arguments_sha256=digest(arguments),
            result_sha256=digest(result),
        )
        if name == "get_context" and isinstance(result, dict):
            details["run_id"] = result.get("run_id")
            details["artifact_sha256"] = {
                k: digest(v) for k, v in result.get("artifacts", {}).items()
            }
        self.record("agent_tool_call", **details)


@contextmanager
def audit_community(output, tenant):
    audit = CommunityAudit(output, tenant)
    token = _ACTIVE.set(audit)
    audit.record("community_started")
    try:
        yield audit
    finally:
        audit.record("community_stopped", agents=len(audit.agents), memories=len(audit.memories))
        _ACTIVE.reset(token)


def observe_agent(agent):
    audit = _ACTIVE.get()
    if audit is not None:
        audit.created(agent)


def observe_tool(agent, name, arguments, result, call_id):
    audit = _ACTIVE.get()
    if audit is not None:
        audit.tool(agent, name, arguments, result, call_id)
