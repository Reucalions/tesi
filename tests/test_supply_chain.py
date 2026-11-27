"""SBOM/OSV: identità esplicite, paginazione completa e contesto consegnato da CAMEL."""

import importlib.util
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

from thesis_agents.fixtures import fixture_evidence
from thesis_agents.orchestration.artifacts import ArtifactSession
from thesis_agents.schemas import VulnerabilityReport
from thesis_agents.schemas.supply_chain import (
    AssetBinding,
    SupplyChainQuery,
    select_component,
)
from thesis_agents.tools.sbom_http import HTTPSupplyChainTool, SupplyChainHTTPSettings

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "services/sbom_gateway/server.py"
SBOM = ROOT / "services/sbom_gateway/data/log4j-demo.cdx.json"


@pytest.fixture
def gateway_module():
    spec = importlib.util.spec_from_file_location("sbom_gateway_test", SERVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def query(case):
    return SupplyChainQuery(
        service_name=case.service_name,
        software={
            "package": case.package_name,
            "version": case.package_version,
            "evidence_id": "E1",
        },
    )


@pytest.fixture
def binding(case):
    return AssetBinding(
        service_name=case.service_name,
        runtime_package=case.package_name,
        component_ref="log4j-core",
    )


@pytest.fixture
def advisory():
    return {
        "id": "TEST-OSV-1",
        "modified": "2026-01-01T00:00:00Z",
        "aliases": ["CVE-2021-44228"],
        "affected": [
            {
                "package": {"ecosystem": "Maven", "name": "org.apache.logging.log4j:log4j-core"},
                "ranges": [
                    {"type": "ECOSYSTEM", "events": [{"introduced": "0"}, {"fixed": "2.15.0"}]}
                ],
            }
        ],
    }


@pytest.fixture
def snapshot(gateway_module, query, binding, advisory):
    gateway = gateway_module.Gateway(
        SBOM, binding, "test-sbom", "demo", "mock", "http://127.0.0.1/osv"
    )
    with httpx.Client(
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"vulns": [advisory]}))
    ) as http:
        return gateway.assess(query, http)


@pytest.fixture
def report(case, tmp_path):
    session = ArtifactSession(case, tmp_path / "report")
    session.publish_runtime_evidence(fixture_evidence(session).model_dump_json())
    return VulnerabilityReport.model_validate(session.lookup_vulnerabilities())


@pytest.mark.parametrize(
    "fault", ["version", "asset", "binding", "purl", "duplicate", "format", "nested"]
)
def test_sbom_binding_rejects_incompatible_inventory(query, binding, fault):
    document = json.loads(SBOM.read_text())
    if fault == "version":
        query.software.version = "2.17.1"
    elif fault == "asset":
        query.service_name = "another-service"
    elif fault == "binding":
        binding.component_ref = "absent"
    elif fault == "purl":
        document["components"][0]["purl"] = "pkg:maven/another/component@2.14.1"
    elif fault == "duplicate":
        document["components"].append(document["components"][0])
    elif fault == "format":
        document["bomFormat"] = "SPDX"
    elif fault == "nested":
        document["components"][0]["components"] = [{}]
    with pytest.raises(ValueError):
        select_component(document, binding, query)


def test_osv_pagination_is_completed_even_when_first_page_is_empty(
    gateway_module, query, binding, advisory
):
    calls = []

    def respond(request):
        body = json.loads(request.content)
        calls.append(body)
        return httpx.Response(
            200,
            json={"vulns": [advisory]} if "page_token" in body else {"next_page_token": "page-1"},
        )

    gateway = gateway_module.Gateway(
        SBOM, binding, "test-sbom", "demo", "mock", "http://127.0.0.1/osv"
    )
    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        result = gateway.assess(query, http)
    assert len(result.pages) == 2
    assert calls[1] == calls[0] | {"page_token": "page-1"}


@pytest.fixture
def supply_chain_server(tmp_path, advisory):
    processes = []

    def launch(script, arguments):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            base = f"http://127.0.0.1:{listener.getsockname()[1]}"
            log = (tmp_path / f"server-{len(processes)}.log").open("w+")
            process = subprocess.Popen(
                [sys.executable, str(script), "--fd", str(listener.fileno()), *arguments],
                pass_fds=(listener.fileno(),),
                stdout=log,
                stderr=log,
            )
            processes.append((process, log))
        with httpx.Client(timeout=0.2, trust_env=False) as http:
            for _ in range(200):
                if process.poll() is not None:
                    log.seek(0)
                    pytest.fail(log.read())
                try:
                    if http.get(base + "/health").status_code == 200:
                        return base
                except httpx.HTTPError:
                    pass
                time.sleep(0.02)
        pytest.fail("Supply chain server not ready")

    def start(*, status=200, pages=None):
        replies = tmp_path / "replies.json"
        requests = tmp_path / "requests.jsonl"
        replies.write_text(
            json.dumps(
                {"status": status, "pages": pages if pages is not None else [{"vulns": [advisory]}]}
            )
        )
        osv = launch(
            ROOT / "tests/support/osv_http_server.py",
            ["--replies", str(replies), "--requests", str(requests)],
        )
        gateway = launch(
            SERVER,
            [
                "--sbom",
                str(SBOM),
                "--source-id",
                "test-sbom",
                "--sbom-kind",
                "demo",
                "--service-name",
                "payment-api",
                "--runtime-package",
                "log4j-core",
                "--component-ref",
                "log4j-core",
                "--osv-kind",
                "mock",
                "--osv-url",
                osv + "/query",
            ],
        )
        return gateway + "/v1/enrichment", requests

    try:
        yield start
    finally:
        for process, log in reversed(processes):
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
            log.close()


def settings_for(url, **overrides):
    return SupplyChainHTTPSettings(
        url=url, expected_kind="mock", source_id="test-sbom", sbom_kind="demo", **overrides
    )


@pytest.mark.mcp_http
@pytest.mark.parametrize("fault", ["http", "source", "kind", "pin", "version"])
def test_http_errors_do_not_fall_back(supply_chain_server, query, fault):
    url, _ = supply_chain_server(status=503 if fault == "http" else 200)
    settings = settings_for(url).model_dump()
    if fault == "source":
        settings["source_id"] = "wrong"
    elif fault == "kind":
        settings["expected_kind"] = "live"
    elif fault == "pin":
        settings["sbom_sha256"] = "0" * 64
    elif fault == "version":
        query.software.version = "99"
    events = []
    with pytest.raises(RuntimeError, match="collection failed"):
        HTTPSupplyChainTool(
            SupplyChainHTTPSettings.model_validate(settings), events.append
        ).collect(query)
    assert events[0]["status"] == "failed"
