"""Prepare independent CAMEL tenant profiles from the verified native Plack deployment."""

import argparse
import hashlib
import json
from pathlib import Path

from thesis_agents.execution_profiles import RealExecutionProfile
from thesis_agents.schemas.telemetry_source import TelemetryInput


def prepare(bundle, services, source_services, native, output):
    bundle, services, source_services, native, output = [
        p.resolve() for p in (bundle, services, source_services, native, output)
    ]
    output.mkdir(exist_ok=False)
    manifest = json.loads((bundle / "manifest.json").read_bytes())
    for name, expected in manifest["files"].items():
        path = (bundle / name).resolve()
        if (
            not path.is_relative_to(bundle)
            or hashlib.sha256(path.read_bytes()).hexdigest() != expected
        ):
            raise ValueError("Frozen source bundle changed")
    for tenant in ("tenant-a", "tenant-b"):
        target = output / tenant
        target.mkdir()
        request = json.loads((native / tenant / "preparation/request.json").read_bytes())
        profile = RealExecutionProfile.model_validate(
            dict(
                sources=json.loads((source_services / tenant / "sources.json").read_bytes()),
                candidate_catalog=dict(
                    path=str(bundle / "candidate-catalog.json"),
                    sha256=hashlib.sha256(
                        (bundle / "candidate-catalog.json").read_bytes()
                    ).hexdigest(),
                ),
                preparation=json.loads((native / tenant / "preparation/profile.json").read_bytes()),
                preparation_scope={k: request[k] for k in ("assessments", "bindings")},
                shared=json.loads((services / tenant / "shared-mcp.json").read_bytes()),
                ranking=json.loads((bundle / tenant / "ranking-profile.json").read_bytes()),
                validation=json.loads((bundle / tenant / "validation-scope.json").read_bytes()),
            )
        )
        profile.candidate_catalog.load_candidates()
        case = json.loads((bundle / tenant / "telemetry-input.json").read_bytes())
        case.update(
            available_capabilities=profile.validation.available_capabilities,
            prohibited_actions=profile.validation.prohibited_actions,
        )
        case = TelemetryInput.model_validate(case)
        (target / "profile.json").write_text(profile.model_dump_json(indent=2) + "\n")
        (target / "input.json").write_text(case.model_dump_json(indent=2) + "\n")
    (output / "services.env").write_bytes((services / "services.env").read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("bundle", "services", "source-services", "native", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    prepare(**vars(parser.parse_args()))
