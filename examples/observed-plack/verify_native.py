"""Read-only/idempotent verification of saved native runs and denied cross-tenant inputs."""

import argparse
import json
from pathlib import Path

from run_native import load_environment

from thesis_agents.mcp.client import MCPToolError
from thesis_agents.mcp.knowledge_client import KnowledgeDeploymentClient
from thesis_agents.mcp.shared_client import SharedMCPProfile, SharedServicesClient
from thesis_agents.mcp.shared_contracts import verify_taxonomy_provenance
from thesis_agents.strategic.finalization_session import NativeStrategicFinalization
from thesis_agents.strategic.validation_session import load_ranking_checkpoint


def verify(services, root, output):
    output.mkdir(exist_ok=False)
    events, report, originals = [], {}, {}
    try:
        for tenant in ("tenant-a", "tenant-b"):
            path = root / tenant
            final_dir = path / (
                "finalization-completed" if tenant == "tenant-a" else "finalization"
            )
            finalization = NativeStrategicFinalization.model_validate_json(
                (final_dir / "native_strategic_finalization.json").read_bytes()
            )
            ranking, _, _ = load_ranking_checkpoint(path / "ranking")
            profile = SharedMCPProfile.load(services / tenant / "shared-mcp.json")
            with SharedServicesClient(
                profile,
                finalization=True,
                audit=events.append,
                stderr_path=output / (tenant + "-decision.stderr.log"),
            ) as client:
                for original in finalization.results:
                    doc = original.record.document
                    native = next(
                        r for r in ranking.results if r.cve_id == doc.recommendation.cve_id
                    )
                    assert client.get_decision(doc.ranking_decision_id) == native.decision_readback
                    assert (
                        client.get_provenance(doc.ranking_decision_id) == native.provenance_readback
                    )
                    assert (
                        client.get_finalization(
                            doc.ranking_decision_id, original.record.finalization_id
                        )
                        == original
                    )
                    assert client.finalize_recommendation(original.record.document_json) == original
                    verify_taxonomy_provenance(
                        [c.ranking for c in doc.recommendation.candidates],
                        original.record.provenance,
                    )
                    originals[tenant] = original
            report[tenant] = dict(
                ranking_readback=True,
                finalization_readback=True,
                idempotent_same_original_commit=True,
                taxonomy_preserved=True,
            )
        denied = [
            ("tenant-b", "foreign-finalization", "ACCESS_DENIED"),
            ("tenant-a", "foreign-ontology", "ACCESS_DENIED"),
            ("tenant-b", "foreign-ontology", "ACCESS_DENIED"),
            ("tenant-a", "altered-ontology", "INVALID_REQUEST"),
            ("tenant-a", "invented-snapshot", "INVALID_REQUEST"),
        ]
        report["guards"] = []
        for index, (tenant, case, expected) in enumerate(denied):
            profile = SharedMCPProfile.load(services / tenant / "shared-mcp.json")
            cls = (
                SharedServicesClient
                if case == "foreign-finalization"
                else KnowledgeDeploymentClient
            )
            extra = dict(finalization=True) if cls is SharedServicesClient else {}
            try:
                with cls(
                    profile,
                    audit=events.append,
                    stderr_path=output / f"guard-{index}.stderr.log",
                    **extra,
                ) as client:
                    if case == "foreign-finalization":
                        client.finalize_recommendation(originals["tenant-a"].record.document_json)
                    else:
                        config = json.loads(
                            (services / tenant / "knowledge-deployment.json").read_bytes()
                        )
                        if case == "foreign-ontology":
                            other = "tenant-b" if tenant == "tenant-a" else "tenant-a"
                            key = json.loads(
                                (services / other / "knowledge-deployment.json").read_bytes()
                            )["ontologies"][1]["key"]
                            client.call("read_ontology", {"ontology_key": key}, lambda value: value)
                        elif case == "altered-ontology":
                            item = config["ontologies"][0]
                            client.publish_ontology(
                                item["key"], "Ontology(<urn:altered>)", item["role"]
                            )
                        else:
                            record = config["snapshot"]
                            client.call(
                                "register_snapshot",
                                dict(
                                    snapshot_id="urn:invented:snapshot",
                                    version=record["version"],
                                    builder=record["builder"],
                                    manifest_digest=record["manifestDigest"],
                                    files=[],
                                ),
                                lambda value: value,
                            )
                raise AssertionError("The guard accepted an unauthorized input")
            except MCPToolError as error:
                assert error.code == expected
                report["guards"].append(dict(tenant=tenant, case=case, rejected_with=error.code))
        (output / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
    finally:
        (output / "mcp-audit.json").write_text(json.dumps(events, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("services", "root", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    load_environment(args.services)
    verify(args.services, args.root, args.output)
