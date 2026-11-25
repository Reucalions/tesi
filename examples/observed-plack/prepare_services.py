"""Prepare isolated SaaS and MCP/source profiles from verified Costa inputs.

No lifecycle commands, ledger operations, credentials or real execution result
are created by this compiler. Images must be specified by immutable Docker ID.
"""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import yaml

from thesis_agents.execution_profiles import RealSources, ValidationScope
from thesis_agents.mcp.shared_client import SharedMCPProfile

DATASET_SHA256 = "e3566009408385c7aea7901a9e6499132f0ae4bb07ccbd80d22e2171e5f7990c"


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def saas_config(base, scopes, image_id):
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id):
        raise ValueError("An immutable Docker image ID is required")
    config = json.loads(json.dumps(base))
    if set(config["services"]) != {"saas-node-org1", "saas-node-org2"}:
        raise ValueError("Expected exactly two Costa SaaS services")
    if (
        set(scopes) != {"tenant-a", "tenant-b"}
        or len({s.ontology_key for s in scopes.values()}) != 2
    ):
        raise ValueError("Two distinct tenant ontology keys are required")
    for index, tenant in enumerate(("tenant-a", "tenant-b"), 1):
        service = config["services"][f"saas-node-org{index}"]
        env = dict(item.split("=", 1) for item in service["environment"])
        if env["MSP_ID"] != f"Org{index}MSP" or env["CHANNEL_NAME"] != "consortium":
            raise ValueError("SaaS organization/channel differs from the Costa profile")
        peer_port = 7041 if index == 1 else 7061
        if env["DISCOVERY_URLS"] != f"grpcs://peer0.org{index}.costa.test:{peer_port}":
            raise ValueError("Historical Fabric endpoints are not permitted")
        if service["ports"] != [f"127.0.0.1:{8800 + index}:8800"]:
            raise ValueError("Expected the dedicated loopback SaaS port")
        if f"saas-org{index}-data:/usr/src/app/data" not in service["volumes"]:
            raise ValueError("Expected the tenant's dedicated SaaS volume")
        env["SEMANTIC_ONTOLOGY_KEY"] = scopes[tenant].ontology_key
        service.update(image=image_id, environment=env)
        service.pop("build", None)
        service["labels"] = {"org.costa-thesis.case": "plack", "org.costa-thesis.tenant": tenant}
    config["networks"]["fablo"] = {"external": True, "name": "costa_cti_consortium_basic"}
    return config


def prepare(bundle, ledger, pipeline, node, image_id, output):
    bundle, ledger, pipeline, node = (p.resolve() for p in (bundle, ledger, pipeline, node))
    for repository in (ledger, pipeline):
        branch = subprocess.check_output(
            ["git", "branch", "--show-current"], cwd=repository, text=True
        ).strip()
        if branch != "costa-thesis":
            raise ValueError("External repositories must remain on costa-thesis")
    manifest = json.loads((bundle / "manifest.json").read_bytes())
    if manifest["contract"] not in ("plack-context-bindings-v2", "plack-context-bindings-v3"):
        raise ValueError("Expected the rebound Plack source bundle")
    taxonomy = manifest["contract"] == "plack-context-bindings-v3"
    if taxonomy and manifest.get("taxonomy_schema_version") != 1:
        raise ValueError("Unsupported Plack taxonomy contract")
    for name, expected in manifest["files"].items():
        path = (bundle / name).resolve()
        if not path.is_relative_to(bundle) or sha(path) != expected:
            raise ValueError("Bundle path/digest mismatch")
    scopes = {
        tenant: ValidationScope.model_validate_json(
            (bundle / tenant / "validation-scope.json").read_bytes()
        )
        for tenant in manifest["tenants"]
    }
    base = yaml.safe_load((ledger / "testbed/coexistence/docker-compose.saas.yaml").read_text())
    compose = saas_config(base, scopes, image_id)
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    write(output / "compose.saas.json", compose)
    bridge_source = pipeline / "mcp-fablo-server"
    bridge = output / "bridge"
    bridge.mkdir()
    for name in ("package.json", "package-lock.json", "tsconfig.json", "src", "tests"):
        source = bridge_source / name
        if source.is_dir():
            shutil.copytree(source, bridge / name)
        elif source.is_file():
            shutil.copyfile(source, bridge / name)
    # A separate dependency tree keeps build/test caches out of the live checkout.
    shutil.copytree(bridge_source / "node_modules", bridge / "node_modules", symlinks=True)
    env = {
        "PLACK_SCHEMA_VERSION": "2",
        "PLACK_FABRIC_CHANNEL": "consortium",
        "PLACK_MCP_TIMEOUT_MS": "120000",
        "PLACK_TENANT_A_REST_URL": "http://127.0.0.1:8801",
        "PLACK_TENANT_B_REST_URL": "http://127.0.0.1:8802",
    }
    if taxonomy:
        env["PLACK_TAXONOMY_SCHEMA_VERSION"] = "1"
    (output / "services.env").write_text("".join(f"{k}={v}\n" for k, v in env.items()))
    source = bundle / "sources/source-integration"
    for tenant in ("tenant-a", "tenant-b"):
        variable = "PLACK_" + tenant.upper().replace("-", "_") + "_REST_URL"
        profile = SharedMCPProfile.model_validate(
            {
                "operational_schema_version": 2,
                **({"taxonomy_schema_version": 1} if taxonomy else {}),
                "connection": {
                    "command": str(node),
                    "args": [str(bridge / "build/index.js")],
                    "cwd": str(bridge),
                    "expected_kind": "real",
                    "timeout_seconds": 120,
                    "env_from": {
                        "FABLO_REST_URL": variable,
                        "FABLO_CHANNEL": "PLACK_FABRIC_CHANNEL",
                        "FABLO_TIMEOUT_MS": "PLACK_MCP_TIMEOUT_MS",
                        "FABLO_OPERATIONAL_SCHEMA_VERSION": "PLACK_SCHEMA_VERSION",
                        **(
                            {"FABLO_TAXONOMY_SCHEMA_VERSION": "PLACK_TAXONOMY_SCHEMA_VERSION"}
                            if taxonomy
                            else {}
                        ),
                    },
                },
            }
        )
        write(output / tenant / "shared-mcp.json", profile.model_dump(mode="json"))
        sources = RealSources.model_validate(
            {
                "telemetry": {
                    "url": "http://127.0.0.1:8004/v1/observations",
                    "source_id": "plack-sdk-baseline",
                    "acquisition": "sdk-file",
                },
                "countermeasure_input": {
                    "url": "http://127.0.0.1:8005/v1/enrichment",
                    "expected_kind": "unsupported",
                    "source_id": "plack-cpan-installation",
                    "sbom_kind": "provided",
                    "sbom_sha256": sha(source / "sbom.cdx.json"),
                },
                "vulnerability": {
                    "transport": "mcp",
                    "url": "http://127.0.0.1:8003/mcp",
                    "expected_kind": "real",
                    "timeout_seconds": 60,
                },
                "vulnerability_adapter": "cve2owl-v1",
                "cti_dataset_sha256": DATASET_SHA256,
            }
        )
        write(output / tenant / "sources.json", sources.model_dump(mode="json"))
        shutil.copyfile(
            bundle / tenant / "telemetry-input.json", output / tenant / "telemetry-input.json"
        )
    write(
        output / "manifest.json",
        {
            "contract": "plack-service-preparation-v1",
            "bundle_sha256": sha(bundle / "manifest.json"),
            "saas_image_id": image_id,
            "compose_project": "plack-costa-saas",
            "deployment_verified": False,
            "ontologies_published": False,
            "bridge_source": str(bridge_source),
            "node_sha256": sha(node),
            "files": {
                p.relative_to(output).as_posix(): sha(p)
                for p in sorted(output.rglob("*"))
                if p.is_file() and "node_modules" not in p.parts
            },
        },
    )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bundle", "ledger", "pipeline", "node", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--image-id", required=True)
    print(prepare(**vars(parser.parse_args())))
