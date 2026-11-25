"""Freeze a serial 2 x 2 x 3 Plack protocol before any comparative execution."""

import argparse
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        stream.write(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def schedule():
    orders = [
        [("a", "deterministic"), ("b", "camel"), ("a", "camel"), ("b", "deterministic")],
        [("b", "deterministic"), ("a", "camel"), ("b", "camel"), ("a", "deterministic")],
        [("a", "camel"), ("b", "deterministic"), ("a", "deterministic"), ("b", "camel")],
    ]
    result = []
    for repetition, order in enumerate(orders, 1):
        for tenant, mode in order:
            slot = len(result) + 1
            result.append(
                dict(
                    slot=slot,
                    tenant="tenant-" + tenant,
                    mode=mode,
                    repetition=repetition,
                    slot_id=f"s{slot:02d}-tenant-{tenant}-{mode}-r{repetition}",
                )
            )
    return result


def execution_files(workspace):
    return sorted(
        {
            *workspace.glob("thesis_agents/**/*.py"),
            *workspace.glob("thesis_agents/data/*.json"),
            *workspace.glob("examples/observed-plack/*.py"),
            workspace / "config/plack/metrics.json",
            workspace / "pyproject.toml",
            workspace / "requirements.lock",
        }
    )


def prepare(output, profiles, registry):
    root, profiles = output.resolve(), profiles.resolve()
    if (root / "protocol.json").exists():
        raise ValueError("Protocol already frozen; use its existing campaign")
    source = {
        str(path.relative_to(WORKSPACE)): sha(path)
        for path in execution_files(WORKSPACE)
        if "__pycache__" not in path.parts
    }
    profile_hashes = {
        str(path): sha(path)
        for path in sorted(profiles.rglob("*"))
        if path.is_file() and path.suffix in {".json", ".env"}
    }
    a = json.loads((profiles / "tenant-a/profile.json").read_bytes())
    b = json.loads((profiles / "tenant-b/profile.json").read_bytes())
    assert a["candidate_catalog"] == b["candidate_catalog"]
    assert a["ranking"]["knowledge_snapshot_id"] == b["ranking"]["knowledge_snapshot_id"]
    assert a["candidate_catalog"]["sha256"] == sha(a["candidate_catalog"]["path"])
    # Pin external sources including the local changes already accepted by prior tasks.
    repositories = {}
    for label, repo in [
        ("framework", WORKSPACE),
        ("ledger", Path("/Users/reucalion/Desktop/semantic-cti-ledger-argumentation")),
        ("pipeline", Path("/Users/reucalion/Desktop/agent-based-cti-argumentation-pipeline")),
    ]:

        def git(*args, repo=repo):
            return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()

        state = dict(
            path=str(repo), branch=git("branch", "--show-current"), head=git("rev-parse", "HEAD")
        )
        assert state["branch"] == ("full" if label == "framework" else "costa-thesis")
        if label != "framework":
            state["files"] = {
                name: sha(repo / name)
                for name in git(
                    "ls-files", "--cached", "--others", "--exclude-standard", "-z"
                ).split("\0")
                if (repo / name).is_file()
                and (repo / name).stat().st_size <= 10_000_000
                and not name.startswith("output/")
            }
        repositories[label] = state
    protocol = dict(
        contract="plack-comparative-protocol-v1",
        created_at=datetime.now(UTC).isoformat(),
        scope="comparative_replication",
        workspace=str(WORKSPACE),
        profiles=str(profiles),
        metrics_registry=str(registry.resolve()),
        metrics_config=str(WORKSPACE / "config/plack/metrics.json"),
        source_files=source,
        profile_files=profile_hashes,
        repositories=repositories,
        case="CVE-2025-40923",
        catalog=a["candidate_catalog"],
        snapshot=a["ranking"]["knowledge_snapshot_id"],
        source_ontology=a["preparation"],
        expected_choices={"tenant-a": "S_PLACK_UPGRADE", "tenant-b": "S_PLACK_SECURE_SID"},
        model=dict(
            name="tesi-apache-qwen3:4b-32k",
            digest="470a5adcca784ebc7455f6f97af5ab1bab524d6493dd150e14b2ebfc87d14827",
            temperature=0,
            max_tokens=4096,
            context_tokens=32768,
            transport_max_retries=1,
        ),
        model_preconditioning=dict(
            empty_prompt_before_each_attempt=True,
            keep_alive="24h",
            excluded_from_workflow_timer=True,
            prefix_cache="not_purged",
        ),
        executions="serial_fresh_process_per_attempt",
        cooldown_seconds=5,
        tests_during_collection="forbidden",
        maximum_attempts_per_slot=3,
        retry_policy="fresh_complete_execution_only_after_failed_exit_or_failed_manifest",
        outcome_policy="never_retry_a_completed_execution_for_an_unexpected_choice",
        primary_outcome="first_attempt_execution_completion_and_choice_for_each_of_12_slots",
        completed_run_latency="descriptive_conditional_on_completion_report_all_failed_attempt_costs",
        missing_values="null_never_fabricated_zero",
        fabric_attribution="shared_peer_window",
        action_execution="not_performed",
        feedback="separate_readback_of_task_5_proof",
        schedule=schedule(),
    )
    save(root / "protocol.json", protocol)
    save(root / "protocol-digest.json", dict(sha256=sha(root / "protocol.json")))
    print(
        json.dumps(
            dict(
                status="frozen",
                slots=12,
                maximum_attempts=36,
                protocol_sha256=sha(root / "protocol.json"),
            )
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profiles", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    prepare(**vars(parser.parse_args()))
