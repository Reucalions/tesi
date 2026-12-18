# Provenance persistence backend for the prototype without Fabric. It receives a record built by
# ArtifactSession, serializes it, and confirms local storage; it computes no hashes or dependencies.
from pathlib import Path

from thesis_agents.schemas import ProvenanceRecord


class MockProvenanceTool:
    """Local JSON receipt; no ledger transaction or PROV-O conformance claim."""

    def __init__(self, output_dir: Path):
        # The session creates and verifies the directory before constructing the mock.
        self.output_dir = output_dir

    def record_provenance(self, record: ProvenanceRecord) -> dict:
        # Use a fixed filename within the run directory. Indentation and a trailing newline keep
        # output readable and support exact retry comparisons.
        path = self.output_dir / "provenance.json"
        payload = record.model_dump_json(indent=2) + "\n"
        if path.exists():
            # Idempotency: identical content means publication already succeeded. Different content
            # is a conflict and must not overwrite the file.
            if path.read_text() != payload:
                raise ValueError("A different provenance record already exists")
        else:
            # Exclusive mode 'x' prevents overwrites even if another writer creates the file after
            # the exists check but before open.
            with path.open("x", encoding="utf-8") as stream:
                stream.write(payload)
        # Minimal receipt returned to the agent: stored does not imply a blockchain commit.
        return {"run_id": record.run_id, "backend": record.backend, "stored": True}
