"""Typed MCP client with discovery, input validation and a pinned snapshot identity."""

from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from thesis_agents.knowledge.acquire import canonical, sha256
from thesis_agents.knowledge.contracts import (
    QUERIES,
    SERVER_NAME,
    KnowledgeReply,
    Model,
    knowledge_contracts,
)
from thesis_agents.mcp.client import MCPClient, MCPError
from thesis_agents.mcp.settings import MCPConnectionSettings


class KnowledgeProfile(Model):
    contract: Literal["mitre-knowledge-profile-v1"] = "mitre-knowledge-profile-v1"
    connection: MCPConnectionSettings
    snapshot_id: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    max_calls_per_agent: int = Field(default=6, ge=1, le=30)

    @model_validator(mode="after")
    def real_only(self):
        if self.connection.expected_kind != "real":
            raise ValueError("Knowledge service requires a real dataset backend")
        return self

    @classmethod
    def load(cls, path: Path):
        return cls.model_validate_json(path.read_bytes())


class KnowledgeClient:
    def __init__(self, profile: KnowledgeProfile, *, audit=None, stderr_path=None):
        self.profile = KnowledgeProfile.model_validate(profile.model_dump())
        self.client = MCPClient(
            profile.connection,
            contracts=knowledge_contracts(),
            audit=audit,
            stderr_path=stderr_path,
        )

    def __enter__(self):
        self.client.__enter__()
        try:
            if self.client.server_info["name"] != SERVER_NAME:
                raise MCPError("Unexpected MITRE knowledge server")
            self.status = self.call("taxonomy_status")
        except BaseException:
            self.client.__exit__(None, None, None)
            raise
        return self

    def __exit__(self, *exc):
        return self.client.__exit__(*exc)

    def call(self, name, request=None):
        if name == "taxonomy_status":
            if request is not None:
                raise ValueError("Status has no input")
            arguments, query = {}, {}
        else:
            model = QUERIES[name]
            request = model.model_validate(
                request if isinstance(request, dict) else request.model_dump()
            )
            query = request.model_dump(mode="json")
            arguments = {"request": query}

        def parse(payload):
            reply = KnowledgeReply.model_validate(payload)
            if (
                reply.snapshot_id != self.profile.snapshot_id
                or reply.operation != name.removeprefix("taxonomy_")
                or reply.query_sha256 != sha256(canonical(query))
            ):
                raise ValueError("Knowledge reply does not match pinned query/snapshot")
            return reply

        return self.client.call_tool(name, arguments, parse)
