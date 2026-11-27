"""Trasporto stdio reale: processi, isolamento, CAMEL e teardown senza socket."""

import json
import os
import sys
from pathlib import Path

import pytest

from thesis_agents.mcp.client import MCPClient, MCPError
from thesis_agents.mcp.settings import MCPStdioSettings
from thesis_agents.schemas import SoftwareObservation
from thesis_agents.tools.vulnerability_mcp import MCPVulnerabilityTool, lookup_contracts

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "tests/support/mcp_stdio_server.py"


def stdio_settings(tmp_path, *, kind="lookup", fault="none", **kwargs):
    return MCPStdioSettings(
        command=sys.executable,
        args=(
            str(SERVER),
            "--pid-file",
            str(tmp_path / "child.pid"),
            "--kind",
            kind,
            "--fault",
            fault,
        ),
        cwd=str(ROOT),
        expected_kind="mock",
        timeout_seconds=5,
        **kwargs,
    )


def assert_child_stopped(path):
    pid = int(path.read_text())
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)


def test_stdio_lookup_literal_arguments_environment_and_cleanup(tmp_path, monkeypatch):
    monkeypatch.setenv("PARENT_SENTINEL", "explicit-value")
    monkeypatch.setenv("UNMAPPED_SENTINEL", "unmapped-secret")
    shell_target = tmp_path / "shell-must-not-run"
    literal = f"$(touch {shell_target}); `touch {shell_target}`"
    settings = stdio_settings(tmp_path, env_from={"CHILD_SENTINEL": "PARENT_SENTINEL"})
    settings = settings.model_copy(
        update={
            "args": (
                *settings.args,
                "--state-file",
                str(tmp_path / "state.json"),
                "--literal",
                literal,
            )
        }
    )
    events = []
    with MCPClient(
        settings,
        contracts=lookup_contracts(),
        audit=events.append,
        stderr_path=tmp_path / "stderr.log",
    ) as connection:
        result = MCPVulnerabilityTool(connection).lookup_vulnerabilities(
            SoftwareObservation(package="log4j-core", version="2.14.1", evidence_id="E1")
        )
        assert result.vulnerabilities[0].evidence_ids == ["E1"]
        with pytest.raises(MCPError, match="non autorizzato"):
            connection.call_tool("unconfigured_tool", {}, lambda x: x)
    assert_child_stopped(tmp_path / "child.pid")
    assert json.loads((tmp_path / "state.json").read_text()) == {
        "literal": literal,
        "explicit": "explicit-value",
        "unmapped": None,
    }
    assert not shell_target.exists()
    assert "Fixture stderr" in (tmp_path / "stderr.log").read_text()
    assert events[-1]["status"] == "validated"
    audit = json.dumps(events)
    assert all(secret not in audit for secret in ("explicit-value", "unmapped-secret", literal))
    assert "explicit-value" not in settings.model_dump_json()
