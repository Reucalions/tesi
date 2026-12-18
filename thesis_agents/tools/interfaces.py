# Backend contracts outside the agents' generative reasoning. Protocol defines structural
# compatibility: an adapter can implement the required method without inheriting the interface
# class. Signatures provide typing rather than implementations or runtime checks; ArtifactSession
# validates backend results.
from typing import Protocol, runtime_checkable

from thesis_agents.schemas import (
    ArgumentationGraph,
    CountermeasureCandidate,
    DecisionContext,
    LookupResult,
    ProvenanceRecord,
    RankingResult,
    RuntimeEvidence,
    SemanticValidationResult,
    SoftwareObservation,
)
from thesis_agents.schemas.supply_chain import SupplyChainQuery, SupplyChainSnapshot
from thesis_agents.schemas.telemetry_source import TelemetryQuery, TelemetrySnapshot


class TelemetryTool(Protocol):
    def collect(self, query: TelemetryQuery) -> TelemetrySnapshot: ...


class SupplyChainTool(Protocol):
    def collect(self, query: SupplyChainQuery) -> SupplyChainSnapshot: ...


class VulnerabilityTool(Protocol):
    # Input: a published software observation with its evidence reference. Output: correlated
    # findings or an explicit indication that the case is unsupported.
    def lookup_vulnerabilities(self, software: SoftwareObservation) -> LookupResult: ...


@runtime_checkable
class RuntimeVulnerabilityTool(Protocol):
    """Backend che richiede il contesto completo verificato, oltre al banner software."""

    def lookup_runtime_vulnerabilities(
        self, evidence: RuntimeEvidence, snapshot: TelemetrySnapshot
    ) -> LookupResult: ...


class RankingTool(Protocol):
    # Receive the full graph and return a deterministic strategy order. A future adapter may
    # encapsulate several MCP calls behind this signature.
    def rank_graph(self, graph: ArgumentationGraph) -> RankingResult: ...


class SemanticTool(Protocol):
    # Check one candidate against evidence, report, and scenario policy. Strategic control handles
    # fallback and chooses the next candidate.
    def validate_countermeasure(
        self, strategy: CountermeasureCandidate, context: DecisionContext
    ) -> SemanticValidationResult: ...


class ProvenanceTool(Protocol):
    # Persist an already constructed record and return a receipt. A mock receipt confirms a local
    # write, not a ledger transaction.
    def record_provenance(self, record: ProvenanceRecord) -> dict: ...
