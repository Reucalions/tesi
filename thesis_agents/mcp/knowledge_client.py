"""Operator knowledge deployment through a separate, bounded MCP authority."""

import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from thesis_agents.mcp.client import MCPClient, MCPError
from thesis_agents.mcp.finalization_contracts import CommitReceipt
from thesis_agents.mcp.shared_contracts import WireModel


class OntologyReadback(WireModel):
    contract: Literal["ontology-readback-v1"]
    ontology_key: str
    sha256: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    size_bytes: int = Field(gt=0)
    content: str
    role: str

    @model_validator(mode="after")
    def verify_bytes(self):
        raw = self.content.encode()
        if (
            self.size_bytes != len(raw)
            or self.sha256 != "sha256:" + hashlib.sha256(raw).hexdigest()
        ):
            raise ValueError("Ontology readback digest or size mismatch")
        return self


class OntologyPublication(OntologyReadback):
    contract: Literal["ontology-publication-v1"]
    disposition: Literal["created", "already-present"]
    commit: CommitReceipt | None = None

    @model_validator(mode="after")
    def require_commit(self):
        if (self.disposition == "created") != (self.commit is not None):
            raise ValueError("New publication requires an explicit Fabric commit")
        return self


class KnowledgeDeploymentClient:
    """Kept separate from the four decision tools available to ordinary agents."""

    def __init__(self, profile, *, audit=None, stderr_path=None):
        self.profile = profile
        snapshot = json.loads(
            (Path(__file__).parents[1] / "data/shared-knowledge-schemas-v1.json").read_bytes()
        )
        self.client = MCPClient(
            profile.connection,
            contracts={name: (row["input"], row["output"]) for name, row in snapshot.items()},
            audit=audit,
            stderr_path=stderr_path,
        )

    def __enter__(self):
        self.client.__enter__()
        if self.client.server_info["name"] != self.profile.server_name:
            self.client.__exit__(None, None, None)
            raise MCPError("Unexpected knowledge bridge")
        return self

    def __exit__(self, *exc):
        return self.client.__exit__(*exc)

    def call(self, action, arguments, verify):
        def parse(envelope):
            if (
                set(envelope) != {"ok", "action", "payload"}
                or envelope["ok"] is not True
                or envelope["action"] != action
            ):
                raise ValueError("Knowledge tool envelope mismatch")
            return verify(envelope["payload"])

        return self.client.call_tool(action, arguments, parse)

    def publish_ontology(self, key, content, role):
        sha = "sha256:" + hashlib.sha256(content.encode()).hexdigest()

        def verify(payload):
            response = OntologyPublication.model_validate(payload)
            if (response.ontology_key, response.content, response.role, response.sha256) != (
                key,
                content,
                role,
                sha,
            ):
                raise ValueError("Publication differs from requested ontology")
            return response

        return self.call(
            "publish_ontology", {"ontology_key": key, "content": content, "sha256": sha}, verify
        )

    def read_ontology(self, key, content, role):
        def verify(payload):
            response = OntologyReadback.model_validate(payload)
            if (response.ontology_key, response.content, response.role) != (key, content, role):
                raise ValueError("Readback differs from configured ontology")
            return response

        return self.call("read_ontology", {"ontology_key": key}, verify)
