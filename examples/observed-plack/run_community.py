"""Run one isolated CAMEL community against the verified real Plack services."""

import argparse
import hashlib
import json
import os
import shutil
import time
from pathlib import Path

import httpx

from thesis_agents.config import ModelSettings
from thesis_agents.execution_profiles import RealExecutionProfile
from thesis_agents.execution_runtime import run_real
from thesis_agents.observability.metrics import RunObserver
from thesis_agents.orchestration.community_audit import audit_community
from thesis_agents.orchestration.phase_tool_model import PhaseToolCompatibleModel
from thesis_agents.schemas.telemetry_source import TelemetryInput


def capture_sources(root):
    workspace = Path(__file__).resolve().parents[2]
    files = [
        *(workspace / "thesis_agents").rglob("*.py"),
        *(workspace / "thesis_agents/data").glob("*.json"),
        *(workspace / "examples/observed-plack").glob("*.py"),
    ]
    manifest = {}
    for path in files:
        if "__pycache__" in path.parts:
            continue
        relative = path.relative_to(workspace)
        manifest[str(relative)] = hashlib.sha256(path.read_bytes()).hexdigest()
        target = root / "source-code" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    (root / "source-snapshot.json").write_text(
        json.dumps(dict(timing="before_inference", files=manifest), indent=2) + "\n"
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
    root = args.output.resolve()
    root.mkdir(exist_ok=False)
    capture_sources(root)
    for line in (args.profiles / "services.env").read_text().splitlines():
        if line and not line.startswith("#"):
            key, value = line.split("=", 1)
            os.environ[key] = value
    os.environ.update(CAMEL_MODEL_LOG_ENABLED="true", CAMEL_LOG_DIR=str(root / "llm"))
    profile = RealExecutionProfile.load(args.profiles / args.tenant / "profile.json")
    shutil.copy2(args.metrics_config, root / "configured-metrics.json")
    case = TelemetryInput.model_validate_json(
        (args.profiles / args.tenant / "input.json").read_bytes()
    )
    settings = ModelSettings(
        model="tesi-apache-qwen3:4b-32k",
        api_key="local",
        base_url="http://127.0.0.1:11434/v1",
        timeout=600,
        temperature=0,
        max_tokens=4096,
        context_tokens=32768,
    )
    with httpx.Client(base_url="http://127.0.0.1:11434", trust_env=False, timeout=10) as http:
        tags = http.get("/api/tags").raise_for_status().json()["models"]
        model = next(m for m in tags if m["name"] == settings.model)
        assert model["digest"] == "470a5adcca784ebc7455f6f97af5ab1bab524d6493dd150e14b2ebfc87d14827"
        show = http.post("/api/show", json={"model": settings.model}).raise_for_status().json()
        (root / "ollama-model.json").write_text(json.dumps(show, indent=2) + "\n")
    manifest = dict(
        contract="plack-camel-community-v1",
        tenant=args.tenant,
        tenant_msp=profile.ranking.tenant_id,
        model=settings.model,
        model_digest=model["digest"],
        temperature=settings.temperature,
        context_tokens=settings.context_tokens,
        max_tokens=settings.max_tokens,
        tool_serialization="force-single-authorized-tool-v1",
        source_acquisition="recorded-sdk-observations-over-live-http-and-cti-mcp",
        catalog_sha256=profile.candidate_catalog.sha256,
        knowledge_snapshot_id=profile.ranking.knowledge_snapshot_id,
        knowledge_snapshot_digest=profile.ranking.knowledge_snapshot_digest,
        action_execution="not_performed",
        status="running",
        metrics_contract="plack-run-metrics-v1",
        metrics_scope=args.metrics_scope,
        metrics_config_sha256=hashlib.sha256(args.metrics_config.read_bytes()).hexdigest(),
    )

    def backend_factory():
        return PhaseToolCompatibleModel(
            model_type=settings.model,
            api_key=settings.api_key,
            url=settings.base_url,
            timeout=settings.timeout,
            max_retries=1,
            context_tokens=settings.context_tokens,
            model_config_dict={
                "temperature": settings.temperature,
                "max_tokens": settings.max_tokens,
            },
        )

    started = time.monotonic()
    try:
        with (
            RunObserver(
                root / "metrics",
                tenant=profile.ranking.tenant_id,
                mode="camel",
                scope=args.metrics_scope,
                config=json.loads(args.metrics_config.read_bytes()),
                registry=args.metrics_registry,
            ),
            audit_community(root, profile.ranking.tenant_id) as audit,
        ):
            manifest["community_id"] = audit.community_id
            (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
            result = run_real(
                profile,
                case,
                root / "artifacts",
                backend_factory,
                workflow="pipeline",
                model=settings.model,
            )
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
