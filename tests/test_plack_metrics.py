"""Measurement boundaries, missing data and read-only exporter behavior."""

import asyncio
import importlib.util
import json
import os
import subprocess
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from thesis_agents.observability.metrics import (
    RunObserver,
    bind_run_id,
    metric_phase,
    model_usage,
    observed_call,
    parse_peer_metrics,
    sample_process_tree,
)
from thesis_agents.observability.summary import fabric_windows, prometheus_text, write_summary
from thesis_agents.observability.workforce import MetricsWorkforceCallback

PROJECT = Path(__file__).parents[1]


@pytest.fixture
def observer(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "thesis_agents.observability.metrics.sample_process_tree",
        lambda: dict(
            root_rss_bytes=1000,
            tree_rss_bytes=2500,
            processes=2,
            incomplete=False,
        ),
    )
    return RunObserver(
        tmp_path / "metrics", tenant="Org2MSP", mode="camel", scope="unit_test", config={}
    )


def test_phase_failures_retries_recoveries_and_tool_errors_are_distinct(observer):
    with observer:
        bind_run_id("run-fixture")
        callback = MetricsWorkforceCallback(observer)
        event = SimpleNamespace(task_id="telemetry")
        callback.log_task_started(event)
        callback.log_task_failed(event)
        callback.log_task_started(event)
        with observed_call("tool_call", name="collect_runtime_evidence", role="TelemetryAgent"):
            pass
        callback.log_task_completed(event)
        with pytest.raises(ValueError), metric_phase("strategic_native_ranking"):
            with observed_call("tool_call", name="rank_remediations"):
                raise ValueError("fixture failure")
    summary = json.loads((observer.output / "summary.json").read_bytes())
    assert summary["phase_retries"] == 1 and summary["phase_recoveries"] == 1
    assert summary["phase_errors"] == 2 and summary["tool_errors"] == 1
    assert summary["transport_retries"] is None
    assert summary["memory"]["sampled_peak_tree_rss_bytes"] == 2500
    assert summary["fabric"] == [] and not summary["coverage"]["fabric"]
    assert len(summary["phases"]) == 2


def test_observation_does_not_retry_or_suppress_domain_failure(observer):
    calls = []
    with pytest.raises(RuntimeError), observer:
        with observed_call("tool_call", name="fixture"):
            calls.append(1)
            raise RuntimeError("real boundary failed")
    summary = json.loads((observer.output / "summary.json").read_bytes())
    assert calls == [1] and summary["status"] == "failed" and summary["tool_errors"] == 1


def test_inactive_observation_preserves_results_and_errors():
    with observed_call("tool_call", name="fixture"):
        result = object()
    assert result is not None
    with pytest.raises(ValueError), metric_phase("fixture"):
        raise ValueError("unchanged")


def test_resource_probe_errors_remain_missing_not_zero(observer, monkeypatch):
    def fail():
        raise OSError("fixture denied")

    monkeypatch.setattr("thesis_agents.observability.metrics.sample_process_tree", fail)
    with observer:
        bind_run_id("run-unobserved")
    summary = json.loads((observer.output / "summary.json").read_bytes())
    assert summary["memory"]["sampled_peak_tree_rss_bytes"] is None
    assert not summary["coverage"]["resources"]
    text = prometheus_text(summary)
    assert "plack_run_sampled_peak_tree_rss_bytes{" not in text
    assert summary["collection_errors"]["resource_sample_error"] >= 2


def test_same_observer_cannot_cross_tenants_or_runs(observer):
    with observer:
        bind_run_id("run-one")
        with pytest.raises(ValueError, match="cross run"):
            bind_run_id("run-two")


def test_model_usage_keeps_provider_counts_and_unknowns():
    counts = dict(prompt_tokens=3, completion_tokens=2, total_tokens=5)
    assert model_usage(SimpleNamespace(usage=counts)) == counts
    assert model_usage(SimpleNamespace(usage=None)) is None
    assert model_usage(SimpleNamespace(usage=dict(prompt_tokens=True))) is None


def test_sync_and_async_model_hooks_measure_logical_calls_without_changing_payload(
    observer, monkeypatch
):
    from thesis_agents.orchestration.bounded_model import BoundedCompatibleModel
    from thesis_agents.orchestration.phase_tool_model import PhaseToolCompatibleModel

    result = SimpleNamespace(usage=dict(prompt_tokens=4, completion_tokens=1, total_tokens=5))
    calls = []

    def sync(self, messages, response_format=None, tools=None):
        calls.append(messages)
        return result

    async def asynchronous(self, messages, response_format=None, tools=None):
        return sync(self, messages, response_format, tools)

    monkeypatch.setattr(BoundedCompatibleModel, "_run", sync)
    monkeypatch.setattr(BoundedCompatibleModel, "_arun", asynchronous)
    model = object.__new__(PhaseToolCompatibleModel)
    model.model_type = "fixture-model"
    payload = [{"role": "user", "content": "unchanged"}]
    with observer:
        assert model._run(payload) is result
        assert asyncio.run(model._arun(payload)) is result
    summary = json.loads((observer.output / "summary.json").read_bytes())
    assert calls == [payload, payload] and summary["llm_calls"] == 2
    assert summary["llm_tokens"]["total_tokens"] == 10


def test_peer_parser_keeps_channel_and_series_dimensions():
    raw = "\n".join(
        [
            "# TYPE ledger_blockchain_height gauge",
            'ledger_blockchain_height{channel="consortium"} 10',
            'ledger_blockchain_height{channel="historical"} 200',
            'ledger_transaction_count{channel="consortium",validation_code="VALID"} 8',
            "process_resident_memory_bytes 99",
        ]
    )
    result = parse_peer_metrics(raw, "consortium")
    assert len(result) == 2 and all(r["labels"]["channel"] == "consortium" for r in result.values())
    assert next(r for r in result.values() if r["name"] == "ledger_transaction_count")["value"] == 8


@pytest.mark.parametrize("invalid", ["NaN", "Inf", "-1"])
def test_peer_parser_rejects_nonfinite_or_negative_values(invalid):
    with pytest.raises(ValueError):
        parse_peer_metrics(
            'ledger_blockchain_height{channel="consortium"} ' + invalid, "consortium"
        )


def test_window_counters_are_shared_and_resets_are_not_zero():
    def sample(value, at):
        return dict(
            event="fabric_sample",
            peer="peer0",
            at=at,
            metrics={
                "height": dict(
                    name="ledger_blockchain_height", labels={"channel": "consortium"}, value=value
                )
            },
        )

    row = fabric_windows([sample(10, "start"), sample(13, "end")])[0]
    assert row["deltas"][0]["delta"] == 3
    assert row["attribution"] == "all_peer_traffic_in_observation_window"
    reset = fabric_windows([sample(10, "start"), sample(1, "end")])[0]
    assert reset["deltas"][0]["delta"] is None
    assert reset["deltas"][0]["unavailable_reason"] == "counter_reset_or_height_regression"
    single = fabric_windows([sample(10, "start")])[0]
    assert single["deltas"][0]["delta"] is None


def test_registry_is_immutable_and_prometheus_escapes_labels(observer, tmp_path):
    with observer:
        bind_run_id("run-export")
    summary = json.loads((observer.output / "summary.json").read_bytes())
    summary["selected_strategies"] = ['quote"and\\slash\n']
    registry = tmp_path / "registry"
    write_summary(summary, tmp_path / "copy.json", registry=registry)
    text = (registry / "run-export.prom").read_text()
    assert 'quote\\"and\\\\slash\\n' in text
    summary["workflow_seconds"] += 1
    with pytest.raises(ValueError, match="conflict"):
        write_summary(summary, tmp_path / "other.json", registry=registry)


def test_live_process_probe_includes_a_real_child():
    child = subprocess.Popen(["sleep", "20"])
    try:
        sample = sample_process_tree()
        assert sample["processes"] >= 2 and sample["tree_rss_bytes"] >= sample["root_rss_bytes"]
    finally:
        child.terminate()
        child.wait(timeout=5)


def test_read_only_node_exporter_rejects_writes_and_bad_registry(tmp_path):
    (tmp_path / "run-one.prom").write_text("fixture_metric 1\n")
    (tmp_path / "run-one.json").write_text('{"run_id":"run-one"}')
    env = os.environ | dict(METRICS_DIRECTORY=str(tmp_path), METRICS_HTTP_PORT="0")
    process = subprocess.Popen(
        ["node", str(PROJECT / "services/plack_metrics/server.cjs")],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    try:
        port = json.loads(process.stdout.readline())["port"]
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False) as client:
            assert client.get("/health").json()["read_only"]
            assert client.get("/metrics").text == "fixture_metric 1\n"
            assert client.get("/api/runs").json() == [{"run_id": "run-one"}]
            assert client.post("/metrics").status_code == 405
            assert client.get("/not-a-file").status_code == 404
            (tmp_path / "run-one.json").write_text("{broken")
            assert client.get("/health").status_code == 503
    finally:
        process.terminate()
        process.communicate(timeout=10)


def test_dashboard_separates_run_labels_from_shared_fabric_queries():
    path = PROJECT / "examples/observed-plack/prepare_monitoring.py"
    spec = importlib.util.spec_from_file_location("metrics_monitoring_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    board = module.dashboard()
    assert board["uid"] == "plack-runs-v1" and len(board["panels"]) == 18
    scope = next(v for v in board["templating"]["list"] if v["name"] == "scope")
    assert scope["current"]["value"] == "metrics_smoke"
    for panel in board["panels"]:
        for target in panel.get("targets", []):
            query = target["expr"]
            if query.startswith("plack_"):
                assert 'run_id=~"$run"' in query and 'scope=~"$scope"' in query
            else:
                assert "$run" not in query and "$tenant" not in query


@pytest.mark.parametrize("mode", ["camel", "deterministic"])
def test_historical_import_preserves_missing_fields_and_original_bytes(tmp_path, monkeypatch, mode):
    from thesis_agents.observability.historical import summarize_saved_run

    root = tmp_path / "archive"
    (root / "artifacts").mkdir(parents=True)
    manifest = dict(
        contract="plack-camel-community-v1"
        if mode == "camel"
        else "plack-deterministic-baseline-v1",
        run_id="run-archived",
        tenant_msp="Org1MSP",
        status="dry_run_completed",
        elapsed_seconds=10.0,
    )
    (root / "manifest.json").write_text(json.dumps(manifest))
    (root / "artifacts/execution.json").write_text(
        json.dumps(
            dict(
                run_id="run-archived",
                inference_mode=mode,
            )
        )
    )
    if mode == "camel":
        (root / "agent-events.jsonl").write_text(
            json.dumps(
                dict(
                    event="agent_tool_call",
                    role="TelemetryAgent",
                    tool="get_context",
                )
            )
            + "\n"
        )
        (root / "llm").mkdir()
        (root / "llm/one.json").write_text(
            json.dumps(
                dict(
                    request_timestamp="2026-11-20T10:00:00",
                    response_timestamp="2026-11-20T10:00:02",
                    response=dict(usage=dict(prompt_tokens=5, completion_tokens=2, total_tokens=7)),
                )
            )
        )
    else:
        (root / "artifacts/controller-events.jsonl").write_text(
            json.dumps(
                dict(
                    event="tool_completed",
                    stage="telemetry",
                    tool="get_context",
                    elapsed_seconds=0.1,
                )
            )
            + "\n"
        )
    original = {str(p): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    monkeypatch.setattr(
        "thesis_agents.observability.historical.native_metadata",
        lambda root: dict(commits=[], selected_strategies=[]),
    )
    result = summarize_saved_run(root)
    assert result["memory"]["sampled_peak_tree_rss_bytes"] is None
    assert result["phases"] == [] and result["fabric"] == []
    assert not result["coverage"]["resources"] and not result["coverage"]["phase_timers"]
    assert result["llm_calls"] == (1 if mode == "camel" else 0)
    assert result["tool_errors"] is None if mode == "camel" else result["tool_errors"] == 0
    assert {str(p): p.read_bytes() for p in root.rglob("*") if p.is_file()} == original
    text = prometheus_text(result)
    assert "plack_run_sampled_peak_tree_rss_bytes{" not in text
    assert "plack_phase_duration_seconds{" not in text
