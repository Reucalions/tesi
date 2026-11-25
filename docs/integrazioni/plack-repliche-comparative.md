# Plack: protocollo delle repliche comparative

Raccolta conclusa il 24 novembre 2026: **12 slot osservati, 11 workflow
completati, uno slot con budget esaurito e 16 tentativi**. La
[sintesi sperimentale](../tecnica/plack-sintesi-sperimentale.md) e il
[pacchetto riproducibile](../../evaluation/plack-comparison/results-20261124/README.md)
riportano risultati, fallimenti e limiti. Il protocollo originario e gli
addenda seguenti rimangono distinti, con i rispettivi digest.

La raccolta del punto 8 della [roadmap](../roadmap-plack-attuale.md) usa un
solo caso, CVE-2025-40923, su due tenant e due modalità. Ogni combinazione
ha tre ripetizioni: dodici repliche programmate. Le prove storiche, i collaudi
delle metriche, il registro, il feedback e la composizione non entrano nella
coorte comparativa.

Protocollo e prove della nuova campagna:
`output/plack-replications-20261124/`. Il file `protocol.json` con il suo
SHA-256 viene congelato prima del primo run. Le azioni restano in dry-run.
Repository dei servizi su `costa-thesis`, framework su `full`, senza commit
o push. Deployment applicativo e immagini restano quelli del task 5;
il monitoraggio resta quello del task 7.

## Domande e criteri

1. Lo stesso caso produce scelte coerenti con le policy A/B e conserva
   workflow, artefatti, sessioni, memorie e provenance separati?
2. Quali differenze osserviamo fra il percorso deterministico e CAMEL in
   esito, tool, richieste LLM, tentativi/recuperi, durata e RSS del launcher?
3. Il ranking di due candidate viene seguito dalla validazione e dal
   fallback alla prima effettivamente applicabile?

Le due candidate appartengono al catalogo fissato dell'operatore: upgrade
e generatore SID sicuro. CAMEL ne produce la revisione motivata e coordina
le acquisizioni; non inventa nuove contromisure, score o capacità.
Il ranking nativo attribuisce lo stesso score alle due candidate; l'ordine
stabile per ID presenta l'upgrade per primo. Si attende upgrade per A e,
per B, rifiuto dell'upgrade e scelta del generatore sicuro. Una scelta
inattesa viene registrata come risultato; non causa una ripetizione selettiva.

## Invarianti e ordine

Profili originali in `output/plack-camel-20261121/profiles/`, catalogo SHA-256
`5468deb5ebd348bd9135a0c2b9c07a8266c37d368c2c3f1af0015b16728f10f4`,
snapshot `urn:costa:plack:snapshot:v2:0202bc974230e8a5` e policy A/B invariati.
Sorgenti eseguibili, profili e revisioni dei repository sono verificati
prima di ciascun nuovo tentativo. Nessuna correzione al backend o al percorso
agentico viene introdotta a metà raccolta.

| Blocco | Ordine prefissato |
| --- | --- |
| 1 | A deterministico → B CAMEL → A CAMEL → B deterministico |
| 2 | B deterministico → A CAMEL → B CAMEL → A deterministico |
| 3 | A CAMEL → B deterministico → A deterministico → B CAMEL |

L'ordine alterna parzialmente tenant e modalità; non è una randomizzazione
né un controbilanciamento completo. Ogni esecuzione ha un processo nuovo,
directory nuova, identità nuove e l'ambito metrico `comparative_replication`.
I run sono seriali, con cinque secondi di intervallo fra tentativi. Le suite
del framework e le installazioni delle dipendenze terminano prima della
raccolta; non vengono eseguite durante le misure.

Ollama mantiene il modello `tesi-apache-qwen3:4b-32k`, digest
`470a5adcca784ebc7455f6f97af5ab1bab524d6493dd150e14b2ebfc87d14827`,
temperatura zero, contesto 32.768 e budget di uscita 4.096. Prima di ogni
tentativo, in entrambe le modalità, una richiesta con prompt vuoto precarica
il modello senza generare testo; vengono verificati digest e contesto
effettivo con `/api/ps`. Questa preparazione comune è fuori dal timer del
workflow. La baseline non costruisce agenti o client di inferenza: le sue
richieste LLM rimangono zero. La cache dei prefissi Ollama non viene svuotata;
la raccolta riguarda questo assetto locale con modello precaricato.
Riferimenti: [API generate](https://docs.ollama.com/api/generate),
[modelli caricati](https://docs.ollama.com/api/ps).

## Fallimenti e denominatori

Il difetto di propagazione osservato nel task 7 rimane dichiarato: un commit
atteso sul peer del chiamante non garantisce che tutti gli endorser abbiano
già ricevuto il blocco successivamente letto. Il protocollo conserva il
backend attuale e rende visibili eventuali fallimenti, senza aggiungere
retry nascosti alla chiamata di ranking.

Per ciascuno dei dodici slot sono ammessi al massimo tre tentativi completi,
solo dopo uscita fallita o manifest non concluso. Ogni nuovo tentativo ha
processo, directory e run ID nuovi. Si conservano log, artefatti, errori,
misure disponibili e scritture Fabric valide dei tentativi falliti. Il
coordinatore CAMEL conserva i propri limiti preesistenti: retry di attività
e nuove esecuzioni complete sono conteggi distinti.

Il risultato primario usa tutti i dodici primi tentativi: completamento,
scelta e fallimenti, con denominatore esplicito per ciascuna cella. Se sono
necessari tentativi ulteriori, la sintesi riporta anche numero e costo di
tutte le esecuzioni. Le durate dei dodici run conclusi sono statistiche
descrittive condizionate al completamento, non una stima che ignora i guasti.
Un fallimento al terzo tentativo lascia il relativo slot incompleto e non
permette di dichiarare concluse le dodici repliche.

## Misure e verifiche

La raccolta riusa il [contratto metrico](plack-metriche-dashboard.md):
durata di workflow e nove fasi, tool, richieste logiche LLM/token, errori,
retry e recuperi di attività, RSS campionata del launcher e discendenti,
finestre Fabric e ricevute dei commit. I retry interni HTTP/SDK non
strumentati restano ignoti; i campioni mancanti non diventano zeri.

La RSS esclude il processo Ollama già avviato e i servizi esterni; la somma
RSS può contare pagine condivise. I campioni possono perdere picchi brevi.
Le metriche Fabric misurano il traffico condiviso dei peer nella finestra,
non la sola attività del tenant; la stessa transazione compare su quattro
peer e non va contata quattro volte. Gli errori di campionamento sono
distinti da errori dei tool e fallimenti delle attività.

Alla fine della raccolta si verificano gli artefatti tipizzati e le tracce
SDK effettive, gli input comuni e le differenze di policy, ranking e
validazioni, selezione, commit e provenance. Nuove sessioni MCP rileggono
indipendentemente le finalizzazioni. Si controllano le identità dei processi,
gli agenti e le memorie CAMEL, i percorsi degli artefatti e gli identificatori
dei grafi/decisioni/finalizzazioni. Questa separazione applicativa non
equivale a riservatezza dello stato dai gestori degli altri peer consortili.

La prova di feedback resta separata: si rilegge via MCP il ciclo del task 5
con i due feedback e la versione riqualificata 1.0.1, verificando contenuto,
origine e idempotenza. Non cambia il catalogo usato dalle dodici repliche e
non dimostra miglioramento dei pesi o efficacia operativa del rimedio.

La sintesi usa dati individuali, mediane, media, minimo/massimo e dispersione
con denominatore osservato. Con tre ripetizioni per cella non si sostengono
significatività statistica o generalizzazioni a casi/modelli diversi. Figure
e CSV accompagnano il report; i dati JSON e i digest delle fonti permettono
il ricalcolo senza ripetere le operazioni Fabric.

## Esecuzione e ripresa

```sh
.venv/bin/python examples/observed-plack/prepare_replications.py \
  --output output/plack-replications-20261124 \
  --profiles output/plack-camel-20261121/profiles \
  --registry output/plack-monitoring-services-20261123/registry

.venv/bin/python examples/observed-plack/run_replications.py \
  --root output/plack-replications-20261124
```

Il preparatore rifiuta un protocollo già congelato. Il runner ha un lock
esclusivo e un registro degli eventi persistente: la ripresa verifica i
digest degli artefatti già conclusi e non li riesegue. Se un processo figlio
del precedente avvio è ancora attivo, rifiuta una seconda esecuzione.
Preflight abbandonati e tentativi interrotti sono preservati. Le credenziali
non sono stampate nei log o copiate nel report.


## Interruzione dell’ambiente e ripresa del 24 novembre

L’utente ha spento tutti i container per ridurre i consumi del computer.
Cinque repliche erano concluse. Il primo tentativo della sesta replica
(CAMEL A, ripetizione 2) ha incontrato `BACKEND_UNAVAILABLE` durante la
rilettura della finalizzazione ed è fallito; il controllo di disponibilità
successivo ha fermato il runner senza avviare il secondo tentativo.
Artefatti, costi e 172 errori di campionamento Fabric restano conservati.
La ricevuta di pubblicazione al blocco 73 è presente: lo spegnimento ha
impedito la rilettura e la chiusura del workflow, non ha annullato il commit.
Il fallimento è classificato come interruzione esterna dell’ambiente,
senza attribuirlo a un difetto intrinseco dell’orchestrazione.

La ripresa usa lo stesso protocollo, codice, modello, catalogo e profili,
con un nuovo processo per il secondo tentativo dello slot 6. Sono stati
riavviati soltanto 18 container esistenti: un orderer Costa, quattro peer,
otto istanze chaincode, due SaaS correnti e tre servizi di monitoraggio.
Rete storica, CA, CLI e versioni precedenti restano spente. Nessun container,
volume o immagine è stato ricreato. I peer Costa erano concordi all’altezza
74 prima della ripresa; i sei target di monitoraggio erano attivi.

`restart-20261124/continuation-addendum.json` registra questa variazione
senza modificare il protocollo congelato. Le misure distinguono le due
condizioni dell’ambiente (`environment_epoch`) e il tentativo interrotto
(`external_interruption`). La riduzione da 32 a 18 container attivi, il
riavvio e lo stato della cache limitano il confronto dei tempi: non si
presenta la campagna come benchmark ininterrotto in condizioni identiche.
La rete storica rimane spenta: il suo ultimo livello verificato è 203,
non una nuova misura effettuata dopo lo spegnimento.


## Scelta concordata: conservare il codice e osservare tutti i dodici slot

Dopo l’esaurimento dello slot 6, l’utente ha scelto di mantenere il codice
fissato e includere i fallimenti nei risultati. `continuation-policy.json`
e il relativo digest registrano la scelta prima degli slot rimanenti.
L’unica variazione del controllo della raccolta è passare allo slot
successivo dopo tre tentativi falliti, conservando lo slot come
`budget_exhausted`. Il limite rimane tre per ogni slot, senza un quarto
tentativo dello slot 6. Profili, prompt, codice misurato, modello, catalogo,
snapshot, ordine e politica di selezione restano congelati.

`evaluation/plack-comparison/continue_collection.py` importa la funzione
`launch` del controller originale: esegue gli stessi controlli di integrità,
precondizionamento e acquisizione, con nuovi processi e artefatti. Il suo
digest è fissato nell’addendum. I quattro test del controllo sono terminati
prima della continuazione; nessuna suite viene eseguita nei periodi misurati.

La chiusura della raccolta significa dodici slot osservati, non dodici
workflow necessariamente riusciti. Per ogni cella rimangono tre primi
tentativi, tutti inclusi in `primary-attempts.csv`. `attempts.csv` conserva
anche gli ulteriori tentativi. Gli slot esauriti e i costi dei fallimenti
restano nel rapporto, distinguendo l’interruzione esterna dagli altri errori.
Le statistiche condizionate ai completamenti usano n effettivo, anche zero;
un tempo non osservato non viene sostituito con zero. `statistics.csv`
distingue first_attempt, completed e all_attempts.

Questa continuazione modifica esplicitamente la regola di arresto globale
del protocollo originario, senza riscriverlo. I risultati non saranno
presentati come dodici successi o come campagna ininterrotta. I controlli
di equivalenza degli esiti richiedono un riferimento CAMEL concluso dello
stesso tenant; se la stessa ripetizione è fallita, il confronto di input ed
esiti usa un’altra ripetizione conclusa e non viene qualificato come coppia
di misure prestazionali.


## Completamento del ripristino: CA dei tenant

Il primo ripristino selettivo a 18 container ha omesso una dipendenza:
il bridge MCP crea un client con token vuoto e richiede `/user/enroll`
alla CA del tenant per ogni nuova sessione. Il primo tentativo di B r2
nella continuazione ha ricevuto `HTTP_ERROR` prima che il SaaS registrasse
l’esecuzione del ranking. Questa attribuzione ambientale si basa sul codice
congelato del bridge, sulle CA spente e sulle riletture autenticate riuscite
dopo il ripristino; il messaggio HTTP conservato è generico.

Il tentativo successivo di B r2 è stato interrotto con SIGINT, conservando
manifest, eventi e riepilogo con `KeyboardInterrupt`. Il controller è stato
fermato durante il ripristino, per impedire altri avvii. Le due CA esistenti
`ca.org1.costa.test` e `ca.org2.costa.test` sono state riavviate a tentativo
chiuso. Due nuove sessioni MCP hanno riletto decisioni originali A/B,
verificandole esattamente, prima di riprendere il controller. Nessuna
modifica a codice, immagini, profili o parametri del modello.

Il gruppo necessario è quindi di 20 container; CA dell’orderer, CLI,
rete storica e versioni precedenti restano spente. Il limite di tre
tentativi continua a includere anche l’interruzione operativa. I file
`ca-dependency-addendum.json`, `ca-repair-request.json`,
`ca-repair-readback/` e `runtime-after-ca-repair.json` sono nella cartella
`restart-20261124/` e conservano prove e tempi della correzione.

Si distinguono tre condizioni: before_shutdown (32 container),
restart_18_CA_off e restored_20_CA_on. `failure_classification` separa
lo spegnimento dell’utente, la dipendenza omessa dall’operatore,
l’interruzione per il ripristino e gli altri errori di esecuzione.
Il tempo esterno rilevato dal controller del tentativo interrotto include
la pausa: è conservato come controller_observed_wall_seconds e non viene
spacciato per tempo del launcher, che resta null per quel tentativo.
Il workflow_seconds salvato dall’osservatore rimane una misura effettiva.
Le richieste LLM interrotte possono avere token non noti: i conteggi
osservati sono accompagnati da llm_usage_unknown_calls, senza stime inventate.

## Chiusura e diagnostica temporale dopo la raccolta

La baseline conclude sei slot al primo tentativo; CAMEL quattro al primo
e cinque entro il budget. A CAMEL r2 resta esaurito. Sono verificati i
cinque tentativi falliti, le undici finalizzazioni concluse, le riletture
indipendenti e i rifiuti cross-tenant. La ricevuta nativa al blocco 73 del
tentativo interrotto è confermata senza cambiare il suo esito fallito.

La diagnostica a posteriori degli eventi confronta orologio civile e timer
monotono, con soglia descrittiva di cinque secondi e nessuna esclusione.
Due run B CAMEL mostrano scarti di 3.708,17 s e 8.039,90 s, compatibili con
sospensione del computer; la causa non è verificata indipendentemente.
`timing-observations.csv` conserva finestre, differenze e digest delle fonti.
`workflow_seconds` rimane il tempo monotono osservato;
`launcher_wall_seconds` conserva il tempo civile del processo, con estremi
diversi da quelli della finestra metrica. Le latenze non sono presentate
come benchmark continuo in condizioni uniformi.

Il tentativo interrotto B r2 a2 ha dodici risposte SDK con usage e una
richiesta senza risposta: 68.265 token prompt e 1.240 completion sono
conservati come consumo osservato, con totale reale ignoto.
`token_counts_complete` e `llm_usage_unknown_calls` mantengono visibile
questa distinzione nei dati e nei CSV.

970 test Python passati dopo la raccolta, inclusi dieci test statistici e
quattro del controllo di continuazione. La prima esecuzione della suite
finale nel sandbox è stata interrotta per errori PermissionError sui socket
dei server di test; log conservato e suite completa rilanciata con accesso
locale. Nessuna suite durante le misure o nei repository SaaS originali.
Il ricalcolo offline, i digest e la conservazione degli artefatti sono
controllati separatamente dall'esecuzione sperimentale.
