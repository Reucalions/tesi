"""CPAN coverage and provenance failures must stop enrichment, never imply safety."""

import copy
import importlib.util
import json
from pathlib import Path

import httpx
import pytest

from services.sbom_gateway.server import Gateway
from thesis_agents.execution_profiles import RealSources
from thesis_agents.mcp.client import digest
from thesis_agents.schemas import VulnerabilityReport
from thesis_agents.schemas.supply_chain import (
    AssetBinding,
    SupplyChainQuery,
    SupplyChainSnapshot,
    countermeasure_context,
)

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def cpan(tmp_path):
    ref = "pkg:cpan/Plack-Middleware-Session@0.34"
    document = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "components": [
            {
                "bom-ref": ref,
                "type": "library",
                "name": "Plack-Middleware-Session",
                "version": "0.34",
                "purl": ref,
            }
        ],
    }
    path = tmp_path / "sbom.json"
    path.write_text(json.dumps(document))
    binding = AssetBinding(
        service_name="plack", runtime_package="Plack::Middleware::Session", component_ref=ref
    )
    query = SupplyChainQuery(
        service_name="plack",
        software={
            "package": "Plack::Middleware::Session",
            "version": "0.34",
            "evidence_id": "otel:E1",
        },
    )
    return path, binding, query


def assess(cpan):
    path, binding, query = cpan

    def forbidden(request):
        raise AssertionError("Unsupported CPAN must not make OSV requests")

    with httpx.Client(transport=httpx.MockTransport(forbidden)) as http:
        return Gateway(path, binding, "cpan-test", "provided", "unsupported", None).assess(
            query, http
        )


def test_cpan_has_explicit_coverage_without_fake_osv_page(cpan):
    snapshot = assess(cpan)
    assert snapshot.contract == "sbom-cpan-v1" and snapshot.backend == "sbom-cpan-http-v1"
    assert snapshot.osv_url is None and snapshot.pages == []
    report = VulnerabilityReport(asset_id="plack", lookup_status="unsupported", vulnerabilities=[])
    context = countermeasure_context(snapshot, report)
    assert context.component.purl.startswith("pkg:cpan/")
    assert context.osv_kind == "unsupported" and context.advisories == []
    assert "unavailable OSV coverage" in " ".join(context.limitations)
    assert report.lookup_status == "unsupported"


@pytest.mark.parametrize(
    "change",
    [
        {"osv_kind": "live"},
        {"osv_kind": "mock"},
        {"osv_url": "https://api.osv.dev/v1/query"},
        {"pages": [{"request": {}, "response": {}}]},
        {"contract": "sbom-osv-v1"},
        {"backend": "sbom-osv-http-v1"},
    ],
)
def test_cpan_cannot_masquerade_as_live_or_empty_osv_result(cpan, change):
    payload = assess(cpan).model_dump(mode="json") | change
    with pytest.raises(ValueError, match="CPAN requires"):
        SupplyChainSnapshot.model_validate(payload)


@pytest.mark.parametrize("fault", ["version", "module-name", "author", "maven", "digest"])
def test_cpan_identity_and_source_digests_are_binding(cpan, fault):
    payload = assess(cpan).model_dump(mode="json")
    component = payload["document"]["components"][0]
    if fault == "version":
        component["version"] = "0.36"
        component["purl"] = "pkg:cpan/Plack-Middleware-Session@0.36"
    elif fault == "module-name":
        component["name"] = "Plack::Middleware::Session"
    elif fault == "author":
        component["purl"] = "pkg:cpan/MIYAGAWA/Plack-Middleware-Session@0.34"
    elif fault == "maven":
        component.update(purl="pkg:maven/x/y@0.34", name="y", group="x")
    else:
        payload["source_sha256"] = "broken"
    payload["document_sha256"] = digest(payload["document"])
    with pytest.raises(ValueError):
        SupplyChainSnapshot.model_validate(payload)


def test_real_sources_accept_cpan_gap_but_still_reject_mock_and_demo():
    sources = {
        "telemetry": {
            "url": "http://localhost/otel",
            "source_id": "observed-plack",
            "acquisition": "sdk-file",
        },
        "vulnerability": {
            "transport": "mcp",
            "url": "http://localhost/mcp",
            "expected_kind": "real",
        },
        "vulnerability_adapter": "cve2owl-v1",
        "countermeasure_input": {
            "url": "http://localhost/sbom",
            "source_id": "plack",
            "sbom_kind": "provided",
            "expected_kind": "unsupported",
        },
    }
    assert RealSources.model_validate(sources).countermeasure_input.expected_kind == "unsupported"
    for key, value in [("sbom_kind", "demo"), ("expected_kind", "mock")]:
        changed = copy.deepcopy(sources)
        changed["countermeasure_input"][key] = value
        with pytest.raises(ValueError):
            RealSources.model_validate(changed)


def test_modified_installation_is_rejected_before_sbom_generation(tmp_path):
    path = ROOT / "examples/observed-plack/integrate_sources.py"
    spec = importlib.util.spec_from_file_location("plack_sources", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    local = tmp_path / "local"
    local.mkdir()
    (local / "Session.pm").write_text("modified dependency")
    (tmp_path / "source_manifest.json").write_text(json.dumps({"files": {}}))
    (tmp_path / "installation-inventory.json").write_text(
        json.dumps({"installed_files": {"Session.pm": "a" * 64}})
    )
    with pytest.raises(ValueError, match="Installed inventory mismatch"):
        module.verify_installation(tmp_path)
