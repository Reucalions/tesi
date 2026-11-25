"""Measurements and Prometheus gauges; missing observations never become zero."""

import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from thesis_agents.strategic.finalization_session import NativeStrategicFinalization


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line]


def native_metadata(run):
    path = run / "artifacts/finalization/native_strategic_finalization.json"
    if not path.exists():
        return dict(commits=[], selected_strategies=[])
    final = NativeStrategicFinalization.model_validate_json(path.read_bytes())
    return dict(
        commits=[
            dict(finalization_id=r.record.finalization_id, **r.commit.model_dump())
            for r in final.results
        ],
        selected_strategies=[
            r.record.document.recommendation.selected_strategy_id for r in final.results
        ],
    )


def mcp_observations(run):
    rows, sources = [], {}
    for relative in ["artifacts/shared_mcp_events.jsonl", "artifacts/sources/mcp_events.jsonl"]:
        path = run / relative
        if not path.exists():
            continue
        sources[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
        client = "shared" if "shared_" in relative else "cti"
        for row in read_rows(path):
            if row["event"] == "tool_call":
                rows.append(
                    dict(
                        name=row["tool"],
                        client=client,
                        status=row["status"],
                        duration_seconds=row.get("elapsed_seconds"),
                    )
                )
    return rows, sources


def group_calls(rows, *, keys=("phase", "name")):
    grouped = defaultdict(list)
    for row in rows:
        grouped[tuple(row.get(key, "unavailable") for key in keys)].append(row)
    result = []
    for label, calls in sorted(grouped.items()):
        durations = [r["duration_seconds"] for r in calls if r.get("duration_seconds") is not None]
        result.append(
            dict(
                **dict(zip(keys, label, strict=True)),
                calls=len(calls),
                errors=sum(r["status"] not in {"completed", "validated"} for r in calls),
                duration_seconds=sum(durations) if len(durations) == len(calls) else None,
            )
        )
    return result


def fabric_windows(events):
    peers = defaultdict(list)
    for row in events:
        if row["event"] == "fabric_sample":
            peers[row["peer"]].append(row)
    windows = []
    for peer, rows in sorted(peers.items()):
        first, last = rows[0], rows[-1]
        deltas = []
        for series in sorted(first["metrics"].keys() | last["metrics"].keys()):
            a, b = first["metrics"].get(series), last["metrics"].get(series)
            model = b or a
            value = b["value"] - a["value"] if a and b and len(rows) >= 2 else None
            reason = None if value is not None else "missing_boundary_sample_or_series"
            if value is not None and value < 0:
                value, reason = None, "counter_reset_or_height_regression"
            deltas.append(
                dict(
                    name=model["name"],
                    labels=model["labels"],
                    delta=value,
                    unavailable_reason=reason,
                )
            )
        windows.append(
            dict(
                peer=peer,
                samples=len(rows),
                first_at=first["at"],
                last_at=last["at"],
                attribution="all_peer_traffic_in_observation_window",
                deltas=deltas,
            )
        )
    return windows


def summarize_observation(observer):
    events = observer.events
    ended = next(row for row in reversed(events) if row["event"] == "observation_finished")
    phases = defaultdict(list)
    for row in events:
        if row["event"] == "phase_finished":
            phases[row["phase"]].append(row)
    phase_rows = []
    resources = [r for r in events if r["event"] == "resource_sample"]
    for phase, attempts in sorted(phases.items()):
        memory = [r["tree_rss_bytes"] for r in resources if phase in r["active_phases"]]
        phase_rows.append(
            dict(
                phase=phase,
                origin=attempts[0]["origin"],
                attempts=len(attempts),
                retries=max(0, len(attempts) - 1),
                errors=sum(r["status"] != "completed" for r in attempts),
                recovered=attempts[-1]["status"] == "completed"
                and any(r["status"] != "completed" for r in attempts[:-1]),
                status=attempts[-1]["status"],
                duration_seconds=sum(r["duration_seconds"] for r in attempts),
                sampled_peak_tree_rss_bytes=max(memory) if memory else None,
            )
        )
    tools = group_calls([r for r in events if r["event"] == "tool_call"])
    llm = [r for r in events if r["event"] == "llm_call"]
    usage = [r["usage"] for r in llm if r.get("usage") is not None]
    tokens = (
        {
            key: sum(r[key] for r in usage)
            for key in ["prompt_tokens", "completion_tokens", "total_tokens"]
        }
        if len(usage) == len(llm)
        else None
    )
    mcp, mcp_sources = mcp_observations(observer.output.parent)
    run = observer.output.parent
    errors = Counter(r["event"] for r in events if r["event"].endswith("_error"))
    phase_errors = sum(r["errors"] for r in phase_rows)
    row = dict(
        contract="plack-run-metrics-v1",
        measurement_kind="live_observation",
        run_id=observer.run_id or observer.observer_id,
        tenant=observer.tenant,
        mode=observer.mode,
        scope=observer.scope,
        status=ended["status"],
        workflow_seconds=ended["duration_seconds"],
        phases=phase_rows,
        tools=tools,
        tool_calls=sum(r["calls"] for r in tools),
        tool_errors=sum(r["errors"] for r in tools),
        phase_errors=phase_errors,
        phase_retries=sum(r["retries"] for r in phase_rows),
        phase_recoveries=sum(r["recovered"] for r in phase_rows),
        llm_calls=len(llm),
        llm_errors=sum(r["status"] == "failed" for r in llm),
        llm_seconds=sum(r["duration_seconds"] for r in llm),
        llm_tokens=tokens,
        transport_retries=None,
        transport_retry_scope="SDK_internal_HTTP_retries_not_instrumented",
        memory=dict(
            samples=len(resources),
            interval_seconds=observer.config.resource_interval_seconds,
            sampled_peak_root_rss_bytes=max(r["root_rss_bytes"] for r in resources)
            if resources
            else None,
            sampled_peak_tree_rss_bytes=max(r["tree_rss_bytes"] for r in resources)
            if resources
            else None,
            scope="launcher_and_descendant_processes_excludes_external_services_and_Ollama",
            incomplete_samples=sum(r["incomplete"] for r in resources),
        ),
        fabric=fabric_windows(events),
        mcp=group_calls(mcp, keys=("client", "name")),
        collection_errors=dict(errors),
        coverage=dict(
            phase_timers=bool(phases),
            resources=bool(resources),
            fabric=len({r["peer"] for r in events if r["event"] == "fabric_sample"})
            == len(observer.config.fabric_endpoints)
            and bool(observer.config.fabric_endpoints),
            tool_timers=True,
            coordinator_retries=True,
            sdk_transport_retries=False,
        ),
        source_digests={
            "metrics/events.jsonl": hashlib.sha256(
                (observer.output / "events.jsonl").read_bytes()
            ).hexdigest(),
            **mcp_sources,
        },
        **native_metadata(run),
    )
    return row


def prometheus_text(summary):
    """Completed per-run quantities are gauges, not cross-run monotonic counters."""
    labels = {k: str(summary[k]) for k in ["run_id", "tenant", "mode", "scope"]}
    lines = []

    def emit(name, value, **extra):
        if value is None:
            return
        if not isinstance(value, int | float) or not math.isfinite(value) or value < 0:
            raise ValueError("Metric values must be finite nonnegative observations")
        fields = labels | {k: str(v) for k, v in extra.items()}
        encoded = ",".join(
            f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in sorted(fields.items())
        )
        lines.append(f"plack_{name}{{{encoded}}} {float(value):.12g}")

    emit(
        "run_info",
        1,
        status=summary["status"],
        measurement_kind=summary["measurement_kind"],
        selected_strategy=",".join(s or "abstention" for s in summary["selected_strategies"]),
    )
    for key, metric in [
        ("workflow_seconds", "run_duration_seconds"),
        ("tool_calls", "run_tool_calls"),
        ("tool_errors", "run_tool_errors"),
        ("phase_errors", "run_phase_errors"),
        ("phase_retries", "run_phase_retries"),
        ("phase_recoveries", "run_phase_recoveries"),
        ("llm_calls", "run_llm_calls"),
        ("llm_errors", "run_llm_errors"),
        ("llm_seconds", "run_llm_duration_seconds"),
    ]:
        emit(metric, summary.get(key))
    for key, value in summary["memory"].items():
        if key in {"samples", "sampled_peak_root_rss_bytes", "sampled_peak_tree_rss_bytes"}:
            emit("run_" + key, value)
    for phase in summary["phases"]:
        emit("phase_duration_seconds", phase["duration_seconds"], phase=phase["phase"])
        emit("phase_attempts", phase["attempts"], phase=phase["phase"])
        emit(
            "phase_sampled_peak_tree_rss_bytes",
            phase["sampled_peak_tree_rss_bytes"],
            phase=phase["phase"],
        )
    for tool in summary["tools"]:
        emit("tool_calls", tool["calls"], phase=tool["phase"], tool=tool["name"])
        emit("tool_errors", tool["errors"], phase=tool["phase"], tool=tool["name"])
        emit(
            "tool_duration_seconds",
            tool["duration_seconds"],
            phase=tool["phase"],
            tool=tool["name"],
        )
    for call in summary["mcp"]:
        emit("mcp_calls", call["calls"], client=call["client"], tool=call["name"])
        emit("mcp_errors", call["errors"], client=call["client"], tool=call["name"])
        emit(
            "mcp_duration_seconds",
            call["duration_seconds"],
            client=call["client"],
            tool=call["name"],
        )
    for key, available in summary["coverage"].items():
        emit("measurement_available", int(available), metric=key)
    for token, value in (summary.get("llm_tokens") or {}).items():
        emit("run_" + token, value)
    for window in summary["fabric"]:
        for delta in window["deltas"]:
            if delta["name"] not in {"ledger_transaction_count", "ledger_blockchain_height"}:
                continue
            emit(
                "fabric_window_" + delta["name"],
                delta["delta"],
                peer=window["peer"],
                attribution=window["attribution"],
                **delta["labels"],
            )
    return "\n".join(lines) + "\n"


def write_summary(summary, target, *, registry=None):
    raw = json.dumps(summary, indent=2, allow_nan=False) + "\n"
    with Path(target).open("x") as stream:
        stream.write(raw)
    prometheus = prometheus_text(summary)
    Path(target).with_suffix(".prom").write_text(prometheus)
    if registry:
        registry = Path(registry)
        registry.mkdir(parents=True, exist_ok=True)
        identity = summary["run_id"]
        if not all(c.isalnum() or c in "-_" for c in identity):
            raise ValueError("Invalid registry run identity")
        # Each imported/completed run is immutable; the HTTP exporter never writes it.
        for suffix, content in [(".json", raw), (".prom", prometheus)]:
            path = registry / (identity + suffix)
            if path.exists():
                if path.read_text() != content:
                    raise ValueError("Metrics registry run identity conflict")
            else:
                with path.open("x") as stream:
                    stream.write(content)
