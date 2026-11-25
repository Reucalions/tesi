"""Run a fresh real-backend Plack baseline without constructing or requesting a model."""

import argparse
import hashlib
import json
import os
import shutil
import time
from pathlib import Path

from thesis_agents.execution_profiles import RealExecutionProfile
from thesis_agents.execution_runtime import run_real
from thesis_agents.observability.metrics import RunObserver
from thesis_agents.schemas.telemetry_source import TelemetryInput


def capture_sources(root):
    workspace = Path(__file__).resolve().parents[2]
    files = [
        *(workspace / "thesis_agents").rglob("*.py"),
        *(workspace / "thesis_agents/data").glob("*.json"),
        *(workspace / "examples/observed-plack").glob("*.py"),
    ]
    manifest = {}
    for path in sorted(files):
        if "__pycache__" in path.parts:
            continue
        relative = path.relative_to(workspace)
        manifest[str(relative)] = hashlib.sha256(path.read_bytes()).hexdigest()
        target = root / "source-code" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    (root / "source-snapshot.json").write_text(
        json.dumps(dict(timing="before_execution", files=manifest), indent=2) + "\n"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profiles", type=Path, required=True)
    parser.add_argument("--tenant", choices=["tenant-a", "tenant-b"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--metrics-config",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "config/plack/metrics.json",
    )
    parser.add_argument("--metrics-registry", type=Path)
    parser.add_argument("--metrics-scope", default="integration")
    args = parser.parse_args()
    profile_dir = args.profiles.resolve() / args.tenant
    profile = RealExecutionProfile.load(profile_dir / "profile.json")
    case = TelemetryInput.model_validate_json((profile_dir / "input.json").read_bytes())
    if profile.candidate_catalog is None:
        raise ValueError("Frozen catalog required")
    profile.candidate_catalog.load_candidates()
    root = args.output.resolve()
    root.mkdir(exist_ok=False)
    capture_sources(root)
    for name in ["profile.json", "input.json"]:
        shutil.copy2(profile_dir / name, root / ("configured-" + name))
    shutil.copy2(args.metrics_config, root / "configured-metrics.json")
    for line in (args.profiles / "services.env").read_text().splitlines():
        if line and not line.startswith("#"):
            key, value = line.split("=", 1)
            os.environ[key] = value
    # The runner has no ModelSettings, backend factory, model probe or inference client.
    registry_versions = profile.candidate_catalog.load_registry_versions()
    feedback_records = profile.candidate_catalog.load_feedback_records()
    manifest = dict(
        contract="plack-feedback-revalidation-v1"
        if feedback_records
        else "plack-registry-reuse-v1"
        if registry_versions
        else "plack-deterministic-baseline-v1",
        tenant=args.tenant,
        tenant_msp=profile.ranking.tenant_id,
        model=None,
        inference="not_performed",
        llm_requests=0,
        conversational_memory="not_created",
        controller_policy="fixed-plack-tool-sequence-v1",
        source_acquisition="recorded-sdk-observations-over-live-http-and-cti-mcp",
        catalog_sha256=profile.candidate_catalog.sha256,
        knowledge_snapshot_id=profile.ranking.knowledge_snapshot_id,
        knowledge_snapshot_digest=profile.ranking.knowledge_snapshot_digest,
        source_profile_sha256=hashlib.sha256(
            (profile_dir / "profile.json").read_bytes()
        ).hexdigest(),
        source_input_sha256=hashlib.sha256((profile_dir / "input.json").read_bytes()).hexdigest(),
        action_execution="not_performed",
        status="running",
        metrics_contract="plack-run-metrics-v1",
        metrics_scope=args.metrics_scope,
        metrics_config_sha256=hashlib.sha256(args.metrics_config.read_bytes()).hexdigest(),
    )
    if registry_versions:
        manifest["registry_sources"] = [
            v.reference.model_dump(mode="json") for v in registry_versions
        ]
        manifest["comparison_scope"] = "registry_reuse_smoke_not_comparative_replication"
    if feedback_records:
        manifest["feedback_sources"] = [
            r.reference.model_dump(mode="json") for r in feedback_records
        ]
        manifest["comparison_scope"] = "feedback_cycle_not_comparative_replication"
    started = time.monotonic()
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    try:
        with RunObserver(
            root / "metrics",
            tenant=profile.ranking.tenant_id,
            mode="deterministic",
            scope=args.metrics_scope,
            config=json.loads(args.metrics_config.read_bytes()),
            registry=args.metrics_registry,
        ):
            result = run_real(profile, case, root / "artifacts", inference_mode="deterministic")
        manifest.update(
            status=result["status"],
            run_id=result["run_id"],
            shared_finalization=result["shared_finalization"],
        )
    except BaseException as exc:
        manifest.update(status="failed", error_type=type(exc).__name__)
        raise
    finally:
        manifest["elapsed_seconds"] = round(time.monotonic() - started, 6)
        (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest), flush=True)


if __name__ == "__main__":
    main()
