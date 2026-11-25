# Registro condiviso delle strategie Plack

Il registro aggiunge tre operazioni di dominio al percorso MCP → SaaS →
Fabric: `publish_strategy_version`, `search_strategy_versions` e
`get_strategy_version`. Non occorre un nuovo chaincode: le versioni sono
conservate nell'argumentation esistente, separatamente da grafi e
raccomandazioni contestuali. I servizi restano su `costa-thesis`; il framework
resta su `full`.

## Versioni e qualificazione

La chiave identifica CVE, organizzazione proprietaria, strategia e versione.
I contenuti sono immutabili: stessa versione e stessa origine restituiscono
la pubblicazione originale; un'origine diversa produce conflitto. Le versioni
sono pubbliche nel consorzio. L'identità Fabric determina il proprietario;
il chiamante non può inviare autore, punteggi o qualificazione arbitrari.

Una pubblicazione deve riferirsi a una finalizzazione del proprio tenant.
Il SaaS rilegge la decisione e le validazioni registrate; il chaincode deriva
il template dalla finalizzazione. Servono accettazione nativa, accettazione
operativa e stato effettivo `accepted`. Sono distinti due livelli:

- `selected-validated`: candidata accettata e selezionata nella decisione originale;
- `validated-alternative`: candidata accettata ma non selezionata.

Questa ammissione comprende le alternative validate, estendendo la proposta
iniziale che considerava solo la strategia selezionata. Nel caso fissato A
seleziona sempre l'upgrade, mentre B lo vieta: pubblicare anche il generatore
sicuro consente di mostrare un riuso positivo senza cambiare policy o scelta
di A. La distinzione resta esplicita. Nessuna qualificazione attesta
l'applicazione del rimedio: tutte le decisioni sono in dry-run.

Il template comprende azione, prerequisiti, vincoli, riferimento semantico,
individuo KG e annotazioni MITRE versionate. Il record aggiunge digest del
contenuto, finalizzazione e digest del documento sorgente, proprietario,
versione e transazione di pubblicazione. Non trasferisce capacità del tenant,
divieti, score o accettazione al consumatore. Le annotazioni D3FEND/ATT&CK
conservano il loro ruolo di metadati.

La ricerca richiede una CVE, limita ogni pagina a 1–50 elementi e usa un
bookmark per continuare nell'ordine lessicografico delle chiavi. Non seleziona
automaticamente la versione più recente. Usa scansioni per intervallo
compatibili con LevelDB; non richiede query ricche CouchDB. I metodi generici
per i grafi rifiutano il namespace `strategy:`.

## Riuso nel contesto di B

`StrategyRegistryClient` espone una capacità separata dai tool di decisione.
La lettura è predefinita; la pubblicazione richiede l'abilitazione esplicita
del client. I contratti MCP sono fissati in
`thesis_agents/data/shared-strategy-registry-v1.json`. Gli stessi metodi
documentati possono essere adattati a tool CAMEL; i normali client di ranking
non acquisiscono automaticamente autorità di pubblicazione.

La preparazione del riuso cerca e recupera le versioni esatte tramite MCP,
verifica digest e ricevute, e materializza i loro requisiti nel catalogo del
caso. I riferimenti semantici devono coincidere con il perimetro configurato
dall'operatore. Descrizioni e binding del caso restano configurazione locale;
azione, prerequisiti e vincoli provengono dai template recuperati. B mantiene
capacità, divieti e ontologia propri.

Le candidate hanno contratti specifici, `registry-case-candidates-v1` oppure
`camel-registry-case-candidates-v1`, e conservano i record delle versioni.
Il loro digest entra nella preparazione, nelle richieste di validazione e
nella finalizzazione. Il generatore canonico esterno rimane invariato.
Il percorso ripete acquisizione delle fonti, preparazione, ranking nativo,
validazione semantica e operativa, selezione e finalizzazione.

La finalizzazione accetta l'estensione opzionale `registry_sources`, con
copertura esatta delle candidate. SaaS e chaincode confrontano i riferimenti
con lo stato del registro e con i requisiti della nuova decisione. La
provenance PROV-O include le versioni pubblicate e relazioni
`prov:wasDerivedFrom`; il client verifica questi collegamenti. I documenti
precedenti, privi dell'estensione, conservano il loro formato e le loro
ricevute originali.

## Riproduzione del collaudo

Gli script sono in `examples/observed-plack/`:

1. `prepare_registry_reuse.py`: pubblicazione di A, ricerca paginata e
   recupero da B, rifiuti attesi e creazione dei profili di riuso.
2. `run_baseline.py`: nuova esecuzione deterministica sul profilo di B;
   quando rileva versioni del registro usa il manifesto
   `plack-registry-reuse-v1`, distinto dalle repliche comparative.
3. `verify_registry_reuse.py`: verifica degli artefatti e del legame tra
   pubblicazioni e finalizzazione del consumatore.
4. `reread_registry.py`: nuove sessioni MCP per riletture, idempotenza e
   conflitto fra origini diverse della stessa versione.

Le prove iniziate il 22 novembre e proseguite il 23 sono in
`output/plack-registry-20261122/`. Le nuove configurazioni sono in
`services/compose.saas.json` e `services/compose.ranking.json`; i volumi dati
dei SaaS sono quelli esistenti. I container precedenti sono conservati spenti.
La definizione Fabric resta versione 1.0, sequenza 1: cambiano i server CCaaS
agli endpoint esistenti. Non reinizializzare Fablo.

## Risultati del collaudo

A ha pubblicato `S_PLACK_UPGRADE:1.0.0` al blocco 32 e
`S_PLACK_SECURE_SID:1.0.0` al blocco 33. La prima è `selected-validated`,
la seconda `validated-alternative`; entrambe derivano dalla finalizzazione
originale di A della baseline deterministica. B le ha trovate in due pagine
da un elemento e recuperate con digest e ricevute identici.

Il nuovo run B è `run-a0be4244f5644b089f7685b08c8f9903`: otto nodi del DAG
completati, 26 chiamate del controllore comprese otto letture di contesto,
nessuna richiesta LLM, durata complessiva circa 200 secondi. B rifiuta
nuovamente l'upgrade e seleziona `S_PLACK_SECURE_SID`. La nuova
finalizzazione `FIN_f4e114b53733958e49d9e04611cba6a349b1aa3ed682beeae289a1c7f2d9df44`
è committata al blocco 36, transazione
`1ced857712f9a9ac58ec62b6ad4bc65f2068043cbde80db2ac7a928a0f7acb69`.
I riferimenti alle due versioni sono verificati sia nel documento sia nella
provenance.

Riletture indipendenti prima e dopo il riavvio di entrambi i SaaS confermano
versioni, ricevute e finalizzazione. Ripubblicazioni identiche e
rifinalizzazione conservano le transazioni originali. Un'altra finalizzazione
di A non può sovrascrivere la stessa versione (`FINALIZATION_CONFLICT`). B
non può pubblicare usando la decisione di A né qualificare il proprio
upgrade rifiutato: i due tentativi ricevono `INVALID_REQUEST`; l'ownership
Fabric è verificata separatamente dai test Go.

Suite finale: 874 test Python, 218 SaaS eseguiti nella copia isolata,
47 bridge MCP e 22 test Go principali (52 includendo i sottotest).
Ruff e controlli sulle nuove righe completano la verifica statica.
Il bridge conserva whitespace preesistente, registrato in `diff-check.log`. Il primo
tentativo del collaudo negativo, che riusava una sessione dopo il rifiuto,
rimane in `registry/`; il percorso riuscito è in `registry-r2/`.

L'audit conserva tutti i 42 container precedenti: 36 invariati, sei vecchi
endpoint spenti e sei nuovi endpoint attivi, per 48 container complessivi.
I quattro peer Costa concordano ad altezza 37; la rete storica resta ad
altezza 203. Libreria nativa di ranking, ontologia di ranking e tre gateway
delle fonti sono invariati.

Le prove principali sono `reuse-verification.json`,
`readback-after-restart/verification.json`, `runtime-verification.json`,
`deployment-plan.json`, i log delle suite e `artifact-manifest.json` nella
directory del task.

## Limiti

Il collaudo di riuso è deterministico e non costituisce una nuova esecuzione
LLM o una replica del confronto CAMEL/baseline. Il contratto delle candidate
supporta anche la revisione CAMEL; la ricerca e la pubblicazione del collaudo
sono guidate dal controllore. I rimedi non sono applicati. Feedback,
adattamento e composizione restano task successivi.

Le ricevute sono controlli del backend su commit e rilettura, non attestazioni
crittografiche dell'immagine o del codice in esecuzione. La precedente
assurance del chaincode resta `UNVERIFIABLE`; l'audit dei file e delle immagini
è una prova distinta. La condivisione non introduce riservatezza rispetto
agli amministratori degli altri peer.

Durante l'ispezione iniziale è stato invocato per errore lo script di audit
della baseline con `--help`, opzione che quello script non gestisce: ha
rigenerato `output/plack-baseline-20261122/runtime-after.json`. Il manifest
storico è conservato e segnala la differenza dei byte; gli originali esatti
di quel singolo snapshot non sono recuperabili. Il confronto normalizzato
con lo snapshot precedente conferma che cambia solo l'ordine degli array
dei mount. Non risultano modifiche allo stato dei servizi. `audit-incident.json` e
`historical-artifacts-check.json` documentano l'evento: gli altri 5.721 file
storici verificati conservano i digest originali.

Le prime suite SaaS sono state lanciate direttamente nel repository esterno:
alcuni test preesistenti cancellano la directory locale delle decisioni e
rigenerano `fablo-rest/data/benchmark_results.json`. Sono stati ripristinati
15 file storici da copie con digest identico agli originali. Il benchmark
locale originale non ha una copia recuperabile: i nuovi byte sono conservati
in `regenerated-local-benchmark.json` e l'anomalia è descritta in
`local-test-side-effect.json`. Dei 142 file protetti, 141 conservano il digest
originale; le relazioni e i documenti DOCX/PDF sono invariati. I volumi Docker
del dimostratore non sono coinvolti. La verifica finale SaaS usa una copia
isolata in `checks/saas/`: usare questa modalità anche nei prossimi task,
confrontando i sorgenti con il repository prima dell'esecuzione.
