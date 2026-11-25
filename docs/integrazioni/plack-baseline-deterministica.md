# Plack: baseline deterministica sui backend reali

La baseline esegue una sequenza fissa sullo stesso caso delle comunità CAMEL:
acquisizione OTel/SBOM/CTI, pubblicazione delle candidate, preparazione canonica,
ranking nativo, validazione, selezione e finalizzazione condivisa. Usa gli stessi
profili, catalogo, snapshot v2, contesti dei tenant e regola della prima candidata
effettivamente accettata nell'ordine nativo. Le azioni restano in dry-run.

## Esito del collaudo — 22 novembre 2026

**Punto 3 della roadmap concluso.** Due run indipendenti completano gli otto
nodi del DAG e la finalizzazione condivisa, con gli stessi esiti dei riferimenti
CAMEL. Ogni processo esegue 26 chiamate del controllore, comprese otto letture
di contesto, senza richieste LLM o memorie conversazionali.

| Tenant | Run baseline | Scelta | Blocco |
| --- | --- | --- | --- |
| Org1MSP | `run-71d684e8a0cb46b4a451c88d14f9a51b` | `S_PLACK_UPGRADE` | 28 |
| Org2MSP | `run-8a258e88bab747749933ce9611d534a8` | `S_PLACK_SECURE_SID` | 31 |

Score nativo 0.9803590774536133 per entrambe le candidate, con ordinamento
stabile per ID. A accetta entrambi i rimedi. B rifiuta l'upgrade sia semanticamente
sia operativamente e accetta il generatore sicuro. Il fallback conserva la
regola e le policy già collaudate con CAMEL. Le nuove decisioni e finalizzazioni
hanno ID distinti dai riferimenti e dall'altro tenant.

`output/plack-baseline-20261122/baseline-verification.json` documenta il
confronto; `live-readback/verification.json` conferma riletture, provenance,
idempotenza dei commit originali e rifiuto cross-tenant `ACCESS_DENIED`.
Passati 855 test Python, inclusi 12 nuovi test della baseline, e Ruff.
I primi due avvii dei test mirati restano come diagnostica dell'importazione
dei gateway e della registrazione di una fixture; il collaudo reale e la
suite completa sono conclusi. Nessun sorgente SaaS, bridge o chaincode cambiato.

`runtime-verification.json` conferma 42 container e tre gateway originari
invariati, quattro peer Costa concordi ad altezza 32 e rete storica conservata
ad altezza 203 con gli stessi hash. I repository esterni restano su `costa-thesis`,
il framework su `full`; nessun commit o push.

La [roadmap](../roadmap-plack-attuale.md) passa al registro minimo condiviso
delle strategie, punto 4.

## Modalità di esecuzione

`run_real(..., inference_mode="deterministic")` riusa le sessioni e gli otto
nodi del DAG del percorso reale. La modalità richiede il catalogo fissato e
il workflow `pipeline`; modello e factory LLM sono vietati. Il launcher
[`run_baseline.py`](../../examples/observed-plack/run_baseline.py) non crea
ModelSettings, agenti, backend LLM o memorie conversazionali e non interroga
Ollama, nemmeno per il controllo del modello.

`DeterministicController` chiama soltanto i metodi consentiti per ciascuna
fase. Legge i contesti e usa `next_operation()` delle sessioni native per
parametri, CVE e ordine delle invocazioni. Il limite di operazioni impedisce
cicli non terminanti; un errore tecnico blocca i discendenti del DAG senza
retry automatico o sostituzione del backend. Ogni fase conserva gli stessi
controlli di prerequisiti, immutabilità, commit e rilettura delle sessioni CAMEL.

I gateway OTel/SBOM sono interrogati via HTTP; CTI, SaaS e Fabric tramite MCP.
Il generatore esterno rigenera la proiezione dal KG completo. Il controllore
non riceve SDK Fabric, comandi Docker o accesso generico al ledger. Le verifiche
Docker dell'operatore restano separate dal percorso decisionale.

Le fonti sono riacquisizioni degli eventi SDK già registrati. La baseline
pubblica integralmente il report CTI acquisito e le due candidate del catalogo,
senza stime numeriche. `operator-case-candidates-v1` indica il produttore
`OperatorCaseCatalog` e `inference=not_performed`. L'origine della preparazione
è `tool_findings_with_operator_case_catalog`; CAMEL conserva la propria origine
e le revisioni testuali del modello. Anche la candidata proibita resta nel
catalogo e viene sottoposta alla validazione del tenant.

Il DAG conserva i nomi dei ruoli dei contratti. In questa modalità indicano
responsabilità logiche: lo scheduler è `deterministic-artifact-controller`.
`controller-events.jsonl` registra invocatore, controller ID, PID, run ID,
fase, tool, digest di argomenti e risultato, durata ed eventuali errori.
`execution.json` e il manifesto dichiarano modalità deterministica, modello
assente e zero richieste LLM. I digest dei documenti finalizzati collegano
gli artefatti effettivi alla provenance condivisa.

## Confronto con CAMEL

[`verify_baseline.py`](../../examples/observed-plack/verify_baseline.py) rilegge
anche le prove CAMEL congelate e verifica la corrispondenza seguente:

| Materiale | Verifica |
| --- | --- |
| Profilo e input di ogni tenant | Uguaglianza con gli ingressi dei run CAMEL |
| OTel | Stessa osservazione software, selettore, file sorgente ed evidence ID |
| CTI e SBOM | Stessi finding, dataset, documento SBOM e copertura OSV |
| Catalogo | Stesse candidate, azioni, prerequisiti, vincoli e digest |
| Preparazione | Stesso generatore, KG, ontologia ALN, binding, grafi e richieste native |
| Ranking e selezione | Stessi score, ordine, annotazioni, accettabilità e scelta |
| Finalizzazione | Nuovi record per i run della baseline, con commit e provenance validi |

Identificativi di run, decisione e finalizzazione sono nuovi. I timestamp di
acquisizione e i digest che li comprendono possono differire; anche gli hash
delle candidate cambiano perché le revisioni CAMEL appartengono soltanto al
percorso con inferenza. Il confronto mantiene tutte le condizioni semantiche
e operative, senza imporre uguaglianza ai metadati propri dell'esecuzione.

I run di integrazione servono a verificare il funzionamento dei due percorsi.
Le 12 repliche comparative e la raccolta completa delle metriche restano un
task successivo. Le durate di queste prove non stabiliscono un vantaggio
prestazionale o statistico. L'assurance chaincode mantiene i limiti già
documentati nel [collaudo nativo](plack-primo-percorso-nativo.md).

## Riproduzione

I [servizi del collaudo nativo](plack-primo-percorso-nativo.md) e i profili
delle [comunità CAMEL](plack-comunita-camel.md) devono essere disponibili.
Non occorre reinizializzare o aggiornare il deployment. Ogni cartella di
destinazione deve essere nuova; gli ingressi originari restano in sola lettura.

```sh
.venv/bin/python examples/observed-plack/run_baseline.py \
  --profiles output/plack-camel-20261121/profiles \
  --tenant tenant-a --output /tmp/plack-baseline-a-nuova

.venv/bin/python examples/observed-plack/run_baseline.py \
  --profiles output/plack-camel-20261121/profiles \
  --tenant tenant-b --output /tmp/plack-baseline-b-nuova

.venv/bin/python examples/observed-plack/verify_baseline.py \
  --tenant-a /tmp/plack-baseline-a-nuova \
  --tenant-b /tmp/plack-baseline-b-nuova \
  --camel-a output/plack-camel-20261121/tenant-a-r2 \
  --camel-b output/plack-camel-20261121/tenant-b-r1 \
  --bundle output/plack-taxonomy-20261121/bundle-r1 \
  --output /tmp/plack-baseline-confronto-nuovo.json

.venv/bin/python examples/observed-plack/reread_communities.py \
  --tenant-a /tmp/plack-baseline-a-nuova \
  --tenant-b /tmp/plack-baseline-b-nuova \
  --profiles output/plack-camel-20261121/profiles \
  --output /tmp/plack-baseline-riletture-nuove
```

La verifica delle riletture native è comune alle due modalità: nuove sessioni
MCP, decisioni/provenance originali, record finalizzati, ripetizione idempotente,
snapshot attivo e rifiuto cross-tenant.
