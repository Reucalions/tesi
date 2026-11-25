"""Continuation must retain exhausted failures and never retry a completed choice."""

import importlib.util
from pathlib import Path

import pytest


@pytest.fixture
def controller():
    path = Path(__file__).parents[1] / "evaluation/plack-comparison/continue_collection.py"
    spec = importlib.util.spec_from_file_location("plack_continuation_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("complete_at", [1, 2, None])
def test_bounded_terminal_outcome_preserves_failed_slot(controller, tmp_path, complete_at):
    calls = []

    def launch(root, protocol, slot, number):
        calls.append(number)
        return dict(
            attempt=slot["slot_id"] + f"-a{number}",
            status="completed" if number == complete_at else "failed",
            selected_strategy="unexpected_completed_choice",
        )

    slot = dict(slot=6, slot_id="s06", tenant="tenant-a", mode="camel", repetition=2)
    result = controller.collect_slot(
        tmp_path,
        dict(maximum_attempts_per_slot=3, cooldown_seconds=5),
        slot,
        launch=launch,
        cooldown=lambda _: None,
    )
    expected = complete_at or 3
    assert calls == list(range(1, expected + 1))
    assert result["status"] == ("completed" if complete_at else "budget_exhausted")
    assert result["attempts"] == expected


def test_live_child_refusal_is_not_converted_into_an_observed_failure(controller, tmp_path):
    def launch(*args):
        raise RuntimeError("An unfinished child is still running")

    with pytest.raises(RuntimeError, match="still running"):
        controller.collect_slot(
            tmp_path,
            dict(maximum_attempts_per_slot=3, cooldown_seconds=5),
            dict(slot=6, slot_id="s06"),
            launch=launch,
        )
