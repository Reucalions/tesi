"""Source community specialization: acquired facts and immutable Plack remedies."""

from thesis_agents.canonical.camel_catalog import CamelCaseCandidates, CatalogReview
from thesis_agents.canonical.feedback_candidates import CamelFeedbackRegistryCandidates
from thesis_agents.canonical.registry_candidates import CamelRegistryCaseCandidates
from thesis_agents.execution_runtime import RealSourceSession
from thesis_agents.schemas import RuntimeEvidence, VulnerabilityReport

CATALOG_PROMPT = """You are CountermeasureAgent. This is a bounded review of the fixed
Plack case catalog, not open candidate generation. Read get_context, keeping runtime_evidence
and vulnerability_report separate. Acquire collect_countermeasure_context when required;
OSV CPAN coverage unsupported does not override the confirmed CTI finding.
Read external_inputs.case_catalog. Review BOTH catalog remedies against the evidence and
report, stating their prerequisites and tenant policy limitations without declaring either
selected, valid or executed. Publish with publish_candidate_strategies(reviews=[...]); each
review has strategy_id and rationale. Use precisely S_PLACK_UPGRADE and S_PLACK_SECURE_SID.
The tool supplies the immutable catalog content. Do not produce benefit/impact estimates,
new actions, versions, prerequisites or scores. You do not choose the final strategy.
A prohibited upgrade still belongs to the catalog and must be reviewed: downstream native
validation decides applicability. No action is executed. Finish only after publication."""


class PlackCatalogSourceSession(RealSourceSession):
    catalog_prompt = CATALOG_PROMPT

    def __init__(self, case, output_dir, profile, **kwargs):
        self.catalog = profile.candidate_catalog.model_copy(deep=True)
        self._catalog_candidates = self.catalog.load_candidates()
        expected = {
            (cve, c.id) for c in self._catalog_candidates for cve in c.addressed_vulnerabilities
        }
        if {(b.cve_id, b.strategy_id) for b in profile.preparation_scope.bindings} != expected:
            raise ValueError("Catalog and canonical bindings differ")
        if any(
            record.author_msp != profile.ranking.tenant_id
            for record in self.catalog.load_feedback_records()
        ):
            raise ValueError("Feedback belongs to another consumer tenant")
        super().__init__(case, output_dir, profile, **kwargs)
        (self.output_dir / "catalog-settings.json").write_text(
            self.catalog.model_dump_json(indent=2) + "\n"
        )
        (self.output_dir / "case-catalog.json").write_bytes(self.catalog.path.read_bytes())

    def verify_catalog(self):
        if (
            self.catalog.load_candidates() != self._catalog_candidates
            or (self.output_dir / "case-catalog.json").read_bytes()
            != self.catalog.path.read_bytes()
        ):
            raise ValueError("Source catalog changed after community construction")

    def artifact_schema(self, name):
        return (
            self.candidate_publication_schema()
            if name == "candidate_strategies"
            else super().artifact_schema(name)
        )

    def candidate_publication_schema(self):
        if self.catalog.load_feedback_records():
            return CamelFeedbackRegistryCandidates
        return (
            CamelRegistryCaseCandidates
            if self.catalog.load_registry_versions()
            else CamelCaseCandidates
        )

    def get_context(self):
        """Read acquired facts, published artifacts and the pinned operator case catalog.

        Returns:
            dict: Separate source artifacts, fixed candidate facts and policy configuration.
        """
        self.verify_catalog()
        context = super().get_context()
        context.setdefault("external_inputs", {})["case_catalog"] = {
            "origin": "operator_configuration",
            "sha256": self.catalog.sha256,
            "candidates": [c.model_dump(mode="json") for c in self._catalog_candidates],
            "publication": "publish_candidate_strategies(reviews=[{strategy_id, rationale}, ...])",
            "numeric_ranking_weights": "not-assigned",
            "available_capabilities": list(self.case.available_capabilities),
            "prohibited_actions": list(self.case.prohibited_actions),
        }
        versions = self.catalog.load_registry_versions()
        if versions:
            context["external_inputs"]["case_catalog"].update(
                origin="shared_strategy_registry",
                registry_versions=[v.model_dump(mode="json") for v in versions],
                qualification_scope="source tenant only; fresh ranking and validation required",
            )
        feedback = self.catalog.load_feedback_records()
        if feedback:
            context["external_inputs"]["case_catalog"].update(
                origin="shared_strategy_feedback",
                feedback_records=[r.model_dump(mode="json") for r in feedback],
                feedback_scope=(
                    "historical consumer validation; recompute ranking and validity; "
                    "no action executed"
                ),
            )
        return context

    def publish_catalog_reviews(self, reviews: list[CatalogReview]) -> dict:
        """Publish a CAMEL review of both immutable catalog candidates.

        Args:
            reviews (list[CatalogReview]): One grounded rationale per configured strategy ID.

        Returns:
            dict: Published candidates with unchanged catalog facts and model review text.
        """
        self.require_confirmed_catalog_inputs()
        versions = self.catalog.load_registry_versions()
        feedback = self.catalog.load_feedback_records()
        candidate = self.candidate_publication_schema()(
            contract="camel-feedback-registry-case-candidates-v1"
            if feedback
            else "camel-registry-case-candidates-v1"
            if versions
            else "camel-case-candidates-v1",
            **({"registry_versions": versions} if versions else {}),
            producer="CountermeasureAgent",
            **({"feedback_records": feedback} if feedback else {}),
            catalog_sha256=self.catalog.sha256,
            strategies=self._catalog_candidates,
            inference="camel",
            numeric_ranking_weights="not-assigned",
            reviews=[CatalogReview.model_validate(r) for r in reviews],
        )
        return self._commit("candidate_strategies", candidate).model_dump(mode="json")

    def require_confirmed_catalog_inputs(self):
        """Shared source/catalog invariants for CAMEL reviews and the fixed baseline."""
        self.verify_catalog()
        self.require("runtime_evidence", RuntimeEvidence)
        report = self.require("vulnerability_report", VulnerabilityReport)
        self._verify_cti_snapshot(report)
        self._verify_supply_chain_snapshot()
        if {v.cve_id for v in report.vulnerabilities} != {"CVE-2025-40923"}:
            raise ValueError("Fixed catalog requires exactly the confirmed Plack finding")

    def publish_candidate_strategies(self, payload: str):
        raise ValueError("Use publish_catalog_reviews; catalog facts are immutable")
