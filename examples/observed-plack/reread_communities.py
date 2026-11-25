"""Independent MCP readbacks of completed CAMEL runs; repeated publication is idempotent."""

import argparse
import json
from pathlib import Path

from run_native import load_environment

from thesis_agents.execution_profiles import RealExecutionProfile
from thesis_agents.mcp.client import MCPToolError
from thesis_agents.mcp.knowledge_client import KnowledgeDeploymentClient
from thesis_agents.mcp.shared_client import SharedServicesClient
from thesis_agents.strategic.finalization_session import NativeStrategicFinalization
from thesis_agents.strategic.validation_session import load_ranking_checkpoint


def reread(tenant_a, tenant_b, profiles, output):
    output.mkdir(exist_ok=False)
    load_environment(profiles)
    events = []
    results = {}
    originals = {}
    try:
        for tenant, root in [("tenant-a", tenant_a), ("tenant-b", tenant_b)]:
            run = root / "artifacts"
            profile = RealExecutionProfile.load(run / "real-profile.json")
            finalization = NativeStrategicFinalization.model_validate_json(
                (run / "finalization/native_strategic_finalization.json").read_bytes()
            )
            ranking, _, _ = load_ranking_checkpoint(run / "strategic")
            with SharedServicesClient(
                profile.shared,
                finalization=True,
                audit=events.append,
                stderr_path=output / (tenant + "-shared.stderr.log"),
            ) as client:
                for row in ranking.results:
                    assert client.get_decision(row.ranking.decision_id) == row.decision_readback
                    assert client.get_provenance(row.ranking.decision_id) == row.provenance_readback
                for row in finalization.results:
                    assert (
                        client.get_finalization(
                            row.record.document.ranking_decision_id, row.record.finalization_id
                        )
                        == row
                    )
                    assert client.finalize_recommendation(row.record.document_json) == row
                    originals[tenant] = row
            with KnowledgeDeploymentClient(
                profile.shared,
                audit=events.append,
                stderr_path=output / (tenant + "-knowledge.stderr.log"),
            ) as client:

                def verify(value, expected=profile.ranking):
                    assert value["snapshotId"] == expected.knowledge_snapshot_id
                    assert value["manifestDigest"] == expected.knowledge_snapshot_digest
                    return value

                snapshot = client.call("get_active_snapshot", {}, verify)
            results[tenant] = dict(
                independent_ranking_readback=True,
                independent_finalization_readback=True,
                idempotent_original_commit=True,
                snapshot_id=snapshot["snapshotId"],
                commit=originals[tenant].commit.model_dump(),
            )
        profile_b = RealExecutionProfile.load(tenant_b / "artifacts/real-profile.json")
        try:
            with SharedServicesClient(
                profile_b.shared,
                finalization=True,
                audit=events.append,
                stderr_path=output / "cross-tenant.stderr.log",
            ) as client:
                client.finalize_recommendation(originals["tenant-a"].record.document_json)
            raise AssertionError("Foreign-tenant finalization was accepted")
        except MCPToolError as error:
            assert error.code == "ACCESS_DENIED"
            results["cross_tenant_finalization"] = "ACCESS_DENIED"
        (output / "verification.json").write_text(
            json.dumps(dict(status="passed", results=results), indent=2) + "\n"
        )
    finally:
        (output / "mcp-audit.json").write_text(json.dumps(events, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("tenant-a", "tenant-b", "profiles", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    reread(**vars(parser.parse_args()))
