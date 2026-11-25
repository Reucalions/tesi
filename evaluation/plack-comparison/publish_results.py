"""Package compact, hashed results for offline reproduction after all checks pass."""

import argparse
import json
import shutil
from pathlib import Path

from analyze import sha


def read(path):
    return json.loads(path.read_bytes())


def package(root, output):
    assert read(root / "campaign.json")["slots"] == 12
    assert read(root / "run-verification/verification.json")["status"] == "passed"
    assert read(root / "runtime-verification.json")["status"] == "passed"
    assert read(root / "monitoring-verification/verification.json")["status"] == "passed"
    output.mkdir(parents=True, exist_ok=False)
    for path in (root / "analysis").iterdir():
        if path.is_file():
            name = "analysis-input-manifest.json" if path.name == "manifest.json" else path.name
            shutil.copy2(path, output / name)
    shutil.copytree(root / "figures", output / "figures")
    proof = output / "proofs"
    proof.mkdir()
    for relative in [
        "hardware.json",
        "protocol-digest.json",
        "continuation-policy-digest.json",
        "campaign.json",
        "runtime-verification.json",
        "monitoring-verification/verification.json",
        "run-verification/verification.json",
        "feedback-readback/verification.json",
        "restart-20261124/continuation-addendum.json",
        "restart-20261124/ca-dependency-addendum.json",
    ]:
        if relative.startswith("restart-") and not (root / relative).exists():
            continue
        target = proof / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / relative, target)
    index = []
    events = [
        json.loads(line) for line in (root / "campaign-events.jsonl").read_text().splitlines()
    ]
    for event in events:
        if event["event"] != "attempt_finished":
            continue
        run = root / "runs" / event["attempt"]
        files = {}
        for relative in [
            "manifest.json",
            "metrics/summary.json",
            "metrics/events.jsonl",
            "artifacts/finalization/native_strategic_finalization.json",
            "artifacts/finalization/native/CVE-2025-40923/finalize_recommendation.json",
        ]:
            path = run / relative
            if path.is_file():
                files[relative] = dict(source=str(path.resolve()), sha256=sha(path))
                # Raw event streams and full conversations stay in the preserved evidence root.
                if relative != "metrics/events.jsonl":
                    target = proof / "runs" / event["attempt"] / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, target)
        index.append(dict(attempt=event["attempt"], status=event["status"], files=files))
    (output / "evidence-index.json").write_text(json.dumps(index, indent=2) + "\n")
    (output / "README.md").write_text(
        "# Risultati comparativi Plack, 24 novembre 2026\n\n"
        "12 slot osservati, due tenant × due modalità × tre ripetizioni programmate. "
        "Gli slot esauriti rimangono risultati falliti; completamento della raccolta "
        "e completamento dei workflow sono distinti. "
        "`summary.json` distingue completamento al primo tentativo, latenze condizionate "
        "al completamento e costi osservati di tutti i tentativi. I dati mancanti sono null.\n\n"
        "`primary-attempts.csv` contiene i dodici primi tentativi; `attempts.csv` "
        "conserva anche tutti i tentativi successivi. `statistics.csv` distingue "
        "le popolazioni first_attempt, completed e all_attempts e contiene "
        "n, media, mediana, estremi e deviazione standard campionaria di ciascuna popolazione. "
        "`timing-observations.csv` conserva gli scarti fra orologio civile e monotono, "
        "compatibili con sospensione del computer ma senza verifica della causa. "
        "I token delle risposte ricevute nel tentativo interrotto sono inclusi come "
        "consumo osservato: la richiesta senza usage mantiene il totale reale ignoto. "
        "`candidates.csv`, `phases.csv`, `tools.csv` e `mcp.csv` dettagliano il percorso. "
        "`figures/sintesi-sperimentale.pdf` è la relazione di tre pagine in PT Sans.\n\n"
        "Per ricalcolare le statistiche senza Ollama, MCP o Fabric, "
        "dalla radice del repository:\n\n"
        "```sh\npython3 evaluation/plack-comparison/reproduce.py "
        "--results evaluation/plack-comparison/results-20261124 "
        "--output /tmp/plack-offline-check-new\n```\n\n"
        "`manifest.json` verifica tutti i file del pacchetto. `evidence-index.json` "
        "collega i risultati alle tracce integrali preservate in "
        "`output/plack-replications-20261124/`. `proofs/` conserva ricevute dei controlli "
        "e riepiloghi metrici, senza copiare credenziali o conversazioni complete.\n\n"
        "Un solo caso e tre osservazioni primarie per cella consentono "
        "un confronto descrittivo. I tempi dei soli successi non misurano "
        "la prestazione complessiva quando i tassi di completamento differiscono. "
        "Lo spegnimento esterno di Docker ha interrotto un tentativo: la ripresa "
        "conserva le prove precedenti. Il ripristino iniziale con 18 container "
        "ha omesso le due CA necessarie; dopo la correzione sono attivi 20 container. "
        "Le tre condizioni dell'ambiente e le interruzioni sono dichiarate nei record. "
        "Il modello è residente prima di ogni run; la cache dei prefissi non è svuotata. "
        "La RSS esclude il server Ollama e gli altri servizi. Il catalogo delle due "
        "candidate è fissato dall'operatore e le azioni restano in dry-run. "
        "La rilettura del feedback precedente è separata dalla coorte e non è "
        "un nuovo ciclo di apprendimento o una prova di efficacia dei rimedi.\n"
    )
    manifest = {
        str(path.relative_to(output)): sha(path)
        for path in sorted(output.rglob("*"))
        if path.is_file()
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(dict(status="packaged", files=len(manifest), output=str(output))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    package(**vars(parser.parse_args()))
