"""Experimental scheduling, no outcome filtering, immutable recovery and bounded retries."""

import importlib.util
import json
import os
from collections import Counter
from pathlib import Path

import psutil
import pytest

ROOT = Path(__file__).parents[1]


def module(name):
    path = ROOT / "examples/observed-plack" / (name + ".py")
    spec = importlib.util.spec_from_file_location("test_" + name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))


@pytest.fixture
def runner():
    return module("run_replications")


def artifacts(root, choice="unexpected-choice"):
    save(root / "manifest.json", dict(status="dry_run_completed", run_id="run-one"))
    save(
        root / "metrics/summary.json",
        dict(status="completed", run_id="run-one", selected_strategies=[choice]),
    )


def test_schedule_has_three_slots_per_cell_and_four_distinct_cells_per_round():
    rows = module("prepare_replications").schedule()
    assert len(rows) == len({row["slot_id"] for row in rows}) == 12
    assert set(Counter((r["tenant"], r["mode"]) for r in rows).values()) == {3}
    for repeat in [1, 2, 3]:
        assert len({(r["tenant"], r["mode"]) for r in rows if r["repetition"] == repeat}) == 4


def test_completed_execution_with_unexpected_choice_is_not_retried(runner, tmp_path):
    artifacts(tmp_path)
    assert runner.completed(tmp_path)


def test_inconsistent_run_identity_is_not_complete(runner, tmp_path):
    artifacts(tmp_path)
    save(tmp_path / "metrics/summary.json", dict(status="completed", run_id="foreign-run"))
    assert not runner.completed(tmp_path)


def test_finished_attempt_tampering_blocks_recovery(runner, tmp_path):
    target = tmp_path / "runs/slot-a1"
    artifacts(target)
    runner.append(
        tmp_path,
        "attempt_finished",
        attempt="slot-a1",
        status="completed",
        summary_sha256=runner.sha(target / "metrics/summary.json"),
    )
    path = target / "metrics/summary.json"
    path.write_text(path.read_text() + "\n")
    with pytest.raises(ValueError, match="artifact changed"):
        runner.recover_attempt(tmp_path, "slot-a1")


def test_running_child_cannot_be_relaunched(runner, tmp_path):
    runner.append(
        tmp_path,
        "attempt_started",
        attempt="slot-a1",
        pid=os.getpid(),
        process_created=psutil.Process().create_time(),
    )
    with pytest.raises(RuntimeError, match="still running"):
        runner.recover_attempt(tmp_path, "slot-a1")


def test_abandoned_preflight_is_preserved_and_not_overwritten(runner, tmp_path):
    path = tmp_path / "preflight/slot-a1.json"
    save(path, dict(original="preserved"))
    original = path.read_bytes()
    result = runner.launch(tmp_path, {}, dict(slot_id="slot"), 1)
    assert result["status"] == "interrupted" and path.read_bytes() == original


def test_frozen_execution_source_change_blocks_launch(runner, tmp_path):
    source = tmp_path / "worker.py"
    source.write_text("original")
    protocol = dict(
        workspace=str(tmp_path),
        source_files={"worker.py": runner.sha(source)},
        profile_files={},
        repositories={},
    )
    source.write_text("changed")
    with pytest.raises(ValueError, match="source changed"):
        runner.immutable_inputs(protocol)


def test_protocol_digest_change_blocks_campaign_before_launch(runner, tmp_path):
    save(tmp_path / "protocol.json", dict(altered=True))
    save(tmp_path / "protocol-digest.json", dict(sha256="wrong"))
    with pytest.raises(ValueError, match="digest mismatch"):
        runner.run(tmp_path)


def test_full_execution_retry_is_explicit_bounded_and_serial(runner, tmp_path, monkeypatch):
    calls = []
    protocol = dict(
        workspace=str(tmp_path),
        source_files={},
        profile_files={},
        repositories={},
        schedule=[dict(slot=1, slot_id="one"), dict(slot=2, slot_id="two")],
        maximum_attempts_per_slot=3,
        cooldown_seconds=0,
    )
    save(tmp_path / "protocol.json", protocol)
    save(tmp_path / "protocol-digest.json", dict(sha256=runner.sha(tmp_path / "protocol.json")))

    def launch(root, config, slot, number):
        calls.append((slot["slot"], number))
        status = "failed" if slot["slot"] == number == 1 else "completed"
        return runner.append(
            root,
            "attempt_finished",
            attempt=slot["slot_id"] + str(number),
            slot=slot["slot"],
            status=status,
        )

    monkeypatch.setattr(runner, "launch", launch)
    runner.run(tmp_path)
    assert calls == [(1, 1), (1, 2), (2, 1)]
    result = runner.read(tmp_path / "campaign.json")
    assert result["slots"] == 2 and result["attempt_count"] == 3
    assert sum(r["event"] == "full_execution_retry" for r in runner.journal(tmp_path)) == 1
