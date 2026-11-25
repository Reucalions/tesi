"""Run an immutable serial protocol with an append-only journal and explicit attempts."""

import argparse
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx
import psutil


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def append(root, event, **details):
    row = dict(event=event, at=datetime.now(UTC).isoformat(), **details)
    with (root / "campaign-events.jsonl").open("a") as stream:
        stream.write(json.dumps(row) + "\n")
    print(json.dumps(row), flush=True)
    return row


def immutable_inputs(protocol):
    workspace = Path(protocol["workspace"])
    for name, digest in protocol["source_files"].items():
        if sha(workspace / name) != digest:
            raise ValueError("Execution source changed after protocol freeze: " + name)
    for name, digest in protocol["profile_files"].items():
        if sha(name) != digest:
            raise ValueError("Frozen profile changed: " + name)
    for state in protocol["repositories"].values():
        for args, expected in [
            (["branch", "--show-current"], state["branch"]),
            (["rev-parse", "HEAD"], state["head"]),
        ]:
            actual = subprocess.check_output(["git", *args], cwd=state["path"], text=True).strip()
            if actual != expected:
                raise ValueError("Repository branch or HEAD changed")
        for name, digest in state.get("files", {}).items():
            if sha(Path(state["path"]) / name) != digest:
                raise ValueError("Frozen service source changed: " + name)


def completed(path):
    """Completion is independent of the recommended strategy; never select on outcome."""
    try:
        manifest = read(path / "manifest.json")
        summary = read(path / "metrics/summary.json")
    except (FileNotFoundError, json.JSONDecodeError):
        return False
    return (
        manifest["status"] == "dry_run_completed"
        and summary["status"] == "completed"
        and manifest["run_id"] == summary["run_id"]
    )


def journal(root):
    path = root / "campaign-events.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def recover_attempt(root, name):
    path = root / "runs" / name
    events = [row for row in journal(root) if row.get("attempt") == name]
    started = next((r for r in events if r["event"] == "attempt_started"), None)
    ended = next((r for r in events if r["event"] == "attempt_finished"), None)
    if ended:
        for relative, field in [
            ("manifest.json", "manifest_sha256"),
            ("metrics/summary.json", "summary_sha256"),
        ]:
            if ended.get(field) and sha(path / relative) != ended[field]:
                raise ValueError("Completed attempt artifact changed: " + name)
        if ended["status"] == "completed" and not completed(path):
            raise ValueError("Completed attempt no longer has complete artifacts: " + name)
        return ended
    if started:
        try:
            process = psutil.Process(started["pid"])
            if (
                process.is_running()
                and abs(process.create_time() - started["process_created"]) < 0.01
            ):
                raise RuntimeError("An unfinished child is still running: " + name)
        except psutil.NoSuchProcess:
            pass
    return append(
        root,
        "attempt_finished",
        attempt=name,
        returncode=None,
        status="completed" if completed(path) else "interrupted",
        recovered_from_artifacts=True,
        source_exit_status="unavailable",
        manifest_sha256=sha(path / "manifest.json") if (path / "manifest.json").exists() else None,
        summary_sha256=sha(path / "metrics/summary.json")
        if (path / "metrics/summary.json").exists()
        else None,
    )


def readiness(protocol):
    result = dict(at=datetime.now(UTC).isoformat(), load_average=os.getloadavg())
    with httpx.Client(trust_env=False, timeout=120) as client:
        model = protocol["model"]
        response = (
            client.post(
                "http://127.0.0.1:11434/api/generate",
                json=dict(
                    model=model["name"],
                    prompt="",
                    stream=False,
                    keep_alive=protocol["model_preconditioning"]["keep_alive"],
                ),
            )
            .raise_for_status()
            .json()
        )
        if response.get("response") or response.get("eval_count", 0):
            raise ValueError("Model preloading unexpectedly generated output")
        result["preload"] = response
        result["ollama_version"] = (
            client.get("http://127.0.0.1:11434/api/version").raise_for_status().json()
        )
        running = client.get("http://127.0.0.1:11434/api/ps").raise_for_status().json()
        current = next(r for r in running["models"] if r["name"] == model["name"])
        if (
            current["digest"] != model["digest"]
            or current.get("context_length") != model["context_tokens"]
        ):
            raise ValueError("Loaded model digest or context differs from frozen protocol")
        result["loaded_models"] = running
        result["exporter"] = client.get("http://127.0.0.1:38900/health").raise_for_status().json()
        result["targets"] = (
            client.get("http://127.0.0.1:39090/api/v1/targets").raise_for_status().json()
        )
        targets = result["targets"]["data"]["activeTargets"]
        if len(targets) != 6 or any(row["health"] != "up" for row in targets):
            raise ValueError("Monitoring targets are not all healthy")
        heights = {}
        for peer, port in [
            ("peer0.org1", 38041),
            ("peer1.org1", 38042),
            ("peer0.org2", 38061),
            ("peer1.org2", 38062),
        ]:
            raw = client.get(f"http://127.0.0.1:{port}/metrics").raise_for_status().text
            line = next(
                line
                for line in raw.splitlines()
                if line.startswith('ledger_blockchain_height{channel="consortium"}')
            )
            heights[peer] = int(float(line.rsplit(" ", 1)[1]))
        if len(set(heights.values())) != 1:
            raise ValueError("Peer heights differ before the measured attempt")
        result["peer_heights"] = heights
    return result


def launch(root, protocol, slot, attempt_number):
    name = slot["slot_id"] + f"-a{attempt_number}"
    target = root / "runs" / name
    preflight_path = root / "preflight" / (name + ".json")
    if target.exists() or preflight_path.exists():
        return recover_attempt(root, name)
    immutable_inputs(protocol)
    try:
        preflight = readiness(protocol)
    except Exception as error:
        append(
            root,
            "preflight_failed",
            attempt=name,
            error_type=type(error).__name__,
            reason=str(error),
        )
        raise
    with preflight_path.open("x") as stream:
        stream.write(json.dumps(preflight, indent=2) + "\n")
    script = "run_community.py" if slot["mode"] == "camel" else "run_baseline.py"
    command = [
        sys.executable,
        str(Path(protocol["workspace"]) / "examples/observed-plack" / script),
        "--profiles",
        protocol["profiles"],
        "--tenant",
        slot["tenant"],
        "--output",
        str(target),
        "--metrics-config",
        protocol["metrics_config"],
        "--metrics-scope",
        protocol["scope"],
        "--metrics-registry",
        protocol["metrics_registry"],
    ]
    with (root / "logs" / (name + ".log")).open("x") as log:
        process = subprocess.Popen(
            command, stdout=log, stderr=subprocess.STDOUT, cwd=protocol["workspace"]
        )
        append(
            root,
            "attempt_started",
            attempt=name,
            slot=slot["slot"],
            command=command,
            pid=process.pid,
            process_created=psutil.Process(process.pid).create_time(),
            preflight_sha256=sha(preflight_path),
        )
        returncode = process.wait()
    status = "completed" if returncode == 0 and completed(target) else "failed"
    return append(
        root,
        "attempt_finished",
        attempt=name,
        slot=slot["slot"],
        returncode=returncode,
        status=status,
        manifest_sha256=sha(target / "manifest.json")
        if (target / "manifest.json").exists()
        else None,
        summary_sha256=sha(target / "metrics/summary.json")
        if (target / "metrics/summary.json").exists()
        else None,
    )


def run(root):
    root = root.resolve()
    with (root / "campaign.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        protocol = read(root / "protocol.json")
        if sha(root / "protocol.json") != read(root / "protocol-digest.json")["sha256"]:
            raise ValueError("Protocol digest mismatch")
        immutable_inputs(protocol)
        if (root / "campaign.json").exists():
            result = read(root / "campaign.json")
            for slot in result["accepted"]:
                assert recover_attempt(root, slot["attempt"])["status"] == "completed"
            print(json.dumps(result), flush=True)
            return
        for name in ["runs", "logs", "preflight"]:
            (root / name).mkdir(exist_ok=True)
        append(
            root, "campaign_started", pid=os.getpid(), protocol_sha256=sha(root / "protocol.json")
        )
        accepted = []
        for slot in protocol["schedule"]:
            for number in range(1, protocol["maximum_attempts_per_slot"] + 1):
                result = launch(root, protocol, slot, number)
                if result["status"] == "completed":
                    accepted.append(dict(slot, attempt=result["attempt"]))
                    break
                append(
                    root,
                    "full_execution_retry",
                    slot=slot["slot"],
                    previous_attempt=result["attempt"],
                )
                time.sleep(protocol["cooldown_seconds"])
            else:
                raise RuntimeError(
                    "Slot exhausted its predeclared attempt budget: " + slot["slot_id"]
                )
            time.sleep(protocol["cooldown_seconds"])
        summary = dict(
            status="completed",
            accepted=accepted,
            slots=len(accepted),
            protocol_sha256=sha(root / "protocol.json"),
            attempt_count=sum(row["event"] == "attempt_finished" for row in journal(root)),
        )
        with (root / "campaign.json").open("x") as stream:
            stream.write(json.dumps(summary, indent=2) + "\n")
        append(root, "campaign_completed", slots=len(accepted), attempts=summary["attempt_count"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    run(**vars(parser.parse_args()))
