"""Export selected metric summaries as JSON and CSV without altering their sources."""

import argparse
import csv
import hashlib
import json
from pathlib import Path


def table(path, rows, fields):
    with path.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def collect(summaries, output):
    output.mkdir(exist_ok=False)
    records = [json.loads(path.read_bytes()) for path in summaries]
    identities = [row["run_id"] for row in records]
    if len(identities) != len(set(identities)):
        raise ValueError("Repeated run identity in selected summaries")
    runs, phases, tools, mcp, fabric = [], [], [], [], []
    for row in records:
        common = {key: row[key] for key in ["run_id", "tenant", "mode", "scope"]}
        tokens = row.get("llm_tokens") or {}
        commits = row["commits"]
        runs.append(
            dict(
                row,
                **{
                    k: row["memory"][k]
                    for k in ["sampled_peak_root_rss_bytes", "sampled_peak_tree_rss_bytes"]
                },
                **tokens,
                finalization_transaction_ids=";".join(r["transaction_id"] for r in commits),
                finalization_blocks=";".join(r["block_number"] for r in commits),
            )
        )
        for name, target in [("phases", phases), ("tools", tools), ("mcp", mcp)]:
            target.extend(common | entry for entry in row[name])
        for window in row["fabric"]:
            fabric.extend(
                common
                | {
                    **delta,
                    "peer": window["peer"],
                    "attribution": window["attribution"],
                    "labels": json.dumps(delta["labels"], sort_keys=True),
                }
                for delta in window["deltas"]
            )
    labels = ["run_id", "tenant", "mode", "scope"]
    table(
        output / "runs.csv",
        runs,
        labels
        + [
            "measurement_kind",
            "status",
            "workflow_seconds",
            "tool_calls",
            "tool_errors",
            "phase_errors",
            "phase_retries",
            "phase_recoveries",
            "llm_calls",
            "llm_errors",
            "llm_seconds",
            "prompt_tokens",
            "completion_tokens",
            "total_tokens",
            "sampled_peak_root_rss_bytes",
            "sampled_peak_tree_rss_bytes",
            "transport_retries",
            "finalization_transaction_ids",
            "finalization_blocks",
        ],
    )
    table(
        output / "phases.csv",
        phases,
        labels
        + [
            "phase",
            "origin",
            "attempts",
            "retries",
            "errors",
            "recovered",
            "status",
            "duration_seconds",
            "sampled_peak_tree_rss_bytes",
        ],
    )
    table(
        output / "tools.csv",
        tools,
        labels + ["phase", "name", "calls", "errors", "duration_seconds"],
    )
    table(
        output / "mcp.csv", mcp, labels + ["client", "name", "calls", "errors", "duration_seconds"]
    )
    table(
        output / "fabric-windows.csv",
        fabric,
        labels + ["peer", "attribution", "name", "labels", "delta", "unavailable_reason"],
    )
    payload = dict(
        contract="plack-metrics-bundle-v1",
        records=records,
        source_digests={
            str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in summaries
        },
        missing_value_policy="null in JSON, empty cell in CSV; never fabricated zero",
    )
    (output / "metrics.json").write_text(json.dumps(payload, indent=2) + "\n")
    print(
        json.dumps(dict(status="exported", runs=len(records), phases=len(phases), tools=len(tools)))
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", dest="summaries", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    collect(**vars(parser.parse_args()))
