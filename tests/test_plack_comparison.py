"""Scientific reporting: missing values, failed-attempt costs and wire contract aliases."""

import importlib.util
import json
from pathlib import Path

import pytest


@pytest.fixture
def analysis():
    path = Path(__file__).parents[1] / "evaluation/plack-comparison/analyze.py"
    spec = importlib.util.spec_from_file_location("plack_comparison_analysis_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_unknown_is_not_zero_and_zero_is_an_observation(analysis):
    result = analysis.stats([None, 0, 4])
    assert result["n"] == 2 and result["missing"] == 1
    assert result["mean"] == result["median"] == 2
    assert result["observed_sum"] == 4
    unknown = analysis.stats([None, None])
    assert unknown["n"] == 0 and unknown["observed_sum"] is None


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1, True])
def test_invalid_observations_are_not_aggregated(analysis, bad):
    with pytest.raises(ValueError):
        analysis.stats([bad])


def test_retry_cost_does_not_disappear_from_conditional_completion_statistics(analysis):
    rows = [
        dict(
            tenant="tenant-a",
            mode="camel",
            accepted=True,
            attempt_number=1,
            status="completed",
            choice_conforms=True,
            selected_strategy="S_PLACK_UPGRADE",
            resources={
                key: value
                for key in [
                    "workflow_seconds",
                    "launcher_wall_seconds",
                    "llm_calls",
                    "prompt_tokens",
                    "completion_tokens",
                ]
            },
        )
        for value in [10, 20, 30]
    ]
    rows[0]["attempt_number"] = 2
    failed = dict(
        rows[0],
        accepted=False,
        external_interruption=True,
        attempt_number=1,
        status="failed",
        choice_conforms=None,
        selected_strategy=None,
        resources={key: 5 for key in rows[0]["resources"]},
    )
    cell = analysis.aggregate(rows + [failed])[0]
    assert cell["attempts"] == 4 and cell["failed_attempts"] == 1
    assert cell["first_attempt_completions"] == 2 and cell["first_attempts"] == 3
    assert cell["external_interruptions"] == 1
    assert cell["conditional_completed_metrics"]["workflow_seconds"]["median"] == 20
    assert cell["all_attempt_costs"]["workflow_seconds"]["observed_sum"] == 65


def test_unexpected_completed_choice_is_reported_without_filtering(analysis):
    rows = [
        dict(
            tenant="tenant-b",
            mode="deterministic",
            accepted=True,
            attempt_number=1,
            status="completed",
            choice_conforms=(i != 0),
            selected_strategy="unexpected" if i == 0 else "S_PLACK_SECURE_SID",
            resources={
                key: 1
                for key in [
                    "workflow_seconds",
                    "launcher_wall_seconds",
                    "llm_calls",
                    "prompt_tokens",
                    "completion_tokens",
                ]
            },
        )
        for i in range(3)
    ]
    cell = analysis.aggregate(rows)[0]
    assert cell["completed"] == 3 and cell["conforming_choices"] == 2
    assert cell["choices"]["unexpected"] == 1


def test_incomplete_cell_cannot_masquerade_as_three_repetitions(analysis):
    with pytest.raises(ValueError, match="three scheduled"):
        analysis.aggregate([dict(tenant="tenant-a", mode="camel", accepted=True, attempt_number=1)])


def test_zero_completions_preserves_three_observations_without_zero_latency(analysis):
    rows = [
        dict(
            tenant="tenant-a",
            mode="camel",
            accepted=False,
            attempt_number=1,
            status="failed",
            choice_conforms=None,
            selected_strategy=None,
            resources={"workflow_seconds": value},
        )
        for value in [1, 2, 3]
    ]
    cell = analysis.aggregate(rows)[0]
    assert cell["completed"] == 0 and cell["exhausted_slots"] == 3
    assert cell["first_attempts"] == 3 and cell["first_attempt_completions"] == 0
    assert cell["conditional_completed_metrics"]["workflow_seconds"]["median"] is None
    assert cell["primary_attempt_metrics"]["workflow_seconds"]["median"] == 2
    assert cell["all_attempt_costs"]["workflow_seconds"]["observed_sum"] == 6


def test_wire_effective_status_and_cross_scope_rejection(analysis, tmp_path):
    def save(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value) + "\n")

    slots, accepted, events = [], [], []
    for index in range(12):
        tenant = "tenant-a" if index < 6 else "tenant-b"
        mode = "camel" if index % 2 else "deterministic"
        slot_id = f"slot{index}"
        name = slot_id + "-a1"
        slots.append(
            dict(
                slot=index + 1,
                slot_id=slot_id,
                tenant=tenant,
                mode=mode,
                repetition=(index % 6) // 2 + 1,
            )
        )
        accepted.append([slot_id, name])
        events.extend(
            [
                dict(event="attempt_started", attempt=name, at="2026-11-24T10:00:00+00:00"),
                dict(
                    event="attempt_finished",
                    attempt=name,
                    at="2026-11-24T10:00:10+00:00",
                    status="completed",
                    returncode=0,
                ),
            ]
        )
        run = tmp_path / "runs" / name
        metric = dict(
            status="completed",
            scope="comparative_replication",
            mode=mode,
            tenant="Org1MSP" if tenant == "tenant-a" else "Org2MSP",
            run_id="run-" + slot_id,
            source_digests={},
            memory={},
            llm_tokens=None,
            collection_errors={},
        )
        if index == 11:
            metric["llm_calls"] = 2
            save(
                run / "llm/known.json",
                dict(response=dict(usage=dict(prompt_tokens=8, completion_tokens=3))),
            )
            save(run / "llm/interrupted.json", dict(request={}))
        save(run / "metrics/summary.json", metric)
        (run / "metrics/events.jsonl").write_text(
            json.dumps(dict(at="2026-11-24T10:00:00+00:00", elapsed_seconds=0))
            + "\n"
            + json.dumps(
                dict(
                    at="2026-11-24T11:00:10+00:00" if index == 0 else "2026-11-24T10:00:10+00:00",
                    elapsed_seconds=10,
                )
            )
            + "\n"
        )
        save(run / "manifest.json", dict(status="dry_run_completed"))
        doc = dict(
            recommendation=dict(
                selected_strategy_id="selected",
                candidates=[
                    dict(
                        ranking=dict(rank=1, score=0.98),
                        disposition="selected",
                        validation=dict(
                            strategy_id="selected",
                            response=dict(
                                status="accepted",
                                operational=dict(status="accepted"),
                                effectiveStatus="accepted",
                            ),
                        ),
                    )
                ],
            )
        )
        save(
            run / "artifacts/finalization/native_strategic_finalization.json",
            dict(results=[dict(record=dict(document_json=json.dumps(doc)), commit={})]),
        )
        events[-1]["summary_sha256"] = analysis.sha(run / "metrics/summary.json")
        events[-1]["manifest_sha256"] = analysis.sha(run / "manifest.json")
    save(
        tmp_path / "protocol.json",
        dict(schedule=slots, expected_choices={"tenant-a": "selected", "tenant-b": "selected"}),
    )
    save(tmp_path / "protocol-digest.json", dict(sha256=analysis.sha(tmp_path / "protocol.json")))
    save(
        tmp_path / "campaign.json",
        dict(
            accepted=[
                dict(slot, attempt=name) for slot, (_, name) in zip(slots, accepted, strict=True)
            ],
            attempt_count=12,
        ),
    )
    (tmp_path / "campaign-events.jsonl").write_text("\n".join(json.dumps(r) for r in events) + "\n")
    _, records = analysis.load_campaign(tmp_path)
    assert len(records) == 12 and records[0]["candidates"][0]["effective"] == "accepted"
    assert records[0]["timing_observation"]["wall_minus_monotonic_seconds"] == 3600
    assert records[0]["timing_observation"]["absolute_divergence_exceeds_5s"]
    assert not records[1]["timing_observation"]["absolute_divergence_exceeds_5s"]
    assert records[0]["accepted"]  # Clock disagreement never changes the outcome.
    assert records[11]["resources"]["prompt_tokens"] == 8
    assert records[11]["resources"]["completion_tokens"] == 3
    assert records[11]["resources"]["llm_usage_unknown_calls"] == 1
    assert not records[11]["token_counts_complete"]
    assert records[11]["token_counts_are_observed_lower_bound"]
    p = tmp_path / "runs/slot0-a1/metrics/summary.json"
    metric = json.loads(p.read_bytes())
    metric["scope"] = "metrics_smoke"
    save(p, metric)
    events[1]["summary_sha256"] = analysis.sha(p)
    (tmp_path / "campaign-events.jsonl").write_text("\n".join(json.dumps(r) for r in events) + "\n")
    with pytest.raises(ValueError, match="Historical/smoke"):
        analysis.load_campaign(tmp_path)
