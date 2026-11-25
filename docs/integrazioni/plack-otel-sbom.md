# Plack: integrazione OTel e SBOM

Il workload Plack è collegato ai tool HTTP di telemetria e supply chain.
Il collaudo del 20 novembre 2026 acquisisce nuove osservazioni, interroga il
CTI reale tramite MCP e pubblica gli artefatti del framework. Per i due tenant
la fonte baseline è comune, mentre directory, run ID e policy sono distinti.
Non è ancora un'esecuzione delle comunità CAMEL o della validazione semantica.

## Fonti e collegamenti

`integrate_sources.py` prepara una nuova installazione locale dal lock CPAN
esistente ed esegue il workload nelle configurazioni baseline e workaround.
Ogni processo completa sei richieste tramite `Plack::Test::MockHTTP`, con tre
sessioni create e riprese. I 19 controlli Perl del generatore vengono eseguiti.
Non viene aperto un endpoint applicativo di rete.

Un osservatore Python **esterno al processo Perl** usa OpenTelemetry SDK 1.44.0
e l'encoder OTLP ufficiale per esportare sei log per configurazione. Non è una
strumentazione SDK Perl né un Collector. L'evento conserva il timestamp della
richiesta nativa; `observedTimeUnixNano` indica quando l'osservatore la acquisisce,
dopo la fine del processo. La finestra della query usa quest'ultimo tempo.
La distinzione segue i [campi del modello OTel](https://opentelemetry.io/docs/specs/otel/logs/data-model/)
e le [API SDK Python](https://opentelemetry-python.readthedocs.io/en/latest/sdk/_logs.html).

Gli attributi resource dichiarano servizio, istanza, pacchetto e versione letti
dal report verificato, origine dell'osservatore, hash del report e del modulo
caricato. Il log contiene anche il puntatore alla richiesta nativa. Il gateway
esistente filtra istanza, pacchetto e finestra, senza estrazione dal testo libero.
Esposizione di rete e deserializzazione restano `null`; i permessi dei tenant
non diventano attributi runtime o capacità concesse dalla telemetria.

La SBOM è generata automaticamente dal lock e dall'inventario della nuova
installazione: 39 distribuzioni CPAN, inclusi prerequisiti di build e test.
Il manifesto dell'installazione e i file presenti vengono confrontati prima
della generazione. Per Session, State e Crypt::SysRandom viene inoltre
confrontato il modulo caricato con il contenuto dell'archivio sorgente fissato.
Gli hash degli archivi sono nelle referenze `distribution`; gli hash dei
moduli caricati sono nelle proprietà e nel manifesto di correlazione.
Non si confondono il digest del tar e quello del file `.pm`.

Il documento viene validato con lo [schema ufficiale CycloneDX 1.6](https://github.com/CycloneDX/specification/blob/1.6/schema/bom-1.6.schema.json),
SHA-256 `3e92dddbc30cf7f6a02b80f0942b1a4cfd4fb1c26f1dfc4310afa9d613cafb93`.
Il generatore è locale e specifico del workload; non dichiara una scansione
completa dell'host, di Perl core o delle dipendenze dell'osservatore, né un
grafo completo delle dipendenze.

Il binding dell'operatore collega `Plack::Middleware::Session` al componente
`pkg:cpan/Plack-Middleware-Session@0.34`. Il PURL identifica la distribuzione,
mentre il nome runtime identifica il modulo. È il formato senza namespace
ammesso dalla [definizione CPAN PURL](https://github.com/package-url/purl-spec/blob/main/types/cpan-definition.json).
L'adapter accetta intenzionalmente questo sottoinsieme, senza alias automatici,
qualifier o namespace autore.

## Copertura OSV e compatibilità

Alla verifica del 20 novembre, CPAN non compare nel
[registro ecosistemi OSV](https://github.com/google/osv.dev/blob/master/osv/ecosystems/_ecosystems.py)
né nella [mappatura dei PURL](https://github.com/google/osv.dev/blob/master/osv/purl_helpers.py).
L'adapter CPAN dichiara quindi `osv_kind: unsupported`, `osv_url: null` e
`pages: []`, senza richieste OSV. Questo significa copertura indisponibile,
non assenza di vulnerabilità. Non viene usato un nome Maven per interrogare CPAN.
Le copie consultate sono conservate con digest nelle evidenze.

Il nuovo contratto è `sbom-cpan-v1`, backend `sbom-cpan-http-v1`.
Il contratto Maven `sbom-osv-v1` conserva endpoint, paginazione e serializzazione
precedenti; per Maven una risposta senza pagine continua a essere rifiutata.
Il client controlla query, source ID, modalità e hash della SBOM configurata.
Gli snapshot CPAN con pagine OSV, modalità live/mock o contratto Maven vengono
rifiutati. Il contesto per CountermeasureAgent esplicita la copertura mancante.
`RealSources` ammette una SBOM fornita con copertura OSV non supportata;
continua a rifiutare SBOM demo e OSV mock in modalità reale.

## Collaudo e risultati

Prova definitiva: `output/plack-otel-sbom-20261120/run-r2/` e
`http-check-r3/`. Le prove preliminari restano conservate come diagnostica.
`check_sources.py` ospita gateway HTTP reali su porte loopback temporanee,
usa i client del framework e avvia il backend CTI esterno in un processo
separato tramite MCP stdio. La query usa il nome osservato immutato e il
dataset reale fissato a SHA-256
`e3566009408385c7aea7901a9e6499132f0ae4bb07ccbd80d22e2171e5f7990c`.
Il matching rimane nel backend esterno; gli agenti non ne importano il motore.

Tre sessioni del framework sono state verificate: baseline A, baseline B e
workaround A come controllo distinto. Tutte osservano Session 0.34 e ottengono
dal CTI `CVE-2025-40923`; il workaround non modifica la versione installata.
I due tenant baseline condividono i byte OTel, i selettori e gli evidence ID.
Gli hash degli snapshot acquisiti separatamente differiscono, perché il
timestamp di acquisizione del gateway è distinto. Il tenant B conserva il
divieto dichiarato di upgrade. Non sono stati interrogati i servizi di ranking,
validazione, provenance o Fabric, né effettuate chiamate LLM.
Il collaudo disabilita esplicitamente i backend strategici non utilizzati.
Passati 19 controlli Perl, 86 test Python mirati e l'intera suite di 766 test,
con due warning RDFLib preesistenti. Ruff e `git diff --check` passati.

I contesti semantici preparati nel passo precedente restano riferiti alle loro
istanze originali. Prima della distribuzione occorre collegare esplicitamente
i nuovi evidence ID e le nuove istanze ai profili dei tenant, conservando la
provenienza della prova separata di upgrade. L'integrazione delle fonti non
trasforma quella prova in un aggiornamento applicato al workload baseline.

## Riproduzione

Dalla radice del progetto, con l'ambiente del framework disponibile:

```sh
.venv/bin/python -m pip install --target output/plack-observer-deps \
  -r examples/observed-plack/requirements-otel.lock

curl --fail --location \
  https://raw.githubusercontent.com/CycloneDX/specification/1.6/schema/bom-1.6.schema.json \
  --output output/plack-bom-1.6.schema.json

PYTHONPATH=output/plack-observer-deps .venv/bin/python \
  examples/observed-plack/integrate_sources.py \
  --output output/plack-sources-new \
  --archive-cache output/plack-observed-workload-20261119/archive-cache \
  --schema output/plack-bom-1.6.schema.json

PYTHONPATH=. .venv/bin/python examples/observed-plack/check_sources.py \
  --sources output/plack-sources-new --output output/plack-sources-check-new \
  --cti-src /Users/reucalion/Desktop/agent-based-cti-argumentation-pipeline/app/src \
  --sqlite /Users/reucalion/Desktop/agent-based-cti-argumentation-pipeline/app/data/cve2owl_20260523_143950.affected.sqlite
```

Le directory di output devono essere nuove. Le wheel fissate sono anche in
`python-wheels/` delle evidenze per installazione offline su piattaforma compatibile.
Gli schemi vengono verificati tramite digest prima dell'uso. Il collaudo chiude
i gateway e il processo CTI: i profili con le porte temporanee documentano la
prova, non sono endpoint persistenti per una successiva esecuzione completa.
I repository esterni restano su `costa-thesis`; il framework resta sul branch
`full` già concordato. Nessun cambio di branch è necessario per riprodurre.

Aggiornamento del 21 novembre: completato il
[collegamento delle evidenze ai contesti dei tenant](plack-source-rebinding.md).
Le fonti e le date di acquisizione qui descritte restano invariate.
