"""Observe the remaining fixed slots, retaining exhausted failures as terminal outcomes.

The measured launchers and their frozen controller are imported without modification.
Only the stop-after-exhaustion collection rule is amended by the user's recorded choice.
"""

import argparse
import fcntl
import importlib.util
import json
import os
import time
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "frozen_plack_collection_controller", WORKSPACE / "examples/observed-plack/run_replications.py"
)
FROZEN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FROZEN)


def collect_slot(root, protocol, slot, launch=None, cooldown=time.sleep):
    """A failed slot stays failed after the fixed budget; completed choices are not filtered."""
    launch = FROZEN.launch if launch is None else launch
    maximum = protocol["maximum_attempts_per_slot"]
    for number in range(1, maximum + 1):
        name = slot["slot_id"] + f"-a{number}"
        existed = any(
            e.get("attempt") == name and e["event"] == "attempt_finished"
            for e in FROZEN.journal(root)
        )
        result = launch(root, protocol, slot, number)
        if result["status"] == "completed":
            return dict(slot, attempt=result["attempt"], status="completed", attempts=number)
        if number < maximum and not existed:
            FROZEN.append(
                root, "full_execution_retry", slot=slot["slot"], previous_attempt=result["attempt"]
            )
            cooldown(protocol["cooldown_seconds"])
    return dict(slot, attempt=result["attempt"], status="budget_exhausted", attempts=maximum)


def run(root):
    root = root.resolve()
    with (root / "campaign.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        protocol = FROZEN.read(root / "protocol.json")
        assert (
            FROZEN.sha(root / "protocol.json")
            == FROZEN.read(root / "protocol-digest.json")["sha256"]
        )
        policy_path = root / "continuation-policy.json"
        policy = FROZEN.read(policy_path)
        assert (
            FROZEN.sha(policy_path)
            == FROZEN.read(root / "continuation-policy-digest.json")["sha256"]
        )
        assert policy["original_protocol_sha256"] == FROZEN.sha(root / "protocol.json")
        assert policy["controller_sha256"] == FROZEN.sha(__file__)
        assert policy["maximum_attempts_per_slot"] == protocol["maximum_attempts_per_slot"] == 3
        FROZEN.immutable_inputs(protocol)
        if (root / "campaign.json").exists():
            result = FROZEN.read(root / "campaign.json")
            for slot in result["results"]:
                assert FROZEN.recover_attempt(root, slot["attempt"])["status"] == (
                    "completed" if slot["status"] == "completed" else "failed"
                )
            print(json.dumps(result), flush=True)
            return
        FROZEN.append(
            root, "continuation_started", pid=os.getpid(), policy_sha256=FROZEN.sha(policy_path)
        )
        outcomes = []
        for slot in protocol["schedule"]:
            outcome = collect_slot(root, protocol, slot)
            outcomes.append(outcome)
            recorded = [
                e
                for e in FROZEN.journal(root)
                if e["event"] == "slot_observed" and e["slot_id"] == slot["slot_id"]
            ]
            if recorded:
                assert recorded[-1]["outcome"] == outcome
            else:
                FROZEN.append(root, "slot_observed", slot_id=slot["slot_id"], outcome=outcome)
            time.sleep(protocol["cooldown_seconds"])
        accepted = [r for r in outcomes if r["status"] == "completed"]
        failed = [r for r in outcomes if r["status"] == "budget_exhausted"]
        summary = dict(
            status="collection_completed_with_failures" if failed else "completed",
            slots=len(outcomes),
            completed_slots=len(accepted),
            accepted=accepted,
            failed_slots=failed,
            results=outcomes,
            protocol_sha256=FROZEN.sha(root / "protocol.json"),
            continuation_policy_sha256=FROZEN.sha(policy_path),
            attempt_count=sum(e["event"] == "attempt_finished" for e in FROZEN.journal(root)),
        )
        assert len(outcomes) == 12
        with (root / "campaign.json").open("x") as stream:
            stream.write(json.dumps(summary, indent=2) + "\n")
        FROZEN.append(
            root,
            "campaign_collection_finished",
            slots=12,
            completed=len(accepted),
            exhausted=len(failed),
            attempts=summary["attempt_count"],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    run(**vars(parser.parse_args()))
