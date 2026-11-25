# Plack: due comunità CAMEL

Il collegamento riusa il percorso nativo del primo collaudo: stesso snapshot
Plack v2, due contromisure, due policy e gli stessi SaaS/Fabric. I profili dei
tenant sono separati; le fonti osservate e il catalogo sono ingressi comuni
in sola lettura. Le azioni restano in dry-run.

**Punto 2 della roadmap concluso il 22 novembre 2026.** Entrambi i run sono
`dry_run_completed`, con otto nodi del DAG completati e finalizzazione condivisa.

## Scelte verificate

A seleziona `S_PLACK_UPGRADE`: entrambi i rimedi sono accettabili nel suo
contesto. B seleziona `S_PLACK_SECURE_SID`: l'upgrade viene rifiutato sia dalla
validazione semantica sia dalla policy operativa, con azione proibita e
`upgrade_permitted` mancante; il generatore sicuro è accettato.

Il ranking nativo resta in pareggio a 0.9803590774536133. L'ordinamento stabile
per ID propone prima l'upgrade; il fallback di B deriva dal rifiuto della prima
candidata. Questi risultati verificano il raccordo delle comunità con i
backend, senza attribuire al modello nuovi score o una preferenza numerica
stretta del ranking.

Le finalizzazioni sono state rilette con nuove sessioni MCP. La ripetizione
dei documenti originali restituisce gli stessi record e commit; la pubblicazione
del documento di A con l'identità di B è respinta con `ACCESS_DENIED`.

| Run reale | Tenant | Strategia | Blocco di finalizzazione |
| --- | --- | --- | --- |
| `run-eae7527fbdc34b66a00da1e41d461b26` | Org1MSP | `S_PLACK_UPGRADE` | 22 |
| `run-add1541f41324f4dbf3bde340b64244f` | Org2MSP | `S_PLACK_SECURE_SID` | 25 |

I quattro peer Costa concordano ad altezza 26; la rete storica resta ad altezza
203 con gli stessi hash. I 42 container, le immagini, gli avvii, i mount e le
reti sono invariati; 29 container sono attivi. Conservate anche le firme dei
tre gateway delle fonti. I repository esterni restano su `costa-thesis`, senza
modifiche ai 996 file censiti; il framework resta su `full`.

Le prove sono in `output/plack-camel-20261121/`, cartella aperta il 21 novembre
e verificata il 22. `live-readback/verification.json` documenta le riletture e
`runtime-verification.json` il controllo dell'infrastruttura.

`communities-verification.json` verifica i checkpoint tipizzati, i digest del
bundle, la provenance tassonomica e le tracce effettive del modello:

| Traccia | Tenant A | Tenant B |
| --- | --- | --- |
| Richieste LLM con risposta | 44 | 41 |
| Chiamate ai tool | 29 | 27 |
| Contesti consegnati, con digest verificato | 10 | 9 |
| Memorie distinte registrate | 14 | 14 |
| Token prompt/completamento dichiarati dall'SDK | 477668 / 3373 | 457779 / 2573 |

PID, comunità, agenti, memorie, run ID e finalization ID sono distinti tra i
tenant. Il conteggio degli agenti include i template inattivi e distingue i
wrapper di gestione dell'SDK descritti sotto. I token sono somme delle richieste,
comprendono contesti reinviati e non costituiscono una misura di memoria o un
confronto prestazionale. Passati 843 test Python e Ruff. Le suite SaaS/bridge/Go
restano quelle del precedente collaudo: nessun sorgente esterno è cambiato.

Il prossimo task è la baseline deterministica sugli stessi backend. Registro,
feedback, composizione, metriche complete e 12 repliche comparative restano
nei punti successivi della [roadmap](../roadmap-plack-attuale.md).

## Esecuzione delle comunità

Ogni processo crea una nuova comunità, un run ID, una Workforce CAMEL e gli
agenti delle fasi native. La Workforce coordina TelemetryAgent,
VulnerabilityAgent e CountermeasureAgent. Il DAG controlla le loro pubblicazioni
e abilita SemanticPreparationAgent e le quattro fasi CAMEL di StrategicAgent:
ranking, validazione, selezione e finalizzazione. Un riepilogo testuale non
sostituisce l'artefatto richiesto e non sblocca il passo successivo.

| Aspetto | Tenant A | Tenant B |
| --- | --- | --- |
| Identità SaaS/Fabric | Org1MSP | Org2MSP |
| Endpoint SaaS | 127.0.0.1:8801 | 127.0.0.1:8802 |
| Policy | Upgrade e configurazione consentiti | Upgrade proibito, configurazione consentita |
| Contesto semantico | Context_tenant_a | Context_tenant_b |
| Memoria e artefatti | Processo e cartella dedicati | Processo e cartella dedicati |

Le conversazioni dei worker non sono condivise (`share_memory=False` e
workflow memory disabilitata). Anche ogni clone ha memoria nuova. L'audit
opzionale registra creazione, ruolo, ID agente, identità della memoria e
chiamate ai tool. CAMEL 0.2.90 ricrea internamente coordinatore e task planner
come ChatAgent con ID nuovi, riusando ciascuno la memoria del rispettivo
template inattivo. Le due memorie di gestione restano distinte. La verifica
riconosce queste conversazioni SDK dai prompt, senza tool di dominio;
un controllo separato di costruzione conserva anche il sorgente SDK e il digest.
Il modello è il Qwen3 4B locale già installato,
`tesi-apache-qwen3:4b-32k`, con digest fissato, temperatura 0, contesto 32768 e
risposta massima 4096 token. Se una fase espone un solo tool, il backend
richiede esplicitamente quel tool con il parametro di protocollo tool_choice;
il modello deve comunque generare una chiamata strutturata valida. I log SDK conservano richieste, risposte, ID dei
tool e uso dei token. Il budget del contesto rifiuta richieste eccessive.

Gli agenti leggono OTel e SBOM via HTTP e CTI via MCP. Il percorso strategico
usa soltanto i tool MCP di dominio del SaaS. Non vengono esposti SDK Fabric,
comandi Docker o operazioni generiche sul ledger agli agenti.

## Catalogo e provenienza

Il profilo `RealExecutionProfile` accetta l'opzione `candidate_catalog`, con
percorso assoluto e digest SHA-256. In questa modalità CountermeasureAgent
rilegge separatamente evidenza e rapporto CTI, acquisisce il contesto SBOM/OSV
e pubblica una revisione di ciascuna delle due candidate fissate. L'assenza di
copertura OSV CPAN resta `unsupported` e non annulla il finding CTI.

Il tool di pubblicazione riceve soltanto ID e motivazione delle revisioni;
azione, descrizione, prerequisiti e vincoli vengono conservati dal catalogo.
Il contratto `camel-case-candidates-v1` non aggiunge stime numeriche e vieta
candidate nuove, mancanti o duplicate. Le motivazioni restituite dal modello
sono commenti della revisione, non misure di efficacia né nuove associazioni
MITRE. Possono riprendere le motivazioni già fornite dal catalogo operatore.

La preparazione riconosce questa origine distinta da quella del collaudo
operatore: `camel_tool_findings_with_case_catalog`. Il generatore esterno
mantiene il suo contratto originale e rigenera la proiezione dal KG completo.
Il ranking nativo, l'ordinamento e la regola della prima candidata effettivamente
accettata restano quelli verificati nel task precedente.

La finalizzazione conserva i digest degli artefatti specifici del run,
comprese le revisioni. Le tracce locali dimostrano quali agenti hanno richiesto
i tool; il SaaS conserva la provenance del workflow e i risultati del backend.
La sua etichetta dei ruoli produttori non è una verifica autonoma dell'inferenza.
L'assurance chaincode resta distinta dall'audit delle immagini del primo collaudo.

Le letture dei gateway riacquisiscono gli stessi eventi SDK registrati. Il
nuovo snapshot della risposta può avere un digest diverso per i metadati di
acquisizione: versione software, selettore, digest del file OTel ed evidence ID
devono coincidere con il caso fissato. Non si dichiarano nuove osservazioni
del workload o mitigazioni applicate.

## Preparazione e riproduzione

I servizi e le ontologie già attivi non vanno reinizializzati.
[`prepare_communities.py`](../../examples/observed-plack/prepare_communities.py)
verifica il bundle e prepara input e profilo per ogni tenant:

```sh
.venv/bin/python examples/observed-plack/prepare_communities.py \
  --bundle output/plack-taxonomy-20261121/bundle-r1 \
  --services output/plack-native-20261121/services \
  --source-services output/plack-taxonomy-20261121/services \
  --native output/plack-native-20261121 \
  --output /tmp/plack-profili-camel-nuovi
```

Ogni esecuzione deve avere una directory nuova. Usare prima `tenant-a` e poi
`tenant-b`, con gli stessi parametri del modello:

```sh
.venv/bin/python examples/observed-plack/run_community.py \
  --profiles /tmp/plack-profili-camel-nuovi \
  --tenant tenant-a --output /tmp/plack-camel-tenant-a-nuovo

.venv/bin/python examples/observed-plack/run_community.py \
  --profiles /tmp/plack-profili-camel-nuovi \
  --tenant tenant-b --output /tmp/plack-camel-tenant-b-nuovo
```

[`verify_communities.py`](../../examples/observed-plack/verify_communities.py)
ricontrolla DAG, checkpoint tipizzati, commit, annotazioni, fatti osservati,
chiamate realmente richieste al modello e disgiunzione degli ID dei tenant.
Le prove di questa integrazione sono separate dalla raccolta futura delle
12 repliche CAMEL/deterministiche prevista dalla roadmap.

```sh
.venv/bin/python examples/observed-plack/verify_communities.py \
  --tenant-a /tmp/plack-camel-tenant-a-nuovo \
  --tenant-b /tmp/plack-camel-tenant-b-nuovo \
  --bundle output/plack-taxonomy-20261121/bundle-r1 \
  --output /tmp/plack-camel-verifica-nuova.json

.venv/bin/python examples/observed-plack/reread_communities.py \
  --tenant-a /tmp/plack-camel-tenant-a-nuovo \
  --tenant-b /tmp/plack-camel-tenant-b-nuovo \
  --profiles /tmp/plack-profili-camel-nuovi \
  --output /tmp/plack-camel-riletture-nuove
```

La seconda verifica apre nuove sessioni MCP. Rilegge decisioni, provenance e
finalizzazioni, ripete la pubblicazione originale verificando l'idempotenza e
controlla il rifiuto della finalizzazione di A con l'identità di B. Non
reinizializza servizi né genera nuove raccomandazioni.


## Tentativo diagnostico conservato

Il primo run A (`tenant-a-r1`) ha completato i tre produttori, la preparazione,
il ranking reale e le riletture. Il modello ha poi emesso una chiamata di
pubblicazione come testo; il recupero è stato fermato dal controllo di budget
(24196 token stimati di richiesta, 8192 riservati alla risposta, margine 1024,
contesto 32768). Il checkpoint di ranking non è stato pubblicato; i discendenti
sono bloccati e la run resta `failed`. Le transazioni già effettuate e le
tracce restano conservate. Nessun testo è stato reinterpretato come tool call.

Verificato su Ollama locale il supporto della selezione esplicita dell'unico
tool autorizzato. I nuovi run usano tale protocollo e una riserva di risposta
4096, con lo stesso modello e contesto. Sono cambi di serializzazione/budget;
non cambiano candidati, policy, score o contenuto degli artefatti autorevoli.
La raccolta comparativa futura deve usare parametri fissati prima delle repliche.
