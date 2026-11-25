"""Standalone scientific figures and a concise PDF using the project's PT Sans fonts."""

import argparse
import json
import os
import statistics
import tempfile
import textwrap
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "plack-mpl-cache-20261124"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

WORKSPACE = Path(__file__).resolve().parents[2]
COLORS = {"deterministic": "#265D83", "camel": "#BC613A"}
CELLS = [
    (tenant, mode) for tenant in ["tenant-a", "tenant-b"] for mode in ["deterministic", "camel"]
]
PHASES = [
    "preflight",
    "telemetry",
    "vulnerability",
    "countermeasure",
    "semantic_preparation",
    "strategic_native_ranking",
    "strategic_native_validation",
    "strategic_native_selection",
    "strategic_native_finalization",
]
PHASE_LABELS = [
    "Preflight",
    "Telemetria",
    "Vulnerabilità",
    "Contromisure",
    "Preparazione KG",
    "Ranking",
    "Validazione",
    "Selezione",
    "Finalizzazione",
]


def setup_fonts():
    for path in (WORKSPACE / "docs/materiali/fonts").glob("*.ttf"):
        font_manager.fontManager.addfont(str(path))
    plt.rcParams.update(
        {
            "font.family": "PT Sans",
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
        }
    )


def measured(records, tenant, mode, metric):
    return [
        r["resources"][metric]
        for r in records
        if r["accepted"]
        and r["tenant"] == tenant
        and r["mode"] == mode
        and r["resources"][metric] is not None
    ]


def overview(records):
    fig, axes = plt.subplots(2, 2, figsize=(11.7, 8.3), layout="constrained")
    for axis, metric, title, unit in zip(
        axes.flat,
        ["workflow_seconds", "llm_calls", "tool_calls", "sampled_peak_tree_rss_mib"],
        [
            "Durata del workflow · timer monotono",
            "Richieste logiche LLM",
            "Chiamate ai tool",
            "Picco RSS campionato",
        ],
        ["Secondi · scala logaritmica", "Richieste", "Chiamate", "MiB · launcher e figli"],
        strict=True,
    ):
        for index, (tenant, mode) in enumerate(CELLS):
            values = measured(records, tenant, mode, metric)
            offsets = [(i - (len(values) - 1) / 2) * 0.12 for i in range(len(values))]
            axis.scatter(
                [index + offset for offset in offsets],
                values,
                s=48,
                color=COLORS[mode],
                alpha=0.85,
                zorder=3,
            )
            if values:
                median = statistics.median(values)
                axis.plot([index - 0.23, index + 0.23], [median, median], color="#222222", lw=2)
        axis.set_xticks(
            range(4),
            [
                f"{tenant[-1].upper()} · {mode}\n"
                f"n={len(measured(records, tenant, mode, 'workflow_seconds'))}/3"
                for tenant, mode in CELLS
            ],
        )
        axis.set_title(title)
        axis.set_ylabel(unit)
        axis.grid(axis="y", color="#D9DDE1", alpha=0.7)
        if metric == "workflow_seconds":
            axis.set_yscale("log")
        else:
            axis.set_ylim(bottom=0)
    fig.suptitle("Plack · misure condizionate al completamento del workflow", fontsize=16)
    fig.supxlabel(
        "Punti: run individuali · tratto nero: mediana · fallimenti rendicontati separatamente",
        fontsize=9,
    )
    return fig


def outcomes_figure(records, summary):
    fig, axes = plt.subplots(2, 1, figsize=(11.7, 8.3), layout="constrained")
    labels = [f"{t[-1].upper()} · {m}" for t, m in CELLS]
    primary = [
        [r for r in records if r["tenant"] == t and r["mode"] == m and r["attempt_number"] == 1]
        for t, m in CELLS
    ]
    indexed = {(c["tenant"], c["mode"]): c for c in summary["cells"]}
    sets = [
        (
            "Esito del primo tentativo · tutte le 12 osservazioni programmate",
            [
                (
                    "Concluso",
                    "#39836B",
                    [sum(r["status"] == "completed" for r in p) for p in primary],
                ),
                (
                    "Ambiente/interruzione",
                    "#D99B35",
                    [sum(r["environment_failure"] for r in p) for p in primary],
                ),
                (
                    "Altro fallimento",
                    "#BB514E",
                    [
                        sum(r["status"] != "completed" and not r["environment_failure"] for r in p)
                        for p in primary
                    ],
                ),
            ],
        ),
        (
            "Esito finale dello slot · massimo tre tentativi, codice fissato",
            [
                (
                    "Concluso al primo",
                    "#39836B",
                    [indexed[k]["first_attempt_completions"] for k in CELLS],
                ),
                (
                    "Concluso dopo retry",
                    "#467CB2",
                    [
                        indexed[k]["completed"] - indexed[k]["first_attempt_completions"]
                        for k in CELLS
                    ],
                ),
                ("Budget esaurito", "#BB514E", [indexed[k]["exhausted_slots"] for k in CELLS]),
            ],
        ),
    ]
    for axis, (title, series) in zip(axes, sets, strict=True):
        bottom = [0] * 4
        for label, color, values in series:
            axis.bar(range(4), values, bottom=bottom, label=label, color=color, width=0.6)
            for index, value in enumerate(values):
                if value:
                    axis.text(
                        index,
                        bottom[index] + value / 2,
                        str(value),
                        ha="center",
                        va="center",
                        color="white",
                        weight="bold",
                    )
            bottom = [a + b for a, b in zip(bottom, values, strict=True)]
        assert bottom == [3] * 4
        axis.set(title=title, ylabel="Slot", ylim=(0, 3.2))
        axis.set_yticks(range(4))
        axis.set_xticks(range(4), labels)
        axis.legend(ncols=3, loc="upper center", bbox_to_anchor=(0.5, -0.13), frameon=False)
    fig.supxlabel(
        "Ogni colonna conserva tre slot · "
        "gli errori dell'ambiente restano distinti dagli altri fallimenti",
        fontsize=9,
    )
    return fig


def phase_figure(records):
    fig, axes = plt.subplots(1, 2, figsize=(11.7, 8.3), layout="constrained", sharey=True)
    for axis, tenant in zip(axes, ["tenant-a", "tenant-b"], strict=True):
        for mode, offset in [("deterministic", -0.14), ("camel", 0.14)]:
            for index, phase in enumerate(PHASES):
                values = [
                    p["duration_seconds"]
                    for r in records
                    if r["accepted"] and r["tenant"] == tenant and r["mode"] == mode
                    for p in r["phases"]
                    if p["phase"] == phase
                ]
                ys = [
                    index + offset + (j - (len(values) - 1) / 2) * 0.045 for j in range(len(values))
                ]
                axis.scatter(values, ys, color=COLORS[mode], s=24, alpha=0.7)
                if values:
                    med = statistics.median(values)
                    axis.plot(
                        [med, med],
                        [index + offset - 0.12, index + offset + 0.12],
                        color="#222222",
                        lw=2,
                    )
        axis.set_title("Tenant " + tenant[-1].upper())
        axis.set_xscale("log")
        axis.set_xlabel("Durata di fase (s) · scala logaritmica")
        axis.grid(axis="x", color="#D9DDE1", alpha=0.7)
    axes[0].set_yticks(range(9), PHASE_LABELS)
    axes[0].invert_yaxis()
    fig.legend(
        handles=[
            Line2D([], [], color=COLORS[m], marker="o", ls="", label=label)
            for m, label in [("deterministic", "Deterministico"), ("camel", "CAMEL")]
        ],
        loc="outside lower center",
        ncols=2,
        frameon=False,
    )
    fig.suptitle("Workflow conclusi · durate delle fasi con retry interni inclusi", fontsize=15)
    return fig


def cover(summary):
    fig = plt.figure(figsize=(8.3, 11.7))
    fig.text(0.08, 0.94, "Plack · sintesi sperimentale", fontsize=22, weight="bold")
    intro = (
        f"Caso {summary['case']}. Due tenant, due modalità, tre ripetizioni: "
        f"12 slot osservati, {summary['completed_runs']} workflow conclusi e "
        f"{summary['exhausted_slots']} slot con budget esaurito "
        f"su {summary['attempts']} tentativi. "
        "Catalogo di due rimedi, "
        "snapshot e codice fissati. Modello locale Qwen3 4B, contesto 32.768, temperatura zero. "
        "Azioni in dry-run; prova di feedback separata dalla coorte."
    )
    fig.text(0.08, 0.88, textwrap.fill(intro, 88), va="top", fontsize=11)
    headings = [
        "Tenant",
        "Modalità",
        "Primo\ntentativo",
        "Conclusi\n/ slot",
        "Mediana\nworkflow (s)",
        "Mediana\nLLM",
        "Mediana\ntool",
        "Mediana RSS\n(MiB)",
    ]
    rows = []
    for cell in summary["cells"]:
        metrics = cell["conditional_completed_metrics"]
        rows.append(
            [
                cell["tenant"][-1].upper(),
                "CAMEL" if cell["mode"] == "camel" else "Det.",
                f"{cell['first_attempt_completions']}/3",
                f"{cell['completed']}/3",
                *[
                    "n.d." if metrics[key]["median"] is None else f"{metrics[key]['median']:.1f}"
                    for key in [
                        "workflow_seconds",
                        "llm_calls",
                        "tool_calls",
                        "sampled_peak_tree_rss_mib",
                    ]
                ],
            ]
        )
    axis = fig.add_axes((0.06, 0.59, 0.88, 0.19))
    axis.axis("off")
    table = axis.table(cellText=rows, colLabels=headings, loc="center", cellLoc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(8.3)
    table.scale(1, 2)
    for (row, _), cell in table.get_celld().items():
        cell.set_edgecolor("#D1D8DF")
        if row == 0:
            cell.set_facecolor("#E7EEF5")
    conforming = sum(c["conforming_choices"] for c in summary["cells"])
    observations = [
        f"Scelte coerenti fra i workflow conclusi: {conforming}/{summary['completed_runs']}. "
        "L'upgrade è la prima candidata "
        "nell'ordine del ranking; B deve scartarla e valutare il generatore sicuro. "
        "Il pareggio degli score è conservato, senza alterare il grafo.",
        "Il catalogo delle due contromisure è fissato dall'operatore. CAMEL aggiunge "
        "revisione motivata delle candidate, coordinamento, richieste al modello e recuperi "
        "osservabili. Ranking, validazione e politica di selezione restano comuni.",
        "Le durate della tabella sono condizionate al completamento. Fallimenti del primo "
        "tentativo e costi di tutti i tentativi sono in summary.json e attempts.csv. "
        + (
            "Spegnimento Docker e ripristino delle CA introducono tre condizioni "
            "dell'ambiente: 32, 18 e 20 container attivi. "
            if summary.get("environment_continuation")
            else ""
        )
        + "Con tre repliche per cella non si generalizzano i risultati.",
        f"{len(summary.get('clock_divergences', []))} run mostrano scarti fra orologio "
        "civile e timer monotono, compatibili con "
        "sospensione del computer; causa non verificata. Le durate in tabella usano "
        "il timer monotono; i tempi civili e gli scarti sono conservati nei CSV.",
        "RSS campionata del launcher e discendenti: esclusi Ollama già avviato e servizi "
        "esterni. Finestre Fabric condivise, senza attribuzione esclusiva al tenant. "
        "Intervalli nominali; mancanti e timeout sono conservati.",
    ]
    y = 0.53
    for paragraph in observations:
        wrapped = textwrap.fill(paragraph, 94)
        fig.text(0.08, y, wrapped, va="top", fontsize=10, linespacing=1.25)
        y -= 0.024 + 0.015 * len(wrapped.splitlines())
    fig.text(
        0.08,
        0.04,
        "Font PT Sans · dati e procedura riproducibili nel pacchetto della sintesi",
        fontsize=9,
    )
    return fig


def plot(results, output):
    output.mkdir(parents=True, exist_ok=False)
    setup_fonts()
    records, summary = [
        json.loads((results / name).read_bytes()) for name in ["records.json", "summary.json"]
    ]
    figures = {
        "comparative-overview": overview(records),
        "completion-outcomes": outcomes_figure(records, summary),
        "phase-durations": phase_figure(records),
    }
    for name, figure in figures.items():
        for extension in ["png", "svg", "pdf"]:
            figure.savefig(output / (name + "." + extension), dpi=180, bbox_inches="tight")
    with PdfPages(output / "sintesi-sperimentale.pdf") as pdf:
        first = cover(summary)
        pdf.savefig(first)
        plt.close(first)
        for name in ["completion-outcomes", "comparative-overview"]:
            pdf.savefig(figures[name])
    for figure in figures.values():
        plt.close(figure)
    print(json.dumps(dict(status="plotted", figures=3, report_pages=3, font="PT Sans")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    plot(**vars(parser.parse_args()))
