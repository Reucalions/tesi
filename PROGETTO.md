# Progetto CTI agentico: architettura, funzionamento e risultati

Questa è la documentazione generale del progetto. Il [README](README.md)
contiene installazione e avvio. Il
[report accademico](docs/materiali/report-finale/Report_AlessandroCosta.pdf)
sviluppa la trattazione con esempi semantici, tabelle e grafici.

## Obiettivo e stato effettivo

Il prototipo trasforma evidenze sul software in raccomandazioni motivate:
identifica il componente osservato, consulta la conoscenza CTI, prepara
candidate, ne verifica compatibilità e policy e conserva decisione e
provenienza. L'obiettivo è una decisione controllabile, inclusa l'astensione
quando mancano informazioni, permessi o prerequisiti.

Sono disponibili un mockup, una pipeline con servizi reali, un dimostratore
Plack con due comunità CAMEL e due organizzazioni Fabric, una baseline
deterministica, registro e feedback delle strategie, composizione predefinita,
metriche e un servizio informativo MITRE completo nelle release fissate.
Le raccomandazioni rimangono in **dry-run**: non vengono automaticamente
applicati aggiornamenti o cambi di configurazione ai sistemi analizzati.

## Architettura e responsabilità

```mermaid
flowchart TD
    O[Gateway OpenTelemetry] --> T[TelemetryAgent]
    K[CTI MCP: KG cve2owl] --> V[VulnerabilityAgent]
    S[Gateway SBOM e OSV] --> C[CountermeasureAgent]
    T --> V
    T --> C
    V --> C
    T --> P[SemanticPreparationAgent]
    V --> P
    C --> P
    P --> A[StrategicAgent: ranking, validazione, selezione, finalizzazione]
    A --> M[Bridge MCP di dominio]
    M --> B[SaaS del tenant]
    B --> F[Fabric: argomentazione, Tiny-ME, decisione e PROV-O]
    R[Snapshot ATT&CK e D3FEND] --> I[MCP informativo in sola lettura]
    I --> V
    I --> C
    I --> P
    I --> A
```

| Componente | Responsabilità |
| --- | --- |
| TelemetryAgent | Acquisire e pubblicare l'evidenza runtime senza inventare attributi mancanti |
| VulnerabilityAgent | Interrogare CTI per lo stesso asset e conservare fonti, intervalli ed esiti incerti |
| CountermeasureAgent | Formulare candidate o rivedere il catalogo fissato del caso, rispettandone i vincoli |
| SemanticPreparationAgent | Collegare evidenze e candidate ai binding canonici e pubblicare OWL, ALN e grafi |
| StrategicAgent | Richiedere ranking e validazioni, scegliere la prima accettata e finalizzare la raccomandazione |
| Coordinatore CAMEL | Gestire dipendenze, pubblicazioni obbligatorie e recuperi limitati |
| SaaS e contratti Fabric | Gestire identità, policy, motori specialistici, persistenza e riletture |

Il percorso reale ha otto nodi: tre produttori, preparazione e quattro fasi
strategiche. Non sono otto ruoli autonomi. Le quattro fasi finali appartengono
allo stesso ruolo strategico. Un testo del modello che dichiara successo
senza pubblicare l'artefatto richiesto non sblocca i nodi successivi.

Gli agenti usano Fabric attraverso tool di dominio, secondo il percorso
**MCP → SaaS → Fabric**. Certificati, MSP, TLS, enrollment e dettagli dei
contratti rimangono nel backend. Il framework non introduce un proprio
ranking alternativo o un reasoner parallelo nel percorso nativo.

## Modalità di esecuzione

La scelta dei backend è distinta dalla scelta dell'inferenza.

| Percorso | Inferenza | Backend | Utilità |
| --- | --- | --- | --- |
| Mock con fixture | Nessuna | Mock locali | Prima prova e controlli dei contratti |
| CAMEL con mock | Modello reale configurato | Mock locali | Orchestrazione e tool calling |
| CAMEL reale | Modello reale configurato | CTI, preparazione e servizi nativi | Workflow completo con finalizzazione |
| Baseline Plack | Nessuna | Gli stessi servizi reali di CAMEL | Confronto del contributo dell'orchestrazione |
| Verifica dei pacchetti scientifici | Nessuna | Dati conservati | Ricalcolo di risultati senza servizi |
| Probe MITRE | Nessuna | MCP e snapshot locale reale | Collaudo informativo indipendente da Fabric |

`main.py` seleziona `mockup` o `real` con `--backend-mode`; `--mode`
seleziona fixture o CAMEL. La baseline reale usa il launcher dedicato
`examples/observed-plack/run_baseline.py`, non la modalità fixture.
L'opzione `--workflow pipeline` rende esplicite le dipendenze dei produttori;
`auto` riguarda il coordinamento CAMEL, non concede pubblicazioni arbitrarie.
Un errore del servizio reale non attiva automaticamente un mock.

## Evidenze, identità e copertura

I contratti Pydantic distinguono input, evidenza runtime, rapporto CTI,
candidate, preparazione e risultati strategici. Campi sconosciuti, identità
incoerenti e alterazioni dei contenuti sono rifiutati ai confini della sessione.
Digest e riferimenti rendono verificabile da quale ingresso dipende ogni
pubblicazione. Non provano da soli la veridicità del produttore originario.

### OpenTelemetry

Il gateway HTTP legge esportazioni SDK o fonti registrate esplicitamente
configurate. Filtra servizio, istanza, pacchetto e finestra e conserva origine,
timestamp e hash. Nome e versione devono essere dichiarati nell'instrumentazione
o sostenuti dal binding della fonte. Una dipendenza osservata non dimostra
automaticamente esposizione, deserializzazione o sfruttamento.

Nel caso Plack un osservatore Python esterno al processo Perl usa lo SDK OTel
per esportare le richieste native. Sono distinti timestamp della richiesta e
tempo di osservazione. Il workload controllato completa sei richieste e tre
sessioni per configurazione; il confronto baseline/workaround produce dodici
log SDK. Non è una strumentazione SDK Perl o una rilevazione di attacchi reali.

### CTI, identità del prodotto e pacchetti Ubuntu

Il servizio MCP interroga il KG cve2owl indicizzato in SQLite. Risposta,
versione, asset, evidenza e digest del dataset devono corrispondere alla
richiesta. `unknown`, ambiguità, copertura assente ed errore tecnico hanno
significati distinti da un risultato negativo.

Il resolver Apache distingue nome commerciale, alias CTI e pacchetto della
distribuzione: 113 identità candidate, sei equivalenti e 107 escluse nel
campione. Le voci associate corrispondono a 120 CVE distinte. La successiva
valutazione Ubuntu comprende 34 casi corretti dalla distribuzione, 28 non
interessati, 46 potenzialmente interessati e 12 indeterminati. Il confronto
usa la revisione completa Debian/Ubuntu, conservando i backport.

Identificare il prodotto non dimostra che il pacchetto inventariato coincida
con il processo osservato. Quando manca tale legame, il sistema può produrre
richieste di approfondimento anziché strategie. Una verifica pendente non
entra nel ranking delle contromisure.

### SBOM e OSV

Il gateway supply chain associa un componente CycloneDX all'asset mediante
servizio, nome, versione e coordinate. L'adapter implementa sottoinsiemi
espliciti Maven e CPAN; non dichiara un parser universale. Per Maven, OSV è
consultato per pacchetto e versione, completando tutte le pagine. Errori o
token ripetuti bloccano la risposta parziale.

La SBOM Plack deriva dall'installazione controllata e dal lock di 39
distribuzioni CPAN. Il modulo runtime è collegato alla distribuzione
`pkg:cpan/Plack-Middleware-Session@0.34`. Sono conservati hash degli archivi e
dei moduli caricati, che rappresentano oggetti differenti. Nella configurazione
studiata, CPAN dichiara OSV `unsupported` e non emette query: non è un esito
«nessuna vulnerabilità». Un advisory supplementare non diventa implicitamente
un finding CTI né una contromisura accettata.

### Applicazione Java per nuovi ingressi

`examples/observed-app/` conserva un workload Java che produce cinque log SDK
e una SBOM CycloneDX della build. Con Java 17 e Maven si preparano fonti nuove:

```sh
.venv/bin/python examples/observed-app/prepare.py \
  --component logback-core --dependency-version 1.5.24 \
  --output output/logback-fonti-nuove
```

Il controllo negativo usa 1.5.25; il profilo Log4j rimane il default. Lo script
confronta identità, versione e hash del JAR caricato con i dati di build. Non
avvia gateway o CAMEL. `--skip-build` riusa gli artefatti Maven esistenti ma
esegue di nuovo il programma: non va usato dopo cambi alla build.

## Preparazione canonica e ragionamento

L'operatore collega esplicitamente gli ID delle proposte agli individui del
KG. La preparazione controlla provenienza, copertura delle CVE e binding;
riusa i moduli della pipeline esterna per costruire asserzioni OWL dell'asset,
grafi per CVE e proiezioni ALN per Tiny-ME. Il modello non inventa IRI o
sinonimi per colmare un legame mancante.

Gli archi CVE–rimedio provengono dalla conoscenza. In presenza di più candidate,
un anello orientato secondo ID canonici è una convenzione di confronto, non
una relazione causale o una prova d'indipendenza dall'ordine. Polarità e pesi
nativi appartengono al backend; le stime linguistiche del mock non li sostituiscono.

Il ranking argomentativo conserva score e ordine restituiti dal servizio,
inclusi pareggi e valori negativi. I risultati non finiti, mancanti o estranei
agli ID attesi restano errori. Il caso a candidata singola usa la convenzione
dichiarata del servizio; non costituisce un benchmark multicandidata.

Tiny-ME valuta asset e rimedio con IRI assoluti e ontologia fissata. Abduzione,
contrazione e Bonus restano operazioni distinte. Penalità e spiegazioni native
non sono una probabilità. L'affinità normalizzata non modifica il ranking.

### Policy e selezione

La policy esplicita capacità, prerequisiti, azioni vietate e mapping dei vincoli.
È un contesto dichiarato dall'operatore, distinto dai fatti osservati. Una
risposta semantica favorevole non supera un divieto operativo.

| Esito effettivo | Significato |
| --- | --- |
| `rejected` | Conflitto semantico o divieto operativo |
| `requires_prerequisites` | Requisiti necessari non soddisfatti |
| `requires_review` | Condizioni non valutabili automaticamente |
| `accepted` | Esiti applicabili favorevoli |

La combinazione usa questa precedenza. Le candidate sono validate e conservate;
la selezione sceglie la prima effettivamente accettata nel ranking oppure
motiva l'astensione. Non trasforma la prima proposta in un'azione autorizzata.

## Servizi MCP esposti

L'interfaccia CTI fornisce lookup e metadati della fonte. Il bridge nativo
espone le seguenti operazioni strategiche:

| Tool | Funzione |
| --- | --- |
| `rank_remediations` | Conservazione del grafo e ranking dei rimedi |
| `validate_countermeasure` | Valutazione semantica e operativa |
| `get_decision` | Rilettura del ranking |
| `get_provenance` | Rilettura della provenienza della decisione |
| `finalize_recommendation` | Pubblicazione della raccomandazione condivisa |
| `get_finalization` | Rilettura di documento, PROV-O e ricevuta |

Registro e feedback aggiungono interfacce di pubblicazione, ricerca paginata e
recupero esatto di versioni e riscontri. Le relative autorità sono esplicite;
una connessione di sola lettura non acquista permessi di pubblicazione.

Il client esegue handshake e discovery, controlla gli schemi selezionati e
valida gli output. Supporta HTTP e stdio; con stdio usa comando e argomenti
senza shell e chiude il processo. Le credenziali vengono risolte nell'ambiente
del chiamante. Errori applicativi e guasti di trasporto rimangono distinti.
Un timeout non autorizza una ripetizione nascosta di operazioni mutanti.

Gli schemi condivisi v1 sono conservati; v2 abilita l'azione di configurazione
del generatore SID. L'estensione tassonomica storica Plack è selezionata
esplicitamente e non cambia le regole matematiche del ranking.

## ATT&CK e D3FEND completi

### Dataset e riproducibilità

| Fonte | Release | Copertura conservata |
| --- | --- | --- |
| ATT&CK Enterprise | 20.1 | 26.699 oggetti STIX, incluse 21.822 relazioni |
| ATT&CK Mobile | 20.1 | 2.706 oggetti STIX, incluse 1.954 relazioni |
| ATT&CK ICS | 20.1 | 2.570 oggetti STIX, incluse 1.832 relazioni |
| D3FEND | 1.6.0 | Ontologia completa, 47.397 triple RDF |
| Mapping D3FEND pubblicati | 1.6.0 | 16.249 righe con tecniche, artefatti e relazioni |

La copertura riguarda le release fissate, non tutte le versioni storiche.
Gli oggetti STIX includono gruppi, software, campagne, mitigazioni, analitiche,
strategie di rilevazione e relazioni. Record revocati o deprecati restano
leggibili, con filtro esplicito. RDF conserva restrizioni, nodi anonimi,
lingue e datatype. I mapping inferiti pubblicati sono un ingresso distinto
dall'ontologia; non si presume che siano tutti materializzati nelle triple.

Il lock `thesis_agents/data/mitre-datasets-v1.lock.json` fissa commit ATT&CK,
URL, release, dimensioni e SHA-256 degli otto ingressi, incluse le licenze.
Lo snapshot ha identità
`sha256:2237a538b9ef4dd5caffe0f7b5bdf341e5ad860b0d7d7c9505e7f06a2f67e4ec`.
Le fonti complete e l'indice SQLite FTS5 sono locali; la consultazione non
richiede Internet. Un aggiornamento crea uno snapshot distinto.

Fonti ufficiali: [ATT&CK STIX Data](https://github.com/mitre-attack/attack-stix-data)
e [risorse D3FEND](https://d3fend.mitre.org/resources/ontology/).
Le pagine esterne citate nei record non vengono scaricate automaticamente.

### Cinque tool informativi

| Tool | Richiesta e risultato |
| --- | --- |
| `taxonomy_status` | Versioni, conteggi, fonti e digest |
| `taxonomy_search` | Ricerca lessicale per parole o ID; filtri di catalogo, dominio e tipo |
| `taxonomy_read` | Lettura integrale del record a blocchi JSON, con offset e hash |
| `taxonomy_relations` | Relazioni STIX e triple RDF, entranti e uscenti |
| `taxonomy_defenses` | Mapping pubblicati per ID ATT&CK esatto e dominio |

Risposte e query sono legate allo snapshot e ai digest. La paginazione permette
di ricostruire il record completo. La pertinenza lessicale della ricerca non
è un ranking delle contromisure. Non vengono propagati implicitamente mapping
dal padre alle sottotecniche o fra Enterprise, Mobile e ICS. Un risultato
vuoto indica assenza di un mapping esatto nelle versioni interrogate.

Per esempio, T1190 restituisce 27 righe di mapping pubblicati, con artefatti
intermedi; non equivale a 27 piani applicabili. Servono ancora evidenze,
binding canonici, requisiti e validazione. Si consultano inferenze MITRE
pubblicate, senza eseguire un nuovo reasoner OWL generale o aggiungere
automaticamente assiomi D3FEND a Tiny-ME.

### Disponibilità per gli agenti

Un profilo esplicito registra cinque FunctionTool CAMEL in VulnerabilityAgent,
CountermeasureAgent, SemanticPreparationAgent e StrategicAgent. TelemetryAgent
e coordinatore non ricevono questi tool. Il profilo distribuito ammette sei
chiamate per agente; i cloni hanno memoria e budget propri.

La lettura del contesto resta il primo passo nei ruoli con sequenza controllata.
Le consultazioni possono avvenire fra le operazioni obbligatorie di dominio;
non eliminano le pubblicazioni richieste. HTTP in sola lettura può essere
condiviso dai tenant, mentre memorie, query e audit restano per run. L'audit
informativo è locale, distinto dall'attestazione Fabric.

I collaudi confrontano integralmente 31.975 oggetti STIX e tutte le righe dei
mapping con gli originali. La ricostruzione offline ha prodotto indice e
manifest identici nell'ambiente verificato. I quattro ruoli hanno invocato
tool reali con inferenza programmata: è un controllo dell'accesso, non una
valutazione della scelta autonoma dei riferimenti da parte di un LLM.

## Plack e le due organizzazioni Fabric

Il caso è CVE-2025-40923 su `Plack::Middleware::Session` 0.34. Le alternative
canoniche fissate sono l'upgrade alla 0.36 e la configurazione di un generatore
SID sicuro, verificato localmente con entropia di sistema. La configurazione
non cambia la versione del componente: il lookup può continuare a segnalare
la vulnerabilità. Questo non misura l'efficacia della mitigazione.

| Aspetto | Tenant A | Tenant B |
| --- | --- | --- |
| Identità Fabric | Org1MSP | Org2MSP |
| Peer dell'organizzazione | Due | Due |
| SaaS | Porta 8801, volume proprio | Porta 8802, volume proprio |
| Policy | Upgrade e configurazione consentiti | Upgrade proibito, configurazione consentita |
| Risultato | Upgrade accettato e scelto | Upgrade rifiutato; generatore sicuro scelto |

Le organizzazioni condividono il canale `consortium`, quattro peer complessivi
e un orderer. Le istanze dei contratti CCaaS sono separate per peer e contratto.
Si tratta di organizzazioni Fabric effettive, oltre alle comunità applicative
separate. Processi, agenti, memoria, contesti e artefatti dei tenant sono distinti.
La topologia è fissata a due organizzazioni: non è una misura di scalabilità
al variare del loro numero.

Le due candidate hanno score nativo uguale, 0.9803590774536133. L'ordine
stabile per ID presenta prima l'upgrade. A accetta entrambe; B rifiuta
l'upgrade semanticamente e operativamente e seleziona la successiva.
Non sono introdotti score artificiali per ottenere il fallback.

D3-SU classifica l'upgrade e D3-ACH il cambio di configurazione secondo un
mapping revisionato dall'operatore. T1606.001, Web Cookies, rimane un'ipotesi
contestuale, con attacco osservato falso. Il catalogo completo recupera cinque
relazioni ATT&CK e 23 righe D3FEND, con nove etichette difensive: sono
informazioni di riferimento, distinte dalle due candidate operative del caso.

## Registro, feedback e composizione

Il registro distingue il template dalla sua qualificazione in un contesto.
Versione, proprietario, digest e finalizzazione d'origine sono controllati.
A pubblica upgrade 1.0.0 selezionato e generatore sicuro 1.0.0 come alternativa
validata. B recupera le versioni esatte e le rivaluta interamente: il riuso
non trasferisce policy, score o accettazione dell'organizzazione produttrice.

Il feedback è derivato dalla finalizzazione del consumatore, non da punteggi
arbitrari del chiamante. B può pubblicare il generatore sicuro 1.0.1 con lo
stesso template e nuova qualificazione, collegata alla versione di A e ai
riscontri. Non è apprendimento dei pesi o miglioramento misurato del rimedio.
Versioni e decisioni sono immutabili; ripetizioni identiche sono idempotenti.

La composizione controllata valuta generatore sicuro seguito da upgrade con
override conservato. A ammette due passi su due; B soltanto il prefisso di un
passo e rifiuta il piano intero. Gli stati previsti non diventano osservazioni
o nuovi permessi. La valutazione composta rimane locale e collegata alle
finalizzazioni native dei componenti. Pianificazione libera e attuazione
automatica non sono implementate.

## Provenienza e persistenza

PROV-O collega evidenze, preparazione, ranking, validazioni, contesto e decisione
mediante entità, attività e agenti. La finalizzazione conserva documento e
provenienza nella stessa transazione del contratto esistente. Il completamento
richiede una rilettura conforme di contenuto, digest, ricevuta, transazione e
codice di commit; il solo transaction ID non basta.

Il backend gestisce certificati, enrollment e connessioni. I metadati SaaS
locali e lo stato del ledger sono distinti e richiedono conservazione propria.
Le prove verificano idempotenza e rifiuto delle finalizzazioni cross-tenant.
Lo stato consortile è visibile agli amministratori dei peer: isolamento
applicativo e integrità non implicano riservatezza amministrativa o efficacia
dei rimedi. Il framework si affida ai riscontri del backend autenticato;
non ricostruisce tutte le firme dei blocchi.

## Sperimentazione e risultati

Le campagne sono tenute distinte per codice, input, revisione e confini delle
misure. Le copie degli artefatti non contano come nuove esecuzioni. Tutti i
filoni principali sono ripresi nel report; i pacchetti scientifici conservano
dati e ricevute per verificarne i risultati.

| Campagna | Evidenza e risultato |
| --- | --- |
| Mockup | Contratti, alternative, prerequisiti mancanti e astensione su scenari controllati |
| Estrazione e CTI | 12 documenti e 16 interrogazioni; F1 entità 0,7778, esattezza documentale 0,75, identità 13/16 |
| Casi C1–C4 | C1 e C4 completano e finalizzano con prerequisiti mancanti; C2 senza finding; C3 con evidenza insufficiente |
| Ranking nativo | Cinque grafi, originali e permutati, 30 run; score e pesi invariati nei confronti previsti |
| Spiegazioni | Associazione corretta per 60/60 cammini verificati; restano ambiguità e spiegazioni parziali |
| Sensibilità ai pesi | Variazioni ripetibili degli score su un grafo, vincitore invariato |
| Ragionamento | Abduzione, contrazione e Bonus verificati come servizi distinti |
| Blockchain | Confronto nativo on/off-chain e 15 coppie evaluate/invoke, con confini di misura espliciti |
| Runtime | Replay con/senza contesto runtime a inventario e CTI fissati: output del generatore invariati |
| Plack | Due organizzazioni, CAMEL e baseline, alternative e fallback coerenti con le policy |
| Riuso | Registro, feedback e qualificazione derivata collaudati separatamente |
| Composizione | A accetta il piano di due passi; B soltanto il prefisso |
| MITRE | Integrità, ricostruzione offline, trasporti e accesso dei ruoli; compatibilità Plack |

Il campione di estrazione è assistito e non revisionato da annotatori umani
indipendenti; le metriche misurano componenti deterministici. C1 mostra
abduzione 38 e affinità 0,62, con esito effettivo condizionato. Il successo
tecnico della pipeline non implica accettazione della candidata.

### Le repliche Plack

Due tenant × due modalità × tre ripetizioni definiscono dodici slot.
Ogni slot ha un budget massimo di tre tentativi. Sono conservati tutti i
sedici tentativi, inclusi i cinque falliti: undici workflow conclusi e uno
slot esaurito. Codice e ingressi della campagna rimangono congelati.

| Tenant | Modalità | Successi iniziali | Conclusi/slot | Mediana workflow [s], solo completamenti |
| --- | --- | --- | --- | --- |
| A | Deterministica | 3/3 | 3/3 | 198,07 |
| A | CAMEL | 2/3 | 2/3 | 1.964,12 |
| B | Deterministica | 3/3 | 3/3 | 202,82 |
| B | CAMEL | 2/3 | 3/3 | 2.129,49 |

Tutte le undici scelte concluse rispettano le policy. La baseline impiega
26 tool e nessuna richiesta LLM per completamento; CAMEL 27 tool e 39–42
richieste. Quattro dei cinque completamenti CAMEL recuperano una pubblicazione
mancante mediante retry interno. I fallimenti comprendono spegnimento Docker,
due errori di tool calling e due tentativi legati al ripristino delle CA.

I sedici tentativi sommano 14.698,69 secondi monotoni, 308 richieste LLM e
352 tool. I token noti sono almeno 3.142.809 prompt e 26.319 completion; una
richiesta interrotta ha uso ignoto. Mediane condizionate al successo e costo
di tutti i tentativi sono misure distinte.

La prova MITRE successiva è separata: sette chiamate informative e cinque
native per tenant, diciassette complessive, confermano ranking, validazioni
e scelte da checkpoint canonici verificati. Non riesegue acquisizione,
preparazione, inferenza CAMEL o finalizzazione Fabric. Non misura un
miglioramento della decisione grazie ai nuovi cataloghi.

### Limiti delle conclusioni

Il catalogo operativo Plack è fissato a due rimedi e non dimostra generazione
libera di strategie. Il confronto osserva revisione e coordinamento agentici,
con costi e fallimenti; non dimostra migliore qualità decisionale. Ambiente
non uniforme, cache, sospensioni e poche osservazioni limitano l'analisi dei
tempi. I confronti distribuiti non isolano il costo puro del consenso.

La completezza dei cataloghi MITRE non estende automaticamente copertura CTI,
binding operativi o efficacia delle difese. Restano da valutare uso autonomo
dei nuovi riferimenti in workflow LLM, nuovi casi, campioni indipendenti e
eventuale attuazione. Non è necessario ampliare questi aspetti per riprodurre
le misure già pubblicate.

## Metriche e dashboard

`config/plack/metrics.json` definisce timer di run e fase, conteggi tool/LLM,
recuperi, campioni RSS e finestre Fabric. L'osservatore scrive eventi e riepiloghi;
l'exporter pubblica i run conclusi. Grafana offre diciotto pannelli e sei target
coprono exporter, quattro peer e orderer.

Le durate monotone sono distinte dal tempo civile; fasi annidate non vanno
sommate. La RSS riguarda launcher e figli, escludendo modello e servizi già
avviati. I contatori Fabric comprendono traffico condiviso: sommare peer non
conta transazioni uniche e il traffico non è attribuito esclusivamente al
tenant. Retry di trasporto e usage mancanti restano ignoti, non zeri.

Gli ambiti `comparative_replication`, `metrics_smoke`, `historical_integration`
e `integration` restano distinti. L'importazione storica non ricostruisce
campioni mancanti né crea nuove osservazioni indipendenti.

## Preparare un testbed reale

Le istruzioni di riavvio dell'installazione esistente sono nel README. Per
costruire un ambiente nuovo occorrono le dipendenze esterne e nuovi output:

1. Preparare i due repository su `costa-thesis`, i dataset CTI effettivi e le
   dipendenze dei moduli di generazione. Il framework Python è installato a parte.
2. Nel repository ledger usare il profilo `testbed/coexistence/` e l'helper
   `testbed/coexistence.py`: `prepare`, `generate`, `patch` e `check` separano
   preparazione e verifica. Il target Costa e il dominio `costa.test` sono
   distinti dalla rete storica. Non generare nuovi certificati sopra un ledger
   popolato. La configurazione effettiva generata conta più dei campi ignorati
   dagli strumenti upstream.
3. Preparare il workload Plack dal lock CPAN con `prepare.py`, le prove di
   upgrade con `check_upgrade.py` e OTel/SBOM con `integrate_sources.py` in
   `examples/observed-plack/`. Le opzioni `--help` descrivono gli ingressi;
   si usano archivi con digest e directory nuove.
4. Preparare contesti, binding e ontologie con `prepare_scenario.py`,
   `source_binding.py` e `annotate_scenario.py`. Le policy dei tenant sono
   dichiarate in `config/plack/tenant-policies.json`; non sono inferite da OTel.
5. Compilare il bridge e preparare SaaS e profili mediante `prepare_services.py`,
   `prepare_native.py` e `deploy_native_config.py`, fornendo percorsi dei
   repository, runtime Node e immagini corrette. Questi programmi separano
   generazione della configurazione e deployment. I profili risultanti devono
   riferirsi allo stesso snapshot e a IRI esistenti.
6. Avviare fonti e servizi; eseguire discovery, verifica dei digest e prove
   isolate prima delle misure. `prepare_communities.py` crea profili distinti;
   `run_baseline.py` e `run_community.py` avviano run nuovi per tenant.

Le suite SaaS vanno eseguite in copie isolate: quelle dei repository esterni
possono ripulire lo stato applicativo. Test e riproduzione offline di questo
repository non richiedono tale operazione. Volumi, CA e metadati SaaS sono
dipendenze operative del riavvio e vanno preservati insieme al ledger.

Una campagna nuova usa `prepare_replications.py` e `run_replications.py`;
analisi e grafici sono in `evaluation/plack-comparison/`. I risultati conclusi
non si aggiornano aggiungendo nuovi run. Il controller congelato appartiene
al protocollo originale: un nuovo esperimento ha un nuovo protocollo e nuovi
digest, senza eliminare tentativi con esiti inattesi.

## Struttura del codice e dei dati

| Percorso | Contenuto |
| --- | --- |
| `thesis_agents/agents/`, `orchestration/` | Ruoli, tool autorizzati, pubblicazioni, coordinamento e DAG |
| `thesis_agents/schemas/` | Contratti Pydantic degli artefatti e delle evidenze |
| `thesis_agents/canonical/` | Preparazione canonica e checkpoint |
| `thesis_agents/strategic/` | Ranking, validazione, selezione e finalizzazione |
| `thesis_agents/mcp/` | Client, protocolli, schemi condivisi, registro e feedback |
| `thesis_agents/knowledge/` | Acquisizione, indice e servizio informativo MITRE |
| `thesis_agents/observability/` | Timer, conteggi, campioni e riepiloghi |
| `services/` | Gateway OTel/SBOM, exporter e adapter sperimentali |
| `config/` | Profili, contratti dei casi e lock degli ingressi |
| `examples/observed-plack/` | Workload, preparazione, launcher e collaudi del caso |
| `tests/` | Suite essenziale, fixture e server temporanei |
| `evaluation/` | Risultati pubblicati e strumenti di ricalcolo |
| `docs/materiali/` | Report, relazione, presentazione, font e sorgenti editoriali |
| `docs/riferimenti/` | Proposta e materiali di riferimento |
| `datasets/mitre-v1/` | Fonti complete e indice locale ricostruibili dal lock |
| `output/` | Soli materiali operativi conservati e nuovi run |
| `archives/` | Copie locali compresse della pulizia e manifest, escluse da Git |

Il gateway Fabric diretto e il chaincode PROV-O separato presenti fra i servizi
sono componenti sperimentali di confronto. Il percorso principale usa il SaaS
e la finalizzazione sul contratto già integrato; non richiede quei servizi
aggiuntivi. Le cartelle di sorgenti riutilizzati nei repository esterni restano
distinte da questo package.

## Test conservati

La suite essenziale contiene **74 funzioni e 160 casi parametrizzati**, in
23 moduli, selezionati dai precedenti 979 casi. Si mantengono regressioni di
comportamento su contratti pubblici e confini di integrazione, anziché ogni
variante incontrata nello sviluppo.

| Area | Garanzia mantenuta |
| --- | --- |
| Avvio e contratti | Configurazione, fixture completa, input rigorosi e output immutabili |
| CAMEL e DAG | Invocazione dei tool, recupero di pubblicazioni mancanti e blocco dei discendenti |
| Fonti | Identità OTel, esportazioni alterate, CTI incerto, binding SBOM e paginazione OSV |
| Percorso nativo | Più CVE, score originali, validazione, fallback, astensione e finalizzazione |
| Backend e MCP | Niente ripiego reale→mock, discovery, stdio, credenziali fuori dagli artefatti |
| Tenant e riuso | Memorie separate, baseline senza LLM, policy locali, versioni e feedback |
| Composizione e statistiche | Prefisso diverso dal piano intero, costi dei retry, sconosciuto diverso da zero |
| MITRE | Integrità, ricostruzione, record completi, trasporti HTTP/stdio e tool dei ruoli |

I test usano directory temporanee, servizi simulati espliciti e modelli
programmati. Un test con MCP reale su loopback verifica il protocollo, non
l'efficacia di un backend Fabric o del modello. I collaudi dei servizi reali
restano separati dalla suite automatica. La selezione e la versione precedente
sono recuperabili nell'archivio locale della pulizia.

## Riproduzione e conservazione

Tre pacchetti separano i risultati dalla disponibilità dei servizi:

- `evaluation/final-results-v1/`: metriche dei componenti, casi e confronti
  nativi, con ingressi numerici compressi e manifest; `verify_final_bundle`
  ricalcola e confronta gli artefatti senza repository esterni.
- `evaluation/plack-comparison/results-20261124/`: sedici tentativi, protocollo,
  statistiche, grafici e prove delle undici finalizzazioni; `reproduce.py`
  verifica i digest e ricalcola le celle senza inferenza.
- `evaluation/report-evidence/`: 213 file originali letti dai verificatori
  del report, compressi con inventario e hash. Comprende evidenze C1, sorgenti
  del mockup, riscontri di registro/composizione e prove MITRE. Non è un backup
  completo dei servizi. Il resolver editoriale verifica ed estrae in una
  directory temporanea, senza dipendere dalle vecchie cartelle di output.

I manifest dei pacchetti scientifici originali rimangono invariati. Le note
Markdown interne ai pacchetti congelati documentano quegli artefatti; non
costituiscono guide operative alternative a questo documento e al README.

La pulizia conserva nel filesystem i percorsi montati dai container, i profili
attivi, il bridge necessario e le fonti dei gateway. I risultati storici e le
note sostituite sono in archivi locali verificabili; cache, toolchain e copie
di dipendenze non usate sono rimosse. Prima di riusare una vecchia procedura,
estrarre l'archivio in una cartella separata e controllare prerequisiti e
manifest. I sorgenti applicativi e le decisioni misurate non vengono riscritti
per adattare la storia alla nuova organizzazione della documentazione.

PDF e Word accademici e documenti manuali sono conservati. Per il report il
limite di quaranta pagine è verificato sul PDF; il conteggio nativo Word
dipende dal renderer e non è dichiarato verificato. La generazione editoriale
può ricreare anteprime e versioni Markdown non necessarie all'avvio del progetto.
