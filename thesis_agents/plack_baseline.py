"""Fixed-catalog source publication for real execution without model inference."""

from thesis_agents.canonical.case_candidates import CaseCandidates
from thesis_agents.canonical.feedback_candidates import FeedbackRegistryCandidates
from thesis_agents.canonical.registry_candidates import RegistryCaseCandidates
from thesis_agents.plack_catalog_session import PlackCatalogSourceSession


class PlackBaselineSourceSession(PlackCatalogSourceSession):
    def __init__(self, case, output_dir, profile, *, model=None):
        super().__init__(case, output_dir, profile, model=model, inference_mode="deterministic")

    def artifact_schema(self, name):
        return (
            self.candidate_publication_schema()
            if name == "candidate_strategies"
            else super().artifact_schema(name)
        )

    def candidate_publication_schema(self):
        if self.catalog.load_feedback_records():
            return FeedbackRegistryCandidates
        return RegistryCaseCandidates if self.catalog.load_registry_versions() else CaseCandidates

    def get_context(self):
        context = super().get_context()
        context["external_inputs"]["case_catalog"]["publication"] = "publish_catalog()"
        context["artifact_producers"].update(
            {
                name: producer
                for name, producer in {
                    "runtime_evidence": "deterministic:telemetry-adapter",
                    "vulnerability_report": "deterministic:cti-adapter",
                    "candidate_strategies": "StrategyFeedbackTool"
                    if self.catalog.load_feedback_records()
                    else "StrategyRegistryTool"
                    if self.catalog.load_registry_versions()
                    else "OperatorCaseCatalog",
                }.items()
                if name in context["artifacts"]
            }
        )
        return context

    def publish_catalog(self):
        self.require_confirmed_catalog_inputs()
        versions = self.catalog.load_registry_versions()
        feedback = self.catalog.load_feedback_records()
        schema = self.candidate_publication_schema()
        candidates = schema(
            contract="feedback-registry-case-candidates-v1"
            if feedback
            else "registry-case-candidates-v1"
            if versions
            else "operator-case-candidates-v1",
            producer="StrategyFeedbackTool"
            if feedback
            else "StrategyRegistryTool"
            if versions
            else "OperatorCaseCatalog",
            **({"feedback_records": feedback} if feedback else {}),
            **({"registry_versions": versions} if versions else {}),
            catalog_sha256=self.catalog.sha256,
            strategies=self._catalog_candidates,
            inference="not_performed",
            numeric_ranking_weights="not-assigned",
        )
        return self._commit("candidate_strategies", candidates).model_dump(mode="json")

    def publish_catalog_reviews(self, reviews):
        raise ValueError("Deterministic baseline does not accept model reviews")
