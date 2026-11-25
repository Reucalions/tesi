"""Compile reviewable read-only deployment files; does not start or mutate services."""

import argparse
import hashlib
import json
import re
from pathlib import Path


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")


def compile_config(bundle, previous_services, output, index, saas_image):
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", saas_image):
        raise ValueError("Configure an immutable Docker image ID")
    bundle, previous_services, output, index = [
        p.resolve() for p in (bundle, previous_services, output, index)
    ]
    output.mkdir(exist_ok=False)
    knowledge = json.loads((bundle / "shared-knowledge.json").read_bytes())
    material = json.dumps(
        knowledge["material"], sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()
    assert "sha256:" + hashlib.sha256(material).hexdigest() == knowledge["snapshot_digest"]
    (output / "snapshot-material.json").write_bytes(material)
    files = [
        (
            "ranking-ontology.owl",
            bundle / "ranking-ontology.owl",
            "/usr/src/app/plack-bundle/ranking-ontology.owl",
            "semantic_ontology",
        ),
        (
            "affected.sqlite",
            index,
            "/usr/src/app/plack-index/affected.sqlite",
            "affected_product_version_index",
        ),
        *[
            (name, bundle / name, "/usr/src/app/plack-bundle/" + name, role)
            for name, role in [
                ("candidate-catalog.json", "operator_case_catalog"),
                ("bindings.json", "operational_bindings"),
                ("canonical-bindings.json", "canonical_bindings"),
                ("taxonomy-reference.json", "reviewed_taxonomy_reference"),
            ]
        ],
        (
            "snapshot-material.json",
            output / "snapshot-material.json",
            "/usr/src/app/plack-deployment/snapshot-material.json",
            "snapshot_identity_material",
        ),
    ]
    records = []
    for name, source, _, role in files:
        raw = source.read_bytes()
        records.append(
            dict(
                fileName=name,
                fileSizeBytes=len(raw),
                sha256="sha256:" + hashlib.sha256(raw).hexdigest(),
                role=role,
            )
        )
    snapshot = dict(
        snapshotId=knowledge["snapshot_id"],
        version="2.0.0",
        status="ACTIVE",
        createdAt="2026-11-21T00:00:00Z",
        builder="costa-plack-context-bindings-v3",
        schemaVersion="knowledge-snapshot-v1",
        manifestDigest=knowledge["snapshot_digest"],
        files=records,
    )
    write(output / "snapshot-record.json", snapshot)
    compose = json.loads((previous_services / "compose.saas.json").read_bytes())
    for n, tenant in [(1, "tenant-a"), (2, "tenant-b")]:
        scope = json.loads((bundle / tenant / "validation-scope.json").read_bytes())
        validation = bundle / tenant / "validation-ontology.owl"
        ontologies = [
            dict(
                key="costa-plack-ranking-" + knowledge["material"]["ranking_ontology_sha256"][:16],
                file_path="/usr/src/app/plack-bundle/ranking-ontology.owl",
                sha256="sha256:" + knowledge["material"]["ranking_ontology_sha256"],
                role="ranking",
            ),
            dict(
                key=scope["ontology_key"],
                file_path=f"/usr/src/app/plack-bundle/{tenant}/validation-ontology.owl",
                sha256="sha256:" + hashlib.sha256(validation.read_bytes()).hexdigest(),
                role="validation",
            ),
        ]
        deployment = dict(
            contract="knowledge-deployment-config-v1",
            tenant_msp=f"Org{n}MSP",
            snapshot=snapshot,
            files=[dict(file_name=name, file_path=target) for name, _, target, _ in files],
            ontologies=ontologies,
        )
        write(output / tenant / "knowledge-deployment.json", deployment)
        service = compose["services"][f"saas-node-org{n}"]
        service["image"] = saas_image
        service["environment"]["COSTA_KNOWLEDGE_DEPLOYMENT"] = (
            f"/usr/src/app/plack-deployment/{tenant}/knowledge-deployment.json"
        )
        service["volumes"] += [
            f"{bundle}:/usr/src/app/plack-bundle:ro",
            f"{output}:/usr/src/app/plack-deployment:ro",
            f"{index}:/usr/src/app/plack-index/affected.sqlite:ro",
        ]
        profile = json.loads((previous_services / tenant / "shared-mcp.json").read_bytes())
        bridge = output.parent / "build/pipeline"
        profile["connection"]["args"] = [str(bridge / "build/index.js")]
        profile["connection"]["cwd"] = str(bridge)
        write(output / tenant / "shared-mcp.json", profile)
    write(output / "compose.saas.json", compose)
    (output / "services.env").write_bytes((previous_services / "services.env").read_bytes())
    write(
        output / "source-files.json",
        [
            dict(file_name=name, source=str(source), mounted=target)
            for name, source, target, _ in files
        ],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("bundle", "previous-services", "output", "index"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--saas-image", required=True)
    args = parser.parse_args()
    compile_config(args.bundle, args.previous_services, args.output, args.index, args.saas_image)
