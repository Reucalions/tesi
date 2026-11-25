"""Check published results and recompute descriptive statistics without services or LLM."""

import argparse
import csv
import json
from pathlib import Path

from analyze import aggregate, sha


def reproduce(results, output):
    manifest = json.loads((results / "manifest.json").read_bytes())
    for relative, digest in manifest.items():
        if sha(results / relative) != digest:
            raise ValueError("Published artifact digest differs: " + relative)
    records = json.loads((results / "records.json").read_bytes())
    summary = json.loads((results / "summary.json").read_bytes())
    cells = aggregate(records)
    assert cells == summary["cells"]
    assert sha(results / "protocol.json") == summary["protocol_sha256"]
    if summary.get("continuation_policy_sha256"):
        assert sha(results / "continuation-policy.json") == summary["continuation_policy_sha256"]
    rows = list(csv.DictReader((results / "statistics.csv").open()))
    expected = {
        (c["tenant"], c["mode"], population, name): data
        for c in cells
        for population, field in [
            ("completed", "conditional_completed_metrics"),
            ("first_attempt", "primary_attempt_metrics"),
            ("all_attempts", "all_attempt_costs"),
        ]
        for name, data in c[field].items()
    }
    assert len(rows) == len(expected)
    for row in rows:
        data = expected[(row["tenant"], row["mode"], row["population"], row["metric"])]
        for name, value in data.items():
            assert row[name] == "" if value is None else float(row[name]) == value
    output.mkdir(parents=True, exist_ok=False)
    payload = dict(
        status="passed",
        observed_slots=12,
        completed_runs=summary["completed_runs"],
        attempts=len(records),
        published_files_verified=len(manifest),
        recomputed_cells=cells,
        statistics_rows=len(rows),
        services_required=False,
        inference_performed=False,
    )
    (output / "verification.json").write_text(json.dumps(payload, indent=2) + "\n")
    print(
        json.dumps(
            dict(
                status="passed",
                attempts=len(records),
                cells=len(cells),
                statistics_rows=len(rows),
                services_required=False,
            )
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    reproduce(**vars(parser.parse_args()))
