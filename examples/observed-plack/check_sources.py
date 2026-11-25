"""Exercise real HTTP OTel/SBOM and read-only CTI MCP tools without inference.

Two tenant artifact sessions consume the same baseline observations. A third
session checks the workaround process separately. No ranking/validation is run.
The harness hosts the two HTTP gateways on temporary loopback ports, then closes
them. The configured CTI server runs in a separate process over MCP stdio.
"""

import argparse
import json
import sys
from contextlib import contextmanager
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from services.otel_gateway.server import handler_for as otel_handler
from services.sbom_gateway.server import Gateway
from services.sbom_gateway.server import handler_for as sbom_handler
from thesis_agents.execution_profiles import RealSources
from thesis_agents.execution_runtime import UnconfiguredBackend
from thesis_agents.mcp.client import MCPClient
from thesis_agents.mcp.cti_client import cti_contracts
from thesis_agents.mcp.settings import MCPStdioSettings
from thesis_agents.orchestration.artifacts import ArtifactSession
from thesis_agents.schemas import RuntimeEvidence, VulnerabilityReport
from thesis_agents.schemas.supply_chain import AssetBinding
from thesis_agents.schemas.telemetry_source import TelemetryInput
from thesis_agents.telemetry.settings import TelemetryHTTPSettings
from thesis_agents.tools.cti_mcp import CTIVulnerabilityTool
from thesis_agents.tools.sbom_http import HTTPSupplyChainTool, SupplyChainHTTPSettings
from thesis_agents.tools.telemetry_http import HTTPTelemetryTool

DATASET_SHA256 = "e3566009408385c7aea7901a9e6499132f0ae4bb07ccbd80d22e2171e5f7990c"


@contextmanager
def serve(handler):
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join(timeout=5)
            if thread.is_alive():
                raise RuntimeError("Gateway did not terminate")


def check(sources, output, cti_src, sqlite, policies):
    from integrate_sources import helpers, verify_installation
    from prepare_scenario import TenantPolicies

    helper = helpers()
    sources = sources.resolve()
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    manifest = json.loads((sources / "source-manifest.json").read_text())
    for relative, expected in manifest["files"].items():
        if helper.sha256(sources / relative) != expected:
            raise ValueError("Source integration manifest mismatch")
    verify_installation(sources / "workload")
    declared = TenantPolicies.model_validate_json(policies.read_bytes())
    tenants = [tenant.model_dump(mode="json") for tenant in declared.tenants]
    binding = AssetBinding.model_validate_json((sources / "asset-binding.json").read_bytes())
    gateway = Gateway(
        sources / "sbom.cdx.json",
        binding,
        "plack-cpan-installation",
        "provided",
        "unsupported",
        None,
    )
    # Launcher contains only service wiring; all matching happens in the external
    # read-only backend. Agents do not import its engine or access its SQLite file.
    launcher = (
        "import sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]); "
        "from cti_mcp.service import LookupService; from cti_mcp.server import create_server; "
        "service=LookupService(Path(sys.argv[2]),dataset_id='cve2owl_20260523_143950',"
        "dataset_kind='real'); create_server(service).run(transport='stdio')"
    )
    cti_settings = MCPStdioSettings(
        command=sys.executable,
        args=("-c", launcher, str(cti_src.resolve()), str(sqlite.resolve())),
        expected_kind="real",
        timeout_seconds=60,
    )
    audit, results = [], []
    with (
        serve(sbom_handler(gateway)) as sbom_url,
        MCPClient(
            cti_settings,
            contracts=cti_contracts(),
            audit=audit.append,
            stderr_path=output / "cti-server.log",
        ) as cti,
    ):
        sbom_settings = SupplyChainHTTPSettings(
            url=sbom_url + "/v1/enrichment",
            source_id="plack-cpan-installation",
            sbom_kind="provided",
            expected_kind="unsupported",
            sbom_sha256=helper.sha256(sources / "sbom.cdx.json"),
        )
        for mode in ("baseline", "workaround"):
            with serve(
                otel_handler(sources / mode / "otel.ndjson", "plack-sdk-" + mode, "sdk-file")
            ) as otel_url:
                telemetry_settings = TelemetryHTTPSettings(
                    url=otel_url + "/v1/observations",
                    source_id="plack-sdk-" + mode,
                    acquisition="sdk-file",
                )
                real_sources = RealSources(
                    telemetry=telemetry_settings,
                    countermeasure_input=sbom_settings,
                    vulnerability=cti_settings,
                    vulnerability_adapter="cve2owl-v1",
                    cti_dataset_sha256=DATASET_SHA256,
                )
                for tenant in tenants if mode == "baseline" else tenants[:1]:
                    folder = output / mode / tenant["tenant_id"]
                    case = TelemetryInput.model_validate_json(
                        (sources / mode / "telemetry-input.json").read_bytes()
                    )
                    case.prohibited_actions = [] if tenant["upgrade_permitted"] else ["upgrade"]
                    session = ArtifactSession(
                        case,
                        folder,
                        model="source-integration-no-inference",
                        telemetry_tool=HTTPTelemetryTool(telemetry_settings, audit.append),
                        supply_chain_tool=HTTPSupplyChainTool(sbom_settings, audit.append),
                        vulnerability_tool=CTIVulnerabilityTool(
                            cti, folder, expected_dataset_sha256=DATASET_SHA256
                        ),
                        ranking_tool=UnconfiguredBackend(),
                        semantic_tool=UnconfiguredBackend(),
                        provenance_tool=UnconfiguredBackend(),
                    )
                    evidence = session.collect_runtime_evidence()
                    session.publish_runtime_evidence(json.dumps(evidence))
                    report = session.lookup_vulnerabilities()
                    session.publish_vulnerability_report(json.dumps(report))
                    context = session.collect_countermeasure_context()
                    runtime = session.require("runtime_evidence", RuntimeEvidence)
                    findings = session.require("vulnerability_report", VulnerabilityReport)
                    assert runtime.software[0].version == "0.34"
                    assert runtime.endpoint_exposed is None
                    assert runtime.deserialization_observed is None
                    assert findings.lookup_status == "matched"
                    assert [v.cve_id for v in findings.vulnerabilities] == ["CVE-2025-40923"]
                    assert context["osv_kind"] == "unsupported" and context["advisories"] == []
                    assert context["runtime_evidence_id"] == runtime.software[0].evidence_id
                    assert context["report_cves_without_osv_match"] == ["CVE-2025-40923"]
                    helper.write_json(folder / "tenant-policy.json", tenant)
                    helper.write_json(
                        folder / "sources-profile.json", real_sources.model_dump(mode="json")
                    )
                    results.append(
                        {
                            "mode": mode,
                            "tenant_id": tenant["tenant_id"],
                            "run_id": session.run_id,
                            "runtime": runtime.model_dump(mode="json"),
                            "cves": [v.cve_id for v in findings.vulnerabilities],
                            "osv_kind": context["osv_kind"],
                        }
                    )
    # Gateway acquisition times differ per request; the underlying observations,
    # selectors, source bytes and evidence IDs must still be identical.
    for result in results[:2]:
        runtime = result["runtime"]
        result["shared_observation"] = {
            **runtime,
            "telemetry": {k: v for k, v in runtime["telemetry"].items() if k != "snapshot_sha256"},
        }
    assert results[0]["shared_observation"] == results[1]["shared_observation"]
    assert results[0]["run_id"] != results[1]["run_id"]
    helper.write_json(output / "audit.json", audit)
    helper.write_json(
        output / "verification.json",
        {
            "passed": True,
            "sessions": results,
            "http_gateways_closed": True,
            "cti_transport": "mcp-stdio",
            "cti_dataset_sha256": DATASET_SHA256,
            "source_manifest_sha256": helper.sha256(sources / "source-manifest.json"),
            "tenant_policies_sha256": helper.sha256(policies),
            "llm_calls": 0,
            "fabric_access": "none",
            "osv_requests": 0,
            "semantic_context_rebinding": "pending",
            "ranking_and_validation": "not-executed",
        },
    )
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cti-src", type=Path, required=True)
    parser.add_argument("--sqlite", type=Path, required=True)
    parser.add_argument("--policies", type=Path, default=Path("config/plack/tenant-policies.json"))
    args = parser.parse_args()
    print(json.dumps(check(args.sources, args.output, args.cti_src, args.sqlite, args.policies)))
