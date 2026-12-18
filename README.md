# Thesis Agents

A research prototype for explainable Cyber Threat Intelligence (CTI), built
with CAMEL agents, typed evidence contracts, MCP tools, semantic reasoning,
and Hyperledger Fabric.

The system connects software observations to known vulnerabilities, compares
countermeasures against tenant policies, and records a traceable recommendation
or a justified abstention. Countermeasures are evaluated in **dry-run** mode;
the prototype does not apply software updates or configuration changes.

The project includes:

- OpenTelemetry, SBOM, and CTI evidence acquisition and validation.
- Agent orchestration with explicit dependencies and validated output artifacts.
- Native ranking and semantic validation through the **MCP → SaaS → Fabric** path.
- A two-tenant Plack case, a deterministic baseline, and a shared strategy registry.
- Pinned ATT&CK and D3FEND datasets exposed through a read-only MCP service.
- Frozen experimental results that can be verified without running the services.

See [PROGETTO.md](PROGETTO.md) for architecture, experimental findings, and
limitations. That document and the academic reports are written in Italian.

## Requirements

- **Python 3.11 or 3.12.** The dependency lock was verified on Python 3.12 and
  macOS ARM64.
- **Ollama**, or a configured model provider, for CAMEL inference.
- **Docker** and the external CTI/ledger services for real-backend execution.

The first example requires only the Python environment. Ollama, Docker, and
the MITRE datasets are optional until their corresponding workflows are used.
Run the commands below from the repository root unless stated otherwise.

## Quickstart

Create a virtual environment and install the locked dependencies:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip install --no-deps -e .
python -m pip check
```

Keep this virtual environment activated for the Python commands below. Activate
it again when opening another terminal.

Run the built-in Log4j example without a model or external services:

```sh
python main.py --backend-mode mockup --mode fixtures
```

The launcher prints a new run directory under `output/` and the final decision.
Each run preserves its input, evidence, vulnerability report, candidate
strategies, ranking, validation results, decision, and provenance. This example
checks the local contracts using fixed data and mock tools. Use a fresh output
directory for each run when specifying `--output` explicitly.

To inspect the CLI or export the JSON schemas:

```sh
python main.py --help
python main.py --export-schemas /tmp/thesis-agents-schemas
```

Use a new schema export directory for each invocation.

## Execution modes

| Workflow | Inference | Domain services | Purpose |
| --- | --- | --- | --- |
| Mockup with fixtures | None | Local mocks | Quickstart and repeatable contract checks |
| CAMEL with mockup | Configured model | Local mocks | Agent coordination and tool use |
| CAMEL with real backends | Configured model | CTI, preparation, SaaS, and Fabric | Full decision workflow |
| Plack deterministic baseline | None | The same real backends | Comparison with agent orchestration |

`--mode` selects fixtures or CAMEL; `--backend-mode` selects mockup or real
services. The real baseline has its own launcher and is separate from fixture
mode. A real-backend failure does not silently switch to a mock.

## Run CAMEL with Ollama

Start Ollama, then prepare the model defined by the repository's `Modelfile`:

```sh
ollama pull qwen3:4b-instruct
ollama create tesi-qwen3:4b -f Modelfile
cp .env.example .env
```

Set these values in `.env`:

```dotenv
LLM_MODEL=tesi-qwen3:4b
LLM_API_KEY=local
LLM_BASE_URL=http://localhost:11434/v1
LLM_TIMEOUT_SECONDS=300
LLM_TEMPERATURE=0
LLM_MAX_TOKENS=2048
LLM_CONTEXT_TOKENS=16384
```

Launch the four-agent mockup pipeline:

```sh
python main.py --backend-mode mockup --mode camel --workflow pipeline
```

Shell environment variables take precedence over `.env`. The configured context
size must match the model server. This workflow uses actual model inference
while keeping the domain tools simulated. CAMEL is pinned to `0.2.90`; the
project uses MCP SDK version 1.

## Real backends and the Plack case

Real execution requires two companion repositories:

- `agent-based-cti-argumentation-pipeline`: CTI MCP, OWL/ALN generation, and the SaaS bridge.
- `semantic-cti-ledger-argumentation`: Fabric network, contracts, and SaaS services.

The reference deployment uses branch `costa-thesis` in both repositories and
branch `full` for this framework. A fresh clone of this repository supports the
mockup, tests, and offline result verification. It does not include the local
CTI database, deployment credentials, certificates, or operational profiles.

For a new deployment, follow the
[testbed preparation guide](PROGETTO.md#preparare-un-testbed-reale) and adapt
[the backend profile example](config/backends.real.example.json). Configure
the endpoints and environment variables referenced by your profile, then run:

```sh
python main.py --backend-mode real --mode camel --workflow pipeline \
  --backends /path/to/backend-profile.json \
  --input /path/to/telemetry-input.json \
  --output output/real-run-new
```

For the prepared local Plack deployment, start its services using the runbook
below, then choose a launcher:

```sh
python examples/observed-plack/run_baseline.py \
  --profiles output/plack-camel-20261121/profiles \
  --tenant tenant-a --output output/plack-baseline-a-new
```

```sh
python examples/observed-plack/run_community.py \
  --profiles output/plack-camel-20261121/profiles \
  --tenant tenant-a --output output/plack-camel-a-new
```

Repeat with `tenant-b` and a new output directory. Tenant A permits an upgrade;
tenant B prohibits it and permits the secure-generator alternative. The CAMEL
launcher pins the experimental model `tesi-apache-qwen3:4b-32k`, its digest, and
its settings. For a different model or deployment, create new profiles and use
the general launcher above. Real runs can record new Fabric transactions.

<details>
<summary>Restart the existing local Plack testbed</summary>

These commands assume the original containers, volumes, datasets, and ignored
`output/` profiles are already present. They restart services without rebuilding
the ledger or regenerating certificates. Start Docker first. If a container or
profile is missing, use the testbed preparation guide linked above.

```sh
docker start ca.org1.costa.test ca.org2.costa.test \
  orderer0.orderergroup1.orderer.costa.test \
  peer0.org1.costa.test peer1.org1.costa.test \
  peer0.org2.costa.test peer1.org2.costa.test
docker start ccaas_peer{0,1}.org{1,2}.costa.test_consortium_{user-registry,argumentation}_1.0
docker compose --project-name plack-feedback-saas \
  -f output/plack-feedback-20261123/services/compose.saas.json start
```

Brace expansion requires Bash or Zsh. The network has **Org1MSP and Org2MSP,
two peers per organization, one orderer, and the `consortium` channel**. The
SaaS endpoints are `http://127.0.0.1:8801` and `http://127.0.0.1:8802`.

Reuse source gateways if they are already running. Otherwise, start each in a
separate terminal. For CTI, run the following from the companion pipeline
repository, replacing `THESIS_ROOT` with this repository's absolute path:

```sh
THESIS_ROOT=/absolute/path/to/tesi
PYTHONPATH=app/src "$THESIS_ROOT/.venv/bin/python" -m cti_mcp.server \
  --sqlite app/data/cve2owl_20260523_143950.affected.sqlite \
  --dataset-id cve2owl_20260523_143950 --dataset-kind real --port 8003
```

The CTI input must be the actual SQLite database; profiles verify its digest.
Run the remaining gateways from this repository's root:

```sh
python services/otel_gateway/server.py \
  --file output/plack-source-rebinding-20261121/bundle-r2/sources/source-integration/baseline/otel.ndjson \
  --source-id plack-sdk-baseline --acquisition sdk-file --port 8004
```

```sh
python services/sbom_gateway/server.py \
  --sbom output/plack-source-rebinding-20261121/bundle-r2/sources/source-integration/sbom.cdx.json \
  --source-id plack-cpan-installation --sbom-kind provided \
  --service-name observed-plack-session \
  --runtime-package 'Plack::Middleware::Session' \
  --component-ref 'pkg:cpan/Plack-Middleware-Session@0.34' \
  --osv-kind unsupported --port 8005
```

The SBOM binding must match its retained `bom-ref`. These gateways expose
recorded observations and inventory. The stdio domain bridge is started and
stopped by the client; it needs no separate terminal.

The optional monitoring stack can be restarted with:

```sh
docker compose --project-name plack-metrics-20261123 \
  --env-file output/plack-monitoring-services-20261123/.env \
  -f output/plack-monitoring-services-20261123/compose.json start
```

Open [Grafana](http://127.0.0.1:33000/d/plack-runs-v1),
[Prometheus](http://127.0.0.1:39090), or the
[metrics endpoint](http://127.0.0.1:38900/metrics).

</details>

## ATT&CK and D3FEND knowledge service

The service indexes complete pinned releases of ATT&CK Enterprise, Mobile,
and ICS, the D3FEND ontology, and published mappings. Its source URLs and
SHA-256 digests are recorded in the [dataset lock](thesis_agents/data/mitre-datasets-v1.lock.json).

On a new installation, download the pinned sources and build the index:

```sh
python -m thesis_agents.knowledge.acquire --output datasets/mitre-v1
```

The destination must not exist. To verify the source files of an existing snapshot:

```sh
python -m thesis_agents.knowledge.acquire --output datasets/mitre-v1 --verify-only
```

Probe the MCP service without a model or Fabric:

```sh
python -m thesis_agents.knowledge.probe \
  --profile config/mitre-knowledge.stdio.json --output output/mitre-probe-new
```

The stdio profile manages the server lifecycle automatically. To expose the
same snapshot over HTTP instead:

```sh
python -m thesis_agents.knowledge.server \
  --snapshot datasets/mitre-v1 --transport streamable-http --port 8010
```

Use [the HTTP profile](config/mitre-knowledge.http.json) with an HTTP client.
To enable knowledge tools in a CAMEL run, add
`--knowledge-profile config/mitre-knowledge.stdio.json` to the general launcher.
The profile grants `taxonomy_status`, `taxonomy_search`, `taxonomy_read`,
`taxonomy_relations`, and `taxonomy_defenses` to four authorized agent roles.
Retrieved references still require evidence binding and tenant validation before
they can support a recommendation.

## Testing and reproducibility

The locked environment includes development tools:

```sh
python -m pytest -q
ruff check thesis_agents services examples tests
```

The suite currently collects **160 cases**. It uses temporary data, programmed
model responses, and mock services; some tests bind temporary loopback ports.
It does not require paid providers or a live Fabric network. See the
[test selection rationale](PROGETTO.md#test-conservati) for coverage details.
For development with freshly resolved dependencies, use `python -m pip install -e '.[dev]'`.

Verify the frozen experimental results without Docker, inference, or the
companion repositories:

```sh
python -m evaluation.verify_final_bundle
python evaluation/plack-comparison/reproduce.py \
  --results evaluation/plack-comparison/results-20261124 \
  --output /tmp/thesis-agents-plack-recomputed
```

The second command requires a new output directory. It verifies artifact hashes
and recomputes statistics from preserved inputs; it does not rerun the agents.

## Repository layout

| Path | Contents |
| --- | --- |
| `thesis_agents/` | Agents, contracts, orchestration, semantic preparation, MCP clients, and knowledge service |
| `services/` | Evidence gateways, metrics exporter, and experimental adapters |
| `config/` | Backend profiles, tenant policies, and pinned dataset definitions |
| `examples/` | Observed workloads, preparation scripts, and case launchers |
| `tests/` | Regression tests and integration fixtures |
| `evaluation/` | Frozen results, evidence bundles, and verification tools |
| `docs/materiali/` | Academic reports, presentation, fonts, and document generators |
| `output/`, `datasets/`, `archives/` | Local run data, rebuilt datasets, and recovery archives |

Local run outputs, credentials, the MITRE snapshot, and recovery archives are
excluded from Git. Portable experimental packages are retained under `evaluation/`.

## Documentation and reports

- [Project guide](PROGETTO.md): architecture, MCP contracts, experiments, and limitations.
- [Final report (PDF)](docs/materiali/report-finale/Report_AlessandroCosta.pdf)
  and [editable Word version](docs/materiali/report-finale/report.docx).
- [Internship report (PDF)](docs/materiali/relazione-tirocinio/RelazioneFineTirocinio_AlessandroCosta.pdf)
  and [editable Word version](docs/materiali/relazione-tirocinio/RelazioneFineTirocinio_AlessandroCosta.docx).
- [Final result bundle](evaluation/final-results-v1/README.md)
  and [Plack comparison](evaluation/plack-comparison/results-20261124/README.md).

To regenerate the documents, use a separate environment:

```sh
python3.12 -m venv /tmp/thesis-agents-report-venv
/tmp/thesis-agents-report-venv/bin/python -m pip install -r docs/materiali/report-finale/requirements.txt
/tmp/thesis-agents-report-venv/bin/python docs/materiali/report-finale/genera_report.py
/tmp/thesis-agents-report-venv/bin/python docs/materiali/relazione-tirocinio/genera_relazione.py
```

Report evidence is bundled with digests in `evaluation/report-evidence/` and
extracted to a temporary directory when needed. Historical local archives are
retained in `archives/`; inspect them by extracting into a separate directory.

## License

This repository does not currently include a project-wide license file.
Third-party software, datasets, and bundled fonts retain their respective licenses.
