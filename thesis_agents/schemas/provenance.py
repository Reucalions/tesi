# Local provenance format: run entities, activities, and producers. This prepares for PROV-O/Fabric
# integration; it is neither a serialized ontology nor a set of blockchain transactions.
from typing import Literal

from .base import Identifier, Message, Text


class ProvenanceEntity(Message):
    # Link a logical artifact to its file and SHA-256 digest. The schema stores the digest as a
    # string; the session computes it from bytes.
    id: Identifier
    filename: Text
    sha256: Text


class ProvenanceActivity(Message):
    # used and generated contain entity IDs, linking outputs to consumed data. agent identifies the
    # role responsible for the domain activity.
    id: Identifier
    agent: Text
    used: list[Identifier]
    generated: list[Identifier]


class ProvenanceRecord(Message):
    # run_id distinguishes executions. mode and model distinguish actual CAMEL use, scripted test
    # inference, and model-free fixtures. created_at is recorded when the session is created, not
    # once per activity.
    run_id: Identifier
    mode: Literal["camel", "fixtures"]
    # The default preserves historical records. With MCP, this identifies the recording channel; the
    # separate receipt names the actual remote backend.
    backend: Text = "local-provenance-mock-v1"
    model: str | None
    created_at: Text
    entities: list[ProvenanceEntity]
    # List the input and seven domain outputs. Excluding this record's own hash avoids a circular
    # reference that cannot be stabilized this way.
    activities: list[ProvenanceActivity]
    agents: list[Text]
