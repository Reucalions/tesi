# Prototype CLI: parses options, validates input, and selects execution. CAMEL delegates agent
# collaboration to Workforce; fixture mode checks contracts without inference. Both publish through
# the same ArtifactSession.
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
    # argv=None uses shell arguments; an explicit list lets tests invoke the CLI without starting
    # another process. Return 0 or 1 as the shell exit code.
    parser = argparse.ArgumentParser(description="Prototipo CAMEL per il caso Log4j")
    # mode selects LLM use; workflow selects CAMEL task organization. --workflow takes effect only
    # when Workforce actually starts.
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
        # Schemas describe contracts and can be exported without a model, credentials, or analysis
        # session. This branch exits immediately afterward.
        if args.export_schemas:
            args.export_schemas.mkdir(parents=True, exist_ok=True)
            schemas = {
                "input": StaticTelemetry,
                "telemetry_input": TelemetryInput,
                **ARTIFACT_SCHEMAS,
            }
            for name, schema in schemas.items():
                path = args.export_schemas / f"{name}.schema.json"
                # Exclusive mode 'x' creates a new file and fails if it exists, preventing
                # overwrites.
                with path.open("x", encoding="utf-8") as stream:
                    json.dump(schema.model_json_schema(), stream, indent=2)
                    stream.write("\n")
            print(f"Schemi esportati: {args.export_schemas.resolve()}")
            return 0
        # Load only .env in the current directory, without searching parents. override=False
        # preserves variables already set in the shell.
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
        # Fixture mode requires neither model configuration nor LLM credentials.
        settings = ModelSettings.from_env() if args.mode == "camel" else None
        # importlib.resources locates fixtures in installed packages without depending on the script
        # path. --input selects a different case.
        content = (
            args.input.read_text()
            if args.input
            else (files("thesis_agents").joinpath("data/log4j_case.json").read_text())
        )
        # Validate before creating a session: malformed input must not start a run with partial data
        # or unknown fields.
        schema = TelemetryInput if telemetry_http else StaticTelemetry
        case = schema.model_validate_json(content)
        # UTC makes timestamps interpretable across time zones; the random suffix also distinguishes
        # runs started within the same second.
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
        # Deferred imports load CAMEL orchestration only when needed. Flush output so the artifact
        # destination is visible immediately.
        with (
            connect_backends(session, backends),
            connect_knowledge(knowledge, output, session.run_id),
        ):
            if settings:
                from thesis_agents.orchestration.workforce import run_camel

                # Pass a factory so Workforce can create agent backends without knowing how the
                # model, endpoint, and credential are configured.
                decision = run_camel(session, settings.create_backend, workflow=args.workflow)
            else:
                from thesis_agents.fixtures import run_fixtures

                decision = run_fixtures(session)
        print(f"Esito: {decision.status}; strategia: {decision.selected_strategy_id or 'nessuna'}")
        print("Creati gli 8 artefatti JSON e la copia dell’input.")
        return 0
    except (ValueError, OSError, RuntimeError, ImportError) as exc:
        # Handled errors become stderr messages and exit code 1. Partial artifacts may help diagnose
        # failures; retain them and do not turn execution failure into a domain decision.
        print(f"Errore: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    # Also support python -m thesis_agents.main with the same exit codes.
    raise SystemExit(main())
