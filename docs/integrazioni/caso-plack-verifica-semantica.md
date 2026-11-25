# Caso Plack: verifica semantica preliminare

Il 19 novembre 2026 è stato completato il primo controllo del caso
**CVE-2025-40923, Plack::Middleware::Session 0.34**. La copertura CTI e i due
rimedi sono confermati; Tiny-ME distingue i prerequisiti delle due azioni in
un modello sperimentale esplicito. Il caso può proseguire nell'implementazione,
ma **non è ancora qualificato come percorso completo sui due tenant**.

Entrambi i repository esterni sono rimasti su `costa-thesis`. Il controllo
non modifica il codice applicativo, l'ontologia in uso o il ledger storico.

Passo successivo dello stesso giorno: [supporto operativo del workaround](workaround-plack-contratto-operativo.md).
Il rifiuto descritto sotto riguarda la versione precedente; la nuova policy v2
è implementata e collaudata separatamente, ancora da distribuire ai servizi.

## Caso e rimedi

L'[avviso ufficiale del CPAN Security Group](https://lists.security.metacpan.org/cve-announce/msg/31223483/)
descrive ID di sessione prevedibili nelle versioni precedenti alla 0.35 e indica
due alternative:

| Strategia | Rimedio | Individuo originale nel KG |
| --- | --- | --- |
| Aggiornamento | Passare alla 0.35 o successiva, verificando la versione precisa da fissare per la demo | `CVE-2025-40923_Containers_Cna_Solutions` |
| Workaround | Cambiare `sid_generator` usando un generatore con entropia sicura del sistema | `CVE-2025-40923_Containers_Cna_Workarounds` |

La soglia 0.35 riguarda questa CVE: non equivale alla qualificazione generale
di una versione come sicura. L'avviso HTML è archiviato con URL, data e digest.
I due rimedi esistono già nel KG; nessun nuovo rimedio è stato aggiunto.

## CTI e proiezione originale

Rieseguite due query con `LookupService` reale, in-process e in sola lettura.
Il mapping effettivo del framework conferma:

| Query dichiarata | Esito | Finding |
| --- | --- | --- |
| MIYAGAWA, Plack::Middleware::Session 0.34 | `matched` | CVE-2025-40923 |
| MIYAGAWA, Plack::Middleware::Session 0.35 | `no_findings` | Nessuno nello snapshot esaminato |

Dataset, digest del motore e assessment coincidono con le prove del 6 novembre.
L'indice SQLite resta `e3566009408385c7aea7901a9e6499132f0ae4bb07ccbd80d22e2171e5f7990c`.
Non sono chiamate MCP né osservazioni di un'applicazione in esecuzione.

Riutilizzata la proiezione ALN completa prodotta il 6 novembre, senza ripetere
la scansione del generatore. Ricalcolato il digest del KG originale da
5.062.301.486 byte: `0ffa87d0ff610cd7860dc3cae4bd84e65ab223569ba19ef2f4240fba6da59350`.
Verificati anche il proiettore Costa e il relativo manifesto di installazione.

I due profili originali condividono le espressioni di contesto, fatta eccezione
per il tipo `Solutions`/`Workarounds`. Non contengono i prerequisiti delle azioni.
All'asset diagnostico generato dal builder originale è stata aggiunta soltanto
la normale ABox di collegamento al prodotto/versione interessati.

**Esito nativo senza estensioni:** entrambe le candidate hanno abduzione 35,
contrazione 0, score 65 e stato `requires_prerequisites`. Il semplice cambio
di CVE non risolve quindi il limite del precedente C1.

## Profili sperimentali delle azioni

Creata un'ontologia separata nel namespace locale
`urn:costa:plack:semantic-probe:v1#`. Contiene due richieste di validazione,
associate nel manifesto ai rimedi originali, e contesti dichiarati del
dimostratore. Non sostituisce gli individui KG e non è caricata nei servizi.

| Richiesta | Prerequisiti modellati |
| --- | --- |
| `UpgradeRequest` | Target Plack 0.34; aggiornamento consentito; finestra di manutenzione; capacità di aggiornare il pacchetto; compatibilità verificata |
| `SecureSidGeneratorRequest` | Stesso target; modifica applicativa consentita; supporto all'override; entropia di sistema; implementazione sicura verificata; attivazione della configurazione verificata |

Override ed entropia discendono dal rimedio ufficiale. Finestra e aggiornamento
del pacchetto riprendono la policy operativa esistente. Permessi e verifiche
sono condizioni esplicite del protocollo sperimentale. Le capacità tecniche
sono **ipotesi dichiarate, ancora da osservare nel workload**; non sono risultati
di installazione, compatibilità o efficacia della contromisura.

I prerequisiti sono distinti dal contesto CVSS della vulnerabilità. Non sono
stati copiati attributi della CVE sull'asset per ottenere un'accettazione.
L'assenza di un permesso resta informazione mancante; un divieto esplicito è
modellato con `ObjectComplementOf`.

## Prova Tiny-ME e interpretazione SaaS

Eseguiti **18 confronti nativi**: due sul modello originale, due autocontrolli
risorsa/richiesta coincidenti e quattordici sul modello sperimentale. Tutti
completati, con ontologie coerenti. Il parser compilato Costa
`DomainValidation.parseAffinity` ha verificato tutti gli stati attesi.

| Contesto sperimentale | Aggiornamento | Workaround |
| --- | --- | --- |
| A: entrambi consentiti, capacità dichiarate complete | `accepted` | `accepted` |
| B: aggiornamento esplicitamente vietato | `rejected` | `accepted` |
| B: aggiornamento vietato, entropia non attestata | `rejected` | `requires_prerequisites` |
| Permesso di aggiornare non attestato | `requires_prerequisites` | `accepted` |
| Entrambe le modifiche vietate | `rejected` | `rejected` |
| A: compatibilità dell'aggiornamento non attestata | `requires_prerequisites` | `accepted` |
| Target esplicitamente diverso da Plack 0.34 | `rejected` | `rejected` |

Nei casi accettati abduzione e contrazione sono zero. Nei controlli negativi
del modello sperimentale la penalità rilevante è 1. Il calcolo nativo restituisce
quindi anche score 99 per richieste respinte: **lo stato dipende da conflitti
e prerequisiti, non da una soglia arbitraria sul punteggio**. Questi score sono
affinità semantiche del contratto esistente, non valori del ranking BWAF,
probabilità di successo o misure di efficacia.

Riusati senza modifiche i sorgenti Costa di caricamento, classificazione,
compatibilità, abduzione/contrazione e `calculateScore`, nella stessa routine
interna usata da `ExplainAffinity`. Il controllo non invoca la transazione
Fabric, la cache ledger o un server SaaS. Per interpretare l'output è stato
usato il codice già compilato nell'immagine `costa-fablo-rest:20261119`.

Il builder `costa-tinyme-probe-builder:20261119` è stato materializzato dalla
cache della build Costa, con il log finale interamente `CACHED` per gli step
di compilazione. La prova nativa è durata circa 108 secondi, compilazione
inclusa, in un container temporaneo linux/amd64, senza rete, con sorgenti in
sola lettura, due CPU e limite di memoria di 1,5 GiB. Anche il parser ha usato
un container temporaneo senza rete. I due tentativi preliminari falliti per
montaggi/dipendenze sono conservati; non sono confronti semantici riusciti.
Un tentativo di materializzare il builder con rete disabilitata aveva
invalidato la cache ed è fallito prima del test; la successiva build con le
impostazioni originali ha riusato la cache.

## Limite operativo e prossimo task

Verificato con `OperationalValidation.validateContext` reale che l'azione
proposta **`configure_sid_generator` viene rifiutata con `INVALID_REQUEST`**.
Il contratto attuale ammette `upgrade`, `isolate`, `block_deployment`, `monitor`.
Il workaround non è stato rinominato come una di queste azioni.

Il prossimo task circoscritto è introdurre l'azione operativa del workaround,
con prerequisiti verificabili e contratti coerenti fra framework, MCP e SaaS.
Restano poi il workload Perl osservato e il raccordo canonico dei profili di
validazione ai rimedi KG, con nuova ontologia contestuale, chiave e digest.
Le dichiarazioni sperimentali non devono diventare capacità runtime automatiche.

Il ranking deve continuare a riferirsi alle candidate KG originali. L'associazione
a una richiesta di validazione deve essere esplicita e versionata, mantenendo
i controlli di appartenenza alla CVE e di integrità. La presente prova non
stabilisce quale candidata arriverà prima nel ranking: A accetta entrambe;
il fallback su B dovrà essere verificato dopo il ranking effettivo.

Non sono ancora implementati il workload, le comunità CAMEL separate, un run
completo, D3FEND/ATT&CK, la composizione o il riuso sul ledger. La scelta Plack
è confermata per proseguire, subordinata a questi raccordi; il giorno 1 della
roadmap non è dichiarato interamente concluso.

## Conservazione e riproduzione

Verificati invariati 105 file della pipeline e 881 del ledger, HEAD, riferimenti
Git, stato dei working tree e branch `costa-thesis`. Tutti i 17 container
preesistenti, reti, volumi e tag delle immagini precedenti sono invariati.
L'unica nuova immagine è il builder di prova, conservato per ripetere il controllo.
Nessuna transazione, distribuzione ontologica o contromisura eseguita.

Evidenze in `output/plack-semantic-check-20261119/`:

- `protocol.json`, `experimental-model.json`, `queries.json`: perimetro,
  condizioni, associazioni e confronti;
- `cti/`, `sources/`, `ontologies/`: risposte complete, fonti, manifesti e modelli;
- `results/native-results.json`, `results/parsed-results.json`: output reali
  e interpretazione del parser SaaS;
- `verification.json`, `artifact-manifest.json`: integrità e preservazione;
- `native-run.log`, `builder-build.log`, `attempts/`: esecuzione e diagnostica.

Per ripetere i confronti sugli input congelati, con Docker disponibile e le
immagini indicate, dalla radice del framework:

```sh
.venv/bin/python output/plack-semantic-check-20261119/execute_probe.py
.venv/bin/python output/plack-semantic-check-20261119/interpret_probe.py
.venv/bin/python output/plack-semantic-check-20261119/verify_probe.py
```

Gli script usano soltanto container temporanei senza rete e le directory di
questa prova. Le esecuzioni native precedenti vengono archiviate in `attempts/`.
Il preparatore rifiuta di sovrascrivere un protocollo già generato.

Aggiornamento successivo del 19 novembre: completati il
[contratto operativo del workaround](workaround-plack-contratto-operativo.md)
e il [piccolo workload Perl osservato](workload-plack-osservato.md).
Le condizioni del precedente esperimento Tiny-ME restano dichiarazioni
storiche: i risultati non sono stati ricalcolati usando le nuove osservazioni.
