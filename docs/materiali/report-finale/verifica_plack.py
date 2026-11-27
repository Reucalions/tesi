"""Verify the new report chapter against preserved, immutable experimental evidence."""

import hashlib
import json
import statistics
from pathlib import Path

from fonti import source_label, source_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RESULTS = ROOT / "evaluation/plack-comparison/results-20261124"


def load(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def value(text):
    return float(text.replace(".", "").replace(",", "."))


def verify():
    sources = [
        RESULTS / "manifest.json",
        RESULTS / "summary.json",
        RESULTS / "records.json",
        source_path("output/plack-replications-20261124/run-verification/verification.json"),
        source_path("output/plack-replications-20261124/feedback-readback/verification.json"),
        source_path("output/plack-registry-20261122/reuse-verification.json"),
        source_path("output/plack-composition-20261123/assessment-r1/verification.json"),
        source_path("output/plack-otel-sbom-20261120/verification.json"),
        ROOT / "thesis_agents/data/mitre-taxonomy-plack-v1.json",
    ]
    manifest = load(sources[0])
    assert all(sha(RESULTS / name) == expected for name, expected in manifest.items())
    summary, records, runs, feedback, registry, composition, acquisition = [
        load(p) for p in sources[1:8]
    ]
    assert summary["observed_slots"] == 12 and summary["completed_runs"] == 11
    assert summary["exhausted_slots"] == 1 and summary["attempts"] == 16
    assert len(records) == 16 and sum(r["status"] != "completed" for r in records) == 5
    assert runs["independent_readbacks"] == 11 and runs["conforming_completed_choices"] == 11
    assert runs["isolated_process_identities"] == 16 and runs["camel_communities"] == 10
    assert len(runs["cross_tenant_refusals"]) == 2 and runs["isolation_verified"]
    assert feedback["version"] == "1.0.1" and feedback["content_change"] == "none"
    assert registry["published_versions"] == registry["exact_retrievals"] == 2
    assert (
        registry["consumer_upgrade"] == "rejected"
        and registry["consumer_selection"] == "S_PLACK_SECURE_SID"
    )
    assert registry["qualification"] == {
        "S_PLACK_UPGRADE": "selected-validated",
        "S_PLACK_SECURE_SID": "validated-alternative",
    }
    for tenant, prefix, accepted in [("tenant-a", 2, True), ("tenant-b", 1, False)]:
        outcome = composition["results"][tenant]["outcome"]
        assert outcome["acceptable_prefix_length"] == prefix
        assert outcome["whole_plan_acceptable"] is accepted
    assert composition["composition_ledger_publication"] == "not_performed"
    assert acquisition["sdk_records"] == acquisition["native_requests"] == 12
    assert acquisition["cpan_components"] == 39 and acquisition["osv_kind"] == "unsupported"
    assert acquisition["osv_requests"] == 0
    content = load(HERE / "contenuto.json")
    tables = {
        b["plack_table_id"]: b
        for page in content["pages"]
        for b in page["blocks"]
        if "plack_table_id" in b
    }
    ordered = sorted(summary["cells"], key=lambda c: (c["tenant"], c["mode"] != "deterministic"))
    for completion, costs, cell in zip(
        tables["completion"]["rows"], tables["costs"]["rows"], ordered, strict=True
    ):
        assert completion[0] == cell["tenant"][-1].upper()
        assert completion[2:] == [
            f"{cell['first_attempt_completions']}/3",
            f"{cell['completed']}/3",
            f"{cell['conforming_choices']}/{cell['completed']}",
        ]
        assert costs[:2] == completion[:2] and int(costs[2]) == cell["completed"]
        for displayed, key, precision in zip(
            costs[3:],
            ["workflow_seconds", "llm_calls", "tool_calls", "sampled_peak_tree_rss_mib"],
            [2, 1, 0, 2],
            strict=True,
        ):
            expected = cell["conditional_completed_metrics"][key]["median"]
            assert abs(value(displayed) - expected) <= 0.51 * 10 ** (-precision)
    figures = load(HERE / "dati-figure-plack.json")
    for relative, digest in figures["sources_sha256"].items():
        assert sha(source_path(relative)) == digest
    for i, cell in enumerate(figures["cell_order"]):
        own = [
            r
            for r in records
            if r["accepted"] and r["tenant"] == cell["tenant"] and r["mode"] == cell["mode"]
        ]
        for metric, divisor in [("workflow_seconds", 60), ("sampled_peak_tree_rss_mib", 1)]:
            assert figures["resource_points"][metric][i] == [
                r["resources"][metric] / divisor for r in own
            ]
    for mode, phases in figures["phase_points"].items():
        for phase, points in phases.items():
            actual = [
                p["duration_seconds"]
                for r in records
                if r["accepted"] and r["mode"] == mode
                for p in r["phases"]
                if p["phase"] == phase
            ]
            assert points == actual
    keys = [
        "telemetry",
        "semantic_preparation",
        "strategic_native_ranking",
        "strategic_native_finalization",
    ]
    for row, phase in zip(tables["phases"]["rows"], keys, strict=True):
        for text, mode in zip(row[1:], ["deterministic", "camel"], strict=True):
            assert (
                abs(value(text) - statistics.median(figures["phase_points"][mode][phase])) <= 0.0051
            )
    for row, cell in zip(tables["all_costs"]["rows"], ordered, strict=True):
        assert row[0] == cell["tenant"][-1].upper() and int(row[2]) == cell["attempts"]
        for text, metric in zip(
            row[3:], ["workflow_seconds", "llm_calls", "tool_calls"], strict=True
        ):
            assert abs(value(text) - cell["all_attempt_costs"][metric]["observed_sum"]) <= 0.0051
    assert sum(int(row[1]) for row in tables["failures"]["rows"]) == 5
    assert len(tables["requirements"]["rows"]) == 3
    totals = {
        key: sum((r["resources"][key] or 0) for r in records)
        for key in [
            "workflow_seconds",
            "llm_calls",
            "tool_calls",
            "prompt_tokens",
            "completion_tokens",
        ]
    }
    narrative = " ".join(b.get("text", "") for page in content["pages"] for b in page["blocks"])
    for key, displayed in [
        ("workflow_seconds", "14.698,69"),
        ("llm_calls", "308"),
        ("tool_calls", "352"),
        ("prompt_tokens", "3.142.809"),
        ("completion_tokens", "26.319"),
    ]:
        assert displayed in narrative
        assert abs(value(displayed) - totals[key]) <= 0.0051
    camel_successes = [r for r in records if r["accepted"] and r["mode"] == "camel"]
    assert (
        len(camel_successes) == 5
        and sum(r["resources"]["phase_recoveries"] for r in camel_successes) == 4
    )
    assert sum(r["resources"]["llm_usage_unknown_calls"] for r in records) == 1
    proof = dict(
        status="passed",
        comparative_slots=12,
        completed_workflows=11,
        exhausted_slots=1,
        all_attempts=16,
        failed_attempts_retained=5,
        primary_completions=10,
        numeric_comparison_rows_verified=16,
        figures_verified_against_individual_runs=True,
        phases_verified=9,
        comparative_charts_verified=3,
        prof_requirements_mapped=3,
        registry_feedback_and_composition_verified=True,
        sources_sha256={source_label(p): sha(p) for p in sources},
        measurements_performed=False,
        services_contacted=False,
        actions_executed=False,
    )
    (HERE / "verifica-plack.json").write_text(
        json.dumps(proof, indent=2, ensure_ascii=False) + "\n"
    )
    print(json.dumps({k: v for k, v in proof.items() if k != "sources_sha256"}))


if __name__ == "__main__":
    verify()
