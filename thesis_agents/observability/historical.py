"""Read archived runs into a new report; never backfill unobserved RSS or phases."""

import hashlib
import json
from datetime import datetime
from pathlib import Path

from thesis_agents.observability.summary import (
    group_calls,
    mcp_observations,
    native_metadata,
    read_rows,
)


def summarize_saved_run(root, *, scope="historical_integration"):
    root = Path(root)
    manifest = json.loads((root / "manifest.json").read_bytes())
    mode = "camel" if manifest["contract"] == "plack-camel-community-v1" else "deterministic"
    execution = json.loads((root / "artifacts/execution.json").read_bytes())
    if execution["inference_mode"] != mode or execution["run_id"] != manifest["run_id"]:
        raise ValueError("Historical manifest and execution identity differ")
    mcp, sources = mcp_observations(root)
    sources["manifest.json"] = hashlib.sha256((root / "manifest.json").read_bytes()).hexdigest()
    tools, llm, token_rows = [], [], []
    if mode == "deterministic":
        path = root / "artifacts/controller-events.jsonl"
        for row in read_rows(path):
            if row["event"] in {"tool_completed", "tool_failed"}:
                tools.append(
                    dict(
                        phase=row["stage"],
                        name=row["tool"],
                        status="completed" if row["event"] == "tool_completed" else "failed",
                        duration_seconds=row["elapsed_seconds"],
                    )
                )
        sources[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
    else:
        path = root / "agent-events.jsonl"
        for row in read_rows(path):
            if row["event"] == "agent_tool_call":
                tools.append(
                    dict(
                        phase=row["role"],
                        name=row["tool"],
                        status="unobserved",
                        duration_seconds=None,
                    )
                )
        sources[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted((root / "llm").rglob("*.json")):
            row = json.loads(path.read_bytes())
            duration = (
                datetime.fromisoformat(row["response_timestamp"])
                - datetime.fromisoformat(row["request_timestamp"])
            ).total_seconds()
            if duration < 0:
                raise ValueError("Historical model response predates its request")
            llm.append(duration)
            usage = row.get("response", {}).get("usage")
            if isinstance(usage, dict) and all(
                type(usage.get(k)) is int
                for k in ["prompt_tokens", "completion_tokens", "total_tokens"]
            ):
                token_rows.append(usage)
            sources[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
    tokens = (
        {
            key: sum(r[key] for r in token_rows)
            for key in ["prompt_tokens", "completion_tokens", "total_tokens"]
        }
        if len(token_rows) == len(llm)
        else None
    )
    grouped = group_calls(tools)
    if mode == "camel":
        for row in grouped:
            row["errors"] = None
    return dict(
        contract="plack-run-metrics-v1",
        measurement_kind="reconstructed_from_archived_events",
        run_id=manifest["run_id"],
        tenant=manifest["tenant_msp"],
        mode=mode,
        scope=scope,
        status=manifest["status"],
        workflow_seconds=manifest["elapsed_seconds"],
        phases=[],
        tools=grouped,
        tool_calls=len(tools),
        tool_errors=sum(r["status"] == "failed" for r in tools)
        if mode == "deterministic"
        else None,
        phase_errors=None,
        phase_retries=0 if mode == "deterministic" else None,
        phase_recoveries=0 if mode == "deterministic" else None,
        llm_calls=len(llm),
        llm_errors=0 if mode == "deterministic" else None,
        llm_seconds=sum(llm),
        llm_tokens=tokens,
        transport_retries=None,
        transport_retry_scope="not_observed_in_archived_events",
        memory=dict(
            samples=None,
            interval_seconds=None,
            sampled_peak_root_rss_bytes=None,
            sampled_peak_tree_rss_bytes=None,
            scope="not_observed",
            incomplete_samples=None,
        ),
        fabric=[],
        mcp=group_calls(mcp, keys=("client", "name")),
        collection_errors={},
        coverage=dict(
            phase_timers=False,
            resources=False,
            fabric=False,
            tool_timers=mode == "deterministic",
            coordinator_retries=mode == "deterministic",
            sdk_transport_retries=False,
        ),
        source_digests=sources,
        **native_metadata(root),
    )
