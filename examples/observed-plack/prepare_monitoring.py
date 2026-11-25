"""Prepare a separate pinned-image monitoring stack; no Docker or Fabric mutation."""

import argparse
import json
import re
import secrets
import shutil
from pathlib import Path


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        stream.write(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def dashboard():
    source = {"type": "prometheus", "uid": "plack-prometheus"}
    selected = 'tenant=~"$tenant",mode=~"$mode",run_id=~"$run",scope=~"$scope"'
    panels = [
        dict(
            id=1,
            type="text",
            title="Perimetro delle misure",
            gridPos=dict(x=0, y=0, w=24, h=3),
            options=dict(
                mode="markdown",
                content=(
                    "Misure dei run etichettate per tenant, modalità e ambito. "
                    "Le prove **metrics_smoke** verificano la raccolta; le repliche comparative "
                    "saranno raccolte separatamente. Dati mancanti = nessuna misura, non zero. "
                    "RSS campionata: launcher e figli, esclusi Ollama e servizi esterni. "
                    "Le metriche Fabric riguardano il traffico condiviso dei peer."
                ),
            ),
        )
    ]

    def panel(title, expression, kind, unit, x, y, w=12, h=7, legend=None):
        identifier = len(panels) + 1
        panels.append(
            dict(
                id=identifier,
                title=title,
                type=kind,
                gridPos=dict(x=x, y=y, w=w, h=h),
                datasource=source,
                targets=[
                    dict(
                        refId="A",
                        expr=expression,
                        instant=kind != "timeseries",
                        format="table" if kind == "table" else "time_series",
                        legendFormat=legend or "{{tenant}} · {{mode}} · {{run_id}}",
                    )
                ],
                fieldConfig=dict(
                    defaults=dict(unit=unit, color=dict(mode="palette-classic")), overrides=[]
                ),
                options=dict(
                    orientation="horizontal",
                    displayMode="basic",
                    reduceOptions=dict(calcs=["lastNotNull"], fields="", values=False),
                    showHeader=True,
                ),
            )
        )
        if kind == "table":
            hidden = dict.fromkeys(
                ["Time", "__name__", "instance", "job", "scope", "measurement_kind"], True
            )
            if "plack_run_info{" in expression:
                hidden["Value"] = True
            panels[-1]["transformations"] = [
                dict(
                    id="organize",
                    options=dict(
                        excludeByName=hidden,
                        indexByName={
                            name: index
                            for index, name in enumerate(
                                [
                                    "phase",
                                    "metric",
                                    "tool",
                                    "tenant",
                                    "mode",
                                    "Value",
                                    "status",
                                    "selected_strategy",
                                    "run_id",
                                ]
                            )
                        },
                        renameByName={"Value": "Misura"},
                    ),
                )
            ]

    panel(
        "Run disponibili: esito e strategia individuale",
        "plack_run_info{" + selected + "}",
        "table",
        "short",
        0,
        3,
        w=24,
        h=7,
    )
    panel(
        "Durata del workflow per run",
        "plack_run_duration_seconds{" + selected + "}",
        "bargauge",
        "s",
        0,
        10,
    )
    panel(
        "Picco RSS campionato del processo e figli",
        "plack_run_sampled_peak_tree_rss_bytes{" + selected + "}",
        "bargauge",
        "bytes",
        12,
        10,
    )
    panel(
        "Durata delle fasi, inclusi tutti i tentativi",
        "plack_phase_duration_seconds{" + selected + "}",
        "table",
        "s",
        0,
        17,
    )
    panel(
        "Copertura: 1 misurato, 0 non disponibile",
        "plack_measurement_available{" + selected + "}",
        "table",
        "short",
        12,
        17,
    )
    panel(
        "Chiamate ai tool di agente/controllore",
        "plack_run_tool_calls{" + selected + "}",
        "bargauge",
        "short",
        0,
        24,
        w=8,
    )
    panel(
        "Errori ai tool", "plack_run_tool_errors{" + selected + "}", "bargauge", "short", 8, 24, w=8
    )
    panel(
        "Retry dei task/fasi",
        "plack_run_phase_retries{" + selected + "}",
        "bargauge",
        "short",
        16,
        24,
        w=8,
    )
    panel(
        "Richieste logiche al modello",
        "plack_run_llm_calls{" + selected + "}",
        "bargauge",
        "short",
        0,
        31,
        w=8,
    )
    panel(
        "Token prompt dichiarati dal provider",
        "plack_run_prompt_tokens{" + selected + "}",
        "bargauge",
        "short",
        8,
        31,
        w=8,
    )
    panel(
        "Token completamento dichiarati dal provider",
        "plack_run_completion_tokens{" + selected + "}",
        "bargauge",
        "short",
        16,
        31,
        w=8,
    )
    panel(
        "Latenza cumulata MCP per tool",
        "plack_mcp_duration_seconds{" + selected + "}",
        "table",
        "s",
        0,
        38,
    )
    panel(
        "Chiamate e latenza dei tool per fase",
        "plack_tool_duration_seconds{" + selected + "}",
        "table",
        "s",
        12,
        38,
    )
    panel(
        "Fabric: altezza dei quattro peer (condivisa)",
        'ledger_blockchain_height{job="fabric_peers",channel="consortium"}',
        "timeseries",
        "short",
        0,
        45,
        legend="{{peer}}",
    )
    panel(
        "Fabric: latenza media processamento blocchi (condivisa)",
        'rate(ledger_block_processing_time_sum{job="fabric_peers",channel="consortium"}[1m])'
        ' / rate(ledger_block_processing_time_count{job="fabric_peers",channel="consortium"}[1m])',
        "timeseries",
        "s",
        12,
        45,
        legend="{{peer}}",
    )
    panel(
        "Fabric: RSS corrente dei peer (condivisa)",
        'process_resident_memory_bytes{job="fabric_peers"}',
        "timeseries",
        "bytes",
        0,
        52,
        legend="{{peer}}",
    )
    panel(
        "Fabric: transazioni nella finestra del run, tutte le cause",
        "plack_fabric_window_ledger_transaction_count{" + selected + "}",
        "table",
        "short",
        12,
        52,
    )
    variables = []
    for name, label, query, current in [
        ("scope", "Ambito", "label_values(plack_run_info, scope)", "metrics_smoke"),
        ("tenant", "Tenant", 'label_values(plack_run_info{scope=~"$scope"}, tenant)', "$__all"),
        (
            "mode",
            "Modalità",
            'label_values(plack_run_info{scope=~"$scope",tenant=~"$tenant"}, mode)',
            "$__all",
        ),
        (
            "run",
            "Run",
            'label_values(plack_run_info{scope=~"$scope",tenant=~"$tenant",mode=~"$mode"}, run_id)',
            "$__all",
        ),
    ]:
        variables.append(
            dict(
                name=name,
                label=label,
                type="query",
                datasource=source,
                query=query,
                refresh=1,
                multi=True,
                includeAll=True,
                allValue=".*",
                current=dict(text="All" if current == "$__all" else current, value=current),
            )
        )
    return dict(
        uid="plack-runs-v1",
        title="Plack · CAMEL e deterministico",
        schemaVersion=39,
        version=2,
        tags=["costa-thesis", "plack", "metrics"],
        timezone="browser",
        refresh="5s",
        time={"from": "now-1h", "to": "now"},
        editable=False,
        templating={"list": variables},
        panels=panels,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    for name in ["prometheus-image", "grafana-image", "exporter-image"]:
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--network", default="costa_cti_consortium_basic")
    args = parser.parse_args()
    images = [args.prometheus_image, args.grafana_image, args.exporter_image]
    if not all(re.fullmatch(r"sha256:[a-f0-9]{64}", value) for value in images):
        raise ValueError("Immutable local image identifiers are required")
    root = args.output.resolve()
    if (root / "compose.json").exists():
        raise ValueError("Monitoring configuration already exists")
    root.mkdir(parents=True, exist_ok=True)
    (root / "registry").mkdir(exist_ok=True)
    script = Path(__file__).resolve().parents[2] / "services/plack_metrics/server.cjs"
    shutil.copy2(script, root / "server.cjs")
    source = dict(
        name="Plack Prometheus",
        type="prometheus",
        uid="plack-prometheus",
        access="proxy",
        url="http://prometheus:9090",
        isDefault=True,
        editable=False,
    )
    save(
        root / "grafana/provisioning/datasources/plack.yaml",
        dict(apiVersion=1, datasources=[source]),
    )
    save(
        root / "grafana/provisioning/dashboards/plack.yaml",
        dict(
            apiVersion=1,
            providers=[
                dict(
                    name="Plack",
                    orgId=1,
                    folder="Costa thesis",
                    type="file",
                    disableDeletion=True,
                    updateIntervalSeconds=10,
                    options=dict(path="/var/lib/grafana/dashboards"),
                )
            ],
        ),
    )
    save(root / "grafana/dashboards/plack.json", dashboard())
    peers = []
    for org in [1, 2]:
        for index in [0, 1]:
            peer = f"peer{index}.org{org}.costa.test"
            peers.append(
                dict(targets=[peer + ":9440"], labels=dict(peer=peer, peer_msp=f"Org{org}MSP"))
            )
    # JSON is also YAML; use Prometheus' literal "global" key.
    save(
        root / "prometheus.json",
        {
            "global": dict(scrape_interval="5s"),
            "scrape_configs": [
                dict(
                    job_name="plack_runs",
                    scrape_interval="2s",
                    static_configs=[dict(targets=["exporter:8900"])],
                ),
                dict(job_name="fabric_peers", static_configs=peers),
                dict(
                    job_name="fabric_orderer",
                    static_configs=[
                        dict(targets=["orderer0.orderergroup1.orderer.costa.test:9443"])
                    ],
                ),
            ],
        },
    )
    password = secrets.token_urlsafe(32)
    (root / ".env").write_text("GRAFANA_ADMIN_PASSWORD=" + password + "\n")
    (root / ".env").chmod(0o600)
    services = {
        "exporter": dict(
            image=args.exporter_image,
            command=["node", "/opt/plack-metrics/server.cjs"],
            environment=dict(METRICS_DIRECTORY="/registry", METRICS_HTTP_PORT="8900"),
            volumes=[
                str(root / "server.cjs") + ":/opt/plack-metrics/server.cjs:ro",
                str(root / "registry") + ":/registry:ro",
            ],
            ports=["127.0.0.1:38900:8900"],
            read_only=True,
        ),
        "prometheus": dict(
            image=args.prometheus_image,
            command=[
                "--config.file=/etc/prometheus/prometheus.json",
                "--storage.tsdb.retention.time=14d",
            ],
            volumes=[
                str(root / "prometheus.json") + ":/etc/prometheus/prometheus.json:ro",
                "prometheus-data:/prometheus",
            ],
            ports=["127.0.0.1:39090:9090"],
        ),
        "grafana": dict(
            image=args.grafana_image,
            environment=dict(
                GF_AUTH_ANONYMOUS_ENABLED="true",
                GF_AUTH_ANONYMOUS_ORG_ROLE="Viewer",
                GF_AUTH_DISABLE_LOGIN_FORM="true",
                GF_USERS_ALLOW_SIGN_UP="false",
                GF_SECURITY_ADMIN_PASSWORD="${GRAFANA_ADMIN_PASSWORD}",
                GF_ANALYTICS_REPORTING_ENABLED="false",
            ),
            volumes=[
                "grafana-data:/var/lib/grafana",
                str(root / "grafana/provisioning") + ":/etc/grafana/provisioning:ro",
                str(root / "grafana/dashboards") + ":/var/lib/grafana/dashboards:ro",
            ],
            ports=["127.0.0.1:33000:3000"],
        ),
    }
    for service in services.values():
        service.update(networks=["fablo"], restart="unless-stopped")
    save(
        root / "compose.json",
        dict(
            services=services,
            networks=dict(fablo=dict(external=True, name=args.network)),
            volumes={"prometheus-data": {}, "grafana-data": {}},
        ),
    )
    print(
        json.dumps(
            dict(
                status="prepared",
                services=list(services),
                grafana="http://127.0.0.1:33000/d/plack-runs-v1",
                prometheus="http://127.0.0.1:39090",
                registry=str(root / "registry"),
            )
        )
    )


if __name__ == "__main__":
    main()
