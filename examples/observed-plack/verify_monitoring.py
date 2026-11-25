"""Verify actual Prometheus collection, Grafana provisioning and datasource queries."""

import argparse
import json
import time
from pathlib import Path

import httpx


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def verify(output):
    output.mkdir(exist_ok=False)
    with httpx.Client(trust_env=False, timeout=20) as client:
        prometheus = "http://127.0.0.1:39090"
        grafana = "http://127.0.0.1:33000"
        targets = client.get(prometheus + "/api/v1/targets").raise_for_status().json()
        save(output / "prometheus-targets.json", targets)
        active = targets["data"]["activeTargets"]
        assert len(active) == 6 and all(row["health"] == "up" for row in active)
        health = client.get(grafana + "/api/health").raise_for_status().json()
        save(output / "grafana-health.json", health)
        board = client.get(grafana + "/api/dashboards/uid/plack-runs-v1").raise_for_status().json()
        save(output / "grafana-dashboard.json", board)
        assert len(board["dashboard"]["panels"]) == 18
        source = (
            client.get(grafana + "/api/datasources/uid/plack-prometheus/health")
            .raise_for_status()
            .json()
        )
        save(output / "grafana-datasource-health.json", source)
        assert source["status"] == "OK"
        queries = {
            "historical_runs": 'count(plack_run_info{scope="historical_integration"})',
            "completed_deterministic": (
                'count(plack_run_info{scope="metrics_smoke",'
                'mode="deterministic",status="completed"})'
            ),
            "completed_camel": (
                'count(plack_run_info{scope="metrics_smoke",mode="camel",status="completed"})'
            ),
            "failed_attempts": 'count(plack_run_info{scope="metrics_smoke",status="failed"})',
            "observed_tool_errors": 'sum(plack_run_tool_errors{scope="metrics_smoke"})',
            "historical_memory_series": (
                'count(plack_run_sampled_peak_tree_rss_bytes{scope="historical_integration"})'
            ),
            "historical_phase_series": (
                'count(plack_phase_duration_seconds{scope="historical_integration"})'
            ),
            "peer_heights": 'ledger_blockchain_height{job="fabric_peers",channel="consortium"}',
        }
        values = {}
        for key, query in queries.items():
            response = (
                client.get(prometheus + "/api/v1/query", params={"query": query})
                .raise_for_status()
                .json()
            )
            save(output / (key + ".json"), response)
            assert response["status"] == "success"
            values[key] = response["data"]["result"]

        def scalar(key):
            result = values[key]
            return float(result[0]["value"][1]) if result else 0

        assert scalar("historical_runs") == 4
        assert scalar("completed_deterministic") >= 1 and scalar("completed_camel") >= 1
        assert scalar("failed_attempts") >= 1 and scalar("observed_tool_errors") >= 1
        assert scalar("historical_memory_series") == scalar("historical_phase_series") == 0
        heights = [float(row["value"][1]) for row in values["peer_heights"]]
        assert len(heights) == 4 and len(set(heights)) == 1
        payload = dict(
            from_=str(int((time.time() - 3600) * 1000)),
            to=str(int(time.time() * 1000)),
            queries=[
                dict(
                    refId="A",
                    datasource=dict(type="prometheus", uid="plack-prometheus"),
                    expr='plack_run_duration_seconds{scope="metrics_smoke"}',
                    instant=True,
                    range=False,
                    format="table",
                    intervalMs=15000,
                    maxDataPoints=1000,
                )
            ],
        )
        payload["from"] = payload.pop("from_")
        frames = client.post(grafana + "/api/ds/query", json=payload).raise_for_status().json()
        save(output / "grafana-panel-query.json", frames)
        assert frames["results"]["A"]["status"] == 200 and frames["results"]["A"]["frames"]
        build = client.get(prometheus + "/api/v1/status/buildinfo").raise_for_status().json()
        save(output / "prometheus-build.json", build)
        result = dict(
            status="passed",
            up_scrape_targets=6,
            grafana_version=health["version"],
            prometheus_version=build["data"]["version"],
            dashboard_panels=18,
            completed_deterministic=int(scalar("completed_deterministic")),
            completed_camel=int(scalar("completed_camel")),
            failed_attempts_retained=int(scalar("failed_attempts")),
            historical_missing_values_preserved=True,
            grafana_datasource_query_verified=True,
            peer_height=heights[0],
            comparison_scope="metrics_smoke_not_comparative_replication",
        )
        save(output / "verification.json", result)
        print(json.dumps(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    verify(**vars(parser.parse_args()))
