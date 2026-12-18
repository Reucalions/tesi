# Argumentation graph and ranking-result models. They describe the tool interchange format, not BWAF
# semantics. Structural graph validity does not establish that its estimates are correct.
from typing import Literal

from pydantic import model_validator

from .base import Identifier, Message, UnitScore, require_unique


class Argument(Message):
    # A node represents a strategy, its benefit, or its impact. strategy_id also links auxiliary
    # nodes to their originating proposal.
    id: Identifier
    kind: Literal["strategy", "benefit", "impact"]
    strategy_id: Identifier
    weight: UnitScore


class Relation(Message):
    # Directed edge with normalized weight: support increases the mock score; attack decreases it.
    # source and target reference node IDs.
    source: Identifier
    target: Identifier
    kind: Literal["support", "attack"]
    weight: UnitScore


class ArgumentationGraph(Message):
    # The graph ID lets the session reject rankings from another analysis. Nodes and edges remain
    # serializable Pydantic data.
    id: Identifier
    arguments: list[Argument]
    relations: list[Relation]

    @model_validator(mode="after")
    def check_references(self):
        # Check node uniqueness, one root per strategy, valid references, and absence of self-edges.
        # This neither detects cycles nor validates the real BWAF algorithm's semantics.
        ids = [a.id for a in self.arguments]
        require_unique(ids, "argument IDs")
        strategies = [a.strategy_id for a in self.arguments if a.kind == "strategy"]
        require_unique(strategies, "strategy arguments")
        if any(a.strategy_id not in strategies for a in self.arguments):
            raise ValueError("Every argument must reference a strategy node")
        for r in self.relations:
            if r.source not in ids or r.target not in ids or r.source == r.target:
                raise ValueError("Invalid graph relation")
        return self


class RankedStrategy(Message):
    # Ranking entry: the ID identifies a candidate, and the score comes from the backend.
    strategy_id: Identifier
    score: UnitScore


class RankingResult(Message):
    # backend identifies the implementation that computed the ranking. The session also verifies
    # that its ID set matches the candidates.
    graph_id: Identifier
    backend: str
    ranking: list[RankedStrategy]

    @model_validator(mode="after")
    def check_ranking(self):
        # Validate ordering rather than silently correcting it. Alphabetical ID tie-breaking makes
        # ties independent of insertion order.
        require_unique([r.strategy_id for r in self.ranking], "ranked strategy IDs")
        if self.ranking != sorted(self.ranking, key=lambda r: (-r.score, r.strategy_id)):
            raise ValueError("Ranking must use descending score and strategy ID for ties")
        return self
