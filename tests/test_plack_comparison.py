"""Scientific reporting: missing values, failed-attempt costs and wire contract aliases."""

import importlib.util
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
