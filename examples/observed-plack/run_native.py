"""Operator-driven native preflight. MCP domain tools only; no mitigation execution."""

import argparse
import json
import os
from pathlib import Path

from thesis_agents.canonical.preparation import bytes_digest
from thesis_agents.canonical.session import load_prepared_checkpoint
from thesis_agents.mcp.knowledge_client import KnowledgeDeploymentClient
from thesis_agents.mcp.shared_client import SharedMCPProfile, SharedServicesClient
from thesis_agents.mcp.shared_contracts import verify_taxonomy_provenance
from thesis_agents.strategic.contracts import NativeRankingSettings
from thesis_agents.strategic.finalization_session import NativeFinalizationSession
from thesis_agents.strategic.selection_session import NativeSelectionSession
from thesis_agents.strategic.session import NativeStrategicSession
from thesis_agents.strategic.validation_contracts import ValidationProfile
from thesis_agents.strategic.validation_session import (
    NativeValidationSession,
    load_ranking_checkpoint,
)


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def finish(session):
    session.get_context()
    while operation := session.next_operation():
        arguments = dict(operation)
        getattr(session, arguments.pop("tool"))(**arguments)
    return session.assert_complete()


def load_environment(services):
    for line in (services / "services.env").read_text().splitlines():
        if line and not line.startswith("#"):
            key, value = line.split("=", 1)
            os.environ[key] = value


def deploy_knowledge(services, tenant, output, *, read_only=False):
    profile = SharedMCPProfile.load(services / tenant / "shared-mcp.json")
    deployment = json.loads((services / tenant / "knowledge-deployment.json").read_bytes())
    expected = deployment["snapshot"]
    events, result = (
        [],
        {"tenant": tenant, "operator_preflight": True, "inference": "not_performed"},
    )
    output.mkdir(exist_ok=False)
    sources = {
        row["mounted"]: Path(row["source"])
        for row in json.loads((services / "source-files.json").read_bytes())
    }
    bundle = sources["/usr/src/app/plack-bundle/ranking-ontology.owl"].parent

    def same_record(record):
        if record != expected:
            raise ValueError("Snapshot readback differs from verified deployment")
        return record

    try:
        with KnowledgeDeploymentClient(
            profile, audit=events.append, stderr_path=output / "bridge.stderr.log"
        ) as client:
            result["before"] = client.call("get_active_snapshot", {}, lambda x: x)
            result["ontologies"] = []
            for item in deployment["ontologies"]:
                source = bundle / item["file_path"].removeprefix("/usr/src/app/plack-bundle/")
                content = source.read_text()
                publication = (
                    None
                    if read_only
                    else client.publish_ontology(item["key"], content, item["role"])
                )
                readback = client.read_ontology(item["key"], content, item["role"])
                row = {"readback": readback.model_dump()}
                if publication is not None:
                    row["publication"] = publication.model_dump(exclude_none=True)
                result["ontologies"].append(row)
            if not read_only:
                register = dict(
                    snapshot_id=expected["snapshotId"],
                    version=expected["version"],
                    builder=expected["builder"],
                    manifest_digest=expected["manifestDigest"],
                    files=[
                        dict(
                            file_name=f["fileName"],
                            file_size_bytes=f["fileSizeBytes"],
                            sha256=f["sha256"],
                            role=f["role"],
                        )
                        for f in expected["files"]
                    ],
                )
                result["registered"] = client.call("register_snapshot", register, same_record)

                def activation(payload):
                    if payload != {"success": True, "activeSnapshotId": expected["snapshotId"]}:
                        raise ValueError("Activation mismatch")
                    return payload

                result["activation"] = client.call(
                    "activate_snapshot", {"snapshot_id": expected["snapshotId"]}, activation
                )
            result["readback"] = client.call(
                "get_snapshot_by_id", {"snapshot_id": expected["snapshotId"]}, same_record
            )
            result["active"] = client.call("get_active_snapshot", {}, same_record)

            def verification(payload):
                if (
                    payload.get("contract") != "knowledge-deployment-verification-v1"
                    or payload.get("tenant_msp") != deployment["tenant_msp"]
                    or payload.get("snapshot_id") != expected["snapshotId"]
                    or payload.get("manifest_digest") != expected["manifestDigest"]
                    or payload.get("local_files_verified") is not True
                    or payload.get("ledger_ontologies_verified") is not True
                    or payload.get("native_runtime_attestation")
                    != "operator_container_readback_separate"
                ):
                    raise ValueError("Deployment verification mismatch")
                metadata = [
                    dict(
                        contract="ontology-readback-v1",
                        ontology_key=x["key"],
                        sha256=x["sha256"],
                        role=x["role"],
                        size_bytes=len(
                            (
                                bundle / x["file_path"].removeprefix("/usr/src/app/plack-bundle/")
                            ).read_bytes()
                        ),
                    )
                    for x in deployment["ontologies"]
                ]
                if payload.get("ontologies") != metadata:
                    raise ValueError("Deployment ontology set mismatch")
                return payload

            result["verification"] = client.call("verify_knowledge_deployment", {}, verification)
        write(output / "knowledge.json", result)
    finally:
        write(output / "mcp-audit.json", events)
    return result


def run(services, bundle, tenant, root):
    profile = SharedMCPProfile.load(services / tenant / "shared-mcp.json")
    prepared = root / "preparation"
    preparation, _ = load_prepared_checkpoint(prepared)
    events = []
    try:
        with SharedServicesClient(
            profile,
            finalization=True,
            audit=events.append,
            stderr_path=root / "decision-bridge.stderr.log",
        ) as client:
            native = NativeStrategicSession(
                prepared,
                root / "ranking",
                NativeRankingSettings.model_validate_json(
                    (bundle / tenant / "ranking-profile.json").read_bytes()
                ),
                client,
            )
            ranking = finish(native)
            scope = json.loads((bundle / tenant / "validation-scope.json").read_bytes())
            scope.update(
                run_id=preparation.run_id,
                asset_id=preparation.asset_id,
                ranking_sha256=bytes_digest(
                    (native.output_dir / "native_strategic_ranking.json").read_bytes()
                ),
            )
            validation = NativeValidationSession(
                native.output_dir,
                root / "validation",
                ValidationProfile.model_validate(scope),
                client,
            )
            finish(validation)
            selection = NativeSelectionSession(validation.output_dir, root / "selection")
            recommendation = finish(selection)
            finalization = NativeFinalizationSession(
                selection.output_dir, root / "finalization", client
            )
            finalized = finish(finalization)
            for response in finalized.results:
                verify_taxonomy_provenance(
                    [c.ranking for c in response.record.document.recommendation.candidates],
                    response.record.provenance,
                )
            # Separate readbacks are already mandatory in NativeFinalizationSession.
            result = dict(
                tenant=tenant,
                operator_preflight=True,
                inference="not_performed",
                ranking=ranking.model_dump(mode="json"),
                recommendation=recommendation.model_dump(mode="json"),
                finalization=finalized.model_dump(mode="json"),
            )
            write(root / "native-result.json", result)
            print(
                json.dumps(
                    {
                        "tenant": tenant,
                        "outcomes": [
                            {
                                "outcome": row.outcome,
                                "selected_strategy_id": row.selected_strategy_id,
                            }
                            for row in recommendation.results
                        ],
                    }
                )
            )
    finally:
        write(root / "decision-mcp-audit.json", events)


def resume_finalization(services, tenant, root):
    """Explicit resumption after a deployment correction; original selection is immutable."""
    profile = SharedMCPProfile.load(services / tenant / "shared-mcp.json")
    ranking, _, _ = load_ranking_checkpoint(root / "ranking")
    events = []
    try:
        with SharedServicesClient(
            profile,
            finalization=True,
            audit=events.append,
            stderr_path=root / "resume-bridge.stderr.log",
        ) as client:
            for row in ranking.results:
                if client.get_decision(row.ranking.decision_id) != row.decision_readback:
                    raise ValueError("Original ranking changed before explicit resumption")
                if client.get_provenance(row.ranking.decision_id) != row.provenance_readback:
                    raise ValueError("Original provenance changed before explicit resumption")
            finalization = NativeFinalizationSession(
                root / "selection", root / "finalization-completed", client
            )
            result = finish(finalization)
            for response in result.results:
                verify_taxonomy_provenance(
                    [c.ranking for c in response.record.document.recommendation.candidates],
                    response.record.provenance,
                )
            write(
                root / "native-result.json",
                dict(
                    tenant=tenant,
                    operator_preflight=True,
                    inference="not_performed",
                    ranking=ranking.model_dump(mode="json"),
                    recommendation=finalization.recommendation.model_dump(mode="json"),
                    finalization=result.model_dump(mode="json"),
                ),
            )
    finally:
        write(root / "resume-mcp-audit.json", events)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--services", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--tenant", choices=["tenant-a", "tenant-b"], required=True)
    parser.add_argument("--mode", choices=["deploy", "verify", "run", "finalize"], required=True)
    args = parser.parse_args()
    load_environment(args.services)
    if args.mode == "run":
        run(args.services, args.bundle, args.tenant, args.root)
    elif args.mode == "finalize":
        resume_finalization(args.services, args.tenant, args.root)
    else:
        deploy_knowledge(args.services, args.tenant, args.root, read_only=args.mode == "verify")
