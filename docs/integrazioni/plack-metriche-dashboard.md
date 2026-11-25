# Plack: metriche dei run e dashboard

Il punto 7 della [roadmap](../roadmap-plack-attuale.md) aggiunge osservazioni
ai percorsi CAMEL e deterministico, un exporter in sola lettura e Grafana.
Prove in `output/plack-metrics-20261123/`; configurazioni e registro operativo
in `output/plack-monitoring-services-20261123/`.

Dashboard locale: [Plack · CAMEL e deterministico](http://127.0.0.1:33000/d/plack-runs-v1).
[Prometheus](http://127.0.0.1:39090) espone interrogazioni e target;
l'[exporter](http://127.0.0.1:38900/metrics) espone le misure dei run conclusi.
Le porte sono pubblicate sul loopback. Grafana permette la lettura anonima;
la credenziale amministrativa generata rimane nel file locale `.env`, con
permessi 0600, escluso dalle copie della configurazione.

## Raccolta e significato

`config/plack/metrics.json` fissa il contratto, il campionamento RSS a un
secondo e quello Fabric a cinque secondi. I launcher `run_baseline.py` e
`run_community.py` creano `metrics/events.jsonl`, `metrics/summary.json` e
`metrics/summary.prom`. Gli eventi conservano timestamp UTC, tempo monotono
relativo, run, tenant, modalità e ambito. I contratti applicativi sono invariati.
Gli intervalli sono nominali: gli eventi conservano i timestamp effettivi
anche quando l'acquisizione o la schedulazione ritardano un campione.

| Misura | Origine e perimetro |
| --- | --- |
| Workflow | Tempo monotono attorno a `run_real`, inclusi preflight e collegamenti; escluse le acquisizioni metriche iniziale e finale |
| Fasi | Preflight e otto nodi del DAG; CAMEL usa le callback SDK per le prime tre attività e il DAG per le successive |
| Tool | Chiamate degli agenti CAMEL o del controllore deterministico: numero, durata, errore e fase |
| MCP | Audit dei client condiviso e CTI con durata e stato; livello annidato nei tool, da non sommare alle loro durate |
| LLM | Chiamate logiche al backend del modello, durata, errori e token dichiarati dal provider; zero nella baseline senza inferenza |
| Retry e recuperi | Nuovi tentativi delle attività osservati dal coordinatore; recupero se una fase fallita termina poi con successo |
| Memoria | RSS del launcher e somma RSS del launcher con i discendenti presenti al campione |
| Fabric | Campioni prima/durante/dopo e delta dei quattro peer nella finestra; metriche correnti condivise raccolte anche da Prometheus |

La durata del manifest esterno include anche l'osservatore ed è distinta da
`workflow_seconds`. Le fasi CAMEL includono coordinamento e attesa fra invio
dell'attività e risultato, oltre all'inferenza. Durate annidate o sovrapposte
non sono necessariamente additive.

La memoria esclude Ollama già avviato, SaaS, peer e servizi esterni. La somma
RSS può contare pagine condivise più volte; non misura la memoria fisica
esclusiva. Un processo breve o un picco fra campioni può sfuggire. Una fase
breve può avere memoria `null`, pur avendo la durata osservata. Gli errori di
raccolta restano conservati e non diventano zeri.

I retry interni HTTP/SDK non sono strumentati: `transport_retries` rimane
`null` e il relativo indicatore di disponibilità vale zero. Le chiamate LLM
sono logiche, non una stima delle richieste HTTP fisiche. `coverage` indica
la presenza di osservazioni per famiglia; per la chiusura si verificano
separatamente tutte le nove durate dei run completati.

`status` nel nuovo riepilogo indica se l'esecuzione osservata termina senza
eccezione; nell'importazione storica è conservato lo stato del manifest.
Gli esiti applicativi si verificano nel manifest, nel DAG e nelle
finalizzazioni native. L'osservatore non ritenta operazioni applicative.

## Attribuzione Fabric

Le serie `ledger_*`, `endorser_*` e `process_*` raccolte direttamente da
Prometheus appartengono ai servizi condivisi. I pannelli le presentano senza
attribuirle al tenant selezionato. L'orderer usa la porta operativa interna
9443; il deployment applicativo preesistente non cambia.

I delta per run dichiarano
`attribution=all_peer_traffic_in_observation_window`: correlano una finestra,
non dimostrano che tutto il traffico appartenga al run. La stessa transazione
compare su più peer; sommare i quattro contatori non dà le transazioni uniche.
Serie mancanti o contatori diminuiti producono un valore indisponibile con
motivazione. I commit di finalizzazione sono riferimenti puntuali distinti
da queste misure aggregate.

## Ambiti e dati storici

Ogni serie dei run conserva `run_id`, `tenant`, `mode` e `scope`.

| Ambito | Uso |
| --- | --- |
| `historical_integration` | Importazione in sola lettura delle quattro prove storiche A/B CAMEL/deterministiche |
| `metrics_smoke` | Nuove prove del punto 7, inclusi i tentativi falliti |
| `comparative_replication` | Ambito previsto per le 12 repliche del punto 8, ancora da raccogliere |
| `integration` | Valore predefinito per ulteriori collaudi senza ambito specificato |

`import_metrics.py` legge manifest, tracce SDK/controllore, audit MCP e
finalizzazioni. Non modifica i run originali e non ricostruisce RSS, durate
delle fasi o finestre Fabric assenti. Errori e durate dei tool storici CAMEL
non osservati rimangono indisponibili. Le durate LLM storiche derivano dai
timestamp SDK, con origine distinta dai nuovi timer monotoni. Questi dati
non giustificano conclusioni statistiche sulle prestazioni.

Il primo nuovo tentativo deterministico B fallisce nel ranking. `StoreGraph`
è confermato su Org2 al blocco 49; l'immediato endorsement `RankGraph`
incontra Org1 ancora senza quel blocco, producendo risposte/read-write set
discordanti. Il blocco arriva a Org1 circa 0,29 secondi dopo. Tentativo,
errore e blocco valido restano conservati; una nuova esecuzione completa
riesce. Non sono aggiunti retry nascosti o modifiche al backend. Diagnosi e
log sono nella directory delle prove.

Nel nuovo collaudo CAMEL il CountermeasureAgent termina il primo tentativo
senza pubblicare l'artefatto richiesto. Il coordinatore SDK avvia il secondo
tentativo, che pubblica correttamente le candidate: una fase fallita, un retry
e un recupero effettivamente osservati. Questo evento è distinto dall'errore
del primo run deterministico e dai retry interni HTTP non osservati.

## Avvio e uso

Il testbed applicativo resta `output/plack-feedback-20261123/services/`.
Il monitoraggio ha un progetto Compose separato e due volumi nuovi.
Le immagini sono fissate per ID SHA-256, registrati in `images.json`.
L'exporter riusa il runtime Node dell'immagine SaaS con comando esplicito
per il solo server metrico e registro montato in sola lettura.

Per riavviare lo stack già predisposto:

```sh
docker compose --project-name plack-metrics-20261123 \
  --env-file output/plack-monitoring-services-20261123/.env \
  --file output/plack-monitoring-services-20261123/compose.json up -d
```

`prepare_monitoring.py` genera una nuova configurazione dai tre ID immutabili
richiesti. Il provisioning datasource/dashboard usa file `.yaml` con contenuto
JSON; la dashboard usa un file JSON. Il collaudo iniziale ha rilevato che
l'estensione `.json` dei file di provisioning era ignorata: correzione
conservata e riavvio della sola nuova istanza Grafana. Riferimenti primari:
[provisioning Grafana](https://grafana.com/docs/grafana/latest/administration/provisioning/)
e [configurazione Prometheus](https://prometheus.io/docs/prometheus/latest/configuration/configuration/).

Esempio di nuova esecuzione, con destinazione nuova:

```sh
.venv/bin/python examples/observed-plack/run_baseline.py \
  --profiles output/plack-camel-20261121/profiles --tenant tenant-b \
  --output output/plack-metrics-new/tenant-b-deterministic-r1 \
  --metrics-config config/plack/metrics.json --metrics-scope metrics_smoke \
  --metrics-registry output/plack-monitoring-services-20261123/registry
```

Per CAMEL usare `run_community.py` con gli stessi parametri. Catalogo,
snapshot e policy rimangono quelli dei profili verificati. Il registro
accetta lo stesso run solo con byte identici. L'exporter ammette solo letture,
rifiuta collegamenti simbolici e restituisce errore nelle API del registro
se incontra JSON malformati. Il testo metrico è validato anche dallo scrape
effettivo di Prometheus.

Prometheus raccoglie l'exporter ogni due secondi, quattro peer e orderer ogni
cinque. I valori per run sono gauge di esecuzioni concluse; il run attivo
conserva eventi locali e non viene esportato progressivamente. Grafana ha
18 pannelli e filtri per ambito, tenant, modalità e run. La verifica usa
target effettivi e una query della datasource, oltre al caricamento del JSON.

`collect_metrics.py --summary <summary.json> ... --output <nuova-directory>`
esporta un bundle JSON con digest delle fonti e cinque CSV: run, fasi, tool,
MCP e finestre Fabric. I mancanti sono `null` in JSON e celle vuote in CSV.
Bundle del collaudo: `output/plack-metrics-20261123/exports/`.

## Verifica e passo successivo

Collaudo concluso il 23 novembre 2026: Grafana 13.3.1, Prometheus 3.16.0,
sei target attivi, 18 pannelli e query effettiva della datasource verificata.
I due nuovi run B completano tutte le nove durate previste e otto nodi del
DAG; grafi, score, validazioni e scelte coincidono con i riferimenti verificati.

| Nuovo run B | Workflow osservato | Tool | LLM | Retry / recuperi | Picco RSS campionato launcher e figli | Finalizzazione |
| --- | --- | --- | --- | --- | --- | --- |
| Deterministico `run-bd129457f6e640698592161982dae7d5` | 197,018 s | 26 | 0 | 0 / 0 | 154,31 MiB | Blocco 52 |
| CAMEL `run-6a88063659cf4ea7ad37272cfa0586df` | 1.950,710 s | 27 | 41 | 1 / 1 | 173,39 MiB | Blocco 55 |

Token CAMEL dichiarati dal provider: 457.766 prompt e 2.757 completamento;
conteggi e totali coincidono con i file SDK. Memoria: 195 campioni nel run
deterministico e 1.860 in CAMEL. Nel campionamento Fabric CAMEL sono conservati
sei `ReadTimeout` intermedi, senza zeri sostitutivi; campioni iniziali/finali
completi per tutti i peer e incremento di tre blocchi su ciascuno. I campioni
validi complessivi per peer sono fra 371 e 374 includendo i due estremi.
Il riepilogo JSON conserva questi errori di raccolta separati dagli errori
applicativi; l'indicatore di disponibilità segnala la presenza della famiglia.

Il primo controllo locale richiedeva assenza totale di errori di raccolta.
La verifica finale controlla i timeout registrati e la completezza dei due
estremi di ogni finestra; non elimina i sei campioni mancanti. Log del primo
controllo e osservazioni originali sono conservati. Queste misure provano
la raccolta: il collaudo CAMEL è in parte sovrapposto alla suite del framework
e non costituisce un confronto prestazionale controllato.

Nuove esecuzioni B nelle due modalità verificano raccolta e coerenza con
ranking, validazioni e scelte dei riferimenti A/B; le nuove finalizzazioni
sono rilette tramite MCP. I test coprono errori, retry/recuperi, mancanti,
counter reset, chiamate sincrone/asincrone, RSS di un figlio ed exporter HTTP
effettivo. Dati storici e locali SaaS sono verificati tramite digest; nessuna
suite SaaS è eseguita nei repository che contengono tali dati.

947 test Python passati, inclusi 18 per le metriche; pannelli ricontrollati
dopo la sistemazione delle colonne, Ruff e controlli sulle nuove righe passati.
Riletture MCP indipendenti, idempotenza e rifiuti cross-tenant verificati per
entrambi i nuovi run. Tutti i 54 container originali conservano avvii, immagini,
mount e reti; totale 57, di cui 32 attivi. Quattro peer Costa ad altezza 56,
rete storica invariata a 203. Sorgenti dei servizi, gateway, libreria e
ontologia invariati. Audit di conservazione riferito alla base accettata:
31.249 artefatti storici e 143 file protetti, senza nuove eccezioni.

Il prossimo task è il punto 8: due tenant × due modalità × tre ripetizioni,
catalogo/snapshot fissati, tutti i tentativi e gli errori dichiarati, prova
di feedback separata e sintesi sperimentale. I collaudi delle metriche non
sono repliche comparative. Le azioni rimangono in dry-run e il percorso
applicativo usa Fabric tramite i tool MCP/SaaS.

Durante la raccolta comparativa non eseguire suite di test o altri collaudi
sullo stesso testbed. Usare destinazioni nuove, esecuzioni seriali e un ordine
prefissato che alterni tenant e modalità. Conservare anche i tentativi falliti,
distinguendo errori di esecuzione, retry del coordinatore e nuove esecuzioni
complete. Il ritardo di propagazione osservato in questo collaudo va
considerato nel protocollo e nel resoconto degli errori. Qualunque modifica
del percorso prima della raccolta richiede lo stesso protocollo per entrambe
le modalità e nuovi riferimenti di codice; non correggere il backend a metà
delle repliche. Le finestre Fabric restano aggregate anche con run seriali.
