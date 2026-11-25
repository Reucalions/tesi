"""Version the Plack bundle with reviewed taxonomy metadata, preserving observations."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from thesis_agents.canonical.contracts import CandidateBinding
from thesis_agents.mcp.client import digest
from thesis_agents.mcp.taxonomy_contracts import REVIEWED, TaxonomyAnnotations


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def annotations(action):
    if action not in ("upgrade", "configure_sid_generator"):
        raise ValueError("Only the two reviewed Plack actions are mapped")
    name = "SoftwareUpdate" if action == "upgrade" else "ApplicationConfigurationHardening"
    vocabulary = REVIEWED["d3fend"]
    attack = REVIEWED["attack"]
    return TaxonomyAnnotations.model_validate(
        {
            "contract": "taxonomy-annotations-v1",
            "cve_id": REVIEWED["case"]["cve_id"],
            "effect": "annotation-only",
            "case_source": {key: REVIEWED["case"][key] for key in ("source_url", "source_sha256")},
            "d3fend": {
                **vocabulary["techniques"][name],
                **{key: vocabulary[key] for key in ("release", "source_url", "source_sha256")},
                "mapping_method": "operator-reviewed",
                "rationale": (
                    "The advisory recommends replacing the vulnerable Session distribution "
                    "with a fixed release."
                    if action == "upgrade"
                    else "The advisory permits overriding sid_generator "
                    "with a system-entropy function; "
                    "this changes application configuration to address predictable identifiers. "
                    "The mapping is an analyst classification, "
                    "not a MITRE endorsement of this implementation."
                ),
            },
            "attack_hypotheses": [
                {
                    **attack["techniques"]["T1606.001"],
                    "technique_id": "T1606.001",
                    "catalog_release": attack["catalog_release"],
                    "relation": "contextual-hypothesis",
                    "observed": False,
                    "rationale": (
                        "The advisory describes predictable session IDs "
                        "that could permit unauthorized access. "
                        "An adversary constructing a cookie containing a guessed ID "
                        "is a contextual hypothesis "
                        "related to forged web cookies. No cookie forgery, guessing, "
                        "account takeover or attack "
                        "was exercised or observed in the recorded workload; "
                        "no official CVE-to-ATT&CK link is asserted."
                    ),
                }
            ],
        }
    )


def prepare(bundle, sources, output):
    bundle, sources, output = (p.resolve() for p in (bundle, sources, output))
    manifest = json.loads((bundle / "manifest.json").read_bytes())
    if manifest["contract"] != "plack-context-bindings-v2":
        raise ValueError("Expected the source-rebound Plack bundle")
    for name, expected in manifest["files"].items():
        path = (bundle / name).resolve()
        if not path.is_relative_to(bundle) or sha(path) != expected:
            raise ValueError("Parent bundle path or digest changed")
    source_manifest = json.loads((sources / "manifest.json").read_bytes())
    expected_sources = {
        "d3fend.ttl": REVIEWED["d3fend"],
        "attack-T1606.001.html": REVIEWED["attack"]["techniques"]["T1606.001"],
        "plack-advisory.html": REVIEWED["case"],
    }
    for name, identity in expected_sources.items():
        if sha(sources / name) != identity["source_sha256"] or (
            source_manifest[name]["source_url"] != identity["source_url"]
            or source_manifest[name]["sha256"] != identity["source_sha256"]
        ):
            raise ValueError("Official taxonomy source differs from reviewed bytes")
    for name, identity in source_manifest.items():
        path = (sources / name).resolve()
        if not path.is_relative_to(sources) or sha(path) != identity["sha256"]:
            raise ValueError("Official source manifest path or digest changed")
    # Source and destination must be independent, to keep historical evidence immutable.
    if output.is_relative_to(bundle) or bundle.is_relative_to(output):
        raise ValueError("Output must be independent of the parent bundle")
    catalog = json.loads((bundle / "candidate-catalog.json").read_bytes())
    rows = json.loads((bundle / "bindings.json").read_bytes())
    if {r["id"]: r["action"] for r in catalog["candidates"]} != {
        "S_PLACK_UPGRADE": "upgrade",
        "S_PLACK_SECURE_SID": "configure_sid_generator",
    } or {r["strategy_id"] for r in rows} != {r["id"] for r in catalog["candidates"]}:
        raise ValueError("The reviewed case requires exactly the two bound Plack remedies")
    for row in catalog["candidates"]:
        if row["addressed_vulnerabilities"] != [REVIEWED["case"]["cve_id"]]:
            raise ValueError("Candidate belongs to a different CVE")
        row["taxonomy_annotations"] = annotations(row["action"]).model_dump(mode="json")
    bindings = []
    for row in rows:
        candidate = next(c for c in catalog["candidates"] if c["id"] == row["strategy_id"])
        binding = CandidateBinding.model_validate(
            {
                **{key: row[key] for key in ("cve_id", "strategy_id", "ontology_individual")},
                "description": candidate["description"],
                "taxonomy_annotations": candidate["taxonomy_annotations"],
            }
        )
        bindings.append(binding.model_dump(mode="json", exclude_none=True))
    shutil.copytree(bundle, output)
    taxonomy_dir = output / "sources/taxonomy"
    taxonomy_dir.mkdir()
    for name in (*source_manifest, "manifest.json"):
        shutil.copyfile(sources / name, taxonomy_dir / name)
    write(output / "candidate-catalog.json", catalog)
    write(output / "canonical-bindings.json", bindings)
    write(output / "taxonomy-reference.json", REVIEWED)
    knowledge = json.loads((bundle / "shared-knowledge.json").read_bytes())
    material = {
        **knowledge["material"],
        "parent_snapshot_digest": knowledge["snapshot_digest"],
        "catalog_sha256": sha(output / "candidate-catalog.json"),
        "canonical_bindings_sha256": sha(output / "canonical-bindings.json"),
        "taxonomy_reference_sha256": sha(output / "taxonomy-reference.json"),
    }
    snapshot_digest = "sha256:" + digest(material)
    snapshot_id = "urn:costa:plack:snapshot:v2:" + digest(material)[:16]
    write(
        output / "shared-knowledge.json",
        {
            "snapshot_id": snapshot_id,
            "snapshot_digest": snapshot_digest,
            "material": material,
            "published": False,
        },
    )
    for tenant in manifest["tenants"]:
        path = output / tenant / "ranking-profile.json"
        profile = json.loads(path.read_bytes())
        profile.update(knowledge_snapshot_id=snapshot_id, knowledge_snapshot_digest=snapshot_digest)
        write(path, profile)
    manifest.update(
        contract="plack-context-bindings-v3",
        shared_snapshot_id=snapshot_id,
        parent_manifest_sha256=sha(bundle / "manifest.json"),
        taxonomy_schema_version=1,
    )
    manifest["files"] = {
        p.relative_to(output).as_posix(): sha(p)
        for p in sorted(output.rglob("*"))
        if p.is_file() and p != output / "manifest.json"
    }
    write(output / "manifest.json", manifest)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bundle", "sources", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    print(prepare(args.bundle, args.sources, args.output))
