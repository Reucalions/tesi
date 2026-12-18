"""Explicit, per-run CAMEL access to informational MCP tools, with bounded retrieval."""

import json
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from threading import Lock

from thesis_agents.knowledge.client import KnowledgeClient
from thesis_agents.knowledge.contracts import (
    DefensesQuery,
    ReadQuery,
    RelationsQuery,
    SearchQuery,
)

CURRENT_KNOWLEDGE = ContextVar("mitre_knowledge", default=None)
ROLES = {"VulnerabilityAgent", "CountermeasureAgent", "StrategicAgent", "SemanticPreparationAgent"}
PROMPT = """
The taxonomy_* tools provide the complete pinned MITRE reference snapshot via MCP.
Use taxonomy_search to find records, taxonomy_read to read original descriptions and
references, taxonomy_relations for graph links, taxonomy_defenses for published D3FEND
mappings, and taxonomy_status for coverage and versions. Paginate with next_offset.
Search is lexical retrieval, not a countermeasure ranking. Cite snapshot, source and
technique IDs when discussing retrieved information. Missing mappings mean no mapping
in these source versions. They do not establish that no defense exists. ATT&CK entries
are possible behaviors, never evidence of an observed attack. D3FEND mappings are
reference candidates, never proof of runtime applicability. Preserve configured
candidate bindings, policy, native reasoning and publication contracts. This reference
service does not add candidate bindings, execute mitigations or authorize actions.
You may consult it between the required domain tools within the available call budget.
"""


class KnowledgeTools:
    def __init__(self, binding, role):
        self.binding = binding
        self.role = role
        self.remaining = binding["profile"].max_calls_per_agent
        self._lock = Lock()

    def _call(self, name, request=None):
        # Reserve calls under the lock; failed requests consume the retrieval budget as well.
        with self._lock:
            if self.remaining <= 0:
                raise ValueError("Informational MCP call budget exhausted")
            self.remaining -= 1
        reply = self.binding["client"].call(name, request)
        self.binding["audit"](
            {
                "event": "agent_knowledge_lookup",
                "role": self.role,
                "tool": name,
                "request": request.model_dump() if request else {},
                "response": reply.model_dump(mode="json"),
            }
        )
        return reply.model_dump(mode="json")

    def taxonomy_status(self) -> dict:
        """Read releases, domains, record counts and source digests of the pinned snapshot."""
        return self._call("taxonomy_status")

    def taxonomy_search(
        self,
        query: str,
        catalog: str = "all",
        domain: str = "all",
        kind: str | None = None,
        include_inactive: bool = False,
        offset: int = 0,
        limit: int = 5,
    ) -> dict:
        """Search reference records across the selected catalog and domain.

        Args:
            query: Words or technique identifiers to search; all words must match.
            catalog: MITRE catalog, default all.
            domain: ATT&CK domain or d3fend, default all.
            kind: Optional STIX type or RDF class, for example attack-pattern or class.
            include_inactive: Include revoked and deprecated records when true.
            offset: Zero-based result offset.
            limit: Page size between 1 and 25.

        Returns:
            dict: Matching references with source hashes and next_offset.
        """
        return self._call(
            "taxonomy_search",
            SearchQuery(
                query=query,
                catalog=catalog,
                domain=domain,
                kind=kind,
                include_inactive=include_inactive,
                offset=offset,
                limit=limit,
            ),
        )

    def taxonomy_read(
        self,
        identifier: str,
        catalog: str = "all",
        domain: str = "all",
        offset: int = 0,
        limit: int = 6000,
    ) -> dict:
        """Read original JSON chunks, including descriptions and source references.

        Args:
            identifier: External technique ID, STIX ID, D3FEND URI or mapping ID.
            catalog: MITRE catalog, default all.
            domain: Select a domain when an identifier occurs in multiple domains.
            offset: Character offset into the canonical JSON, initially zero.
            limit: Chunk length between 1 and 12000 characters.

        Returns:
            dict: Original content chunk, full-record hash and next_offset.
        """
        return self._call(
            "taxonomy_read",
            ReadQuery(
                identifier=identifier, catalog=catalog, domain=domain, offset=offset, limit=limit
            ),
        )

    def taxonomy_relations(
        self,
        identifier: str,
        catalog: str = "all",
        domain: str = "all",
        direction: str = "both",
        predicate: str | None = None,
        offset: int = 0,
        limit: int = 5,
    ) -> dict:
        """Explore explicit STIX links and RDF triples; use read to inspect relation source records.

        Args:
            identifier: Technique, record ID or RDF URI.
            catalog: MITRE catalog, default all.
            domain: Domain filter; use d3fend for RDF.
            direction: incoming, outgoing or both.
            predicate: Optional exact STIX relation type or RDF predicate URI.
            offset: Result offset.
            limit: Page size between 1 and 25.

        Returns:
            dict: Paginated source graph links, not a claim about runtime observations.
        """
        return self._call(
            "taxonomy_relations",
            RelationsQuery(
                identifier=identifier,
                catalog=catalog,
                domain=domain,
                direction=direction,
                predicate=predicate,
                offset=offset,
                limit=limit,
            ),
        )

    def taxonomy_defenses(
        self, attack_id: str, domain: str = "enterprise", offset: int = 0, limit: int = 5
    ) -> dict:
        """Retrieve published D3FEND mappings. Tenant applicability remains pending.

        Args:
            attack_id: ATT&CK technique or subtechnique ID, for example T1190.
            domain: enterprise, mobile or ics; domains are never mixed.
            offset: Result offset.
            limit: Page size between 1 and 25.

        Returns:
            dict: Published inference references with artifacts and mapping IDs.
        """
        return self._call(
            "taxonomy_defenses",
            DefensesQuery(attack_id=attack_id, domain=domain, offset=offset, limit=limit),
        )

    def function_tools(self):
        from camel.toolkits import FunctionTool

        return [
            FunctionTool(getattr(self, name))
            for name in (
                "taxonomy_status",
                "taxonomy_search",
                "taxonomy_read",
                "taxonomy_relations",
                "taxonomy_defenses",
            )
        ]


@contextmanager
def connect_knowledge(profile, output, run_id=None):
    """One read-only MCP session per run; logs and agent memories remain tenant-local."""
    if profile is None:
        yield
        return
    if profile.connection.expected_kind != "real":
        raise ValueError("Complete MITRE knowledge requires a real informational backend")
    root, pending, mutex = Path(output), [], Lock()
    audit_path = root / "knowledge_events.jsonl"
    if audit_path.exists():
        raise ValueError("Knowledge audit already exists")

    def audit(event=None):
        with mutex:
            if event is not None:
                pending.append({"run_id": run_id, **event})
            if root.is_dir() and pending:
                actual_run = run_id
                if actual_run is None and (root / "execution.json").is_file():
                    actual_run = json.loads((root / "execution.json").read_bytes()).get("run_id")
                for event in pending:
                    event["run_id"] = event["run_id"] or actual_run
                with audit_path.open("a", encoding="utf-8") as stream:
                    stream.writelines(json.dumps(e, ensure_ascii=False) + "\n" for e in pending)
                pending.clear()

    try:
        with KnowledgeClient(profile, audit=audit) as client:
            audit({"event": "knowledge_snapshot", "status": client.status.model_dump(mode="json")})
            binding = {"profile": profile, "client": client, "audit": audit}
            token = CURRENT_KNOWLEDGE.set(binding)
            try:
                yield
            finally:
                # Restore the caller's context so another run cannot inherit this MCP binding.
                CURRENT_KNOWLEDGE.reset(token)
    finally:
        audit()
        if root.is_dir():
            with (root / "knowledge-profile.json").open("x", encoding="utf-8") as stream:
                stream.write(profile.model_dump_json(indent=2) + "\n")
