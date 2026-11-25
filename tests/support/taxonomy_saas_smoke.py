"""Real MCP/HTTP transport and SaaS code; Fabric and authentication are simulated."""

import argparse
import copy
import json
import os
import subprocess
import time
from pathlib import Path

import httpx

from thesis_agents.mcp.client import digest
from thesis_agents.mcp.shared_client import SharedMCPProfile, SharedServicesClient
from thesis_agents.mcp.shared_contracts import RankRemediationsRequest


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def smoke(node, backend, bridge, bundle, output):
    output.mkdir(exist_ok=False)
    bindings = json.loads((bundle / "canonical-bindings.json").read_bytes())
    names = sorted(row["ontology_individual"] for row in bindings)
    cve = "CVE-2025-40923"
    graph = {
        "nodes": [{"id": cve, "type": "vulnerability"}]
        + [{"id": name, "type": "strategy"} for name in names],
        "edges": [{"from": cve, "to": name} for name in names]
        + [{"from": a, "to": b} for a, b in zip(names, names[1:] + names[:1], strict=True)],
    }
    request = RankRemediationsRequest(
        cve_id=cve,
        candidates=[
            {
                "id": row["ontology_individual"],
                "name": row["ontology_individual"],
                "description": row["description"],
                "taxonomy_annotations": row["taxonomy_annotations"],
                "d3fend_technique": row["taxonomy_annotations"]["d3fend"]["technique_uri"],
            }
            for row in sorted(bindings, key=lambda row: row["ontology_individual"])
        ],
        graph=graph,
    )
    plain = request.model_dump(exclude_none=True)
    for candidate in plain["candidates"]:
        candidate.pop("taxonomy_annotations")
        candidate.pop("d3fend_technique")
    plain = RankRemediationsRequest.model_validate(plain)
    fixture = output / "saas_fixture.cjs"
    # This change applies only to a new copy of the explicit Fabric test double.
    fixture.write_text(
        Path(__file__)
        .with_name("saas_fixture.cjs")
        .read_text()
        .replace('mspId: "Org1MSP"', "mspId: config.MSP_ID")
    )
    report = {"scope": "transport-fixture-fabric-and-authentication-simulated", "tenants": {}}
    for index in (1, 2):
        target = output / f"tenant-{index}"
        target.mkdir()
        msp = f"Org{index}MSP"
        env = os.environ | {
            "SAAS_TEST_BACKEND": str(backend),
            "SAAS_TEST_STATE": str(target),
            "ARGUMENTATION_CHAINCODE": "argumentation",
            "SEMANTIC_CHAINCODE": "user-registry",
            "CHANNEL_NAME": "consortium",
            "MSP_ID": msp,
        }
        with (target / "backend.log").open("x") as log:
            process = subprocess.Popen(
                [str(node), str(fixture)], cwd=backend, env=env, stdout=log, stderr=log
            )
            try:
                for _ in range(200):
                    if (target / "ready.json").exists():
                        break
                    if process.poll() is not None:
                        raise RuntimeError("SaaS transport fixture failed")
                    time.sleep(0.05)
                else:
                    raise TimeoutError("SaaS transport fixture did not start")
                os.environ["TAXONOMY_SMOKE_URL"] = json.loads((target / "ready.json").read_bytes())[
                    "url"
                ]
                os.environ["TAXONOMY_SMOKE_OPERATIONAL"] = "2"
                os.environ["TAXONOMY_SMOKE_SCHEMA"] = "1"
                profile = SharedMCPProfile.model_validate(
                    {
                        "operational_schema_version": 2,
                        "taxonomy_schema_version": 1,
                        "connection": {
                            "command": str(node),
                            "args": [str(bridge / "build/index.js")],
                            "cwd": str(bridge),
                            "expected_kind": "real",
                            "timeout_seconds": 30,
                            "env_from": {
                                "FABLO_REST_URL": "TAXONOMY_SMOKE_URL",
                                "FABLO_OPERATIONAL_SCHEMA_VERSION": "TAXONOMY_SMOKE_OPERATIONAL",
                                "FABLO_TAXONOMY_SCHEMA_VERSION": "TAXONOMY_SMOKE_SCHEMA",
                            },
                        },
                    }
                )
                events = []
                with SharedServicesClient(
                    profile, audit=events.append, stderr_path=target / "bridge.log"
                ) as client:
                    baseline = client.rank_remediations(plain)
                    annotated = client.rank_remediations(request)
                    assert annotated.tenant_id == baseline.tenant_id == msp
                    assert [(r.id, r.rank, r.score) for r in baseline.ranked_strategies] == [
                        (r.id, r.rank, r.score) for r in annotated.ranked_strategies
                    ]
                    assert annotated.slsa_assurance.input_digest == "sha256:" + digest(
                        request.rest_payload()
                    )
                    decision = client.get_decision(annotated.decision_id)
                    provenance = client.get_provenance(annotated.decision_id)
                    assert decision.ranked_strategies == annotated.ranked_strategies
                    for name, value in (
                        ("ranking", annotated),
                        ("decision", decision),
                        ("provenance", provenance),
                        ("plain", baseline),
                    ):
                        write(target / f"{name}.json", value.model_dump(mode="json", by_alias=True))
                # Direct HTTP bypasses client validation to test the SaaS boundary itself.
                invalid = copy.deepcopy(request.rest_payload())
                invalid["candidates"][0]["taxonomyAnnotations"]["attack_hypotheses"][0][
                    "observed"
                ] = True
                response = httpx.post(
                    os.environ["TAXONOMY_SMOKE_URL"] + "/api/v1/remediations/rank",
                    json=invalid,
                    timeout=15,
                    trust_env=False,
                )
                assert response.status_code == 400, response.text
                write(target / "invalid-rejection.json", response.json())
                write(target / "mcp-audit.json", events)
                report["tenants"][msp] = {
                    "status": "passed",
                    "annotations_read_back": True,
                    "simulated_scores_unchanged": True,
                    "invalid_annotation_http_status": 400,
                }
            finally:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=10)
        calls = json.loads((target / "fabric-calls.json").read_bytes())
        stores = [json.loads(c["args"][1]) for c in calls if c["method"] == "StoreGraph"]
        assert stores == [graph, graph]  # Invalid metadata caused no third Fabric write.
    write(output / "verification.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("node", "backend", "bridge", "bundle", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(smoke(**{k: p.resolve() for k, p in vars(args).items()}), indent=2))
