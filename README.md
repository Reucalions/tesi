# Thesis Agents

Prototipo di Cyber Threat Intelligence con agenti CAMEL, fonti OpenTelemetry,
SBOM e CTI, validazione semantica e operativa, servizi MCP e Hyperledger Fabric.
Il risultato è una raccomandazione motivata e verificabile; le contromisure
sono valutate in dry-run.

La spiegazione del progetto, dell'architettura e della sperimentazione è in
[PROGETTO.md](PROGETTO.md). Questo README raccoglie installazione e avvio.

## 1. Installazione

Usare Python 3.11 o 3.12. Eseguire i comandi dalla radice del repository.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip install --no-deps -e .
python -m pip check
```

Per uno sviluppo con dipendenze risolte nuovamente:

```sh
python -m pip install -e '.[dev]'
```

Il lock descrive l'ambiente verificato; CAMEL è fissato a 0.2.90 e MCP usa
la serie 1. Docker e Ollama servono alle modalità reali, non alla prima prova.

## 2. Prima prova senza servizi o modello

```sh
.venv/bin/python main.py --backend-mode mockup --mode fixtures
```

Il comando usa dati prefissati e tool locali. La directory del nuovo run è
stampata dal launcher sotto `output/`. Contiene input, evidenze, candidate,
decisione e provenienza. Non dimostra un'esecuzione LLM o Fabric.

Per vedere le opzioni e i contratti:

```sh
.venv/bin/python main.py --help
.venv/bin/python main.py --export-schemas /tmp/tesi-schemas
```

## 3. Agenti CAMEL con Ollama e backend mock

Installare Ollama e scaricare il modello usato dal Modelfile:

```sh
ollama pull qwen3:4b-instruct
ollama create tesi-qwen3:4b -f Modelfile
cp .env.example .env
```

Compilare `.env`:

```dotenv
LLM_MODEL=tesi-qwen3:4b
LLM_API_KEY=local
LLM_BASE_URL=http://localhost:11434/v1
LLM_TIMEOUT_SECONDS=300
LLM_TEMPERATURE=0
LLM_MAX_TOKENS=2048
LLM_CONTEXT_TOKENS=16384
```

```sh
.venv/bin/python main.py --backend-mode mockup --mode camel --workflow pipeline
```

Ollama deve essere in esecuzione. La shell prevale su `.env`; contesto del
modello e configurazione devono coincidere. Questo percorso usa agenti reali
con servizi di dominio mock.

## 4. Testbed reale Plack con due organizzazioni Fabric

Il testbed locale già predisposto utilizza due copie esterne del software:

- `agent-based-cti-argumentation-pipeline`: CTI MCP, generazione OWL/ALN e bridge SaaS;
- `semantic-cti-ledger-argumentation`: rete Fabric, contratti e SaaS.

Entrambe restano su `costa-thesis`; il framework utilizza il branch `full`
concordato. I backend si selezionano tramite profili, senza cambiare branch.
La configurazione locale richiede quei repository, il KG effettivo, immagini,
certificati e volumi esistenti. Un clone di questo solo repository consente
prova mock, test e ricalcolo offline; non contiene tutte le dipendenze private
del deployment reale.

### Riavvio dei container già creati

Avviare Docker Desktop. I comandi seguenti riavviano la rete Costa esistente,
senza ricreare ledger o certificati. Se un nome non esiste, occorre preparare
il testbed nei repository esterni come descritto in [PROGETTO.md](PROGETTO.md#preparare-un-testbed-reale).

```sh
docker start ca.org1.costa.test ca.org2.costa.test \
  orderer0.orderergroup1.orderer.costa.test \
  peer0.org1.costa.test peer1.org1.costa.test \
  peer0.org2.costa.test peer1.org2.costa.test
docker start ccaas_peer{0,1}.org{1,2}.costa.test_consortium_{user-registry,argumentation}_1.0
docker compose --project-name plack-feedback-saas \
  -f output/plack-feedback-20261123/services/compose.saas.json start
```

La seconda riga richiede Bash o Zsh per l'espansione delle parentesi graffe.
La topologia comprende **Org1MSP e Org2MSP, due peer per organizzazione,
un orderer e il canale `consortium`**. I due SaaS usano rispettivamente
`http://127.0.0.1:8801` e `http://127.0.0.1:8802`.

Le directory operative in `output/` sono conservate perché contengono profili,
ontologie, il bridge compilato e configurazioni montate dai servizi.

### Gateway delle fonti

Prima di avviare un server, verificare che la porta sia libera; se il servizio
è già attivo, riusarlo. Eseguire ciascun gateway in un terminale dedicato.

Il CTI MCP proviene dal repository della pipeline. Dalla sua radice:

```sh
PYTHONPATH=app/src /Users/reucalion/tesi/.venv/bin/python -m cti_mcp.server \
  --sqlite app/data/cve2owl_20260523_143950.affected.sqlite \
  --dataset-id cve2owl_20260523_143950 --dataset-kind real --port 8003
```

Il percorso dell'interprete è quello dell'installazione locale: adattarlo se
il workspace è diverso. Il dataset deve essere il vero SQLite, non un puntatore
Git LFS. I profili verificano il suo digest.

Dalla radice di questo repository:

```sh
.venv/bin/python services/otel_gateway/server.py \
  --file output/plack-source-rebinding-20261121/bundle-r2/sources/source-integration/baseline/otel.ndjson \
  --source-id plack-sdk-baseline --acquisition sdk-file --port 8004
```

```sh
.venv/bin/python services/sbom_gateway/server.py \
  --sbom output/plack-source-rebinding-20261121/bundle-r2/sources/source-integration/sbom.cdx.json \
  --source-id plack-cpan-installation --sbom-kind provided \
  --service-name observed-plack-session \
  --runtime-package 'Plack::Middleware::Session' \
  --component-ref 'pkg:cpan/Plack-Middleware-Session@0.34' \
  --osv-kind unsupported --port 8005
```

Il binding SBOM deve coincidere con il `bom-ref` del documento conservato.
I gateway espongono osservazioni registrate e inventario verificato; non
producono nuovo traffico applicativo o nuove osservazioni di attacco.

### Eseguire il caso

Il percorso deterministico riacquisisce le fonti e usa ranking, Tiny-ME,
policy e finalizzazione reali, senza un modello:

```sh
.venv/bin/python examples/observed-plack/run_baseline.py \
  --profiles output/plack-camel-20261121/profiles \
  --tenant tenant-a --output output/plack-a-nuovo
```

Ripetere con `tenant-b` e una directory nuova. A consente l'upgrade; B lo
vieta e consente il generatore sicuro. Il bridge stdio parte dal client e si
chiude alla fine: non richiede un terminale proprio.

Per CAMEL, con il modello sperimentale locale già presente:

```sh
.venv/bin/python examples/observed-plack/run_community.py \
  --profiles output/plack-camel-20261121/profiles \
  --tenant tenant-a --output output/plack-camel-a-nuovo
```

Questo launcher fissa `tesi-apache-qwen3:4b-32k`, digest, contesto e timeout
della campagna. Non sostituirlo con il modello mock da 16k. Per un modello o
un ambiente diversi, creare nuovi profili e usare il launcher generale:

```sh
set -a
. output/plack-camel-20261121/profiles/services.env
set +a
```

```sh
.venv/bin/python main.py --backend-mode real --mode camel --workflow pipeline \
  --backends /percorso/profilo-reale.json \
  --input /percorso/telemetry-input.json --output output/run-reale-nuovo
```

I profili di esempio contengono placeholder. Le credenziali rimangono locali;
le esecuzioni reali possono registrare nuove transazioni Fabric. Non occorre
rieseguirle per consultare risultati e report.

### Dashboard opzionale

```sh
docker compose --project-name plack-metrics-20261123 \
  --env-file output/plack-monitoring-services-20261123/.env \
  -f output/plack-monitoring-services-20261123/compose.json start
```

[Grafana](http://127.0.0.1:33000/d/plack-runs-v1),
[Prometheus](http://127.0.0.1:39090), [exporter](http://127.0.0.1:38900/metrics).
I pannelli distinguono repliche comparative, collaudi e dati storici.

## 5. ATT&CK e D3FEND tramite MCP

Lo snapshot completo locale è in `datasets/mitre-v1/`. Per verificarlo:

```sh
.venv/bin/python -m thesis_agents.knowledge.acquire --output datasets/mitre-v1 --verify-only
```

Su una nuova installazione, il seguente comando scarica le fonti esatte del
lock e costruisce l'indice. La destinazione deve essere nuova:

```sh
.venv/bin/python -m thesis_agents.knowledge.acquire --output datasets/mitre-v1
```

Prova informativa senza LLM o Fabric, con output nuovo:

```sh
.venv/bin/python -m thesis_agents.knowledge.probe \
  --profile config/mitre-knowledge.stdio.json --output output/mitre-prova-nuova
```

In stdio il server viene gestito automaticamente. Per condividerlo via HTTP:

```sh
.venv/bin/python -m thesis_agents.knowledge.server \
  --snapshot datasets/mitre-v1 --transport streamable-http --port 8010
```

Per abilitare i cinque tool nei quattro ruoli CAMEL autorizzati aggiungere
`--knowledge-profile config/mitre-knowledge.stdio.json` al comando generale
del caso reale. I profili HTTP e stdio fissano lo stesso snapshot. Le
annotazioni recuperate richiedono ancora binding e validazione sul tenant.

## 6. Test e verifica dei risultati

```sh
.venv/bin/python -m pytest -q
.venv/bin/ruff check thesis_agents services examples tests
```

La suite essenziale contiene **160 casi**, senza provider a pagamento o Fabric
reale; alcuni aprono server temporanei su loopback. Le ragioni della selezione
sono in [PROGETTO.md](PROGETTO.md#test-conservati).

Ricalcolo delle campagne pubblicate senza Docker, modello o repository esterni:

```sh
python3 -m evaluation.verify_final_bundle
python3 evaluation/plack-comparison/reproduce.py \
  --results evaluation/plack-comparison/results-20261124 \
  --output /tmp/tesi-plack-ricalcolo
```

L'output del secondo comando deve essere nuovo.

## 7. Report e archivi

[Report finale PDF](docs/materiali/report-finale/Report_AlessandroCosta.pdf),
[Word](docs/materiali/report-finale/report.docx),
[relazione di tirocinio](docs/materiali/relazione-tirocinio/RelazioneFineTirocinio_AlessandroCosta.pdf).
Il PDF finale ha 40 pagine e usa PT Sans. La relazione di tirocinio occupa
quattro pagine, con frontespizio e logo Poliba seguito da tre pagine sul lavoro
fino alla verifica del mockup, ed è disponibile anche in
[Word](docs/materiali/relazione-tirocinio/RelazioneFineTirocinio_AlessandroCosta.docx).

Per rigenerarlo usare un ambiente documentale separato:

```sh
python3.12 -m venv /tmp/tesi-report-venv
/tmp/tesi-report-venv/bin/python -m pip install -r docs/materiali/report-finale/requirements.txt
/tmp/tesi-report-venv/bin/python docs/materiali/report-finale/genera_report.py
```

Nello stesso ambiente, per rigenerare la relazione di tirocinio:

```sh
/tmp/tesi-report-venv/bin/python docs/materiali/relazione-tirocinio/genera_relazione.py
```

Le fonti numeriche e semantiche necessarie sono raccolte con digest in
`evaluation/report-evidence/`; il generatore le verifica ed estrae in una
directory temporanea. La riproduzione non richiede i vecchi output sparsi.

`archives/` conserva localmente la copia precedente di documentazione e test,
gli esperimenti storici compressi e i manifest della pulizia. Per consultare
un archivio, estrarlo in una directory separata:

```sh
mkdir -p /tmp/tesi-archivio
tar -xzf archives/esperimenti-storici.tar.gz -C /tmp/tesi-archivio
```

Gli archivi e i profili operativi locali sono esclusi da Git. I pacchetti
scientifici in `evaluation/` rimangono conservati con i loro manifest originali.
