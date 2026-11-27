"""Read-only MCP service. Startup verifies all source bytes and the derived index."""

import argparse
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from thesis_agents.knowledge.contracts import (
    SERVER_NAME,
    DefensesQuery,
    KnowledgeReply,
    ReadQuery,
    RelationsQuery,
    SearchQuery,
)
from thesis_agents.knowledge.index import KnowledgeStore

READ_ONLY = ToolAnnotations(
    readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False
)


def create_server(snapshot: Path, *, expected_snapshot=None, host="127.0.0.1", port=8010):
    store = KnowledgeStore(snapshot, expected_snapshot)
    server = FastMCP(SERVER_NAME, host=host, port=port, json_response=True, log_level="WARNING")

    @server.tool(annotations=READ_ONLY)
    def taxonomy_status() -> KnowledgeReply:
        """Report pinned releases, complete coverage, source hashes and read-only status."""
        return store.status()

    @server.tool(annotations=READ_ONLY)
    def taxonomy_search(request: SearchQuery) -> KnowledgeReply:
        """Lexical search across all records; results are references, not observed attacks."""
        return store.search(request)

    @server.tool(annotations=READ_ONLY)
    def taxonomy_read(request: ReadQuery) -> KnowledgeReply:
        """Read a complete original record as paginated canonical JSON. Offsets are characters."""
        return store.read(request)

    @server.tool(annotations=READ_ONLY)
    def taxonomy_relations(request: RelationsQuery) -> KnowledgeReply:
        """Explore explicit STIX relationships or RDF triples, including incoming links."""
        return store.relations(request)

    @server.tool(annotations=READ_ONLY)
    def taxonomy_defenses(request: DefensesQuery) -> KnowledgeReply:
        """Find published D3FEND mappings for an exact ATT&CK ID and domain."""
        return store.defenses(request)

    return server


def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline MITRE knowledge via MCP, HTTP or stdio")
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--expected-snapshot")
    parser.add_argument("--transport", choices=("stdio", "streamable-http"), default="stdio")
    parser.add_argument("--host", default="127.0.0.1", choices=("127.0.0.1", "::1"))
    parser.add_argument("--port", type=int, default=8010)
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("Invalid port")
    create_server(
        args.snapshot, expected_snapshot=args.expected_snapshot, host=args.host, port=args.port
    ).run(transport=args.transport)


if __name__ == "__main__":
    main()
