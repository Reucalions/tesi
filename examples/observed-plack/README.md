# Workload Perl osservato: Plack Session

La raccolta comparativa del 24 novembre è conclusa: 12 slot osservati,
11 workflow completati e uno slot esaurito, con tutti i 16 tentativi conservati.
[Protocollo](../../docs/integrazioni/plack-repliche-comparative.md),
[sintesi](../../docs/tecnica/plack-sintesi-sperimentale.md) e
[risultati/PDF riproducibili](../../evaluation/plack-comparison/results-20261124/README.md).
La continuazione scelta dall'utente usa
`evaluation/plack-comparison/continue_collection.py` con i launcher originali
fissati; non eseguire nuovamente il runner su una campagna già chiusa.

Piccola applicazione PSGI per il caso CVE-2025-40923. Esegue realmente
`Plack::Middleware::Session` **0.34** in due processi distinti:

- `baseline`: generatore originale della libreria;
- `workaround`: override di `sid_generator` con `Crypt::SysRandom` **0.007**.

Qui `baseline` indica soltanto la configurazione originale del generatore.
Non implementa la baseline deterministica del futuro confronto con CAMEL.

Il raccordo D3FEND/ATT&CK è documentato nella
[guida alle tassonomie](../../docs/integrazioni/plack-tassonomie.md).
`annotate_scenario.py` produce un nuovo bundle con annotazioni versionate e
binding canonici; conserva osservazioni, ontologie e policy del bundle padre.

Il workaround converte 20 byte del sistema in 40 caratteri esadecimali,
compatibili con il validatore originale. Un errore o una lettura non valida
interrompe la generazione. Non modifica i sorgenti della dipendenza.

L'[avviso del CPAN Security Group](https://lists.security.metacpan.org/cve-announce/msg/31223483/)
descrive il difetto e questo tipo di override. L'API della sorgente di entropia
è documentata in [Crypt::SysRandom](https://metacpan.org/pod/Crypt::SysRandom).

## Esecuzione

Verificato su macOS arm64 con Perl **5.42.2**, Plack **1.0057**, Python 3.11
e compilatore C locale. Il lock conserva 39 distribuzioni, relativi SHA-256
e un sottoinsieme congelato dell'indice CPAN. Include dipendenze di build:
non sono tutte componenti caricate durante le richieste.

Dalla radice del framework, con accesso HTTPS a CPAN per il primo download:

```sh
.venv/bin/python examples/observed-plack/prepare.py \
  --output output/plack-local-new-run
```

Ogni destinazione deve essere nuova. Le installazioni restano sotto
`output/.../local/`; non vengono installati moduli globali.
Le variabili Perl che alterano librerie e opzioni di installazione vengono
rimosse dall'ambiente dei processi figli. Non servono Docker o server attivi.

Per riutilizzare gli archivi già conservati, senza nuove risoluzioni o download:

```sh
.venv/bin/python examples/observed-plack/prepare.py \
  --output output/plack-local-offline-new-run \
  --archive-cache output/plack-observed-workload-20261119/archive-cache \
  --offline
```

Anche `mirror/` di una precedente esecuzione riuscita può fungere da cache.
Gli archivi sono verificati prima di essere eseguiti. Su un ambiente Perl
diverso possono mancare prerequisiti core: l'installazione fallisce senza
aggiornare il lock. Le altre piattaforme non sono state collaudate.

## Evidenze prodotte

Ogni configurazione crea tre sessioni e ripete la richiesta con ciascun cookie:
sei richieste, tre risposte con contatore 1 e tre con contatore 2. Sono oggetti
HTTP elaborati dal middleware attraverso `Plack::Test::MockHTTP` nello stesso
processo; nessun listener di rete. Gli identificatori di sessione sono
conservati soltanto come hash nei report.

| File | Contenuto |
| --- | --- |
| `baseline.json`, `workaround.json` | Versione dal modulo caricato, percorsi e hash, identità del processo, richieste e hash dei cookie, chiamate al callback |
| `generator-tests.tap` | 19 verifiche Perl, inclusi sei guasti di entropia e un guasto durante una richiesta PSGI |
| `installation-inventory.json` | Archivi fissati e 449 file installati nella prova di riferimento; inventario locale, non SBOM CycloneDX |
| `capabilities.json` | Quattro condizioni tecniche verificate nella prova locale, riferimenti alle evidenze e limiti |
| `source_manifest.json` | Comandi, finestre temporali, runtime e digest degli artefatti |
| `application/`, `cpan-lock.json`, `prepare.py` | Copia dei sorgenti effettivamente eseguiti |

Il preparatore verifica hash dei moduli rispetto agli archivi, isolamento delle
dipendenze critiche, freschezza delle osservazioni e corrispondenza fra callback
e cookie. I test dei pacchetti upstream sono saltati durante l'installazione;
i 19 controlli del workload vengono invece eseguiti a ogni preparazione.

`configuration_change_permitted` rimane **ignoto**, da decidere nella policy
del tenant. La procedura di attivazione verificata è l'avvio di un nuovo
processo locale, senza prova di hot reload o autorizzazione al riavvio.
La configurazione sicura viene usata soltanto dal processo dimostrativo separato.

`prepare.py` produce osservazioni JSON native dell'applicazione. Il collegamento
ai gateway è ora disponibile nel preparatore aggiuntivo descritto sotto.
La [nota di integrazione](../../docs/integrazioni/workload-plack-osservato.md)
riporta risultati, prova CTI e limiti.

## Upgrade verificato

[`check_upgrade.py`](check_upgrade.py) prova il passaggio **0.34 → 0.36 nello
stesso prefisso locale**, conservando i file prima/dopo. Il lock aggiuntivo è
[`cpan-upgrade-lock.json`](cpan-upgrade-lock.json). La
[guida dell'upgrade](../../docs/integrazioni/upgrade-plack.md) riporta comandi,
risultati e limiti. L'evidenza prodotta può essere passata a
`prepare_scenario.py --upgrade-evidence` per qualificare i due prerequisiti
tecnici dell'upgrade, senza cambiare i permessi dei tenant.

Il passo seguente è disponibile in
[`prepare_scenario.py`](prepare_scenario.py): collega gli artefatti verificati
ai rimedi canonici e alle policy dei due tenant, con snapshot comune e contesti
distinti. La [guida dei profili](../../docs/integrazioni/profili-plack-tenant.md)
contiene comando, strutture prodotte e attività ancora necessarie prima del run.

## OTel e SBOM

[`integrate_sources.py`](integrate_sources.py) esegue nuovamente il workload,
genera la SBOM CycloneDX validata e usa un osservatore Python esterno con SDK
OpenTelemetry ufficiale. Le dipendenze opzionali sono in
[`requirements-otel.lock`](requirements-otel.lock).
[`check_sources.py`](check_sources.py) verifica il percorso HTTP OTel/SBOM e
CTI MCP con artefatti distinti per i tenant. CPAN dichiara copertura OSV
`unsupported`; il CTI del KG conserva i finding autorevoli.
La [guida OTel/SBOM](../../docs/integrazioni/plack-otel-sbom.md) riporta comandi,
provenienza, risultati e il riallineamento dei contesti ancora da effettuare
prima del ranking e della validazione reali.

Il compilatore accetta ora le fonti raccolte tramite `--source-integration`
e `--source-check`: il nuovo [`source_binding.py`](source_binding.py)
ricontrolla la catena OTel/SBOM/CTI e collega istanza ed evidence ID ai contesti.
`--upgrade-reference` rende esplicito il riferimento della prova separata di
upgrade prima di riutilizzarla per una baseline equivalente. La
[guida del collegamento](../../docs/integrazioni/plack-source-rebinding.md)
riporta il comando completo, le verifiche e i limiti.

[`prepare_services.py`](prepare_services.py) prepara compose e profili delle
fonti e dei due bridge usando l'immagine SaaS per ID immutabile, con chiavi,
MSP, peer, porte e volumi distinti. La
[guida dei servizi attivi](../../docs/integrazioni/plack-servizi-attivi.md)
documenta avvio e collaudo del testbed separato, servizi disponibili e attività
necessarie prima del ranking e della validazione reali.


## Primo percorso nativo Plack

Il [collaudo reale A/B](../../docs/integrazioni/plack-primo-percorso-nativo.md)
è concluso. `prepare_native.py` prepara il checkpoint da KG e catalogo curato
senza inventare score; `deploy_native_config.py` compila i file di deployment;
`run_native.py` pubblica/rilegge le ontologie tramite tool e conduce ranking,
validazione, selezione e finalizzazione. `verify_native.py` rilegge i run salvati
e verifica idempotenza e rifiuti attesi. Configurazioni del primo collaudo in
`output/plack-native-20261121/services/`; per il deployment corrente vedere
la sezione sul feedback sotto. Questo è un preflight dell’operatore,
senza inferenza o applicazione di mitigazioni.

## Comunità CAMEL sul caso fissato

[`prepare_communities.py`](prepare_communities.py) verifica il bundle e genera
profili e input separati per Org1MSP e Org2MSP. [`run_community.py`](run_community.py)
esegue una comunità CAMEL con Ollama locale, conserva richieste e risposte del
modello e usa gli stessi MCP/SaaS/Fabric del collaudo nativo. Le due candidate
restano fissate nel catalogo: il modello ne pubblica le revisioni, mentre
ranking e validazioni restano affidati ai backend reali.

[`verify_communities.py`](verify_communities.py) verifica checkpoint, chiamate,
contesti consegnati al modello e isolamento dei tenant.
[`reread_communities.py`](reread_communities.py) riapre sessioni MCP per le
riletture, la ripetizione idempotente e il rifiuto di finalizzazione cross-tenant.
La [guida delle comunità](../../docs/integrazioni/plack-comunita-camel.md)
riporta parametri, prove e limiti. Le azioni sono sempre in dry-run.

## Baseline deterministica

[`run_baseline.py`](run_baseline.py) usa gli stessi profili A/B delle comunità
e acquisisce nuovamente le fonti reali, con un controllore a sequenza fissa.
Il catalogo operatore è preservato; preparazione, ranking, validazione,
selezione e finalizzazione riusano le sessioni native. Non vengono creati
agenti o backend LLM. Ogni invocazione è tracciata con fase, digest ed esito.

[`verify_baseline.py`](verify_baseline.py) confronta i nuovi run con i riferimenti
CAMEL congelati: ingressi, fatti osservati, candidate, grafi, score, validazioni
e scelte. Le nuove finalizzazioni sono verificate anche tramite il comando
di rilettura comune alle due modalità. La
[guida della baseline](../../docs/integrazioni/plack-baseline-deterministica.md)
riporta comandi, risultati e limiti del confronto di integrazione.


## Registro condiviso e riuso

`prepare_registry_reuse.py` pubblica le candidate accettate di A e recupera
versioni esatte da B tramite i nuovi tool MCP. Materializza il catalogo di
riuso senza cambiare le policy di B. `run_baseline.py` riconosce questo input
e produce un run `plack-registry-reuse-v1`, distinto dalle repliche comparative.
`verify_registry_reuse.py` verifica requisiti, versioni, digest, nuova decisione
e provenance; `reread_registry.py` verifica a freddo idempotenza e immutabilità.

Il collaudo è in `output/plack-registry-20261122/`: pubblicazioni riuscite e
profili in `registry-r2/`, nuovo run in `tenant-b-reuse-r1/`. Il deployment
del registro è conservato in `services/compose.{saas,ranking}.json`; quello
corrente è nella directory del feedback, con volumi dati precedenti riusati.
I test dei servizi SaaS devono usare una copia isolata dei sorgenti: alcuni test
preesistenti cancellano dati dimostrativi locali e rigenerano il benchmark.
Dettagli e limiti nella [guida del registro](../../docs/integrazioni/plack-registro-strategie.md).

## Feedback sul riuso

`prepare_feedback_cycle.py` registra gli esiti nativi della precedente
finalizzazione di B e prepara un catalogo che riferisce le versioni esatte
di A e i feedback immutabili. `run_baseline.py` esegue una nuova valutazione
completa e produce un run `plack-feedback-revalidation-v1`.
`finish_feedback_cycle.py` pubblica la versione riqualificata di B e verifica
origine, commit e idempotenza; `--readback-of` permette la verifica a freddo.
Una valutazione ulteriore richiede una nuova `--derived-version`.
`verify_feedback_cycle.py` verifica digest, contesto, esiti e cronologia.

Il collaudo è in `output/plack-feedback-20261123/`: profili in `cycle-r1/`,
run in `tenant-b-feedback-r1/`, nuova versione in `publication/`.
Configurazioni correnti in `services/compose.{saas,ranking}.json`.
La [guida del feedback](../../docs/integrazioni/plack-feedback-riuso.md)
distingue la riqualificazione dal cambiamento del contenuto del rimedio.
La prova non appartiene alle 12 repliche del confronto CAMEL/deterministico.

## Composizione predefinita

Il piano versionato `config/plack/composition-plan.json` ordina generatore
SID sicuro sulla 0.34 e upgrade a 0.36 con override conservato.
`assess_composition.py` usa due nuovi run nativi, verifica le prove locali
di compatibilità e rilegge le finalizzazioni tramite MCP prima di pubblicare
la valutazione locale. A accetta la sequenza; B accetta il primo passo ma
rifiuta l'upgrade e l'intero piano. Nessuna azione è applicata.

`verify_composition.py` verifica la ripetizione indipendente, gli input, i
risultati e la provenance locale collegata ai record Fabric dei componenti.
Non viene pubblicata una nuova decisione composta sul ledger. Prove separate
dalle repliche comparative in `output/plack-composition-20261123/`.
La [guida della composizione](../../docs/integrazioni/plack-composizione.md)
riporta contratto, comandi e limiti. Il deployment dei servizi rimane quello
del task feedback, senza modifiche a immagini o volumi.

## Metriche e dashboard

I launcher CAMEL e deterministico accettano `--metrics-config`,
`--metrics-scope` e `--metrics-registry`. Producono eventi, riepilogo JSON
e gauge Prometheus per run, fasi, tool, LLM, memoria campionata e finestre
Fabric. `prepare_monitoring.py` prepara un progetto separato con exporter
in sola lettura, Prometheus e Grafana; `verify_monitoring.py` verifica la
raccolta e le query effettive. Dashboard locale:
[Plack](http://127.0.0.1:33000/d/plack-runs-v1).

`import_metrics.py` recupera solo misure presenti nelle prove storiche;
`collect_metrics.py` esporta riepiloghi selezionati in JSON e CSV.
I nuovi collaudi usano `metrics_smoke` e restano separati dalle 12 repliche
comparative. Mancanti e retry interni SDK non osservati rimangono ignoti.
La [guida delle metriche](../../docs/integrazioni/plack-metriche-dashboard.md)
documenta comandi, copertura e limiti dell'attribuzione Fabric.
