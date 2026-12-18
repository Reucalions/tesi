# Authoritative state for one run and the boundary between agents and replaceable backends. Public
# tools validate JSON, enforce cross-artifact constraints, and save files. Agents publish through
# role-specific methods and read serialized copies through get_context rather than mutating state.
# Tool docstrings also describe tools to CAMEL; additional developer explanations remain comments.
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypeVar
from uuid import uuid4

from pydantic import BaseModel

from thesis_agents.agents.contracts import ARTIFACT_OWNERS, ROLE_INPUTS
from thesis_agents.orchestration.explanations import build_explanation
from thesis_agents.schemas import (
    ArgumentationGraph,
    CandidateStrategies,
    DecisionContext,
    FinalDecision,
    LookupResult,
    ProvenanceRecord,
    RankingResult,
    RuntimeEvidence,
    SemanticValidationReport,
    StaticTelemetry,
    VulnerabilityReport,
)
from thesis_agents.schemas.decision import AgentCommentary, ExplanationClaim, ExplanationSource
from thesis_agents.schemas.provenance import ProvenanceActivity, ProvenanceEntity
from thesis_agents.schemas.supply_chain import (
    CountermeasureContext,
    SupplyChainQuery,
    SupplyChainSnapshot,
    countermeasure_context,
)
from thesis_agents.schemas.telemetry import runtime_publication_schema
from thesis_agents.schemas.telemetry_source import TelemetryInput, TelemetrySnapshot
from thesis_agents.schemas.verification import PackageVerificationContext
from thesis_agents.tools.interfaces import (
    ProvenanceTool,
    RankingTool,
    RuntimeVulnerabilityTool,
    SemanticTool,
    SupplyChainTool,
    TelemetryTool,
    VulnerabilityTool,
)
from thesis_agents.tools.provenance_mock import MockProvenanceTool
from thesis_agents.tools.ranking_mock import MockRankingTool, build_graph
from thesis_agents.tools.semantic_mock import MockSemanticTool
from thesis_agents.tools.vulnerability_mock import MockVulnerabilityTool

# T preserves the model type passed to require/_commit for the type checker.
T = TypeVar("T", bound=BaseModel)
# Registry of eight outputs, used for schema export and run verification. input.json is an
# additional input copy, not one of these eight results.
ARTIFACT_SCHEMAS = {
    "runtime_evidence": RuntimeEvidence,
    "vulnerability_report": VulnerabilityReport,
    "candidate_strategies": CandidateStrategies,
    "argumentation_graph": ArgumentationGraph,
    "ranking": RankingResult,
    "semantic_validation": SemanticValidationReport,
    "final_decision": FinalDecision,
    "provenance": ProvenanceRecord,
}

# Producers of the three strategic inputs are context metadata, not extra artifacts. Full provenance
# is recorded separately after the decision.
ARTIFACT_PRODUCERS = {name: ARTIFACT_OWNERS[name] for name in ROLE_INPUTS["StrategicAgent"]}


class ArtifactSession:
    """Per-run state. Agents publish JSON through validated, stage-specific tools.

    Files are write-once, except the accumulated semantic validation report.
    A retry may repeat the same publication, but cannot rewrite prior evidence.
    """

    def __init__(
        self,
        case: StaticTelemetry | TelemetryInput,
        output_dir: Path,
        *,
        mode: str = "camel",
        model: str | None = None,
        telemetry_tool: TelemetryTool | None = None,
        supply_chain_tool: SupplyChainTool | None = None,
        vulnerability_tool: VulnerabilityTool | RuntimeVulnerabilityTool | None = None,
        ranking_tool: RankingTool | None = None,
        semantic_tool: SemanticTool | None = None,
        provenance_tool: ProvenanceTool | None = None,
    ):
        # A nonempty directory may hold another run's results. Reject reuse to keep evidence and
        # earlier decisions separate.
        if mode not in ("camel", "fixtures", "deterministic"):
            raise ValueError("Unknown execution mode")
        if mode == "deterministic" and (
            model is not None
            or any(
                tool is None
                for tool in (vulnerability_tool, ranking_tool, semantic_tool, provenance_tool)
            )
        ):
            raise ValueError("Deterministic execution requires explicit backends and no model")
        if mode == "fixtures" and isinstance(case, TelemetryInput):
            raise ValueError("Fixtures require StaticTelemetry and no remote acquisition")
        if mode == "fixtures" and supply_chain_tool is not None:
            raise ValueError("Fixtures do not allow remote supply chain acquisition")
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        if any(output_dir.iterdir()):
            raise ValueError(f"Output directory must be empty: {output_dir}")
        self.output_dir = output_dir
        self.case = case.model_copy(deep=True)
        # Deep-copy input to isolate session state from subsequent caller changes.
        self.mode = mode
        self.model = model
        self.run_id = f"run-{uuid4().hex}"
        self.created_at = datetime.now(UTC).isoformat()
        self.telemetry_tool = telemetry_tool
        self.supply_chain_tool = supply_chain_tool
        self._supply_chain_snapshot: SupplyChainSnapshot | None = None
        self._countermeasure_context: CountermeasureContext | None = None
        self._package_verification_context: PackageVerificationContext | None = None
        self._telemetry_snapshot: TelemetrySnapshot | None = None
        self._telemetry_evidence: RuntimeEvidence | None = None
        self.vulnerability_tool = vulnerability_tool or MockVulnerabilityTool()
        # Dependency injection: supplied backends satisfy the project's Protocol interfaces. Use
        # mocks when none are supplied; agents call the same interfaces.
        self.ranking_tool = ranking_tool or MockRankingTool()
        self.semantic_tool = semantic_tool or MockSemanticTool()
        self.provenance_tool = provenance_tool or MockProvenanceTool(output_dir)
        self._artifacts: dict[str, BaseModel] = {}
        # _lookup caches the authoritative backend response before agent publication. _validation
        # accumulates attempts, including rejections.
        self._lookup: VulnerabilityReport | None = None
        self._validation = SemanticValidationReport(validations=[])
        self._provenance_receipt: dict | None = None
        self._commit("input", self.case)

    def _commit(self, name: str, value: T) -> T:
        # Publication is idempotent: identical retries are allowed, but changing data after the
        # first write is forbidden. Retries therefore preserve evidence.
        if name in self._artifacts:
            if self._artifacts[name] != value:
                raise ValueError(f"Artifact {name} is immutable once published")
            return value
        path = self.output_dir / f"{name}.json"
        with path.open("x", encoding="utf-8") as stream:
            stream.write(value.model_dump_json(indent=2) + "\n")
        # Do not retain caller-owned objects: later changes to lists or nested fields must not alter
        # an existing publication.
        self._artifacts[name] = value.model_copy(deep=True)
        return value

    def artifact_schema(self, name):
        """Resolve a per-session publication contract, retaining legacy defaults."""
        return ARTIFACT_SCHEMAS[name]

    def require(self, name: str, schema: type[T]) -> T:
        # A missing prerequisite is an error, not an invented default. Reconstructing through
        # model_validate returns a typed copy and reruns schema checks even for in-memory data.
        if name not in self._artifacts:
            raise ValueError(f"Missing prerequisite artifact: {name}")
        return schema.model_validate(self._artifacts[name].model_dump())

    def get_context(self) -> dict:
        """Read authoritative input, validated artifacts, and required JSON schemas.

        Returns:
            dict: Separate artifacts and their producers. StrategicAgent must read
                runtime_evidence, vulnerability_report and candidate_strategies individually.
        """
        # Each artifact retains its own key. model_dump returns serializable data separate from
        # internal models, without mutable state references. Expose producers only for artifacts
        # already published.
        context = {
            "run_id": self.run_id,
            "mode": self.mode,
            "artifacts": {k: v.model_dump(mode="json") for k, v in self._artifacts.items()},
            "artifact_producers": {
                name: (
                    producer
                    if self.mode == "camel"
                    else f"fixture:{producer}"
                    if self.mode == "fixtures"
                    else f"deterministic:{producer}"
                )
                for name, producer in ARTIFACT_PRODUCERS.items()
                if name in self._artifacts
            },
            "schemas": {
                k: ARTIFACT_SCHEMAS[k].model_json_schema()
                for k in ("runtime_evidence", "vulnerability_report", "candidate_strategies")
            },
        }
        # The publication schema depends on the source. Stored data and downstream reads continue to
        # use RuntimeEvidence.
        context["schemas"]["runtime_evidence"] = runtime_publication_schema(
            self.case
        ).model_json_schema()
        context["schemas"]["vulnerability_report"] = (
            self.vulnerability_publication_schema().model_json_schema()
        )
        context["schemas"]["candidate_strategies"] = (
            self.candidate_publication_schema().model_json_schema()
        )
        if self.supply_chain_tool is not None:
            if self._countermeasure_context is not None:
                self._verify_supply_chain_snapshot()
            context["external_inputs"] = {
                "countermeasure": {
                    "required": True,
                    "producer": "ArtifactSession.collect_countermeasure_context",
                    "context": self._countermeasure_context.model_dump(mode="json")
                    if self._countermeasure_context is not None
                    else None,
                }
            }
        report = self._artifacts.get("vulnerability_report")
        if report is not None and report.package_assessment is not None:
            if self._package_verification_context is not None:
                self._verify_package_verification_context()
            context.setdefault("external_inputs", {})["package_verification"] = {
                "required": True,
                "producer": "ArtifactSession.prepare_package_verification",
                "context": self._package_verification_context.model_dump(mode="json")
                if self._package_verification_context is not None
                else None,
            }
        return context

    def candidate_publication_schema(self):
        from thesis_agents.schemas.countermeasure import NonPackageCandidateStrategies

        return (
            CandidateStrategies
            if isinstance(self.vulnerability_tool, RuntimeVulnerabilityTool)
            else NonPackageCandidateStrategies
        )

    def vulnerability_publication_schema(self):
        from thesis_agents.schemas.vulnerability import (
            LegacyVulnerabilityReport,
            UbuntuVulnerabilityReport,
        )

        return (
            UbuntuVulnerabilityReport
            if isinstance(self.vulnerability_tool, RuntimeVulnerabilityTool)
            else LegacyVulnerabilityReport
        )

    def _require_strategic_inputs(
        self,
    ) -> tuple[RuntimeEvidence, VulnerabilityReport, CandidateStrategies]:
        """Validate each producer's artifact independently, never a chain summary."""
        # Three separate reads keep TelemetryAgent evidence independent of the report and
        # strategies, even when those outputs already exist.
        self._verify_supply_chain_snapshot()
        self._verify_package_verification_context()
        return (
            self.require("runtime_evidence", RuntimeEvidence),
            self.require("vulnerability_report", VulnerabilityReport),
            self.require("candidate_strategies", self.artifact_schema("candidate_strategies")),
        )

    def publish_runtime_evidence(self, payload: str) -> dict:
        """Validate and publish the TelemetryAgent's RuntimeEvidence JSON.

        Args:
            payload (str): JSON matching the runtime_evidence schema from get_context.

        Returns:
            dict: Validated RuntimeEvidence; publication fails on altered input facts.
        """
        evidence = RuntimeEvidence.model_validate_json(payload)
        if isinstance(self.case, TelemetryInput):
            if self._telemetry_evidence is None or evidence != self._telemetry_evidence:
                raise ValueError("Call collect_runtime_evidence and preserve its exact evidence")
            self._verify_telemetry_snapshot()
            return self._commit("runtime_evidence", evidence).model_dump(mode="json")
        # Pydantic checks structure and types. This comparison adds a basic semantic constraint: the
        # model cannot change software/version or Boolean facts.
        case = self.case
        if (
            evidence.service_name != case.service_name
            or evidence.telemetry is not None
            or evidence.endpoint_exposed != case.endpoint_exposed
            or evidence.deserialization_observed != case.deserialization_observed
            or len(evidence.software) != 1
            or evidence.software[0].package != case.package_name
            or evidence.software[0].version != case.package_version
        ):
            raise ValueError("RuntimeEvidence must preserve the static telemetry facts")
        return self._commit("runtime_evidence", evidence).model_dump(mode="json")

    def collect_runtime_evidence(self) -> dict:
        """Read configured OTEL observations and return evidence ready to publish.

        Call with {} only when input.source is opentelemetry. The input fixes
        source selector, service instance, package and time window. Unknown flags
        stay null. No observations or ambiguous versions raise an error.

        Returns:
            dict: Authoritative RuntimeEvidence, to publish unchanged.
        """
        if not isinstance(self.case, TelemetryInput) or self.telemetry_tool is None:
            raise ValueError("OpenTelemetry input and a configured telemetry tool are required")
        from thesis_agents.tools.telemetry_http import evidence_from_snapshot

        if self._telemetry_snapshot is None:
            snapshot = self.telemetry_tool.collect(self.case.query())
            if snapshot.query != self.case.query():
                raise ValueError("Telemetry snapshot selector differs from input")
            with (self.output_dir / "telemetry_snapshot.json").open(
                "x", encoding="utf-8"
            ) as stream:
                stream.write(snapshot.model_dump_json(indent=2) + "\n")
            self._telemetry_snapshot = snapshot.model_copy(deep=True)
        # Retain empty or ambiguous lookup snapshots for diagnosis without publishing a report.
        self._telemetry_evidence = evidence_from_snapshot(self._telemetry_snapshot)
        self._verify_telemetry_snapshot()
        return self._telemetry_evidence.model_dump(mode="json")

    def _verify_telemetry_snapshot(self):
        if not isinstance(self.case, TelemetryInput):
            return
        from thesis_agents.tools.telemetry_http import evidence_from_snapshot

        stored = TelemetrySnapshot.model_validate_json(
            (self.output_dir / "telemetry_snapshot.json").read_text(encoding="utf-8")
        )
        if (
            stored != self._telemetry_snapshot
            or stored.query != self.case.query()
            or evidence_from_snapshot(stored) != self._telemetry_evidence
        ):
            raise ValueError("Telemetry snapshot differs from validated source evidence")

    def lookup_vulnerabilities(self) -> dict:
        """Query the vulnerability backend for the published software observation.

        Call with the empty arguments object {}. This tool accepts no arguments;
        software and version are read from the published RuntimeEvidence.

        Returns:
            dict: Authoritative VulnerabilityReport, ready to publish unchanged.
        """
        evidence = self.require("runtime_evidence", RuntimeEvidence)
        self._verify_telemetry_snapshot()
        if self._lookup is None:
            # The initial MVP has one software observation. Lookup receives the published
            # observation, not a package name freely proposed by the LLM.
            if isinstance(self.vulnerability_tool, RuntimeVulnerabilityTool):
                if self._telemetry_snapshot is None:
                    raise ValueError("Runtime vulnerability lookup requires verified telemetry")
                result = self.vulnerability_tool.lookup_runtime_vulnerabilities(
                    evidence, self._telemetry_snapshot
                )
            else:
                result = self.vulnerability_tool.lookup_vulnerabilities(evidence.software[0])
            # Recheck Python backends as well: remote adapters are not the only boundary, and nested
            # models may have been mutated.
            result = LookupResult.model_validate(result.model_dump())
            report = VulnerabilityReport(
                asset_id=evidence.service_name,
                lookup_status=result.status,
                vulnerabilities=result.vulnerabilities,
                cti=result.cti,
                package_assessment=result.package_assessment,
            )
            self._verify_report_evidence(report)
            self._lookup = report
        self._verify_report_evidence(self._lookup)
        return self._lookup.model_dump(mode="json")

    def _verify_report_evidence(self, report: VulnerabilityReport) -> None:
        """Un finding riguarda l'osservazione pubblicata, anche con backend sostitutivi."""
        evidence = self.require("runtime_evidence", RuntimeEvidence)
        software = evidence.software[0]
        if report.asset_id != evidence.service_name:
            raise ValueError("Vulnerability report must reference the observed asset")
        for finding in report.vulnerabilities:
            if (
                finding.package != software.package
                or finding.observed_version != software.version
                or finding.evidence_ids != [software.evidence_id]
            ):
                raise ValueError(
                    "Vulnerability finding must reference the observed software evidence"
                )
        if report.cti is not None and report.cti.observed_software != software:
            raise ValueError("CTI report must reference the observed software evidence")

    def publish_vulnerability_report(self, payload: str) -> dict:
        """Validate and publish the backend report without invented CVEs or scores.

        Args:
            payload (str): JSON returned by lookup_vulnerabilities.

        Returns:
            dict: Validated VulnerabilityReport.
        """
        self.require("runtime_evidence", RuntimeEvidence)
        report = VulnerabilityReport.model_validate_json(payload)
        # Comparing against the cache prevents invented CVEs or altered CVSS/confidence. Publication
        # creates a separate report and leaves evidence intact.
        if self._lookup is None or report != self._lookup:
            raise ValueError("Call lookup_vulnerabilities and preserve its exact report")
        self._verify_report_evidence(report)
        self._verify_cti_snapshot(report)
        return self._commit("vulnerability_report", report).model_dump(mode="json")

    def publish_acquired_vulnerability_report(self) -> dict:
        """Explicitly publish the already acquired CTI report, without LLM recopying.

        The lookup must have succeeded first. The normal publication path still
        checks the source snapshot, evidence, schemas and immutability.
        """
        if self._lookup is None:
            raise ValueError("Call lookup_vulnerabilities before publishing its report")
        return self.publish_vulnerability_report(self._lookup.model_dump_json())

    def _verify_cti_snapshot(self, report):
        """La sintesi pubblicata deve restare derivabile dallo snapshot MCP salvato."""
        if report.package_assessment is not None:
            from thesis_agents.mcp.client import digest
            from thesis_agents.mcp.ubuntu_contracts import PackageAssessment
            from thesis_agents.tools.ubuntu_mcp import map_ubuntu_assessment

            self._verify_telemetry_snapshot()
            response = PackageAssessment.model_validate_json(
                (self.output_dir / report.package_assessment.response_file).read_text()
            )
            if (
                digest(response.model_dump(mode="json"))
                != report.package_assessment.response_sha256
            ):
                raise ValueError("Ubuntu assessment snapshot changed after lookup")
            mapped = map_ubuntu_assessment(response, self._telemetry_snapshot)
            if (mapped.status, mapped.vulnerabilities, mapped.package_assessment) != (
                report.lookup_status,
                report.vulnerabilities,
                report.package_assessment,
            ):
                raise ValueError("Report differs from the Ubuntu assessment and telemetry")
            return
        if report.cti is None:
            return
        from thesis_agents.mcp.client import digest
        from thesis_agents.mcp.cti_contracts import AssessmentResponse
        from thesis_agents.tools.cti_mcp import map_assessment

        software = self.require("runtime_evidence", RuntimeEvidence).software[0]
        response = AssessmentResponse.model_validate_json(
            (self.output_dir / "cti_assessment.json").read_text(encoding="utf-8")
        )
        if digest(response.model_dump(mode="json")) != report.cti.response_sha256:
            raise ValueError("Lo snapshot CTI è cambiato dopo il lookup")
        mapped = map_assessment(response, software)
        if (mapped.status, mapped.vulnerabilities, mapped.cti) != (
            report.lookup_status,
            report.vulnerabilities,
            report.cti,
        ):
            raise ValueError("Report non derivato dallo snapshot CTI e dall'evidenza runtime")

    def publish_candidate_strategies(self, payload: str) -> dict:
        """Validate and publish strategies generated by the CountermeasureAgent.

        Args:
            payload (str): JSON matching candidate_strategies from get_context.

        Returns:
            dict: Validated CandidateStrategies with unique IDs and known CVEs.
        """
        self.require("runtime_evidence", RuntimeEvidence)
        report = self.require("vulnerability_report", VulnerabilityReport)
        self._verify_supply_chain_snapshot()
        candidates = CandidateStrategies.model_validate_json(payload)
        if report.package_assessment is not None:
            self._verify_package_verification_context()
            if (
                candidates.verification_requests
                != self._package_verification_context.verification_requests
            ):
                raise ValueError("Preserve all pending package verification requests unchanged")
        elif candidates.verification_requests:
            raise ValueError("Package verification requests require Ubuntu package evidence")
        known = {v.cve_id for v in report.vulnerabilities}
        # Strategies must reference known CVEs. Unsupported lookup requires an empty set; lack of
        # data is not a diagnosis.
        if known and not candidates.strategies:
            raise ValueError("Generate at least one strategy for the known vulnerability")
        if not known and candidates.strategies:
            raise ValueError(
                "A lookup without confirmed findings cannot ground remediation strategies"
            )
        for strategy in candidates.strategies:
            if not set(strategy.addressed_vulnerabilities) <= known:
                raise ValueError("Candidate references an unknown vulnerability")
        return self._commit("candidate_strategies", candidates).model_dump(mode="json")

    def prepare_package_verification(self) -> dict:
        """Prepare pending checks for Ubuntu package evidence; acquire or execute nothing.

        Call with {} when external_inputs.package_verification.required is true.
        Copy verification_requests into CandidateStrategies alongside strategies.

        Returns:
            dict: Source-bound pending checks, with no upgrade target or runtime finding.
        """
        from thesis_agents.tools.package_verification import package_verification_context

        evidence = self.require("runtime_evidence", RuntimeEvidence)
        report = self.require("vulnerability_report", VulnerabilityReport)
        self._verify_telemetry_snapshot()
        self._verify_cti_snapshot(report)
        if self._package_verification_context is None:
            context = package_verification_context(evidence, report)
            with (self.output_dir / "package_verification_context.json").open("x") as stream:
                stream.write(context.model_dump_json(indent=2) + "\n")
            self._package_verification_context = context.model_copy(deep=True)
        self._verify_package_verification_context()
        return self._package_verification_context.model_dump(mode="json")

    def _verify_package_verification_context(self):
        from thesis_agents.tools.package_verification import package_verification_context

        report = self._artifacts.get("vulnerability_report")
        if report is None or report.package_assessment is None:
            return
        if self._package_verification_context is None:
            raise ValueError("Call prepare_package_verification before publishing strategies")
        self._verify_telemetry_snapshot()
        self._verify_cti_snapshot(report)
        stored = PackageVerificationContext.model_validate_json(
            (self.output_dir / "package_verification_context.json").read_text()
        )
        expected = package_verification_context(
            self.require("runtime_evidence", RuntimeEvidence), report
        )
        if stored != self._package_verification_context or stored != expected:
            raise ValueError("Package verification context differs from validated evidence")

    def collect_countermeasure_context(self) -> dict:
        """Acquire configured SBOM/OSV data for the published runtime observation.

        Call with {} after runtime_evidence and vulnerability_report are published,
        when external_inputs.countermeasure.required is true. Read get_context again
        before generating candidates. This never changes the authoritative CTI report.

        Returns:
            dict: Validated supporting context; fixed range events are not safe targets.
        """
        if self.supply_chain_tool is None or self.mode == "fixtures":
            raise ValueError("A configured remote supply chain input is required")
        evidence = self.require("runtime_evidence", RuntimeEvidence)
        report = self.require("vulnerability_report", VulnerabilityReport)
        self._verify_telemetry_snapshot()
        self._verify_cti_snapshot(report)
        query = SupplyChainQuery(service_name=evidence.service_name, software=evidence.software[0])
        if self._supply_chain_snapshot is None:
            snapshot = SupplyChainSnapshot.model_validate(
                self.supply_chain_tool.collect(query).model_dump(mode="json")
            )
            if snapshot.query != query:
                raise ValueError("Supply chain query differs from runtime evidence")
            with (self.output_dir / "supply_chain_snapshot.json").open(
                "x", encoding="utf-8"
            ) as stream:
                stream.write(snapshot.model_dump_json(indent=2) + "\n")
            self._supply_chain_snapshot = snapshot.model_copy(deep=True)
        if self._countermeasure_context is None:
            context = countermeasure_context(self._supply_chain_snapshot, report)
            with (self.output_dir / "countermeasure_context.json").open(
                "x", encoding="utf-8"
            ) as stream:
                stream.write(context.model_dump_json(indent=2) + "\n")
            self._countermeasure_context = context.model_copy(deep=True)
        self._verify_supply_chain_snapshot()
        return self._countermeasure_context.model_dump(mode="json")

    def _verify_supply_chain_snapshot(self):
        if self.supply_chain_tool is None:
            return
        if self._countermeasure_context is None or self._supply_chain_snapshot is None:
            raise ValueError("Call collect_countermeasure_context before publishing strategies")
        evidence = self.require("runtime_evidence", RuntimeEvidence)
        report = self.require("vulnerability_report", VulnerabilityReport)
        stored = SupplyChainSnapshot.model_validate_json(
            (self.output_dir / "supply_chain_snapshot.json").read_text(encoding="utf-8")
        )
        context = CountermeasureContext.model_validate_json(
            (self.output_dir / "countermeasure_context.json").read_text(encoding="utf-8")
        )
        if (
            stored != self._supply_chain_snapshot
            or stored.query
            != SupplyChainQuery(service_name=evidence.service_name, software=evidence.software[0])
            or context != self._countermeasure_context
            or context != countermeasure_context(stored, report)
        ):
            raise ValueError("Supply chain snapshot/context differs from validated evidence")

    def build_argumentation_graph(self) -> dict:
        """Project published candidates into strategy, benefit and impact arguments.

        Returns:
            dict: ArgumentationGraph built from the candidates' estimates.
        """
        _, _, candidates = self._require_strategic_inputs()
        # Project candidates into the graph without changing estimates or computing rankings. Both
        # other strategic inputs must still be available.
        graph = build_graph(candidates, f"graph:{self.run_id}")
        return self._commit("argumentation_graph", graph).model_dump(mode="json")

    def rank_graph(self) -> dict:
        """Delegate ranking to the deterministic backend, without LLM scores.

        Returns:
            dict: RankingResult in descending score order; ties use strategy ID.
        """
        graph = self.require("argumentation_graph", ArgumentationGraph)
        if "ranking" in self._artifacts:
            return self.require("ranking", RankingResult).model_dump(mode="json")
        result = RankingResult.model_validate(self.ranking_tool.rank_graph(graph).model_dump())
        # Beyond model validity, the response must match this run's graph and strategies exactly,
        # including with a substituted backend.
        ids = {a.strategy_id for a in graph.arguments if a.kind == "strategy"}
        if result.graph_id != graph.id or {r.strategy_id for r in result.ranking} != ids:
            raise ValueError("Ranking backend returned an unrelated graph or candidate set")
        return self._commit("ranking", result).model_dump(mode="json")

    def validate_countermeasure(self, strategy_id: str) -> dict:
        """Validate the next ranked candidate; stop at the first accepted candidate.

        Args:
            strategy_id (str): Next unvalidated strategy ID in the ranking.

        Returns:
            dict: SemanticValidationResult. Rejected candidates require trying the next.
        """
        ranking = self.require("ranking", RankingResult)
        if not ranking.ranking:
            raise ValueError(
                "Ranking is empty: do not call validate_countermeasure. "
                "Call publish_final_decision with selected_strategy_id=null and an "
                "explanation; it also publishes the empty semantic_validation report. "
                "Then call record_provenance."
            )
        for previous in self._validation.validations:
            # An identical retry returns the cached validation without adding another attempt or
            # calling the backend again for that strategy.
            if previous.strategy_id == strategy_id:
                return previous.model_dump(mode="json")
        if any(v.valid for v in self._validation.validations):
            raise ValueError("The first accepted candidate has already been found")
        index = len(self._validation.validations)
        # The attempt count identifies the next candidate. Skipping the first-ranked entry or
        # continuing after acceptance is forbidden.
        if index >= len(ranking.ranking) or ranking.ranking[index].strategy_id != strategy_id:
            raise ValueError("Validate strategies in ranking order without skipping candidates")
        candidates = self.require("candidate_strategies", CandidateStrategies)
        strategy = next(s for s in candidates.strategies if s.id == strategy_id)
        context = DecisionContext(
            # Pass the strategy separately from its context, which includes evidence, report, and
            # scenario capabilities/policies, rather than an LLM summary.
            evidence=self.require("runtime_evidence", RuntimeEvidence),
            vulnerabilities=self.require("vulnerability_report", VulnerabilityReport),
            available_capabilities=self.case.available_capabilities,
            prohibited_actions=self.case.prohibited_actions,
        )
        result = self.semantic_tool.validate_countermeasure(strategy, context)
        # Revalidate external backend output, including cross-field invariants.
        from thesis_agents.schemas import SemanticValidationResult

        result = SemanticValidationResult.model_validate(result.model_dump())
        if result.strategy_id != strategy_id:
            raise ValueError("Semantic backend returned the wrong strategy ID")
        self._validation.validations.append(result)
        path = self.output_dir / "semantic_validation.json"
        temporary = path.with_suffix(".tmp")
        # This is the only progressively updated report. Write a temporary file and replace it
        # atomically to avoid exposing partial JSON.
        temporary.write_text(self._validation.model_dump_json(indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)
        self._artifacts["semantic_validation"] = self._validation.model_copy(deep=True)
        return result.model_dump(mode="json")

    def publish_final_decision(self, selected_strategy_id: str | None, explanation: str) -> dict:
        """Publish a decision consistent with the ranking and all validation attempts.

        With an empty ranking, call this directly with selected_strategy_id=null,
        without calling validate_countermeasure. This also publishes the empty
        semantic_validation report. Call record_provenance after success.

        Args:
            selected_strategy_id (str | None): First accepted strategy, or null if none.
            explanation (str): Agent commentary, preserved as unverified. The tool builds
                the authoritative explanation and source references from validated artifacts.

        Returns:
            dict: FinalDecision. Scores and validation are copied from backend artifacts.
        """
        ranking = self.require("ranking", RankingResult)
        evidence, report, candidates = self._require_strategic_inputs()
        self._verify_telemetry_snapshot()
        # Positive validation alone is insufficient: the decision must still reference published
        # candidates and both original source artifacts.
        if {r.strategy_id for r in ranking.ranking} != {s.id for s in candidates.strategies}:
            raise ValueError("Final decision ranking must match the published candidate strategies")
        accepted = next((v for v in self._validation.validations if v.valid), None)
        # StrategicAgent supplies the ID and explanation but cannot override scores, ranking, or
        # semantic outcomes; those values come from tool results.
        expected_id = accepted.strategy_id if accepted else None
        if selected_strategy_id != expected_id:
            raise ValueError("Select exactly the first semantically accepted strategy")
        if accepted is None and len(self._validation.validations) != len(ranking.ranking):
            raise ValueError("Validate every ranked strategy before declaring none acceptable")
        if "semantic_validation" not in self._artifacts:
            # An empty ranking still produces an empty validation report, preserving a complete,
            # uniform set of eight artifacts.
            self._commit("semantic_validation", self._validation)
        status = "selected" if accepted else "no_valid_strategy"
        if report.lookup_status in ("unsupported", "ambiguous", "no_match", "not_evaluable"):
            # No valid strategy and insufficient evidence are distinct outcomes.
            status = "insufficient_evidence"
        elif report.lookup_status == "no_findings":
            status = "no_findings"
        self._verify_cti_snapshot(report)
        claims = self._decision_claims(expected_id)
        decision = FinalDecision(
            status=status,
            selected_strategy_id=expected_id,
            ranking=ranking.ranking,
            semantic_validation=accepted,
            evidence_ids=[s.evidence_id for s in evidence.software],
            explanation="\n\n".join(c.text for c in claims),
            explanation_method="artifact-derived-v1",
            explanation_claims=claims,
            agent_commentary=AgentCommentary(text=explanation),
        )
        return self._commit("final_decision", decision).model_dump(mode="json")

    def _decision_claims(self, selected_strategy_id: str | None):
        evidence, report, candidates = self._require_strategic_inputs()
        producers = {
            **ARTIFACT_PRODUCERS,
            "ranking": "StrategicAgent",
            "semantic_validation": "StrategicAgent",
        }
        if self.mode == "fixtures":
            producers = {name: f"fixture:{producer}" for name, producer in producers.items()}
        producers["input"] = (
            "TelemetryInput" if isinstance(self.case, TelemetryInput) else "StaticTelemetry"
        )
        claims = build_explanation(
            self.case,
            evidence,
            report,
            candidates,
            self.require("ranking", RankingResult),
            self.require("semantic_validation", SemanticValidationReport),
            selected_strategy_id,
            producers,
        )
        if self._countermeasure_context is not None:
            context = self._countermeasure_context
            claims.append(
                ExplanationClaim(
                    category="limitation",
                    text=(
                        f"Countermeasure input uses SBOM kind={context.sbom_kind} and "
                        f"OSV kind={context.osv_kind}; {len(context.advisories)} active advisories "
                        "correlate with existing CTI findings. "
                        "SBOM binding is declared, not attested. "
                        "OSV fixed boundaries do not establish a globally safe "
                        "or compatible upgrade; "
                        "OSV-only advisories do not become confirmed CTI findings."
                    ),
                    sources=[
                        ExplanationSource(
                            artifact="countermeasure_context",
                            pointer=pointer,
                            producer="ArtifactSession.collect_countermeasure_context",
                        )
                        for pointer in ("/sbom_kind", "/osv_kind", "/advisories", "/limitations")
                    ],
                )
            )
        return claims

    def record_provenance(self) -> dict:
        """Record input/output hashes and the agents responsible for each activity.

        Returns:
            dict: Configured backend receipt. Must follow publication of the decision.
        """
        self.require("final_decision", FinalDecision)
        self._verify_supply_chain_snapshot()
        self._verify_package_verification_context()
        if "provenance" in self._artifacts:
            # Retries also return the remote receipt identity and digest without repeating an
            # already confirmed write.
            return dict(self._provenance_receipt)
        stages = [
            # Declarative projection of domain dependencies, linking used/generated entities to
            # files. This is not a log of every LLM call or retry.
            ("telemetry", "TelemetryAgent", ["input"], ["runtime_evidence"]),
            ("lookup", "VulnerabilityAgent", ["runtime_evidence"], ["vulnerability_report"]),
            (
                "candidates",
                "CountermeasureAgent",
                ["runtime_evidence", "vulnerability_report"],
                ["candidate_strategies"],
            ),
            ("graph", "StrategicAgent", ["candidate_strategies"], ["argumentation_graph"]),
            ("ranking", "StrategicAgent", ["argumentation_graph"], ["ranking"]),
            (
                "validation",
                "StrategicAgent",
                [
                    "input",
                    "runtime_evidence",
                    "vulnerability_report",
                    "candidate_strategies",
                    "ranking",
                ],
                ["semantic_validation"],
            ),
            (
                "decision",
                "StrategicAgent",
                [
                    "input",
                    "runtime_evidence",
                    "vulnerability_report",
                    "candidate_strategies",
                    "ranking",
                    "semantic_validation",
                ],
                ["final_decision"],
            ),
        ]
        entities = [
            # Hash the bytes actually saved, including indentation and newlines. The digest supports
            # content comparison but is not a digital signature.
            ProvenanceEntity(
                id=name,
                filename=f"{name}.json",
                sha256=hashlib.sha256((self.output_dir / f"{name}.json").read_bytes()).hexdigest(),
            )
            for name in self._artifacts
        ]
        report = self.require("vulnerability_report", VulnerabilityReport)
        if isinstance(self.case, TelemetryInput):
            self._verify_telemetry_snapshot()
            entities.append(
                ProvenanceEntity(
                    id="telemetry_snapshot",
                    filename="telemetry_snapshot.json",
                    sha256=hashlib.sha256(
                        (self.output_dir / "telemetry_snapshot.json").read_bytes()
                    ).hexdigest(),
                )
            )
            stages.insert(0, ("collect", "TelemetryAgent", ["input"], ["telemetry_snapshot"]))
            next(stage for stage in stages if stage[0] == "telemetry")[2].append(
                "telemetry_snapshot"
            )
        if report.cti is not None:
            self._verify_cti_snapshot(report)
            entities.append(
                ProvenanceEntity(
                    id="cti_assessment",
                    filename="cti_assessment.json",
                    sha256=hashlib.sha256(
                        (self.output_dir / "cti_assessment.json").read_bytes()
                    ).hexdigest(),
                )
            )
            stages.insert(
                next(i for i, stage in enumerate(stages) if stage[0] == "lookup"),
                ("remote_lookup", "VulnerabilityAgent", ["runtime_evidence"], ["cti_assessment"]),
            )
            next(stage for stage in stages if stage[0] == "lookup")[2].append("cti_assessment")
        if report.package_assessment is not None:
            self._verify_cti_snapshot(report)
            name = "ubuntu_package_assessment"
            entities.append(
                ProvenanceEntity(
                    id=name,
                    filename=f"{name}.json",
                    sha256=hashlib.sha256(
                        (self.output_dir / f"{name}.json").read_bytes()
                    ).hexdigest(),
                )
            )
            stages.insert(
                next(i for i, stage in enumerate(stages) if stage[0] == "lookup"),
                (
                    "remote_package_assessment",
                    "VulnerabilityAgent",
                    ["runtime_evidence", "telemetry_snapshot"],
                    [name],
                ),
            )
            next(stage for stage in stages if stage[0] == "lookup")[2].append(name)
        if self.supply_chain_tool is not None:
            for name in ("supply_chain_snapshot", "countermeasure_context"):
                entities.append(
                    ProvenanceEntity(
                        id=name,
                        filename=f"{name}.json",
                        sha256=hashlib.sha256(
                            (self.output_dir / f"{name}.json").read_bytes()
                        ).hexdigest(),
                    )
                )
            offset = next(i for i, stage in enumerate(stages) if stage[0] == "candidates")
            stages[offset:offset] = [
                (
                    "supply_chain_lookup",
                    "CountermeasureAgent",
                    ["runtime_evidence"],
                    ["supply_chain_snapshot"],
                ),
                (
                    "supply_chain_context",
                    "CountermeasureAgent",
                    ["supply_chain_snapshot", "vulnerability_report"],
                    ["countermeasure_context"],
                ),
            ]
            next(stage for stage in stages if stage[0] == "candidates")[2].append(
                "countermeasure_context"
            )
            next(stage for stage in stages if stage[0] == "decision")[2].append(
                "countermeasure_context"
            )
        if self._package_verification_context is not None:
            name = "package_verification_context"
            entities.append(
                ProvenanceEntity(
                    id=name,
                    filename=f"{name}.json",
                    sha256=hashlib.sha256(
                        (self.output_dir / f"{name}.json").read_bytes()
                    ).hexdigest(),
                )
            )
            stages.insert(
                next(i for i, stage in enumerate(stages) if stage[0] == "candidates"),
                (
                    "prepare_package_verification",
                    "CountermeasureAgent",
                    ["runtime_evidence", "vulnerability_report", "ubuntu_package_assessment"],
                    [name],
                ),
            )
            next(stage for stage in stages if stage[0] == "candidates")[2].append(name)
        record = ProvenanceRecord(
            # Fixture mode explicitly identifies test-data producers, avoiding attribution of
            # outputs to an LLM that did not generate them.
            run_id=self.run_id,
            mode=self.mode,
            model=self.model,
            backend=getattr(self.provenance_tool, "backend", "local-provenance-mock-v1"),
            created_at=self.created_at,
            entities=entities,
            activities=[
                ProvenanceActivity(
                    id=name,
                    agent=agent if self.mode == "camel" else f"fixture:{agent}",
                    used=used,
                    generated=generated,
                )
                for name, agent, used, generated in stages
            ],
            agents=sorted(
                {agent if self.mode == "camel" else f"fixture:{agent}" for _, agent, _, _ in stages}
            ),
        )
        receipt = self.provenance_tool.record_provenance(record)
        # A future backend may persist provenance elsewhere. Keep a local session copy and verify
        # any file already written.
        path = self.output_dir / "provenance.json"
        if not path.exists():
            self._commit("provenance", record)
        else:
            if ProvenanceRecord.model_validate_json(path.read_text()) != record:
                raise ValueError("Stored provenance differs from the submitted record")
            self._artifacts["provenance"] = record
        self._provenance_receipt = dict(receipt)
        return receipt

    def assert_complete(self) -> FinalDecision:
        # Completion checks presence, schema validity, and agreement between memory and files. A
        # CAMEL DONE status or final_decision.json alone is insufficient.
        self._verify_telemetry_snapshot()
        self._verify_supply_chain_snapshot()
        for name, schema in ARTIFACT_SCHEMAS.items():
            value = self.require(name, schema)
            stored = schema.model_validate_json((self.output_dir / f"{name}.json").read_text())
            if value != stored:
                raise ValueError(f"Stored artifact differs from validated state: {name}")
        self._verify_package_verification_context()
        self._verify_cti_snapshot(self.require("vulnerability_report", VulnerabilityReport))
        if hasattr(self.provenance_tool, "verify_export"):
            receipt = self.provenance_tool.verify_export(
                self.require("provenance", ProvenanceRecord)
            )
            if receipt != self._provenance_receipt:
                raise ValueError("Stored provenance receipt differs from validated state")
        decision = self.require("final_decision", FinalDecision)
        # Rebuild explanations from their sources. Well-formed references/text and matching
        # file/memory contents alone do not establish correctness.
        if decision.explanation_method != "artifact-derived-v1" or (
            decision.explanation_claims != self._decision_claims(decision.selected_strategy_id)
        ):
            raise ValueError("Final explanation must be derived from the current artifacts")
        return decision


def json_payload(value: BaseModel | dict) -> str:
    # Normalize tool payloads: serialize Pydantic models or dictionaries as JSON strings, then
    # validate them again at publication boundaries.
    return value.model_dump_json() if isinstance(value, BaseModel) else json.dumps(value)
