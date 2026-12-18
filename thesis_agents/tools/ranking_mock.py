# Illustrative graph and ranking backend without LLM inference. This teaching formula does not
# reproduce the real BWAF contract algorithm.
from thesis_agents.schemas import ArgumentationGraph, CandidateStrategies, RankingResult
from thesis_agents.schemas.argumentation import Argument, RankedStrategy, Relation


def build_graph(candidates: CandidateStrategies, graph_id: str) -> ArgumentationGraph:
    """Explicit graph projection of candidate estimates; no LLM ranking."""
    arguments, relations = [], []
    for s in candidates.strategies:
        # Each candidate produces three nodes: strategy root, benefit, and impact. Prefixes prevent
        # collisions between nodes of the same strategy.
        root = f"strategy:{s.id}"
        arguments.append(Argument(id=root, kind="strategy", strategy_id=s.id, weight=0.5))
        for kind, weight, relation in [
            ("benefit", s.security_benefit, "support"),
            ("impact", s.operational_impact, "attack"),
        ]:
            node_id = f"{kind}:{s.id}"
            arguments.append(Argument(id=node_id, kind=kind, strategy_id=s.id, weight=weight))
            relations.append(Relation(source=node_id, target=root, kind=relation, weight=0.5))
            # Every edge has strength 0.5; source-node weights carry benefit/impact estimates. The
            # resulting score is 0.5 + 0.5*benefit - 0.5*impact.
    return ArgumentationGraph(id=graph_id, arguments=arguments, relations=relations)


class MockRankingTool:
    """One-hop signed weighted sum, NOT the BWAF smart-contract algorithm."""

    def rank_graph(self, graph: ArgumentationGraph) -> RankingResult:
        # Index by ID to retrieve each edge's source weight.
        arguments = {a.id: a for a in graph.arguments}
        ranked = []
        for node in graph.arguments:
            if node.kind != "strategy":
                # Only roots become ranking entries. Other nodes contribute to the score but are not
                # selectable strategies.
                continue
            score = node.weight
            for edge in graph.relations:
                # Use incoming edges and original source weights only; no iterative propagation or
                # argumentation-cycle resolution is performed.
                if edge.target == node.id:
                    sign = 1 if edge.kind == "support" else -1
                    score += sign * edge.weight * arguments[edge.source].weight
            ranked.append(
                # Clamp to the permitted range, then round to eight decimal places.
                RankedStrategy(strategy_id=node.strategy_id, score=round(max(0, min(1, score)), 8))
            )
        return RankingResult(
            graph_id=graph.id,
            backend="signed-one-hop-mock-v1",
            ranking=sorted(ranked, key=lambda r: (-r.score, r.strategy_id)),
            # Negate the score for descending order; use the ID to break ties.
        )
