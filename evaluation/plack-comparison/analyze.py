"""Offline descriptive synthesis of the frozen Plack comparative campaign."""

import argparse
import csv
import hashlib
import json
import math
import statistics
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stats(values):
    observed = [v for v in values if v is not None]
    if any(type(v) not in {int, float} or not math.isfinite(v) or v < 0 for v in observed):
        raise ValueError("Non-finite or negative observation")
    return dict(
        n=len(observed),
        missing=len(values) - len(observed),
        mean=statistics.mean(observed) if observed else None,
        median=statistics.median(observed) if observed else None,
        minimum=min(observed) if observed else None,
        maximum=max(observed) if observed else None,
        sample_stdev=statistics.stdev(observed) if len(observed) > 1 else None,
        observed_sum=sum(observed) if observed else None,
    )


def elapsed(a, b):
    return (datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds()


def clock_observation(path):
    """Describe clock disagreement without inferring its cause or excluding a run."""
    if not path.exists():
        return None
    events = [json.loads(line) for line in path.read_text().splitlines()]
    timed = [e for e in events if "at" in e and "elapsed_seconds" in e]
    if len(timed) < 2:
        return None
    wall = elapsed(timed[0]["at"], timed[-1]["at"])
    monotonic = timed[-1]["elapsed_seconds"] - timed[0]["elapsed_seconds"]
    difference = wall - monotonic
    return dict(
        wall_seconds=wall,
        monotonic_seconds=monotonic,
        wall_minus_monotonic_seconds=difference,
        absolute_divergence_exceeds_5s=abs(difference) > 5,
        diagnostic_threshold_seconds=5,
        cause="not_verified",
        source_events_sha256=sha(path),
    )


def load_campaign(root):
    protocol = read(root / "protocol.json")
    continuation_path = root / "restart-20261124/continuation-addendum.json"
    continuation = read(continuation_path) if continuation_path.exists() else None
    ca_path = root / "restart-20261124/ca-dependency-addendum.json"
    ca_repair = read(ca_path) if ca_path.exists() else None
    if sha(root / "protocol.json") != read(root / "protocol-digest.json")["sha256"]:
        raise ValueError("Frozen protocol digest differs")
    campaign = read(root / "campaign.json")
    slots = {row["slot_id"]: row for row in protocol["schedule"]}
    outcomes = campaign.get("results", campaign["accepted"])
    if len(slots) != 12 or {row["slot_id"] for row in outcomes} != set(slots):
        raise ValueError("Twelve scheduled terminal slots required")
    accepted = {row["slot_id"]: row["attempt"] for row in campaign["accepted"]}
    if not set(accepted).issubset(slots):
        raise ValueError("Completed slots do not match the schedule")
    events = [
        json.loads(line) for line in (root / "campaign-events.jsonl").read_text().splitlines()
    ]
    started = {r["attempt"]: r for r in events if r["event"] == "attempt_started"}
    finished = [r for r in events if r["event"] == "attempt_finished"]
    if len(finished) != len({r["attempt"] for r in finished}):
        raise ValueError("Duplicate attempt termination")
    records, identities = [], set()
    for end in finished:
        name = end["attempt"]
        slot_id, number = name.rsplit("-a", 1)
        slot = slots[slot_id]
        run = root / "runs" / name
        path = run / "metrics/summary.json"
        metrics = read(path) if path.exists() else None
        manifest_path = run / "manifest.json"
        manifest = read(manifest_path) if manifest_path.exists() else {}
        for artifact, key in [(path, "summary_sha256"), (manifest_path, "manifest_sha256")]:
            expected = end.get(key)
            if artifact.exists() and (not expected or sha(artifact) != expected):
                raise ValueError("Campaign audit digest differs: " + str(artifact))
        if metrics:
            if metrics["scope"] != "comparative_replication" or metrics["mode"] != slot["mode"]:
                raise ValueError("Historical/smoke measurement or wrong mode in comparative cohort")
            expected_msp = "Org1MSP" if slot["tenant"] == "tenant-a" else "Org2MSP"
            if metrics["tenant"] != expected_msp or (
                metrics["run_id"] is not None and metrics["run_id"] in identities
            ):
                raise ValueError("Foreign tenant or reused run identity")
            if metrics["run_id"] is not None:
                identities.add(metrics["run_id"])
            for relative, digest in metrics["source_digests"].items():
                if sha(run / relative) != digest:
                    raise ValueError("Metrics input digest differs: " + relative)
        final_path = run / "artifacts/finalization/native_strategic_finalization.json"
        receipt_path = (
            run
            / "artifacts/finalization/native"
            / protocol.get("case", "")
            / "finalize_recommendation.json"
        )
        document, commit, candidates = None, None, []
        response = None
        if final_path.exists():
            final_results = read(final_path)["results"]
            if len(final_results) != 1:
                raise ValueError("Single-case protocol requires exactly one finalization")
            response = final_results[0]
        elif receipt_path.exists():
            response = read(receipt_path)
        if response:
            document = json.loads(response["record"]["document_json"])
            commit = response["commit"]
            for candidate in document["recommendation"]["candidates"]:
                validation = candidate["validation"]
                result = validation["response"]
                candidates.append(
                    dict(
                        strategy_id=validation["strategy_id"],
                        rank=candidate["ranking"]["rank"],
                        score=candidate["ranking"]["score"],
                        semantic=result["status"],
                        operational=result["operational"]["status"],
                        effective=result["effectiveStatus"],
                        disposition=candidate["disposition"],
                    )
                )
        selected = document["recommendation"]["selected_strategy_id"] if document else None
        selected_for_summary = accepted.get(slot_id) == name
        if selected_for_summary and (
            end["status"] != "completed"
            or not metrics
            or metrics["status"] != "completed"
            or manifest.get("status") != "dry_run_completed"
            or not final_path.exists()
            or not document
        ):
            raise ValueError("Accepted run lacks complete measurement/finalization")
        start = started.get(name)
        user_shutdown = bool(continuation and name == continuation["failed_attempt"])
        repair_interruption = bool(ca_repair and name == ca_repair["operator_interrupted_attempt"])
        missing_ca = bool(ca_repair and name == ca_repair["backend_failure_attempt"])
        environment_failure = user_shutdown or repair_interruption or missing_ca
        classification = (
            "external_user_shutdown"
            if user_shutdown
            else "operator_missing_CA"
            if missing_ca
            else "operator_interrupt_for_environment_repair"
            if repair_interruption
            else "execution_failure"
            if end["status"] != "completed"
            else "completed"
        )
        epoch = "original"
        if continuation and start:
            epoch = "before_shutdown" if start["at"] < continuation["at"] else "restart_18_CA_off"
            if ca_repair and start["at"] > ca_repair["at"]:
                epoch = "restored_20_CA_on"
        memory = (metrics or {}).get("memory", {})
        tokens = (metrics or {}).get("llm_tokens") or {}
        peak = memory.get("sampled_peak_tree_rss_bytes")
        calls = (metrics or {}).get("llm_calls")
        sdk_usage = [
            usage
            for p in (run / "llm").rglob("*.json")
            if (usage := read(p).get("response", {}).get("usage"))
        ]
        usage_known = len(sdk_usage)
        if not tokens and sdk_usage:
            tokens = {
                key: sum(usage.get(key, 0) for usage in sdk_usage)
                for key in ["prompt_tokens", "completion_tokens", "total_tokens"]
            }
        usage_unknown = calls - usage_known if calls is not None else None
        if usage_unknown is not None and usage_unknown < 0:
            raise ValueError("More SDK usage records than measured logical requests")
        resource = dict(
            workflow_seconds=(metrics or {}).get("workflow_seconds"),
            launcher_wall_seconds=(
                elapsed(start["at"], end["at"]) if start and not repair_interruption else None
            ),
            tool_calls=(metrics or {}).get("tool_calls"),
            tool_errors=(metrics or {}).get("tool_errors"),
            phase_errors=(metrics or {}).get("phase_errors"),
            phase_retries=(metrics or {}).get("phase_retries"),
            phase_recoveries=(metrics or {}).get("phase_recoveries"),
            llm_calls=(metrics or {}).get("llm_calls"),
            llm_errors=(metrics or {}).get("llm_errors"),
            llm_usage_unknown_calls=usage_unknown,
            llm_seconds=(metrics or {}).get("llm_seconds"),
            prompt_tokens=tokens.get("prompt_tokens"),
            completion_tokens=tokens.get("completion_tokens"),
            sampled_peak_tree_rss_mib=peak / (1024 * 1024) if peak is not None else None,
            memory_samples=memory.get("samples"),
            memory_incomplete_samples=memory.get("incomplete_samples"),
            sampling_errors=sum(metrics["collection_errors"].values()) if metrics else None,
        )
        records.append(
            dict(
                **slot,
                attempt=name,
                attempt_number=int(number),
                status=end["status"],
                external_interruption=user_shutdown or repair_interruption,
                environment_failure=environment_failure,
                failure_classification=classification,
                environment_epoch=epoch,
                controller_observed_wall_seconds=elapsed(start["at"], end["at"]) if start else None,
                controller_wait_includes_repair_pause=repair_interruption,
                returncode=end.get("returncode"),
                accepted=selected_for_summary,
                run_id=(metrics or {}).get("run_id"),
                source_run=str(run.resolve()),
                source_summary_sha256=sha(path) if path.exists() else None,
                selected_strategy=selected,
                expected_strategy=protocol["expected_choices"][slot["tenant"]],
                choice_conforms=selected == protocol["expected_choices"][slot["tenant"]]
                if document
                else None,
                candidates=candidates,
                commit=commit,
                native_commit_present=commit is not None,
                finalization_phase_artifact_completed=final_path.exists(),
                manifest_error=manifest.get("error_type"),
                resources=resource,
                phases=(metrics or {}).get("phases", []),
                tools=(metrics or {}).get("tools", []),
                mcp=(metrics or {}).get("mcp", []),
                fabric=(metrics or {}).get("fabric", []),
                memory_scope=memory.get("scope"),
                collection_errors=(metrics or {}).get("collection_errors"),
                transport_retries=(metrics or {}).get("transport_retries"),
                token_counts_complete=usage_unknown == 0 if usage_unknown is not None else None,
                token_counts_are_observed_lower_bound=bool(usage_unknown and sdk_usage),
                timing_observation=clock_observation(run / "metrics/events.jsonl"),
            )
        )
    if len(records) != campaign["attempt_count"]:
        raise ValueError("Campaign attempt count differs from the audit")
    for outcome in outcomes:
        name = outcome["slot_id"]
        attempts = sorted(
            (r for r in records if r["slot_id"] == name), key=lambda r: r["attempt_number"]
        )
        if not attempts or [r["attempt_number"] for r in attempts] != list(
            range(1, len(attempts) + 1)
        ):
            raise ValueError("Missing or unordered slot attempts")
        if len(attempts) > protocol.get("maximum_attempts_per_slot", 3):
            raise ValueError("Attempt budget exceeded")
        if name not in accepted:
            if len(attempts) != protocol.get("maximum_attempts_per_slot", 3) or any(
                r["status"] == "completed" for r in attempts
            ):
                raise ValueError("Exhausted slot lacks its declared failed attempts")
        elif attempts[-1]["attempt"] != accepted[name] or any(
            r["status"] == "completed" for r in attempts[:-1]
        ):
            raise ValueError("Completed outcome was retried or incorrectly selected")
    return protocol, records


def aggregate(records):
    cells = defaultdict(list)
    for row in records:
        cells[(row["tenant"], row["mode"])].append(row)
    result = []
    for (tenant, mode), attempts in sorted(cells.items()):
        completed = [r for r in attempts if r["accepted"]]
        first = [r for r in attempts if r["attempt_number"] == 1]
        if len(first) != 3 or len(completed) > 3:
            raise ValueError("Each cell needs three scheduled first attempts")
        keys = attempts[0]["resources"]
        result.append(
            dict(
                tenant=tenant,
                mode=mode,
                scheduled=3,
                completed=len(completed),
                exhausted_slots=3 - len(completed),
                attempts=len(attempts),
                first_attempts=3,
                first_attempt_completions=sum(r["status"] == "completed" for r in first),
                failed_attempts=sum(r["status"] != "completed" for r in attempts),
                external_interruptions=sum(r.get("external_interruption", False) for r in attempts),
                environment_failures=sum(r.get("environment_failure", False) for r in attempts),
                execution_failures=sum(
                    r["status"] != "completed" and not r.get("environment_failure", False)
                    for r in attempts
                ),
                conforming_choices=sum(r["choice_conforms"] for r in completed),
                choices=dict(Counter(r["selected_strategy"] for r in completed)),
                conditional_completed_metrics={
                    key: stats([r["resources"][key] for r in completed]) for key in keys
                },
                primary_attempt_metrics={
                    key: stats([r["resources"][key] for r in first]) for key in keys
                },
                all_attempt_costs={
                    key: stats([r["resources"][key] for r in attempts]) for key in keys
                },
            )
        )
    return result


def save(path, value):
    with path.open("x") as stream:
        stream.write(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def csv_file(path, rows, fields):
    with path.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def fmt(value):
    return "n.d." if value is None else f"{value:.2f}"


def analyze(root, output):
    protocol, attempts = load_campaign(root)
    cells = aggregate(attempts)
    continuation_path = root / "restart-20261124/continuation-addendum.json"
    continuation = read(continuation_path) if continuation_path.exists() else None
    ca_path = root / "restart-20261124/ca-dependency-addendum.json"
    ca_repair = read(ca_path) if ca_path.exists() else None
    output.mkdir(parents=True, exist_ok=False)
    limitations = [
        "Un caso CTI fissato, due rimedi del catalogo operatore e tre ripetizioni per cella: "
        "risultati descrittivi, senza significatività statistica dichiarata.",
        "CAMEL rivede e coordina un catalogo circoscritto; ranking, validazione e policy "
        "di selezione restano nativi e condivisi.",
        "Le latenze dei run conclusi sono condizionate al completamento; fallimenti iniziali "
        "e costi osservati di tutti i tentativi sono riportati separatamente.",
        "Ordine seriale parzialmente alternato, senza randomizzazione o confronto a freddo; "
        "cache dei prefissi Ollama non svuotata.",
        "RSS campionata di launcher e discendenti, esclusi Ollama e servizi esterni; "
        "le pagine condivise possono essere contate più volte e i picchi brevi possono sfuggire.",
        "Le finestre Fabric includono tutto il traffico dei peer condivisi; i quattro contatori "
        "non vanno sommati come transazioni uniche.",
        "Retry interni SDK/HTTP non misurati; dati mancanti conservati come null.",
        "workflow_seconds usa il timer monotono, launcher_wall_seconds l'orologio civile. "
        "Scarti superiori a cinque secondi sono una diagnostica a posteriori, senza esclusioni: "
        "sono compatibili con sospensione del computer, ma la causa non è verificata.",
        "I token sono conteggi osservati del provider: richieste interrotte senza risposta "
        "possono avere uso non noto, indicato da llm_usage_unknown_calls.",
        "Le osservazioni del workload sono eventi SDK registrati e riacquisiti via HTTP/MCP; "
        "non è una nuova prova di attacco o attuazione operativa del rimedio.",
        "Gli amministratori consortili possono ispezionare lo stato condiviso; la separazione "
        "applicativa dei tenant non dimostra riservatezza dagli amministratori.",
        "Il feedback è una prova separata di riuso e riqualificazione immutabile; "
        "non aggiorna i pesi del ranking e non misura efficacia operativa.",
    ]
    if continuation:
        limitations.insert(
            0,
            "La campagna attraversa uno spegnimento esterno e un ripristino incompleto: "
            "32 container iniziali, 18 con CA mancanti, poi 20 con CA ripristinate. "
            "Le cause ambientali sono distinte dagli errori di esecuzione; non è un "
            "benchmark ininterrotto in condizioni identiche.",
        )
    summary = dict(
        contract="plack-comparative-synthesis-v1",
        protocol_sha256=sha(root / "protocol.json"),
        scheduled_slots=12,
        completed_runs=sum(c["completed"] for c in cells),
        observed_slots=12,
        exhausted_slots=sum(c["exhausted_slots"] for c in cells),
        first_attempt_completions=sum(c["first_attempt_completions"] for c in cells),
        continuation_policy_sha256=(
            sha(root / "continuation-policy.json")
            if (root / "continuation-policy.json").exists()
            else None
        ),
        attempts=len(attempts),
        cells=cells,
        limitations=limitations,
        case=protocol["case"],
        scope=protocol["scope"],
        feedback_in_comparative_cohort=False,
        environment_continuation=continuation,
        ca_dependency_repair=ca_repair,
        inference_scope="bounded_review_and_coordination_of_fixed_operator_catalog",
        clock_divergences=[
            dict(attempt=r["attempt"], **r["timing_observation"])
            for r in attempts
            if r["timing_observation"] and r["timing_observation"]["absolute_divergence_exceeds_5s"]
        ],
    )
    save(output / "summary.json", summary)
    save(output / "records.json", attempts)
    save(output / "protocol.json", protocol)
    if (root / "continuation-policy.json").exists():
        save(output / "continuation-policy.json", read(root / "continuation-policy.json"))
    save(output / "slot-outcomes.json", read(root / "campaign.json").get("results", []))
    flat = [
        {
            k: r[k]
            for k in [
                "slot",
                "tenant",
                "mode",
                "repetition",
                "attempt",
                "attempt_number",
                "status",
                "external_interruption",
                "environment_failure",
                "failure_classification",
                "environment_epoch",
                "accepted",
                "run_id",
                "selected_strategy",
                "choice_conforms",
                "native_commit_present",
                "finalization_phase_artifact_completed",
                "controller_observed_wall_seconds",
                "controller_wait_includes_repair_pause",
                "token_counts_complete",
                "token_counts_are_observed_lower_bound",
            ]
        }
        | r["resources"]
        for r in attempts
    ]
    csv_file(output / "attempts.csv", flat, list(flat[0]))
    timings = [
        dict(attempt=r["attempt"], **r["timing_observation"])
        for r in attempts
        if r["timing_observation"]
    ]
    if timings:
        csv_file(output / "timing-observations.csv", timings, list(timings[0]))
    csv_file(
        output / "primary-attempts.csv",
        [r for r in flat if r["attempt_number"] == 1],
        list(flat[0]),
    )
    statistics_rows = [
        dict(tenant=c["tenant"], mode=c["mode"], population=population, metric=k, **v)
        for c in cells
        for population, field in [
            ("completed", "conditional_completed_metrics"),
            ("first_attempt", "primary_attempt_metrics"),
            ("all_attempts", "all_attempt_costs"),
        ]
        for k, v in c[field].items()
    ]
    csv_file(
        output / "statistics.csv",
        statistics_rows,
        [
            "tenant",
            "mode",
            "population",
            "metric",
            "n",
            "missing",
            "mean",
            "median",
            "minimum",
            "maximum",
            "sample_stdev",
            "observed_sum",
        ],
    )
    common = ["attempt", "run_id", "tenant", "mode", "repetition", "accepted"]
    for name, fields in [
        (
            "phases",
            [
                "phase",
                "origin",
                "attempts",
                "retries",
                "errors",
                "recovered",
                "status",
                "duration_seconds",
                "sampled_peak_tree_rss_bytes",
            ],
        ),
        ("tools", ["phase", "name", "calls", "errors", "duration_seconds"]),
        ("mcp", ["client", "name", "calls", "errors", "duration_seconds"]),
        (
            "candidates",
            ["strategy_id", "rank", "score", "semantic", "operational", "effective", "disposition"],
        ),
    ]:
        entries = [{k: r[k] for k in common} | entry for r in attempts for entry in r[name]]
        csv_file(output / (name + ".csv"), entries, common + fields)
    text = [
        "# Sintesi sperimentale Plack — raccolta comparativa",
        "",
        f"Caso {protocol['case']}; 12 slot osservati, {summary['completed_runs']} workflow "
        f"conclusi, {summary['exhausted_slots']} slot con budget esaurito "
        f"e {len(attempts)} tentativi.",
        "Due tenant × due modalità × tre ripetizioni; azioni in dry-run. Il feedback è separato.",
        "",
        "| Tenant | Modalità | Primo tentativo completato | Concluse/slot | Scelte coerenti | "
        "Mediana workflow (s) | Min–max (s) | Mediana tool | Mediana LLM | "
        "Mediana RSS launcher+figli (MiB) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c in cells:
        m = c["conditional_completed_metrics"]
        time = m["workflow_seconds"]
        values = [
            c["tenant"],
            c["mode"],
            f"{c['first_attempt_completions']}/3",
            f"{c['completed']}/3",
            f"{c['conforming_choices']}/{c['completed']}" if c["completed"] else "n.d.",
            fmt(time["median"]),
            f"{fmt(time['minimum'])}–{fmt(time['maximum'])}",
            fmt(m["tool_calls"]["median"]),
            fmt(m["llm_calls"]["median"]),
            fmt(m["sampled_peak_tree_rss_mib"]["median"]),
        ]
        text.append("| " + " | ".join(values) + " |")
    if continuation:
        text += [
            "",
            "Un arresto esterno di Docker ha interrotto il primo tentativo dello slot 6. "
            "Le cinque repliche già concluse sono preservate; la ripresa usa gli stessi "
            "eseguibili e input ma riduce i container attivi da 32 a 18. "
            "`external_interruption` ed `environment_epoch` distinguono causa e condizioni "
            "nei dati individuali. Il fallimento resta nel denominatore operativo e nei costi, "
            "senza interpretarlo come guasto intrinseco dell'orchestrazione.",
            "Le due CA dei tenant, inizialmente lasciate spente dall'operatore, sono "
            "necessarie all'enrollment di ogni sessione MCP. Un errore HTTP e "
            "un'interruzione preventiva per il ripristino rimangono nei costi. "
            "Il successivo gruppo di 20 container include le CA e due riletture "
            "autenticate hanno verificato entrambi i tenant, tra finestre misurate. "
            "Il tempo del controller del tentativo interrotto include la pausa di "
            "ripristino: launcher_wall_seconds resta null, workflow_seconds è osservato.",
        ]
    text += [
        "",
        "Le latenze della tabella riguardano i run completati. `attempts.csv` conserva anche "
        "i fallimenti; `summary.json` riporta separatamente i costi osservati di tutti "
        "i tentativi e i denominatori dei mancanti.",
        "`primary-attempts.csv` contiene tutte le dodici osservazioni primarie. "
        "`statistics.csv` distingue first_attempt, completed e all_attempts. "
        "Confrontare solo i tempi dei successi, quando le percentuali di completamento "
        "sono diverse, non dimostra quale percorso sia complessivamente più rapido.",
        "",
        "Il catalogo, il ranking e la scelta ammissibile sono condivisi: CAMEL aggiunge "
        "revisione motivata, chiamate al modello e coordinamento con possibili recuperi. "
        "Queste prove non misurano generazione libera di nuove strategie.",
        "",
        "## Limiti",
        "",
    ]
    text += ["- " + item for item in limitations]
    text += [
        "",
        "## Riproduzione offline",
        "",
        "`records.json` conserva i dati individuali; `summary.json` e i CSV sono calcolati "
        "da questi artefatti. Riferimenti e digest consentono di risalire alle tracce SDK, "
        "agli eventi metrici e alle ricevute native. Non servono nuove chiamate al modello "
        "o scritture Fabric per ricalcolare le statistiche.",
        "",
    ]
    (output / "report.md").write_text("\n".join(text))
    save(
        output / "manifest.json",
        {str(p.relative_to(output)): sha(p) for p in sorted(output.iterdir()) if p.is_file()},
    )
    print(
        json.dumps(
            dict(
                status="analyzed",
                observed_slots=12,
                completed=summary["completed_runs"],
                attempts=len(attempts),
                cells=4,
            )
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    analyze(**vars(parser.parse_args()))
