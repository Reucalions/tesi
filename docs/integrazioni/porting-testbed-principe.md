# Porting preparatorio del testbed e dell'osservabilità — 17 novembre 2026

**Aggiornamento del 19 novembre:** completata la
[verifica dei prerequisiti infrastrutturali](prerequisiti-testbed.md), con profilo
di coesistenza, generazione reale Fablo 2.4.1 e tre immagini Costa costruite.
La descrizione sotto conserva il porting e le questioni aperte al 17 novembre.

Su richiesta dell'utente, verificati e copiati i componenti di Principe utili
alla roadmap dei due tenant, del confronto CAMEL/deterministico e delle strategie
condivise. Applicati **25 file** nei working tree dei due repository esterni,
entrambi sul branch **costa-thesis**. Sono 24 file nuovi e un aggiornamento del
solo `.gitignore` del ledger. Nessun commit, push, cambio di branch o deployment.

## Origine e inventario

Teste remote confermate mediante `git ls-remote`:

| Repository | Revisione `principe-thesis` | File sorgente archiviati |
| --- | --- | --- |
| Pipeline CTI | `18384d7c168225deacb347c5218e10f897b2a6c3` | 40 |
| Ledger / SaaS | `5a31ca8403bf34f6344683787412be0967936d89` | 70 |

I 110 file sono copie degli oggetti Git, con hash SHA-256 e confronto con i file
Costa. L'inventario include sorgenti Python/TypeScript, bridge, semantica, D3FEND,
testbed, Docker, osservabilità, dashboard e test infrastrutturali pertinenti
all'ispezione. Non sono stati copiati segreti, risultati sperimentali upstream,
dataset voluminosi, binari o workflow di pubblicazione automatica.

Gli originali sono in
`output/porting-principe-costa-20261117/originals/{pipeline,ledger}/`.
`inventory.json` riporta per ogni file origine, hash, confronto e decisione:
copia, adattamento, riuso di file identico oppure conservazione di Costa con
archiviazione dell'upstream. La copia bare dell'ispezione precedente è stata usata
per leggere la revisione ledger aggiornata, senza fetch nei repository esterni.

## File disponibili sui branch Costa

**Pipeline: 9 file** sotto `app/observability/principe_thesis/`:

- tre moduli originali `e2e_metrics.py`, `monitoring.py`, `run_manifest.py`;
- un marker di package, necessario per evitare collisioni con altri package `utils`;
- main e due configurazioni OpenTelemetry conservati come riferimenti;
- README e manifesto delle origini/hash.

Il percorso è separato dalla preparazione canonica già fissata alla revisione
Bottalico e dalla pipeline applicativa corrente. I moduli non sono ancora
collegati ai run CAMEL. Il sampler RSS originale richiede `/proc/self/statm`
Linux; l'adattamento macOS resta da realizzare prima dell'uso.

**Ledger: 16 file**:

- otto file sotto `testbed/`: generatore, helper postGenerate, setup, configurazione
  Fablo, due compose, configurazione Prometheus e README;
- manifesto `testbed/PORTING-MANIFEST.json`;
- Dockerfile, `.dockerignore`, `.nvmrc`, helper build e licenza in `fablo-rest/`;
- vocabolario `fablo-rest/client/d3fend_vocabulary.owl` proveniente dalla pipeline;
- aggiornamento mirato del `.gitignore` per rendere tracciabili questi sorgenti.

D3FENDEnricher e SelectiveRecomputationEngine sono già identici alla revisione
upstream: non sono stati sostituiti. Restano preservati bridge MCP, Identity/Ubuntu,
contratti, parsing numerico, cache/identità, validazioni, provenance, commit,
finalizzazione e wrapper nativi Costa. Monitoraggio precedente e dashboard già
presenti sono stati confrontati e conservati.

## Adattamenti necessari alla copia

Il generatore conserva il perimetro concordato di due organizzazioni, quattro
peer e un canale, rifiutando le topologie non raccordate e le sovrascritture.
Il hook GNU sed upstream è sostituito da un helper Python che modifica i soli
comandi Org2 pertinenti e i parametri batch nei file generati.

Il compose utilizza i nomi delle variabili realmente lette dal backend Costa,
certificati in sola lettura e due volumi distinti per l'intera directory dati SaaS.
Prometheus e Grafana hanno volumi persistenti. Porte su localhost, nomi di progetto
Compose distinti e rete Docker esplicita limitano i conflitti con gli altri servizi.

Il setup mostra la guida per default, non contiene reset o pulizie globali e
gestisce solo i due progetti SaaS/monitoraggio. Fabric resta gestito separatamente
dalla configurazione confermata: la rete precedente e il suo ledger sono intatti.

L'immagine SaaS usa Node 22.12.0, il lock Costa e una build multi-stage dei sorgenti;
non usa il dist live. Il contesto Docker contiene soltanto gli input necessari.
Il vocabolario D3FEND viene copiato nel percorso già ricercato dal classificatore:
sette dichiarazioni, 846 byte, non l'ontologia MITRE completa e non una prova di
applicabilità delle strategie o di integrazione nel grafo canonico.

## Verifiche effettuate

Passati undici gruppi di controlli isolati: integrità delle 110 copie originali
e dei 25 file applicati; sintassi Python/shell; check della CLI; parsing reale dei
compose; generazione riproducibile e rifiuto delle sovrascritture/topologie non
supportate; patch Org2 con preservazione di Org1 e idempotenza; CLI con Docker
simulato per guida/reset/rete/arresto senza rimozione di volumi; moduli metrici con
manifesti temporanei; compilazione del SaaS Costa con Node 22.12.0; caricamento
automatico delle sette dichiarazioni D3FEND nel layout runtime.

Il primo tentativo ha individuato una collisione del namespace Python `utils`:
aggiunto il marker nel package copiato, preservando i byte dei tre moduli originali.
Il tentativo e il risultato finale sono conservati separatamente.

Dopo l'applicazione, hash confrontati, check CLI ripetuto nella destinazione
e tutti i 25 file visibili a Git. `git diff --check` passato per framework e
ledger; la pipeline conserva segnalazioni di whitespace in tre file MCP
preesistenti, verificati identici agli hash iniziali. Branch, HEAD e refs
invariati; tutti i sorgenti precedenti preservati. Verificati invariati anche
41 file del report e dei Word manuali.

Non sono stati eseguiti build Docker, avvii/stop/reset di servizi, suite SaaS sugli
store live, transazioni Fabric o inferenze. La compilazione TypeScript ha prodotto
il dist solo in una directory isolata di verifica.

## Passaggio successivo

Riprendere il giorno 1 della roadmap verificando configurazione di rete, immagini
Costa, ontologia/digest e caso con due/tre strategie semanticamente adeguate.
Il testbed dichiara lo schema **Fablo 2.4.3**, mentre il launcher locale esistente
è **2.4.1**: la compatibilità va risolta prima di generare/distribuire la rete.
Non sostituire automaticamente quella esistente.

Restano da integrare metriche CAMEL/SaaS, dashboard effettiva, baseline
deterministica, catalogo/feedback e raccordo D3FEND canonico. Le immagini monitoring
upstream hanno tag `latest`, da fissare prima della raccolta finale. Il porting
non attesta il deployment o il completamento di questi task.

[Evidenze e manifesti](../../output/porting-principe-costa-20261117/README.md).
