# Feedback sul riuso delle strategie Plack

Il punto 5 collega il consumo di una versione condivisa a un feedback
immutabile, a una nuova valutazione completa e a una versione derivata del
consumatore. Il percorso resta MCP → SaaS → Fabric, con servizi su
`costa-thesis` e framework su `full`. Le azioni restano in dry-run.

## Significato del feedback

Il feedback descrive gli esiti nativi già registrati nella finalizzazione
del consumatore. L'autore è determinato dall'identità Fabric: può riferire
soltanto una propria decisione che abbia usato quella precisa versione del
registro. Il chiamante fornisce riferimenti, non punteggi o esiti arbitrari.

Il record contiene il riferimento completo alla versione consumata, digest
di target ed esito, finalizzazione e digest del documento del consumatore,
autore e transazione. L'esito conserva stato semantico, operativo ed
effettivo, disposizione della candidata, divieto dell'azione, capacità
mancanti e vincoli non valutati. Il tipo è
`native-revalidation-dry-run`, con `action_execution=not_performed`.
Non è un'osservazione di efficacia dopo l'applicazione della mitigazione.

Nel caso fissato B riferisce due esiti: generatore sicuro accettato e
selezionato, upgrade rifiutato. Sono giudizi nel contesto di B. A può
recuperarli senza ereditare automaticamente quei giudizi nel proprio contesto.
Nessun punteggio di ranking o requisito del rimedio viene modificato dal
feedback.

## Contratti e autorità

Sono disponibili quattro nuovi tool MCP:

- `record_strategy_feedback`: deriva il feedback dalla finalizzazione del consumatore;
- `get_strategy_feedback`: legge il record e la ricevuta originale;
- `search_strategy_feedback`: cerca feedback per proprietario, CVE, strategia e versione esatti;
- `publish_derived_strategy_version`: pubblica la riqualificazione dopo una nuova valutazione.

`StrategyFeedbackClient` abilita per impostazione predefinita solo lettura
e ricerca. Registrazione e pubblicazione derivata richiedono capacità
distinte. Gli schemi sono fissati in
`thesis_agents/data/shared-strategy-feedback-v1.json`. La ricerca è paginata
(1–50 elementi), usa indici e scansioni LevelDB e conserva gli esiti negativi.
I namespace dei feedback e dei loro indici sono protetti dai metodi generici
per i grafi.

L'identità del feedback dipende da consumatore, finalizzazione e versione
originale. La ripetizione restituisce record e transazione originali.
La pubblicazione di esiti arbitrari, il riferimento a una versione non
consumata e l'uso di una finalizzazione di un altro tenant sono rifiutati.

## Nuova valutazione e versione derivata

Il catalogo di riuso acquisisce i record tramite MCP e li conserva come
input immutabili. I contratti sono `feedback-registry-case-candidates-v1` e,
per la revisione CAMEL, `camel-feedback-registry-case-candidates-v1`. Il
percorso collaudato usa il controllore deterministico; il feedback non viene
trattato come una nuova inferenza CAMEL.

La nuova esecuzione ripete tutti gli otto nodi: acquisizione delle fonti,
preparazione dal KG, ranking, validazione semantica e operativa, selezione
e finalizzazione. Policy, capacità, rimedi, ontologie e algoritmo restano
fissati. L'origine canonica diventa
`tool_findings_with_shared_strategy_feedback`. Il generatore esterno rimane
invariato.

Il digest delle candidate lega i feedback agli input. La finalizzazione
include l'estensione opzionale `feedback_sources`; SaaS e chaincode verificano
esistenza, digest, transazione, autore e corrispondenza con le versioni
riutilizzate. Il documento deve appartenere a una valutazione nuova. PROV-O
collega la raccomandazione e le candidate ai feedback con
`prov:wasDerivedFrom`; il client verifica questi riferimenti.

La versione derivata richiede una candidata nuovamente accettata, una
finalizzazione del consumatore successiva al feedback e il collegamento
esplicito fra i due. Conserva versione originale, feedback e rispettive
transazioni. La pubblicazione ordinaria non può omettere la derivazione
quando la finalizzazione usa feedback.

In questo collaudo l'adattamento è una **riqualificazione del consumatore**:
B pubblica `S_PLACK_SECURE_SID:1.0.1`, derivata dalla versione 1.0.0 di A.
I byte del template sono conservati; cambia il record di qualificazione,
ora del tenant B e sostenuto dalla nuova finalizzazione. Il record dichiara
`adaptation_kind=consumer-requalification` e `content_change=none`.
Non si sostiene un miglioramento della contromisura o un apprendimento dei
pesi. Nuove modifiche al contenuto richiederebbero una qualificazione separata.

## Riproduzione e prove

Gli script in `examples/observed-plack/` separano le operazioni:

1. `prepare_feedback_cycle.py`: registra i feedback di B, verifica le
   riletture di A e i rifiuti attesi, prepara il catalogo e i profili nuovi.
2. `run_baseline.py`: sul profilo con feedback produce un run
   `plack-feedback-revalidation-v1`, separato dalle repliche comparative.
3. `finish_feedback_cycle.py`: pubblica la versione derivata, verifica
   lineage e idempotenza, rilegge versioni e feedback dai due tenant.
4. `verify_feedback_cycle.py`: verifica artefatti tipizzati, digest,
   cronologia dei commit, nuova valutazione e contenuto invariato.

`finish_feedback_cycle.py --readback-of` confronta la pubblicazione con una
copia precedente: serve per la verifica dopo riavvio. Una nuova valutazione
ha nuovi identificativi: non può sovrascrivere la versione già pubblicata.
Per un ciclo ulteriore si specifica una nuova `--derived-version`, distinta
dalla `1.0.1` di questo collaudo.

Le prove sono in `output/plack-feedback-20261123/`: `cycle-r1/` contiene
feedback e profili, `tenant-b-feedback-r1/` la nuova esecuzione e
`publication/` la pubblicazione derivata. Configurazioni correnti in
`services/compose.saas.json` e `services/compose.ranking.json`. Le vecchie
configurazioni restano conservate nelle directory dei rispettivi task.

I test SaaS e bridge si eseguono nelle copie isolate `checks/saas/` e
`checks/bridge/`. I dati locali sono copiati e verificati prima e dopo il
task; gli script e i manifesti dei task conclusi vengono letti senza
rieseguirli. I sei endpoint aggiornati riusano i volumi esistenti e
conservano spenti i container precedenti. Non viene reinizializzata la rete
Fabric e la definizione del chaincode rimane versione 1.0, sequenza 1.

Restano separati la composizione di due azioni, le metriche prestazionali
e le 12 repliche comparative. L'assurance del codice in esecuzione conserva
i limiti già documentati: i commit non attestano l'immagine CCaaS; l'audit
dei file e delle immagini è una prova distinta.

## Risultati del 23 novembre 2026

| Passaggio | Esito verificato |
| --- | --- |
| Feedback sul generatore sicuro | B, accettato e selezionato, blocco 37 |
| Feedback sull'upgrade | B, rifiutato per policy/capacità, blocco 38 |
| Nuova valutazione | `run-18b5f914c9624ba6bd366fb77b7f422e`, otto nodi, 26 chiamate di cui otto contesti, zero richieste LLM |
| Nuova finalizzazione | `FIN_2b7456dc780d6a7ad1ea6ed2792c156f1c164ec98a101d8425c3efd04f099092`, blocco 41 |
| Versione derivata | `Org2MSP:S_PLACK_SECURE_SID:1.0.1`, `selected-validated`, blocco 42 |
| Versione originale | `Org1MSP:S_PLACK_SECURE_SID:1.0.0`, contenuto e ricevuta invariati |

La nuova finalizzazione ha transazione
`f8f54ee5e0d8b9838642cd23e3fd110a9c48d5472c5b770811010b826365ba99`;
la pubblicazione derivata
`c118dfe583043887572de47d6cab70d97a969d36f9197df5db858079004672f8`.
I riferimenti completi sono in `feedback-verification.json` e
`publication/derived-version.json`. I digest del catalogo e delle candidate
legano il nuovo run ai due feedback e alle versioni originali.

Punteggi, policy, capacità ed esiti delle candidate sono uguali al precedente
riuso di B: l'upgrade rimane rifiutato e il generatore sicuro accettato.
Il cambiamento osservabile è la catena immutabile di feedback, rivalutazione
e riqualificazione, non un diverso risultato del ranking.

Dopo il riavvio dei due SaaS sono verificati record, ricevute originali,
idempotenza e riletture da entrambi i tenant. La finalizzazione precedente
di A è ancora leggibile; il tentativo di finalizzazione da un tenant diverso
è rifiutato. Sono inoltre rifiutati feedback su versioni non consumate,
riqualificazioni con finalizzazione precedente, autore diverso e candidata
non accettata. Il primo tentativo diagnostico è conservato in
`publication-attempt-1/`: il rifiuto della candidata non accettata veniva
esposto come `BACKEND_UNAVAILABLE`. Il controllo esplicito nel SaaS ora
restituisce `INVALID_REQUEST` prima dell'invocazione Fabric; test e prova
MCP reale ne verificano il comportamento.

Suite concluse: **896 test Python**, **234 SaaS** nella copia isolata,
**55 bridge MCP**, **27 test Go principali** (57 includendo i sottotest).
Ruff, build TypeScript e controlli sulle nuove righe passano; il whitespace
preesistente del bridge è conservato. Le due segnalazioni Python sono i
DeprecationWarning RDFLib già presenti.

L'audit conserva tutti i **48 container preesistenti**: 42 invariati e sei
vecchi endpoint spenti. Sei endpoint correnti portano il totale a 54;
i due SaaS intermedi creati nel solo task 5 sono stati ricreati da Compose
per installare il controllo corretto, con gli stessi volumi dati.
Il log iniziale dell'aggiornamento anticipava erroneamente la conservazione
di questi due intermedi: `deployment-plan.json` e l'audit finale documentano
la ricreazione effettiva. Nessun container presente prima del task è rimosso.
I quattro peer Costa concordano ad altezza 43; la rete storica rimane a 203.
Libreria nativa, ontologia di ranking, snapshot e tre gateway sono invariati.

Tutti i **6.354 artefatti storici** e i **143 file protetti** censiti all'avvio
hanno digest invariati. Questo confronto parte dallo stato accettato dopo
le anomalie del task 4; non ricostruisce i byte persi allora. Il riepilogo
finale è in `verification.json`, con sorgenti modificati copiati in
`source-code/` e manifesto di integrità degli artefatti.

Il punto 5 della roadmap è concluso. Il prossimo è il punto 6, composizione
predefinita di due azioni con ordine, prerequisiti, effetti e compatibilità
valutati separatamente per ciascun tenant.
