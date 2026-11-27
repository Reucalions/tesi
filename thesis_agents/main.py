# CLI del prototipo: interpreta le opzioni, valida l'input e sceglie l'esecuzione.
# Non implementa la collaborazione fra agenti: nella modalità camel questa viene
# delegata alla Workforce. La modalità fixtures serve invece a provare i contratti
# senza inferenza. Entrambe producono artefatti attraverso la stessa ArtifactSession.
import argparse
import json
import sys
from datetime import UTC, datetime
from importlib.resources import files
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv

from thesis_agents.backends import BackendSettings, connect_backends
from thesis_agents.config import ModelSettings
from thesis_agents.orchestration.artifacts import ARTIFACT_SCHEMAS, ArtifactSession
from thesis_agents.schemas import StaticTelemetry
from thesis_agents.schemas.telemetry_source import TelemetryInput
from thesis_agents.telemetry.settings import TelemetryHTTPSettings
from thesis_agents.tools.sbom_http import SupplyChainHTTPSettings


def main(argv: list[str] | None = None) -> int:
    # argv=None usa gli argomenti della shell; una lista esplicita permette ai test
    # di invocare la CLI senza avviare un processo. Il risultato è 0 o 1 per la shell.
    parser = argparse.ArgumentParser(description="Prototipo CAMEL per il caso Log4j")
    # mode decide se usare un LLM; workflow decide come CAMEL organizza i task.
    # --workflow ha effetto solo quando viene effettivamente avviata la Workforce.
    parser.add_argument("--mode", choices=("camel", "fixtures"), default="camel")
    parser.add_argument(
        "--backend-mode",
        choices=("mockup", "real"),
        help="Switch dei backend della stessa applicazione; indipendente da --mode e dai branch",
    )
    parser.add_argument("--workflow", choices=("pipeline", "auto"), default="pipeline")
    parser.add_argument(
        "--backends", type=Path, help="Profilo JSON dei backend; default mock locali"
    )
    parser.add_argument(
        "--knowledge-profile",
        type=Path,
        help="Profilo MCP informativo MITRE opzionale, indipendente dal caso CTI",
    )
    parser.add_argument(
        "--input", type=Path, help="JSON StaticTelemetry o TelemetryInput secondo il profilo"
    )
    parser.add_argument(
        "--output", type=Path, help="Cartella vuota; default: output/<timestamp>-<id>"
    )
    parser.add_argument(
        "--export-schemas", type=Path, help="Esporta JSON Schema senza eseguire agenti"
    )
    args = parser.parse_args(argv)
    try:
        # Gli schemi descrivono i contratti, quindi possono essere esportati anche
        # senza modello, credenziali o una sessione di analisi. Questo ramo termina qui.
        if args.export_schemas:
            args.export_schemas.mkdir(parents=True, exist_ok=True)
            schemas = {
                "input": StaticTelemetry,
                "telemetry_input": TelemetryInput,
                **ARTIFACT_SCHEMAS,
            }
            for name, schema in schemas.items():
                path = args.export_schemas / f"{name}.schema.json"
                # «x» crea un file nuovo e fallisce se esiste già: evita sovrascritture.
                with path.open("x", encoding="utf-8") as stream:
                    json.dump(schema.model_json_schema(), stream, indent=2)
                    stream.write("\n")
            print(f"Schemi esportati: {args.export_schemas.resolve()}")
            return 0
        # Legge solo .env nella directory corrente, senza cercare nei genitori.
        # override=False preserva eventuali variabili già impostate nella shell.
        load_dotenv(Path.cwd() / ".env", override=False)
        from thesis_agents.knowledge.agent_tools import connect_knowledge
        from thesis_agents.knowledge.client import KnowledgeProfile

        knowledge = (
            KnowledgeProfile.load(args.knowledge_profile) if args.knowledge_profile else None
        )
        if knowledge is not None and args.mode != "camel":
            raise ValueError("MITRE knowledge tools require mode=camel; fixtures remains offline")
        if args.backend_mode == "real":
            from thesis_agents.execution_profiles import RealExecutionProfile
            from thesis_agents.execution_runtime import run_real

            if args.mode != "camel":
                raise ValueError("backend-mode=real requires mode=camel; fixtures uses mock data")
            if not args.backends or not args.input:
                raise ValueError("backend-mode=real requires --backends and --input")
            profile = RealExecutionProfile.load(args.backends)
            if knowledge is not None:
                if profile.knowledge is not None and profile.knowledge != knowledge:
                    raise ValueError("Conflicting informational knowledge profiles")
                profile = profile.model_copy(update={"knowledge": knowledge})
            case = TelemetryInput.model_validate_json(args.input.read_bytes())
            settings = ModelSettings.from_env()
            stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
            output = args.output or Path("output") / f"{stamp}-{uuid4().hex[:8]}"
            result = run_real(
                profile,
                case,
                output,
                settings.create_backend,
                workflow=args.workflow,
                model=settings.model,
            )
            print(f"Backend: real | Modalità: camel | Output: {output.resolve()}")
            print(
                f"Esito: {result['status']}; raccomandazione: {result['recommendation']}; "
                f"finalizzazione condivisa: {result['shared_finalization']}"
            )
            return 0
        backends = BackendSettings.load(args.backends) if args.backends else None
        if args.backend_mode == "mockup":
            from thesis_agents.execution_profiles import require_mockup

            require_mockup(backends)
        telemetry_http = backends and isinstance(backends.telemetry, TelemetryHTTPSettings)
        if telemetry_http and not args.input:
            raise ValueError("Il profilo OpenTelemetry richiede --input con selettore e finestra")
        if (
            args.mode == "fixtures"
            and backends
            and (
                backends.remote_backends()
                or telemetry_http
                or isinstance(backends.countermeasure_input, SupplyChainHTTPSettings)
            )
        ):
            raise ValueError(
                "La modalità fixtures richiede backend locali; usa mcp.probe o mode=camel"
            )
        # In modalità fixtures non si richiedono configurazione o credenziali LLM.
        settings = ModelSettings.from_env() if args.mode == "camel" else None
        # importlib.resources trova la fixture anche quando il package è installato,
        # senza dipendere dal percorso dello script. --input consente un caso diverso.
        content = (
            args.input.read_text()
            if args.input
            else (files("thesis_agents").joinpath("data/log4j_case.json").read_text())
        )
        # La validazione precede la creazione della sessione: un input malformato
        # non deve iniziare un run con dati parziali o campi non riconosciuti.
        schema = TelemetryInput if telemetry_http else StaticTelemetry
        case = schema.model_validate_json(content)
        # UTC rende il timestamp interpretabile su macchine in fusi orari diversi;
        # il suffisso casuale distingue anche due run avviati nello stesso secondo.
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        output = args.output or Path("output") / f"{stamp}-{uuid4().hex[:8]}"
        session = ArtifactSession(
            case, output, mode=args.mode, model=settings.model if settings else None
        )
        backend_mode = args.backend_mode or ("configured" if args.backends else "mockup")
        execution = {
            "backend_mode": backend_mode,
            "inference_mode": args.mode,
            "workflow": args.workflow,
            "run_id": session.run_id,
        }
        (output / "execution.json").write_text(json.dumps(execution, indent=2) + "\n")
        print(f"Backend: {backend_mode}", flush=True)
        print(f"Modalità: {args.mode} | Output: {output.resolve()}", flush=True)
        # Gli import differiti caricano l'orchestrazione CAMEL solo quando serve.
        # Una stampa con flush rende subito visibile dove finiranno gli artefatti.
        with (
            connect_backends(session, backends),
            connect_knowledge(knowledge, output, session.run_id),
        ):
            if settings:
                from thesis_agents.orchestration.workforce import run_camel

                # Si passa una factory: la Workforce può costruire i backend dei vari
                # agenti senza conoscere come modello, endpoint e chiave sono configurati.
                decision = run_camel(session, settings.create_backend, workflow=args.workflow)
            else:
                from thesis_agents.fixtures import run_fixtures

                decision = run_fixtures(session)
        print(f"Esito: {decision.status}; strategia: {decision.selected_strategy_id or 'nessuna'}")
        print("Creati gli 8 artefatti JSON e la copia dell’input.")
        return 0
    except (ValueError, OSError, RuntimeError, ImportError) as exc:
        # Gli errori gestiti diventano un messaggio su stderr e un exit code 1.
        # La sessione può aver scritto artefatti parziali utili a capire il fallimento;
        # questo ramo non li cancella e non trasforma un fallimento in una decisione.
        print(f"Errore: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    # Supporta anche «python -m thesis_agents.main» con gli stessi codici di uscita.
    raise SystemExit(main())
