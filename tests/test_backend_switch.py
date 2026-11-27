"""One launcher, explicit backend switch. Real-mode integration uses synthetic services."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest
import test_canonical_preparation as preparation_tests
import test_telemetry as telemetry_tests
from test_camel_integration import ScriptedToolModel
from test_mcp_stdio import assert_child_stopped, stdio_settings

from services.otel_gateway.server import read_snapshot
from services.sbom_gateway.server import Gateway
from thesis_agents.execution_profiles import RealExecutionProfile
from thesis_agents.fixtures import fixture_candidates
from thesis_agents.main import main
from thesis_agents.mcp.shared_client import SharedMCPProfile
from thesis_agents.orchestration.artifacts import ArtifactSession
from thesis_agents.schemas.supply_chain import AssetBinding, SupplyChainQuery
from thesis_agents.schemas.telemetry_source import TelemetryInput, TelemetryQuery

canonical_case = preparation_tests.canonical_case
ROOT = Path(__file__).resolve().parents[1]


def example():
    return json.loads((ROOT / "config/backends.real.example.json").read_bytes())


def test_real_requires_configuration_and_forbids_fixture_execution(tmp_path):
    assert (
        main(["--backend-mode", "real", "--mode", "fixtures", "--output", str(tmp_path / "out")])
        == 1
    )
    assert main(["--backend-mode", "real", "--output", str(tmp_path / "out")]) == 1
    assert not (tmp_path / "out").exists()


@pytest.fixture
def real_case(canonical_case, tmp_path):
    source, request, preparation = canonical_case
    case = TelemetryInput(
        service_name=request.asset_id,
        service_instance_id="switch-fixture",
        package_name="log4j-core",
        start_time="2026-01-01T00:00:00Z",
        end_time="2026-01-01T00:01:00Z",
        available_capabilities=[],
        prohibited_actions=[],
    )
    export = tmp_path / "otel.json"
    telemetry_tests.write_export(export, telemetry_tests.otel_document(case))
    binding = AssetBinding(
        service_name=case.service_name,
        runtime_package=case.package_name,
        component_ref="log4j-core",
    )
    gateway = Gateway(
        ROOT / "services/sbom_gateway/data/log4j-demo.cdx.json",
        binding,
        "switch-sbom",
        "provided",
        "live",
        "https://api.osv.dev/v1/query",
    )

    class Handler(BaseHTTPRequestHandler):
        fault = None

        def log_message(self, *args):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/telemetry":
                data = read_snapshot(
                    export,
                    TelemetryQuery.model_validate(body),
                    source_id="switch-otel",
                    acquisition="recorded",
                )
            elif self.path == "/supply":
                with httpx.Client(
                    transport=httpx.MockTransport(lambda r: httpx.Response(200, json={}))
                ) as http:
                    data = gateway.assess(SupplyChainQuery.model_validate(body), http)
            else:
                self.send_error(404)
                return
            encoded = data.model_dump_json().encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}"
    lookup = stdio_settings(tmp_path, kind="lookup-real-fixture").model_dump(mode="json")
    lookup.update(expected_kind="real")
    lookup["args"][2] = str(tmp_path / "lookup.pid")
    shared = stdio_settings(tmp_path, kind="shared").model_dump(mode="json")
    shared.update(expected_kind="real")
    shared["args"][2] = str(tmp_path / "shared.pid")
    payload = dict(
        contract="real-execution-v1",
        sources={
            "telemetry": {
                "url": url + "/telemetry",
                "source_id": "switch-otel",
                "acquisition": "recorded",
            },
            "vulnerability": lookup,
            "vulnerability_adapter": "lookup-v1",
            "countermeasure_input": {
                "url": url + "/supply",
                "expected_kind": "live",
                "source_id": "switch-sbom",
                "sbom_kind": "provided",
            },
        },
        preparation=preparation.model_dump(mode="json"),
        preparation_scope=request.model_dump(mode="json", include={"assessments", "bindings"}),
        shared=SharedMCPProfile.model_validate({"connection": shared}).model_dump(mode="json"),
        ranking={
            "tenant_id": "fixture",
            "knowledge_snapshot_id": preparation.knowledge_snapshot_id,
            "knowledge_snapshot_digest": "sha256:" + "b" * 64,
            "ontology_digest": "sha256:" + "a" * 64,
        },
        validation={
            "ontology_key": "fixture-tbox",
            "asset_iri": "urn:switch:asset",
            "bindings": [
                {**b.model_dump(), "countermeasure_iri": "urn:switch:" + b.ontology_individual}
                for b in request.bindings
            ],
            "available_capabilities": [],
            "prohibited_actions": [],
            "constraint_mappings": [],
            "policy_source": "Explicit synthetic operator policy",
        },
    )
    RealExecutionProfile.model_validate(payload)
    case_path, profile_path = tmp_path / "input.json", tmp_path / "profile.json"
    case_path.write_text(case.model_dump_json())
    profile_path.write_text(json.dumps(payload))
    try:
        yield case_path, profile_path, payload
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.fixture
def scripted_models(monkeypatch):
    from thesis_agents.canonical.session import PreparationSession
    from thesis_agents.config import ModelSettings
    from thesis_agents.strategic.finalization_session import NativeFinalizationSession
    from thesis_agents.strategic.selection_session import NativeSelectionSession
    from thesis_agents.strategic.session import NativeStrategicSession
    from thesis_agents.strategic.validation_session import NativeValidationSession

    current = []
    original = ArtifactSession.__init__

    def init(self, *args, **kwargs):
        original(self, *args, **kwargs)
        current[:] = [self]

    monkeypatch.setattr(ArtifactSession, "__init__", init)

    def capture_native(cls):
        original_native = cls.__init__

        def init_native(self, *args, **kwargs):
            original_native(self, *args, **kwargs)
            current[:] = [self]

        monkeypatch.setattr(cls, "__init__", init_native)

    for cls in (
        PreparationSession,
        NativeStrategicSession,
        NativeValidationSession,
        NativeSelectionSession,
        NativeFinalizationSession,
    ):
        capture_native(cls)

    class Model(ScriptedToolModel):
        def _run(self, messages, response_format=None, tools=None):
            if not isinstance(self.session, ArtifactSession):
                names = {t["function"]["name"] for t in tools or []}
                if not names:
                    return self._completion(content='{"content":"Published","failed":false}')
                assert len(names) == 1
                name = names.pop()
                if name == "get_context" or isinstance(self.session, PreparationSession):
                    arguments = {}
                else:
                    arguments = {
                        k: v for k, v in self.session.next_operation().items() if k != "tool"
                    }
                self.tool_calls.append(name)
                return self._completion(
                    tool_calls=[
                        {
                            "id": f"native-{len(messages)}",
                            "type": "function",
                            "function": {"name": name, "arguments": json.dumps(arguments)},
                        }
                    ]
                )
            if not tools and "Coordinate exactly" not in str(messages[0].get("content", "")):
                return self._completion(content='{"content":"Published","failed":false}')
            return super()._run(messages, response_format=response_format, tools=tools)

    class Settings:
        model = "scripted-fixture-only"

        def create_backend(self):
            return Model(current[0])

    monkeypatch.setattr(ModelSettings, "from_env", lambda: Settings())


def args_for(real_case, output):
    case, profile, _ = real_case
    return [
        "--backend-mode",
        "real",
        "--backends",
        str(profile),
        "--input",
        str(case),
        "--output",
        str(output),
    ]


@pytest.mark.mcp_http
@pytest.mark.parametrize(
    "scenario,selected,outcome",
    [
        ("missing", None, "requires_prerequisites"),
        ("accepted", "S_UPGRADE", "recommended"),
        ("alternative", "S_ISOLATE", "recommended"),
        ("review", None, "requires_review"),
        ("rejected", None, "no_valid_strategy"),
    ],
)
def test_one_launcher_real_routes_all_native_stages_without_instantiating_mocks(
    real_case, scripted_models, tmp_path, monkeypatch, scenario, selected, outcome
):
    import thesis_agents.orchestration.artifacts as artifacts
    from thesis_agents.mcp.operational_contracts import ACTION_REQUIREMENTS

    case_path, profile_path, profile = real_case
    case = json.loads(case_path.read_bytes())
    if scenario != "missing":
        profile["validation"]["available_capabilities"] = sorted(
            {c for caps in ACTION_REQUIREMENTS.values() for c in caps} | {"operator_review"}
        )
        if scenario != "review":
            profile["validation"]["constraint_mappings"] = [
                {
                    "strategy_id": c.id,
                    "constraint": constraint,
                    "required_capabilities": ["operator_review"],
                }
                for c in fixture_candidates(["CVE-2021-44228"]).strategies
                for constraint in c.constraints
            ]
        profile["validation"]["prohibited_actions"] = (
            ["upgrade"]
            if scenario == "alternative"
            else list(ACTION_REQUIREMENTS)
            if scenario == "rejected"
            else []
        )
    for key in ("available_capabilities", "prohibited_actions"):
        case[key] = profile["validation"][key]
    case_path.write_text(json.dumps(case))
    profile_path.write_text(json.dumps(profile))

    def forbidden(*args, **kwargs):
        raise AssertionError("Mock instantiated in real mode")

    for name in (
        "MockVulnerabilityTool",
        "MockRankingTool",
        "MockSemanticTool",
        "MockProvenanceTool",
    ):
        monkeypatch.setattr(artifacts, name, forbidden)
    output = tmp_path / "real-run"
    assert main(args_for(real_case, output)) == 0
    state = json.loads((output / "execution.json").read_bytes())
    assert state["backend_mode"] == "real" and state["status"] == "dry_run_completed"
    assert state["completed_stages"] == [
        "sources",
        "preparation",
        "ranking",
        "validation",
        "recommendation",
        "finalization",
    ]
    assert state["recommendation"] == "published" and state["shared_finalization"] == "completed"
    dag = json.loads((output / "dag.json").read_bytes())
    assert len(dag["nodes"]) == 8
    assert all(n["status"] == "completed" for n in dag["nodes"].values())
    recommendation = json.loads((output / state["recommendation_file"]).read_bytes())
    assert recommendation["results"][0]["selected_strategy_id"] == selected
    assert recommendation["results"][0]["outcome"] == outcome
    validation = json.loads((output / "validation/native_strategic_validation.json").read_bytes())
    assert len(validation["attempts"]) == 4
    if scenario == "missing":
        assert all(
            a["response"]["effectiveStatus"] == "requires_prerequisites"
            for a in validation["attempts"]
        )
    finalization = json.loads((output / state["finalization_file"]).read_bytes())
    assert finalization["shared_finalization"] == "completed"
    assert finalization["results"][0]["ledger_readback_verified"] is True
    assert finalization["results"][0]["record"]["transaction_id"].startswith("fixture-tx-")
    assert not (output / "sources/final_decision.json").exists()
    assert_child_stopped(tmp_path / "lookup.pid")
    assert_child_stopped(tmp_path / "shared.pid")


@pytest.mark.mcp_http
def test_real_remote_failure_never_falls_back_to_mockup(real_case, scripted_models, tmp_path):
    case_path, profile_path, profile = real_case
    profile["shared"]["connection"]["args"][-1] = "disconnect"
    profile_path.write_text(json.dumps(profile))
    output = tmp_path / "failed"
    assert main(args_for(real_case, output)) == 1
    state = json.loads((output / "execution.json").read_bytes())
    assert state["status"] == "failed" and state["completed_stages"] == ["sources", "preparation"]
    dag = json.loads((output / "dag.json").read_bytes())
    assert dag["nodes"]["strategic_native_ranking"]["status"] == "failed"
    assert dag["nodes"]["strategic_native_validation"]["status"] == "blocked"
    assert dag["nodes"]["strategic_native_selection"]["status"] == "blocked"
    assert not (output / "validation").exists() and not (output / "final_decision.json").exists()
    assert_child_stopped(tmp_path / "shared.pid")


@pytest.mark.mcp_http
def test_real_empty_assessment_is_a_bounded_outcome_without_ranking(
    real_case, scripted_models, tmp_path
):
    case_path, profile_path, profile = real_case
    profile["sources"]["vulnerability"]["args"][-1] = "unsupported"
    profile_path.write_text(json.dumps(profile))
    output = tmp_path / "no-findings"
    assert main(args_for(real_case, output)) == 0
    state = json.loads((output / "execution.json").read_bytes())
    assert state["status"] == "assessment_completed" and state["outcome"] == "insufficient_evidence"
    assert state["recommendation"] == "not_applicable" and not (tmp_path / "shared.pid").exists()
    assert state["shared_finalization"] == "not_applicable"
    dag = json.loads((output / "dag.json").read_bytes())
    assert all(
        n["status"] == "skipped"
        for k, n in dag["nodes"].items()
        if k.startswith(("semantic_", "strategic_"))
    )


@pytest.mark.mcp_http
@pytest.mark.parametrize(
    "fault", ["finalization-commit", "finalization-digest", "finalization-readback"]
)
def test_shared_finalization_failure_does_not_publish_success(
    real_case, scripted_models, tmp_path, fault
):
    _, profile_path, profile = real_case
    profile["shared"]["connection"]["args"][-1] = fault
    profile_path.write_text(json.dumps(profile))
    output = tmp_path / "finalization-failed"
    assert main(args_for(real_case, output)) == 1
    state = json.loads((output / "execution.json").read_bytes())
    assert state["status"] == "failed" and state["shared_finalization"] == "pending"
    assert state["completed_stages"][-1] == "recommendation"
    dag = json.loads((output / "dag.json").read_bytes())
    assert dag["nodes"]["strategic_native_selection"]["status"] == "completed"
    assert dag["nodes"]["strategic_native_finalization"]["status"] == "failed"
    assert not (output / "finalization/native_strategic_finalization.json").exists()
    assert list((output / "finalization/native").rglob("document.json"))
    assert_child_stopped(tmp_path / "shared.pid")
