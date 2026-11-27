"""Acquisizione OTEL: fixture dichiarate, parser esterno e confine HTTP effettivo."""

import hashlib
import importlib.util
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

from thesis_agents.mcp.client import digest
from thesis_agents.schemas.telemetry_source import TelemetryInput, unix_nano
from thesis_agents.tools.telemetry_http import evidence_from_snapshot

SERVER = Path(__file__).resolve().parents[1] / "services/otel_gateway/server.py"


@pytest.fixture
def gateway():
    spec = importlib.util.spec_from_file_location("gateway_under_test", SERVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def telemetry_input(case):
    return TelemetryInput(
        service_name="test-service",
        service_instance_id="test-instance",
        package_name="log4j-core",
        start_time="2026-01-01T00:00:00Z",
        end_time="2026-01-01T00:01:00Z",
        available_capabilities=case.available_capabilities,
    )


def otel_document(case, *, version="2.14.1"):
    attrs = {
        "service.name": case.service_name,
        "service.instance.id": case.service_instance_id,
        "thesis.software.name": case.package_name,
        "thesis.software.version": version,
    }
    return {
        "resourceLogs": [
            {
                "resource": {
                    "attributes": [
                        {"key": k, "value": {"stringValue": v}} for k, v in attrs.items()
                    ]
                },
                "scopeLogs": [
                    {
                        "logRecords": [
                            {
                                "observedTimeUnixNano": str(unix_nano(case.start_time) + 1000),
                                "body": {
                                    "stringValue": "Synthetic observation for transport tests"
                                },
                            }
                        ]
                    }
                ],
            }
        ]
    }


def write_export(path, *documents):
    path.write_text("".join(json.dumps(d) + "\n" for d in documents))
    return path


@pytest.fixture
def export(tmp_path, telemetry_input):
    return write_export(tmp_path / "otel.json", otel_document(telemetry_input))


def snapshot(gateway, export, case):
    return gateway.read_snapshot(
        export, case.query(), source_id="test-export", acquisition="recorded"
    )


def test_runtime_identity_unknown_flags_and_provenance(gateway, export, telemetry_input):
    data = snapshot(gateway, export, telemetry_input)
    evidence = evidence_from_snapshot(data)
    assert evidence.software[0].version == "2.14.1"
    assert evidence.endpoint_exposed is None and evidence.deserialization_observed is None
    assert data.source_sha256 == hashlib.sha256(export.read_bytes()).hexdigest()
    assert evidence.telemetry.snapshot_sha256 == digest(data.model_dump(mode="json"))
    assert evidence.software[0].evidence_id == data.observations[0].evidence_id
    assert data.observations[0].pointer == "/resourceLogs/0/scopeLogs/0/logRecords/0"
    assert data.acquisition == "recorded"
    assert data.observations[0].observed_time_unix_nano < unix_nano(data.acquired_at)


def test_rotated_export_is_rejected(gateway, export, telemetry_input, monkeypatch):
    original_fstat = gateway.os.fstat
    calls = 0

    def rotate_during_read(fd):
        nonlocal calls
        calls += 1
        if calls == 2:
            replacement = export.with_suffix(".replacement")
            replacement.write_bytes(export.read_bytes())
            replacement.replace(export)
        return original_fstat(fd)

    monkeypatch.setattr(gateway.os, "fstat", rotate_during_read)
    with pytest.raises(ValueError, match="changed while reading"):
        snapshot(gateway, export, telemetry_input)


@pytest.fixture
def gateway_url(export, tmp_path):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        base = f"http://127.0.0.1:{listener.getsockname()[1]}"
        with (tmp_path / "gateway.log").open("w+") as log:
            process = subprocess.Popen(
                [
                    sys.executable,
                    str(SERVER),
                    "--file",
                    str(export),
                    "--source-id",
                    "test-export",
                    "--fd",
                    str(listener.fileno()),
                ],
                pass_fds=(listener.fileno(),),
                stdout=log,
                stderr=log,
            )
            try:
                with httpx.Client(timeout=0.2, trust_env=False) as http:
                    for _ in range(150):
                        if process.poll() is not None:
                            log.seek(0)
                            pytest.fail(log.read())
                        try:
                            if http.get(base + "/health").status_code == 200:
                                break
                        except httpx.HTTPError:
                            pass
                        time.sleep(0.02)
                    else:
                        pytest.fail("Telemetry gateway not ready")
                yield base + "/v1/observations"
            finally:
                process.terminate()
                process.wait(timeout=5)
