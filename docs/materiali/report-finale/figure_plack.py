"""Report figures from the frozen comparison; no service access or new measurements."""

import hashlib
import json
import os
import statistics
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "report-plack-mpl"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RESULTS = ROOT / "evaluation/plack-comparison/results-20261124"
CELLS = [(t, m) for t in ["tenant-a", "tenant-b"] for m in ["deterministic", "camel"]]
LABELS = ["A · det.", "A · CAMEL", "B · det.", "B · CAMEL"]
BLUE, ORANGE, GREEN, RED = "#265D83", "#BC613A", "#39836B", "#B9514D"


def create(Diagram):
    d = Diagram(410)
    d.box(
        20, 10, 920, 60, "Evidenze e catalogo comuni", "Osservazioni SDK registrate · due candidate"
    )
    for x, title, policy in [
        (20, "Contesto del tenant A", "Upgrade consentito"),
        (510, "Contesto del tenant B", "Upgrade proibito"),
    ]:
        d.box(x, 110, 430, 85, title, policy + "\nCAMEL oppure controllore deterministico")
        d.arrow([(480, 70), (480, 90), (x + 215, 90), (x + 215, 110)])
        d.arrow([(x + 215, 195), (x + 215, 235)])
    d.box(
        20,
        235,
        920,
        60,
        "Tool MCP, servizi semantici e Fabric",
        "Identità e contesto del tenant conservati",
    )
    d.box(20, 335, 430, 60, "Decisione A", "Upgrade accettato e selezionato")
    d.box(510, 335, 430, 60, "Decisione B", "Fallback al generatore sicuro")
    for x in [235, 725]:
        d.arrow([(x, 295), (x, 335)])
    d.save("plack-comunita")

    d = Diagram(280)
    for x, title, sub in [
        (20, "A pubblica", "Due versioni 1.0.0\nAccettazioni nel contesto di A"),
        (350, "B recupera e rivalida", "Upgrade rifiutato\nGeneratore sicuro selezionato"),
        (680, "B produce feedback", "Esiti della propria decisione\nOrigine e ricevute conservate"),
    ]:
        d.box(x, 10, 260, 90, title, sub, title_size=19)
    d.arrow([(280, 55), (350, 55)])
    d.arrow([(610, 55), (680, 55)])
    d.box(
        350,
        175,
        590,
        90,
        "Nuova valutazione B · versione 1.0.1",
        "Template invariato · nuova qualificazione e provenienza",
    )
    d.arrow([(810, 100), (810, 175)])
    d.box(
        20, 175, 260, 90, "Origine di A", "Versioni 1.0.0\nImmutabili e rileggibili", title_size=19
    )
    d.arrow([(350, 220), (280, 220)])
    d.label(315, 211, "Derivazione", size=15)
    d.save("plack-riuso")

    for path in (HERE.parent / "fonts").glob("*.ttf"):
        font_manager.fontManager.addfont(str(path))
    plt.rcParams.update(
        {
            "font.family": "PT Sans",
            "font.size": 10.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titlesize": 11.5,
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
        }
    )
    summary = json.loads((RESULTS / "summary.json").read_text())
    records = json.loads((RESULTS / "records.json").read_text())
    indexed = {(c["tenant"], c["mode"]): c for c in summary["cells"]}
    c = [indexed[key] for key in CELLS]
    fig, axes = plt.subplots(1, 2, figsize=(7.5, 2.55), layout="constrained", sharey=True)
    for axis, terminal in zip(axes, [False, True], strict=True):
        series = [
            ([v["first_attempt_completions"] for v in c], GREEN, "Concluso al primo"),
            (
                [v["completed"] - v["first_attempt_completions"] if terminal else 0 for v in c],
                BLUE,
                "Dopo retry",
            ),
            (
                [3 - v["completed"] if terminal else 3 - v["first_attempt_completions"] for v in c],
                RED,
                "Non concluso",
            ),
        ]
        bottom = [0] * 4
        for counts, color, label in series:
            axis.bar(range(4), counts, bottom=bottom, color=color, label=label, width=0.63)
            for i, value in enumerate(counts):
                if value:
                    axis.text(
                        i,
                        bottom[i] + value / 2,
                        str(value),
                        color="white",
                        ha="center",
                        va="center",
                        weight="bold",
                    )
            bottom = [a + b for a, b in zip(bottom, counts, strict=True)]
        assert bottom == [3] * 4
        axis.set(title="Entro il budget" if terminal else "Primo tentativo", ylim=(0, 3.15))
        axis.set_xticks(range(4), LABELS, fontsize=9.5)
        axis.set_yticks(range(4))
    axes[0].set_ylabel("Slot osservati")
    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncols=3, frameon=False, fontsize=9.3)
    save(fig, "plack-esiti")

    fig, axes = plt.subplots(1, 2, figsize=(7.5, 2.75), layout="constrained")
    point_data = {}
    for axis, metric, divisor, title, unit in [
        (axes[0], "workflow_seconds", 60, "Durata del workflow", "Minuti · timer monotono"),
        (
            axes[1],
            "sampled_peak_tree_rss_mib",
            1,
            "Picco RSS campionato",
            "MiB · launcher e discendenti",
        ),
    ]:
        point_data[metric] = []
        for index, (tenant, mode) in enumerate(CELLS):
            values = [
                r["resources"][metric] / divisor
                for r in records
                if r["accepted"] and r["tenant"] == tenant and r["mode"] == mode
            ]
            point_data[metric].append(values)
            color = BLUE if mode == "deterministic" else ORANGE
            xs = [index + (j - (len(values) - 1) / 2) * 0.13 for j in range(len(values))]
            axis.scatter(xs, values, color=color, s=33, alpha=0.85, zorder=3)
            median = statistics.median(values)
            axis.plot([index - 0.23, index + 0.23], [median, median], color="#193044", lw=1.8)
        axis.set_xticks(
            range(4),
            [label + f"\nn={v['completed']}" for label, v in zip(LABELS, c, strict=True)],
            fontsize=9.3,
        )
        axis.set(title=title, ylabel=unit, ylim=(0, None))
        axis.yaxis.set_major_formatter(
            FuncFormatter(lambda value, _: f"{value:g}".replace(".", ","))
        )
        axis.grid(axis="y", alpha=0.25)
    save(fig, "plack-risorse")
    phases = [
        ("preflight", "Preflight"),
        ("telemetry", "Telemetria"),
        ("vulnerability", "Vulnerabilità"),
        ("countermeasure", "Contromisure"),
        ("semantic_preparation", "Preparazione KG"),
        ("strategic_native_ranking", "Ranking"),
        ("strategic_native_validation", "Validazione"),
        ("strategic_native_selection", "Selezione"),
        ("strategic_native_finalization", "Finalizzazione"),
    ]
    phase_points = {}
    fig, axis = plt.subplots(figsize=(7.5, 3.45), layout="constrained")
    for mode, offset, color, label in [
        ("deterministic", -0.15, BLUE, "Deterministica · n=6"),
        ("camel", 0.15, ORANGE, "CAMEL · n=5"),
    ]:
        phase_points[mode] = {}
        for index, (key, _) in enumerate(phases):
            values = [
                p["duration_seconds"]
                for r in records
                if r["accepted"] and r["mode"] == mode
                for p in r["phases"]
                if p["phase"] == key
            ]
            phase_points[mode][key] = values
            ys = [index + offset + (j - (len(values) - 1) / 2) * 0.035 for j in range(len(values))]
            axis.scatter(
                values, ys, color=color, s=16, alpha=0.7, label=label if index == 0 else None
            )
            median = statistics.median(values)
            axis.plot(
                [median, median],
                [index + offset - 0.12, index + offset + 0.12],
                color="#193044",
                lw=1.6,
            )
    axis.set_xscale("log")
    axis.set_xticks([0.01, 0.1, 1, 10, 100, 1000], ["0,01", "0,1", "1", "10", "100", "1.000"])
    axis.set_yticks(range(len(phases)), [label for _, label in phases], fontsize=10)
    axis.invert_yaxis()
    axis.set_xlabel("Durata della fase [s] · scala logaritmica")
    axis.grid(axis="x", alpha=0.22)
    handles, labels = axis.get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncols=2, frameon=False, fontsize=9.7)
    save(fig, "plack-fasi")
    proof = dict(
        scope="completed_workflows_only_for_latency_and_RSS",
        cell_order=[dict(tenant=t, mode=m) for t, m in CELLS],
        outcome_cells=c,
        resource_points=point_data,
        phase_points=phase_points,
        sources_sha256={
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [RESULTS / "summary.json", RESULTS / "records.json"]
        },
    )
    (HERE / "dati-figure-plack.json").write_text(json.dumps(proof, indent=2) + "\n")


def save(fig, name):
    for extension in ["pdf", "png", "svg"]:
        fig.savefig(HERE / f"{name}.{extension}", dpi=190, bbox_inches="tight")
    plt.close(fig)
