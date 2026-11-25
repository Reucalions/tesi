# Cyber Threat Intelligence spiegabile

Progettazione, realizzazione e valutazione di un’architettura multi-agente con servizi semantici e ledger distribuito

POLITECNICO DI BARI
Insegnamento: Information Systems Design and Big Data
Docente: Prof. Saverio Ieva
Autore: Alessandro Costa

## Sommario

Il lavoro presenta un prototipo di Cyber Threat Intelligence che integra osservabilità applicativa, collaborazione tra agenti, rappresentazione semantica delle vulnerabilità e registrazione verificabile delle decisioni. L’obiettivo è trasformare evidenze software eterogenee in raccomandazioni motivate, mantenendo distinta l’acquisizione dei dati dalla formulazione delle proposte e dalla loro validazione.

La soluzione affianca al mockup un'architettura completa con fonti effettive, ragionamento semantico e Hyperledger Fabric. Un caso completo esplicita il passaggio da evidenze e asserzioni **OWL** alla decisione. Il dimostratore Plack estende questa impostazione a due comunità di agenti con policy distinte, due rimedi alternativi, un percorso deterministico di confronto e un registro condiviso con feedback.

La valutazione separa metriche dei componenti, casi applicativi e confronto CAMEL/deterministico. Dodici slot comparativi producono undici workflow conclusi e uno slot esaurito, conservando tutti i sedici tentativi. Le decisioni concluse rispettano le policy dei tenant; interruzioni, costi del modello e limiti dei tempi rimangono espliciti. Registro, feedback e composizione sono collaudi distinti. Le raccomandazioni restano simulate: nessun rimedio viene applicato ai servizi.

### Articolazione del report

| Sezione | Contenuto | Pagina |
| --- | --- | --- |
| 1 | Introduzione e obiettivi | 3 |
| 2 | Problema e soluzione proposta | 4 |
| 3 | Realizzazione e valutazione del mockup | 5 |
| 4 | Architettura completa | 8 |
| 5 | Caso di studio: una run completa | 16 |
| 6 | Plack: comunità, riuso e composizione | 21 |
| 7 | Valutazione e confronto sperimentale | 28 |
| 8 | Conclusioni, limiti e sviluppi futuri | 39 |
|  | Riferimenti bibliografici | 40 |

## 1. Introduzione

La valutazione della sicurezza del software richiede di correlare informazioni che descrivono aspetti differenti dello stesso sistema: componenti effettivamente osservati, dipendenze dichiarate, vulnerabilità note, condizioni di applicabilità e possibilità operative di intervento. La sola presenza di una corrispondenza tra un nome di prodotto e una voce CTI non dimostra né la sfruttabilità di una vulnerabilità né l’adeguatezza di una mitigazione.

L’impiego di modelli linguistici introduce capacità di interpretazione e coordinamento, ma rende necessario delimitare quali affermazioni provengano dalle fonti e quali costituiscano proposte. Analogamente, la registrazione su un ledger può rendere verificabile l’integrità di una decisione, senza dimostrarne automaticamente la correttezza semantica. Il problema progettuale consiste quindi nel collegare osservazione, ragionamento e tracciabilità attraverso contratti espliciti.

### 1.1 Obiettivi e domande di valutazione

Il prototipo persegue tre obiettivi: preservare l’identità delle evidenze durante il passaggio tra agenti e servizi; delegare ranking e validazione a componenti specialistici riutilizzabili; conservare la decisione con la relativa provenienza e con riscontri di persistenza. Le domande sperimentali riguardano la correttezza dell’estrazione e del matching, la stabilità del ranking, il ruolo della validazione rispetto alla proposta iniziale e il costo delle operazioni distribuite.

La collaborazione è implementata mediante agenti con ruoli e strumenti distinti, coordinati dal framework CAMEL [1]. I controlli deterministici verificano pubblicazioni, riferimenti e transizioni di stato. Questa separazione evita che un riepilogo testuale del modello sostituisca un risultato strutturato o che un guasto di servizio venga presentato come un giudizio di sicurezza.

Il confronto multi-tenant traduce tre richieste sperimentali in verifiche concrete: eseguire lo stesso caso in comunità separate, confrontare CAMEL con un percorso prefissato e validare più contromisure prima della scelta. Il caso Plack rende osservabile il rifiuto della prima candidata e il passaggio alla successiva, mantenendo comune il patrimonio di conoscenza.

### 1.2 Perimetro scientifico

L’elaborazione utilizza esportazioni di telemetria e inventari controllati. Non si rivendicano proprietà di funzionamento in tempo reale, copertura generale delle minacce o mitigazione autonoma. Il risultato atteso è una raccomandazione verificabile, oppure un’astensione motivata quando le informazioni non consentono una scelta. Il confronto fra mockup e architettura completa riguarda la sostituzione dei servizi mantenendo le responsabilità del sistema, non l’equivalenza numerica tra un ranking dimostrativo e un motore argomentativo nativo.

## 2. Problema e soluzione proposta

### 2.1 Dall’evidenza alla decisione

Un evento applicativo può riportare un nome software senza identificare univocamente il prodotto, la versione o il pacchetto della distribuzione. Una distinta dei componenti descrive dipendenze dichiarate, ma non prova che siano state eseguite. Un advisory può riguardare una versione upstream senza considerare correzioni distribuite mediante backport. Il sistema deve pertanto mantenere separati osservazione, inventario, identità del prodotto, applicabilità della vulnerabilità e fattibilità della contromisura.

La soluzione adotta un flusso ibrido. Gli agenti acquisiscono e organizzano informazioni e proposte; moduli deterministici generano asserzioni **OWL** e grafi; i servizi specialistici calcolano ranking e valutazioni semantiche; un livello di selezione combina gli esiti con i vincoli operativi. Le identità degli oggetti e i digest delle evidenze collegano l’intero percorso.

### 2.2 Framework e patrimonio software riutilizzato

Il patrimonio di partenza comprende due raccolte software distinte: una pipeline CTI agentica, con estrazione, accesso alla conoscenza e generazione semantica; un insieme di servizi semantici e di argomentazione basati su un ledger distribuito. Le funzionalità sono state ispezionate e integrate selettivamente. Il loro riuso non implica l’impiego di ogni modulo presente: la generazione canonica adottata è deterministica, mentre l’inferenza linguistica è affidata agli agenti CAMEL.

Tabella 1. Riuso e contributi di integrazione.

| Risorsa di partenza | Funzione riutilizzata | Contributo realizzato |
| --- | --- | --- |
| Pipeline CTI | Ricerca sul **KG**, costruttori **OWL** e grafo, proiezione **ALN** | Contratti canonici, verifica delle fonti e raccordo agli agenti |
| Servizi semantici e ledger | **Tiny-ME**, ranking nativo, contratti Fabric e accesso applicativo | Integrazione **MCP**, controlli degli esiti e finalizzazione condivisa |
| CAMEL e inferenza locale | Agenti, strumenti e coordinamento | Ruoli vincolati, pubblicazioni controllate e dipendenze esplicite |
| Standard di evidenza | **OpenTelemetry**, **CycloneDX**, **OWL** e **PROV-O** | Correlazione delle fonti e conservazione della provenienza |

La novità progettuale risiede nel raccordo verificabile tra componenti, nella separazione degli esiti semantici e operativi e nella conservazione delle evidenze. Non viene introdotta una nuova semantica matematica di ranking.

## 3. Realizzazione del mockup

### 3.1 Architettura e responsabilità

Il mockup implementa quattro ruoli: **TelemetryAgent** costruisce l’evidenza degli asset; **VulnerabilityAgent** interroga una sorgente CTI controllata; **CountermeasureAgent** propone strategie; **StrategicAgent** richiede grafo, ranking e validazioni, quindi pubblica la decisione e la provenienza. Il passaggio dei dati avviene attraverso una sessione di artefatti strutturati, distinta dalle memorie conversazionali degli agenti.

![Figura 1. Architettura del mockup. Le frecce rappresentano dipendenze informative; i servizi strategici sono simulati.](architettura-mockup.png)

L’orchestrazione supporta sia esecuzioni con dati prefissati, prive di inferenza, sia esecuzioni CAMEL con un modello locale Qwen erogato da Ollama [12]. Le prime isolano contratti e regole decisionali; le seconde includono formulazione delle proposte, uso degli strumenti e recuperi del coordinatore.

I backend simulati di lookup, ranking, validazione e provenienza possono essere richiamati localmente o tramite **MCP**. Il trasporto remoto consente di verificare serializzazione, discovery e propagazione degli errori, ma non trasforma il servizio simulato in un motore semantico effettivo. Le spiegazioni autorevoli sono derivate dagli artefatti validati; il commento libero del modello rimane riconoscibile come contenuto non verificato.

## 3.2 Contratti, ranking e selezione nel mockup

Gli oggetti scambiati sono validati mediante Pydantic [11]. La sessione verifica anche proprietà trasversali: corrispondenza tra software e osservazione CTI, appartenenza delle strategie alla CVE, presenza delle candidate nel grafo, coerenza dell’ordine di validazione e compatibilità tra decisione finale e risultati degli strumenti. I dati invalidi non alimentano la cache e non autorizzano la pubblicazione di un esito di dominio.

### Regola argomentativa dimostrativa

Per ciascuna strategia il grafo simulato comprende un contributo di beneficio e uno di impatto operativo. A partire da un valore iniziale pari a 0,5, il ranking usa la regola seguente, dove ***B*** e ***I*** sono stime comprese tra zero e uno:

***score***(***s***) = ***clamp***(0,5 + 0,5 ***B***(***s***) − 0,5 ***I***(***s***), 0, 1).

Con beneficio 0,95 e impatto 0,20 si ottiene 0,875. La formula è una scelta dimostrativa del prototipo: non deriva dal motore nativo, non costituisce un risultato empirico e non esprime una probabilità di successo. Il confronto teorico con i Bipolar Weighted Argumentation Frameworks richiede di distinguere aggregazione e influenza [2].

### Sequenza degli strumenti ed esempio di fallback

Tabella 2. Esempio funzionale delle chiamate strategiche.

| Operazione | Informazione trasmessa | Riscontro atteso |
| --- | --- | --- |
| Costruzione del grafo | Candidate e stime di beneficio/impatto | Nodi e archi riferiti alle proposte effettive |
| Ranking | Grafo validato | Ordinamento e punteggi del backend mock |
| Validazione dell’upgrade | Strategia, capacità e divieti | Rifiuto se manca la manutenzione |
| Validazione dell’alternativa | Successiva candidata nel ranking | Accettazione se i requisiti sono soddisfatti |
| Decisione e provenienza | Esiti e fonti utilizzate | Prima candidata accettata oppure astensione |

Un guasto tecnico interrompe il percorso: non equivale a una contromisura rifiutata. Se tutte le proposte violano la policy, l’esito indica assenza di strategie valide. Se manca copertura CTI, il sistema dichiara evidenza insufficiente, senza concludere che il software sia sicuro.

## 3.3 Casi controllati e risultati del mockup

La valutazione del mockup comprende quattro scenari, esercitati con dati prefissati e con due esecuzioni indipendenti del modello per scenario. Il caso nominale usa un componente Log4j con capacità operative disponibili; gli altri casi isolano rispettivamente la manutenzione assente, il divieto delle azioni e la mancata copertura del lookup.

Tabella 3. Esiti dei quattro scenari simulati.

| Scenario | Dati prefissati | Agenti con inferenza locale |
| --- | --- | --- |
| Nominale | Aggiornamento selezionato | Aggiornamento selezionato in entrambe le esecuzioni |
| Manutenzione assente | Upgrade rifiutato; isolamento selezionato | Upgrade rifiutato; monitoraggio selezionato in entrambe |
| Azioni vietate | Nessuna strategia valida | Nessuna strategia valida in entrambe |
| Lookup non supportato | Evidenza insufficiente | Evidenza insufficiente in entrambe |

La differenza tra isolamento e monitoraggio deriva dalle proposte e dalle stime del modello. Entrambe rispettano le regole del mockup; il monitoraggio non viene tuttavia interpretato come eliminazione della vulnerabilità. La prova deterministica dimostra il fallback nella configurazione prescritta, mentre le esecuzioni linguistiche misurano il comportamento del modello entro gli stessi vincoli.

Tabella 4. Durate e richieste al modello nel mockup.

| Scenario | Durata 1 [s] | Durata 2 [s] | Richieste 1 / 2 |
| --- | --- | --- | --- |
| Nominale | 125,43 | 135,10 | 22 / 27 |
| Manutenzione assente | 118,50 | 116,81 | 23 / 23 |
| Azioni vietate | 114,49 | 113,10 | 25 / 25 |
| Lookup non supportato | 150,78 | 111,14 | 37 / 30 |

Le otto esecuzioni completano i controlli sugli artefatti, con 212 richieste al modello, incluse quelle gestionali. I log mostrano recuperi per pubblicazioni mancanti, giudizi automatici non compatibili con un’astensione corretta e una chiamata di validazione respinta sul ranking vuoto. La riuscita finale non implica assenza di errori intermedi. I tempi del mockup restano una coorte distinta da quelli dell’architettura completa.

## 4. Realizzazione dell’architettura completa

### 4.1 Strati applicativi e collegamenti ai servizi

La configurazione completa conserva i ruoli dei produttori, introduce un agente di preparazione semantica e articola il ruolo **StrategicAgent** in ranking, validazione, selezione e finalizzazione. L’accesso infrastrutturale è mediato da un backend applicativo: gli agenti non gestiscono credenziali Fabric, comandi del ledger o dettagli del reasoner.

![Figura 2. Architettura completa. La piattaforma applicativa espone operazioni di dominio; la rete Fabric ospita i contratti specialistici.](architettura-completa.png)

Tabella 5. Tecnologie principali e collocazione.

| Livello | Tecnologie |
| --- | --- |
| Agenti e contratti | Python, CAMEL, Pydantic, Ollama e Qwen |
| Fonti e conoscenza | **OpenTelemetry**, **CycloneDX**, OSV, cve2owl, SQLite, RDFLib e **OWL** |
| Interoperabilità | **MCP**, JSON-RPC, stdio, HTTP, HTTPX, **AnyIO** e Uvicorn |
| Servizi e ledger | Node.js, **TypeScript**, Express, Fabric Gateway, Hyperledger Fabric e Fablo |
| Motori e provenienza | Go, CGO, C++, Boost Graph, **Tiny-ME**, **ALN**, RDF/JSON-LD e **PROV-O** |
| Distribuzione e verifica | Docker, pytest, Jest, test Go e controlli di integrità SHA-256 |

## 4.2 Telemetria, identità e conoscenza CTI

L’ingresso di osservabilità utilizza un gateway HTTP su esportazioni **OpenTelemetry** [3]. Il contratto conserva origine, modalità di acquisizione, riferimenti dell’osservazione e digest. L’estrazione distingue nome e versione esplicitamente dichiarati dall’instrumentazione da attributi non osservati: esposizione di rete, deserializzazione o sfruttamento non vengono dedotti dalla sola presenza di un componente.

**VulnerabilityAgent** interroga un servizio **MCP** sul **KG** cve2owl, indicizzato mediante SQLite. La risposta deve riferirsi allo stesso asset, software, versione ed evidence identifier della richiesta. I verdetti non valutabili, ambigui o privi di copertura sono mantenuti distinti dai riscontri negativi. Le informazioni recuperate alimentano il rapporto CTI; gli advisory di altre fonti non lo sostituiscono implicitamente.

### Identità del prodotto e pacchetti della distribuzione

Il caso Apache rende esplicita la distinzione fra nome commerciale, alias CTI e pacchetto installato. Il resolver controllato conserva 113 identità candidate: sei equivalenti, 107 escluse e nessuna irrisolta nel campione esaminato. Le 129 voci associate alle identità equivalenti corrispondono a 120 CVE distinte. L’equivalenza di identità non certifica l’applicabilità della vulnerabilità alla piattaforma.

Tabella 6. Valutazione separata dell’inventario Apache su Ubuntu.

| Esito sul pacchetto | CVE | Interpretazione |
| --- | --- | --- |
| Corretto dalla distribuzione | 34 | La revisione inventariata raggiunge la soglia del fix |
| Non interessato | 28 | Esclusione esplicita per pacchetto e distribuzione |
| Potenzialmente interessato | 46 | Problema aperto o versione inferiore alla soglia del fix |
| Indeterminato | 12 | Stato del pacchetto non disponibile o non sufficiente |

Il confronto usa python-debian e la revisione completa del pacchetto, evitando ordinamenti lessicografici o il solo numero upstream. La corrispondenza tra inventario e processo osservato richiede un’evidenza ulteriore; non viene assunta. In questo percorso le richieste di approfondimento restano separate dalle strategie e l’insufficienza informativa non produce una raccomandazione artificiale.

## 4.3 Integrazione di SBOM e advisory OSV

La Software Bill of Materials fornisce un inventario dichiarato delle dipendenze. Il gateway dedicato legge documenti **CycloneDX** e associa il software osservato al componente tramite servizio, nome e versione. Le coordinate Maven e il Package URL devono essere coerenti con il componente selezionato. Una discrepanza interrompe l’arricchimento, senza correzioni implicite da parte del modello.

OSV viene interrogato per coordinata del pacchetto e versione [4]. Il servizio acquisisce tutte le pagine della risposta; token ripetuti, superamento dei limiti o errori impediscono di accettare un insieme parziale come completo. I riferimenti CVE degli advisory sono correlati ai finding CTI, mentre gli identificatori non correlati rimangono informazioni supplementari.

Tabella 7. Origine e funzione delle evidenze.

| Fonte | Che cosa documenta | Che cosa non dimostra |
| --- | --- | --- |
| Telemetria **OpenTelemetry** | Componente dichiarato dall’instrumentazione e osservazioni raccolte | Inventario completo, esposizione o sfruttabilità |
| SBOM **CycloneDX** | Dipendenze dichiarate della build o dell’inventario fornito | Esecuzione effettiva di ogni dipendenza |
| **KG** delle vulnerabilità | Relazioni, intervalli e rimedi presenti nella conoscenza | Completezza degli advisory o fattibilità operativa |
| OSV | Advisory per il pacchetto e la versione interrogati | Applicabilità autonoma di una mitigazione |

Il lettore usa sottoinsiemi espliciti di **CycloneDX** per Maven e per il caso CPAN, senza presentarsi come parser universale. La copertura degli advisory è verificata separatamente: il caso CPAN dichiara OSV non supportato nella configurazione studiata. L'interrogazione riguarda il componente associato all'asset, non tutte le dipendenze. Inventari dimostrativi e derivati da installazioni reali restano distinguibili.

**CountermeasureAgent** riceve il contesto verificato insieme al rapporto CTI e pubblica le proprie candidate. Il contesto di arricchimento non genera una strategia al posto dell’agente, non converte un advisory in finding confermato e non attribuisce alla telemetria dati provenienti dall’inventario. Questa separazione è essenziale per una spiegazione fedele delle fonti.

L’integrazione è realizzata mediante HTTP applicativo, client validati e server Uvicorn o gateway dedicati. HTTPX e **AnyIO** supportano comunicazione e coordinamento; il trasporto **MCP** rimane riservato alle interfacce che lo espongono effettivamente.

## 4.4 Preparazione canonica, **OWL** e grafo

**SemanticPreparationAgent** riceve evidenza runtime, rapporto CTI e candidate. I controlli verificano digest, copertura delle CVE, proprietà degli oggetti interessati e associazione esatta tra identificativo della proposta e individuo del **KG**. Il binding è una configurazione esplicita dell’operatore: il modello non inventa IRI o sinonimi per colmare una relazione assente.

I moduli riutilizzati costruiscono asserzioni **OWL** dell’asset osservato, un grafo per CVE e una proiezione nella logica descrittiva **ALN**, destinata al reasoner **Tiny-ME** [5, 6]. RDFLib supporta il trattamento dei contenuti semantici. Manifest e hash distinguono l’ontologia sorgente, la proiezione generata e l’ontologia effettivamente distribuita.

![Figura 3. Esempio di topologia canonica con tre candidate. Le relazioni di rimedio provengono dal KG; l’anello è una convenzione di confronto.](grafo-canonico.png)

Gli archi dalla CVE alle strategie derivano dalle relazioni di rimedio presenti nella conoscenza. Con più strategie, il generatore introduce un anello orientato secondo un ordinamento canonico. L’anello è una convenzione tecnica, non una relazione causale tra azioni né una prova di indipendenza dal posizionamento. L’origine degli archi è conservata; polarità e pesi numerici sono demandati al backend.

Le stime linguistiche di beneficio e impatto del mockup non diventano pesi nativi. Anche i concetti di contesto CVE, prodotto, vendor e debolezza non costituiscono automaticamente profili di requisiti ed effetti delle contromisure. La generazione rimane ibrida: coordinamento agentico e acquisizione assistita da LLM, trasformazioni **OWL**/grafo/**ALN** deterministiche.

## 4.5 Collegamento **MCP** e consolidamento dei backend

Il client **MCP** supporta HTTP e stdio [10]. Nel percorso condiviso viene mantenuta una sessione di processo per le operazioni strategiche; comando e argomenti sono configurati dall’operatore senza esecuzione tramite shell. Il client verifica discovery, schemi, risultati, timeout e chiusura delle risorse. Le credenziali restano esterne ai payload controllati dall’agente.

Il bridge Node.js e **TypeScript** traduce le operazioni di dominio in chiamate REST al backend Express. Questo livello applicativo, organizzato secondo il modello **SaaS**, centralizza autenticazione, tenant, snapshot e policy. Non implica un servizio pubblico ospitato nel cloud: la dimostrazione impiega servizi locali.

Tabella 8. Operazioni strategiche impiegate attraverso **MCP**.

| Operazione | Responsabilità verificata |
| --- | --- |
| Ordinamento dei rimedi | Persistenza del grafo, ranking e conservazione della decisione |
| Validazione della candidata | Valutazione **Tiny-ME** e controllo operativo separati |
| Lettura di ranking e provenienza | Rilettura del ranking e della relativa provenienza |
| Finalizzazione della raccomandazione | Registrazione condivisa della raccomandazione |
| Lettura della finalizzazione | Rilettura di documento, provenienza e ricevuta di commit |

Il consolidamento elimina valori favorevoli di ripiego: un punteggio assente, non finito o associato a un nome estraneo non diventa zero; una risposta malformata non diventa ranking vuoto; una penalità semantica illeggibile non viene trasformata in rifiuto. Identificativi, CVE, digest e snapshot sono confrontati esattamente. Gli errori di input, protocollo e disponibilità restano distinti dagli esiti di dominio.

La conferma della scrittura del grafo e del ranking è verificata prima della pubblicazione della decisione. Le risposte rileggibili conservano assurance e riferimenti originali, senza attribuire una verifica a informazioni non controllate. In caso di scadenza dell’autenticazione, il rinnovo ammesso riguarda soltanto un rifiuto esplicito antecedente all’esecuzione; timeout e guasti non autorizzano la ripetizione automatica di operazioni mutanti.

## 4.6 Validazione semantica e vincoli operativi

La valutazione semantica usa IRI assoluti dell’asset e della contromisura, con una chiave ontologica esplicita. Il lookup confronta gli identificatori completi: due nomi locali uguali in namespace differenti non rappresentano lo stesso individuo. Le richieste estranee al ranking, al tenant o allo snapshot vengono respinte prima dell’interrogazione del reasoner.

**Tiny-ME** restituisce penalità e spiegazioni di abduzione o contrazione. L’adapter controlla la presenza di valori numerici finiti e non negativi e conserva le scale native. Nell’interfaccia applicativa l’affinità deriva dal punteggio nativo diviso per cento; questa normalizzazione non modifica il ranking argomentativo. **Bonus** è un servizio distinto e non viene presunto eseguito quando la risposta applicativa non lo dichiara. Il contratto adotta un punteggio non negativo ottenuto sottraendo da cento la penalità di abduzione, se positiva, oppure quella di contrazione; non si tratta di una probabilità.

### Composizione con la policy operativa

Il contesto operativo comprende capacità disponibili, azioni proibite, prerequisiti e mapping espliciti dei vincoli. È un’assunzione dell’operatore, non un’osservazione prodotta automaticamente dalla telemetria. I requisiti fissi delle categorie di azione sono uniti a quelli della candidata; i vincoli testuali senza mapping richiedono revisione.

Tabella 9. Interpretazione degli esiti effettivi.

| Esito | Significato | Effetto sulla selezione |
| --- | --- | --- |
| Rifiutata | Conflitto semantico o divieto operativo | Candidata non selezionabile |
| Richiede prerequisiti | Caratteristiche semantiche o capacità necessarie non soddisfatte | Nessuna accettazione implicita |
| Richiede revisione | Vincolo o condizione non valutati automaticamente | Decisione sospesa per quella candidata |
| Accettata | Valutazioni applicabili favorevoli | Può essere scelta nell’ordine del ranking |

La precedenza nella combinazione degli esiti è rifiuto, prerequisiti, revisione, accettazione. La policy non sostituisce l’ontologia e le liste operative non vengono presentate come conclusioni inferite da **Tiny-ME**. Una risposta semanticamente favorevole non supera un divieto operativo. Tutte le candidate vengono validate e conservate nel checkpoint; la selezione sceglie la prima effettivamente accettata nell’ordine restituito dal backend.

## 4.7 Orchestrazione, switch e percorsi di esecuzione

Il percorso completo è un **DAG** composto da otto nodi: tre produttori, preparazione canonica e quattro fasi strategiche. CAMEL esegue i produttori e i task dei ruoli; il coordinatore controlla dipendenze, pubblicazioni e avanzamento. Gli otto nodi non corrispondono a otto agenti distinti: ranking, validazione, selezione e finalizzazione sono responsabilità dello stesso ruolo strategico.

Tabella 10. Dipendenze essenziali del percorso completo.

| Fase | Ingressi autorevoli | Pubblicazione verificata |
| --- | --- | --- |
| Produttori | Telemetria, CTI e arricchimento SBOM/OSV | Asset, finding e candidate |
| Preparazione | Tre artefatti dei produttori e binding | **OWL**/**ALN**, grafi e richieste per CVE |
| Ranking | Preparazione e fonti con digest | Ranking e riscontri del backend |
| Validazione | Ranking, IRI e policy | Esiti semantici, operativi ed effettivi |
| Selezione | Graduatoria e tutte le validazioni | Prima accettata o astensione motivata |
| Finalizzazione | Decisione e lineage completo | Record condiviso, ricevuta e rilettura |

Ogni nodo conclude soltanto in presenza di un artefatto valido. La mancanza di una pubblicazione blocca i discendenti; l’alterazione di un ingresso è rilevata mediante controlli di integrità. Quando l’assessment non produce candidate, le fasi native sono non applicabili: non si costruiscono grafi fittizi e non si interroga il reasoner per produrre comunque una decisione.

### Selezione delle modalità

La scelta dei backend, mock oppure reali, è indipendente da quella tra dati prefissati e coordinamento CAMEL. La configurazione reale richiede fonti acquisite, servizi effettivi, binding e profili coerenti; non attiva mock come ripiego. La verifica preliminare accerta la coerenza locale, senza certificare da sola la disponibilità dei servizi remoti.

Il controllo della sequenza limita gli strumenti ammessi a ciascuna fase. Il modello può richiedere operazioni consentite e commentarne i risultati, ma non scegliere nuovi destinatari di rete, riscrivere i digest o sostituire il contenuto dei checkpoint con un riepilogo conversazionale.

## 4.8 Provenienza, persistenza e affidabilità

La raccomandazione locale e la finalizzazione condivisa sono due risultati distinti. Il backend verifica che ranking e validazioni corrispondano alle evidenze effettivamente conservate e registra decisione e provenienza nella stessa transazione del contratto Fabric esistente. Non viene introdotto un secondo servizio di ragionamento o un ledger parallelo.

La provenienza **PROV-O** [7] collega entità, attività e agenti: evidenza runtime, rapporto CTI, candidate, preparazione, ranking, validazione, policy e raccomandazione. I digest riguardano i byte originali delle fonti. I collegamenti documentano il lineage, ma non costituiscono una firma del produttore né una prova indipendente della veridicità del dato originario.

![Figura 4. Catena di provenienza e verifica. Decisione e PROV-O sono registrate insieme; la conclusione richiede una rilettura conforme.](provenienza.png)

L’identità della finalizzazione deriva dal contesto applicativo. Una richiesta identica restituisce il record e la transazione già associati; un contenuto differente a parità di identità genera conflitto. La lettura controlla documento, provenienza, digest, identificativo di transazione e codice di validazione del commit. Il solo identificativo di transazione non è considerato sufficiente.

Fabric Gateway, identità MSP, certificati, TLS e autenticazione del servizio sono gestiti dal backend [8]. La cache delle connessioni distingue i certificati e chiude le risorse scadute, evitando il riuso di un firmatario non coerente. Docker e Fablo supportano la rete e la distribuzione dei contratti Go, con collegamento CGO alle librerie C++.

I metadati locali del backend restano separati dal ledger: una loro perdita può impedire alcune operazioni applicative anche quando il record distribuito è integro. Backup e riletture sono quindi complementari. L’architettura verifica quanto riportato dal backend autenticato; non ricostruisce autonomamente tutte le firme dei blocchi o le attestazioni del reasoner.

## 5. Caso di studio: una run completa

### 5.1 Evidenze, finding e candidata del caso **C1**

L’esempio segue una sola esecuzione applicativa **C1**, completata negli otto nodi del **DAG** e verificata fino alla rilettura della decisione condivisa. Tutti i passaggi descritti appartengono alla stessa run; non vengono combinati gli esiti di prove differenti. Il caso è nominale rispetto alle capacità configurate, ma l’esito semantico rimane condizionato.

![Figura 5. Percorso del caso C1: dalle osservazioni alle descrizioni logiche, fino alla decisione e alla relativa provenienza.](flusso-semantico-c1.png)

Tabella 11. Dati iniziali e riscontri effettivi di **C1**.

| Passaggio | Dato acquisito | Funzione nel flusso |
| --- | --- | --- |
| **OpenTelemetry** | Cinque log; logback-core 1.5.24 | Identifica il software osservato; esposizione e deserializzazione restano indeterminate |
| Matching CTI | QOS.CH Sarl / Logback-core; `CVE-2026-1225` | La versione soddisfa la regola affected: da 0.9.20 a 1.5.24, estremi inclusi |
| SBOM e OSV | `ch.qos.logback:logback-core`; correzione indicata in 1.5.25 | Conferma il componente associato e arricchisce il finding con l’advisory correlato |
| **CountermeasureAgent** | `S_UPGRADE`: aggiornare a 1.5.25 | Produce una candidata con manutenzione e capacità di aggiornamento come prerequisiti |

La SBOM è un inventario fornito, non un’osservazione di esecuzione. La versione correttiva riguarda l’advisory correlato, non certifica la sicurezza generale della destinazione. Le stime della candidata, beneficio 0,9 e impatto 0,3, rimangono proposte dell’agente e non diventano pesi del ranking nativo.

## 5.2 Asserzioni **OWL** generate per l’asset

La preparazione introduce un individuo dell’asset osservato e lo collega agli individui di pacchetto e dichiarazione di versione già identificati nella conoscenza. Per leggere gli estratti si usano gli alias seguenti; gli identificatori effettivi non sono rinominati dal sistema. Il prefisso ontologico comune è `https://swot.sisinflab.poliba.it/cve#`.

Tabella 12. Alias espositivi degli individui effettivamente utilizzati.

| Alias | Nome locale dell’individuo |
| --- | --- |
| ***a*** | `ObservedSoftwareAsset_5a806d8f72e6` |
| ***p*** | `CVE-2026-1225_Containers_Cna_Affected` |
| ***v*** | `CVE-2026-1225_Containers_Cna_Affected_Versions_0` |
| ***c*** | `CVE-2026-1225` |
| ***r*** | `CVE-2026-1225_Containers_Cna_Solutions` |

Tabella 13. Estratto delle asserzioni generate; prefissi omessi e alias sostituiti a scopo espositivo.

| Asserzione OWL abbreviata | Significato |
| --- | --- |
| **ClassAssertion**(**ObservedSoftwareAsset** ***a***) | ***a*** appartiene alla classe degli asset software osservati |
| **ObjectPropertyAssertion**(**hasAffectedPackage** ***a*** ***p***) | ***a*** è collegato al pacchetto affected selezionato |
| **ObjectPropertyAssertion**(**hasAffectedVersionStatement** ***a*** ***v***) | ***a*** è collegato alla regola di versione che ha prodotto il finding |

Queste sono asserzioni sugli individui, appartenenti all’**ABox**. Le dichiarazioni di classi e proprietà ne introducono il vocabolario; le annotazioni **rdfs:comment** ne descrivono l’origine, senza aggiungere requisiti logici al profilo. La corrispondenza della versione è stabilita dal valutatore CTI e riutilizzata dalla preparazione, non ricalcolata da questi tre assiomi.

Il collegamento **hasAffectedPackage**(***a***,***p***) non implica da solo che ***a*** erediti ogni caratteristica di ***p***, della CVE o del rimedio. Occorrerebbero ulteriori assiomi di propagazione o un profilo esplicito. Nel frammento dell’asset non vengono quindi asseriti automaticamente esposizione, vettore d’attacco o capacità di eseguire un aggiornamento. Questa distinzione spiega il diverso contenuto delle descrizioni confrontate dal reasoner.

## 5.3 Descrizioni **ALN** e significato delle annotazioni

La proiezione produce descrizioni per la vulnerabilità ***c*** e il rimedio ***r***. Alla prima assegna il tipo **VulnerabilityArgument**, al secondo **Solutions**; entrambe riusano il contesto della CVE. I termini nella tabella sono estratti dalla congiunzione asserita per ***r***, con alias e prefissi abbreviati. Sono dati della conoscenza proiettata, non osservazioni dedotte dai log.

Tabella 14. Estratto della descrizione asserita del rimedio ***r***.

| Termine o restrizione | Interpretazione |
| --- | --- |
| **Solutions**; `ForCVE_CVE_2026_1225` | Tipo di rimedio e contesto della CVE considerata |
| `TargetsProduct_Logback_core`; `TargetsVendor_QOS_CH_Sarl` | Prodotto e vendor descritti dal **KG** |
| `AddressesCWE_20` | Riferimento alla categoria di debolezza presente nel **KG** |
| **ObjectSomeValuesFrom**(**hasAttackVector** **owl:Thing**) | Esiste almeno un valore per il ruolo **hasAttackVector** |
| **ObjectAllValuesFrom**(**hasAttackVector** **AttackVectorLocal**) | Ogni valore di quel ruolo appartiene ad **AttackVectorLocal** |

La coppia esistenziale/universale è rilevante: la sola restrizione universale non impone l’esistenza di un valore. La proiezione usa la stessa forma per complessità d’attacco elevata, privilegi richiesti elevati, severità bassa e altre dimensioni CVSS rappresentate. Il rapporto CTI normalizzato non espone tutti questi metadati; il generatore li recupera dal **KG**. Non sono pertanto nuove osservazioni runtime o valori inventati dal modello.

### Dati asseriti e conseguenze della terminologia

La **TBox** contiene l’inclusione di **Solutions** in **MitigationStrategy** e di **MitigationStrategy** in **RankingArgument**. Dall’appartenenza asserita di ***r*** a **Solutions** segue quindi che ***r*** è anche una strategia di mitigazione e un argomento di ranking. Questa è una conseguenza degli assiomi di classe; non equivale a dimostrare che l’aggiornamento sia eseguibile sull’asset.

La descrizione di ***r*** caratterizza soprattutto il contesto della vulnerabilità: non formalizza effetti, costi e precondizioni specifici dell’azione. Analogamente, il riferimento a `CWE-20` non attesta che una determinata modalità di sfruttamento sia stata osservata. Il confronto semantico deve essere interpretato entro questo potere descrittivo.

## 5.4 Grafo effettivo e risposta di **Tiny-ME**

Il binding associa `S_UPGRADE` all’individuo ***r***. Il grafo effettivo contiene soltanto due nodi, ***c*** e ***r***, e un arco dalla CVE al rimedio, derivato dalla relazione presente nel **KG**. L’anello multicandidata non compare in questo caso e la preparazione non assegna un peso o un segno all’arco.

![Figura 6. Grafo effettivo di C1. L’arco indica la relazione di rimedio; non rappresenta un peso BWAF misurato.](grafo-c1.png)

Il servizio restituisce rango uno e score 1,0 mediante la convenzione dichiarata per la candidata singola. Non è un risultato di competizione tra azioni. La validazione è una chiamata distinta: la risorsa è l’asset ***a***, la richiesta è il rimedio ***r***, entrambi identificati nell’ontologia distribuita.

Tabella 15. Output di ranking e validazione mantenuti distinti.

| Campo | Valore nel caso C1 | Significato |
| --- | --- | --- |
| Score del ranking | 1,0; convenzione singola | Nessuna preferenza multicandidata dimostrata |
| Penalità di abduzione | 38 | Descrizione mancante rispetto alla richiesta semantica |
| Score di affinità nativo | 62 = 100 − 38 | Funzione del contratto semantico, distinta dal ranking |
| Affinità applicativa | 0,62 | Conversione di scala; non probabilità |
| **Bonus** / contrazione | **Bonus** non eseguito; contrazione non invocata | Il valore zero non prova l’esecuzione di quel ramo |
| Stato semantico | `requires_prerequisites` | Descrizione dell’asset non sufficiente per accettare ***r*** |

L’ipotesi di abduzione restituita include, fra gli altri, **Solutions**, `TargetsProduct_Logback_core`, `ForCVE_CVE_2026_1225` e le restrizioni sul vettore d’attacco. Identifica ciò che occorre aggiungere alla descrizione della risorsa per soddisfare la richiesta. La penalità 38 non è presentata come numero di capacità operative mancanti.

L’assenza di tali termini nel profilo di ***a*** non dimostra che la capacità reale sia assente: segnala un’insufficienza della rappresentazione rispetto al confronto richiesto. Non si può quindi tradurre automaticamente l’ipotesi in una lista di interventi da eseguire.

## 5.5 Decisione, **PROV-O** e riscontro sul ledger

### Dalla valutazione alla decisione condivisa

Nel caso **C1** la policy dichiara disponibili sia `maintenance_window` sia `package_upgrade`, non rileva capacità mancanti e non vieta l’azione. Rimane però un vincolo testuale sulla manutenzione senza mapping strutturato: lo stato operativo è `requires_review`. La semantica restituisce `requires_prerequisites`, che prevale secondo la regola di composizione; la candidata non viene selezionata.

La decisione finale conserva quindi outcome `requires_prerequisites`, identificativo selezionato nullo e azione non eseguita. Gli otto nodi del **DAG** risultano comunque completati: una finalizzazione può registrare correttamente un’astensione motivata. Il caso non confonde disponibilità della capacità operativa con sufficienza della descrizione ontologica.

### Relazioni di provenienza effettivamente prodotte

L’export **PROV-O** conserva 16 entità, nove attività, undici agenti e 40 relazioni. Gli agenti PROV comprendono anche servizi e ruoli applicativi: non corrispondono a undici modelli linguistici. Nella tabella gli alias indicano le entità e attività della stessa run.

Tabella 16. Estratti della provenienza, con identificativi abbreviati.

| Tripla espositiva | Interpretazione |
| --- | --- |
| ***A_prep*** **prov:used** ***E_runtime*** | La preparazione utilizza l’evidenza runtime |
| ***A_val*** **prov:wasAssociatedWith** **TinyME** | La valutazione è associata al reasoner; la policy operativa è tracciata separatamente |
| ***P*** **prov:wasGeneratedBy** ***A_sel*** | La raccomandazione finale deriva dall’attività di selezione |

Il documento condiviso collega mediante otto digest evidenza, rapporto CTI, candidate, preparazione, ranking, validazione, profilo operativo e raccomandazione. Decisione e **PROV-O** sono registrate insieme; il commit del caso appartiene al blocco 22 con codice di validazione zero. La rilettura indipendente conferma record, provenienza e ricevuta identici.

La catena rende verificabile quali informazioni hanno alimentato il risultato. Non certifica la veridicità originaria dei log, non completa il profilo semantico e non trasforma una decisione condizionata in una mitigazione applicata.

## 6. Caso Plack: due tenant e due rimedi

### 6.1 Dalle osservazioni ai profili applicabili

Il middleware Plack::Middleware::Session 0.34 offre un caso concreto: `CVE-2025-40923` riguarda identificativi di sessione prevedibili. Le alternative sono aggiornare la dipendenza a 0.36 oppure configurare un generatore sicuro quando l'aggiornamento non è consentito. Il catalogo è fissato dall'operatore e collegato ai due rimedi canonici della conoscenza CTI; CAMEL ne rivede la motivazione, senza inventare strategie o individui ontologici.

Tabella 17. Fonti e significato delle verifiche Plack.

| Evidenza | Riscontro | Limite |
| --- | --- | --- |
| Applicazione di prova | Sei richieste e tre sessioni per configurazione | HTTP nello stesso processo, senza attacco |
| **OpenTelemetry** e SBOM | Sei log SDK per configurazione; 39 distribuzioni CPAN | Osservatore esterno; inventario non equivalente a esecuzione |
| Compatibilità | Override verificato su 0.34 e 0.36 | Attivazione in processi nuovi; continuità delle sessioni non provata |

I profili distinguono fatti e autorizzazioni: supporto dell'override, entropia e attivazione sono verifiche preliminari locali; permessi di configurazione, riavvio e upgrade sono dichiarazioni del tenant. L'override mantiene la versione 0.34: un lookup basato sulle versioni continua a segnalare la CVE. La presenza del finding non misura l'efficacia della configurazione proposta.

### Che cosa verifica l'applicazione di prova

Due processi eseguono le stesse richieste con generatore originale oppure override. Ogni configurazione crea e riprende tre sessioni; nel workaround gli identificativi prodotti dal callback coincidono con quelli dei cookie. Il generatore usa venti byte di entropia di sistema, codificati in quaranta caratteri esadecimali accettati dal middleware. I guasti di entropia bloccano la sessione senza ripiegare sul generatore debole.

Un osservatore esterno esporta gli eventi applicativi mediante SDK **OpenTelemetry**; la distinta **CycloneDX** deriva dall'installazione verificata. Nei run del confronto queste osservazioni registrate sono acquisite nuovamente tramite i servizi: non si eseguono nuovi attacchi. Il termine baseline del generatore originale è distinto dalla baseline deterministica del confronto tra orchestrazioni.

## 6.2 Profili semantici e scelta della contromisura

Il binding conserva l'identità dei due rimedi CTI e la collega a profili espliciti dei loro prerequisiti. L'upgrade richiede autorizzazione, capacità tecnica, compatibilità e manutenzione; il generatore richiede entropia, override verificato e permessi di configurazione e riavvio. Il modello linguistico non completa requisiti o associazioni semantiche mancanti.

Tabella 18. Policy e classificazione delle due contromisure.

| Rimedio | D3FEND | Tenant A | Tenant B |
| --- | --- | --- | --- |
| Upgrade a 0.36 | Software Update | Consentito | Proibito |
| Generatore SID sicuro | Application Configuration Hardening | Consentito | Consentito |

Il contesto di B rappresenta esplicitamente il divieto di upgrade; un fatto ignoto resta non asserito. Il controllo operativo conserva separatamente permessi, capacità e azioni proibite. **Tiny-ME** e policy operativa sono entrambi favorevoli per le due candidate di A; per B l'upgrade è rifiutato da entrambi i controlli, mentre il generatore è accettato.

Tabella 19. Esempio della selezione dopo il ranking nativo.

| Candidata | Rango | Score | Esito in A | Esito in B |
| --- | --- | --- | --- | --- |
| Upgrade | 1 | 0,98036 | Accettato e scelto | Rifiutato |
| Generatore sicuro | 2 | 0,98036 | Alternativa accettata | Accettato e scelto |

Gli score sono in pareggio e l'ordine stabile per identificativo presenta prima l'upgrade. **StrategicAgent** conserva le validazioni di entrambe le candidate e seleziona la prima effettivamente applicabile. B passa alla seconda senza cambiare ranking o autorizzazioni. Se nessuna fosse accettata, il medesimo criterio produrrebbe un'astensione motivata.

D3FEND classifica le azioni e ne conserva la provenienza; il mapping è dell'operatore e non modifica assiomi **Tiny-ME** o ranking. ATT&CK Web Cookies è soltanto un'ipotesi contestuale: non sono osservati cookie falsificati o accessi ad account altrui. La tassonomia non concede permessi [13, 14].

## 6.3 Comunità separate e percorso deterministico

Ogni tenant dispone di una comunità CAMEL con processi, agenti, sessioni, memorie e artefatti propri. Evidenze e catalogo sono comuni; identità, contesto operativo e policy rimangono distinti. Le richieste sono vincolate al tenant autenticato e la provenienza identifica chi ha acquisito, valutato e finalizzato il risultato.

![Figura 7. Comunità separate sullo stesso caso. La modalità di coordinamento cambia, mentre i servizi specialistici restano comuni e preservano il contesto del chiamante.](plack-comunita.png)

Tabella 20. Traduzione delle richieste sperimentali in verifiche.

| Richiesta | Realizzazione | Criterio osservabile |
| --- | --- | --- |
| Due comunità distinte | Stesso caso, policy A/B differenti | Scelte coerenti e nessuna commistione |
| CAMEL e percorso prefissato | Stesse acquisizioni e fasi native; baseline senza LLM | Esiti, tool, retry, costi e tempi |
| Più contromisure | Ranking di due candidate e validazione di entrambe | Rifiuto dell'upgrade per B e scelta della successiva |

Il percorso deterministico riacquisisce le fonti e attraversa gli stessi otto nodi senza inferenza linguistica. Non riusa una decisione pronta. CAMEL aggiunge revisione motivata e coordinamento, con controlli sulle pubblicazioni e retry limitati. Ranking, reasoner e criterio della prima candidata accettata restano comuni. Le prove di isolamento applicativo non dimostrano riservatezza dagli amministratori dei peer, che possono ispezionare lo stato consortile.

## 6.4 Registro condiviso e riuso delle strategie

Il registro distingue il template di una strategia dalla decisione presa in un contesto. Il template descrive azione, prerequisiti, vincoli, individuo semantico e annotazioni. Il record aggiunge proprietario, versione, digest e finalizzazione di origine. Il tenant non trasferisce al consumatore i propri permessi, score o giudizi di accettazione.

Tabella 21. Esempio di pubblicazione e riqualificazione.

| Tenant | Versione | Qualificazione e significato |
| --- | --- | --- |
| A | Upgrade 1.0.0 | Accettato e selezionato nella decisione di A |
| A | Generatore sicuro 1.0.0 | Alternativa accettata, benché non selezionata da A |

L'identità autenticata determina il proprietario. Per pubblicare occorre una finalizzazione propria con candidata accettata semanticamente e operativamente. Sono pubblicabili sia la scelta sia un'alternativa validata: quest'ultima permette ad A di condividere il generatore sicuro anche se preferisce l'upgrade. Le due qualificazioni restano distinguibili.

Tabella 22. Come B riutilizza una versione qualificata.

| Passaggio | Controllo e utilità |
| --- | --- |
| Ricerca e recupero **MCP** | Versioni esatte, paginazione, digest e ricevute |
| Nuova istanziazione | Requisiti del template nel contesto operativo di B |
| Rivalutazione completa | Nuove fonti, preparazione, ranking e validazione |
| Finalizzazione | Riferimenti alle versioni e derivazioni **PROV-O** |

Nel collaudo B recupera due versioni di A, rifiuta l'upgrade e sceglie il generatore sicuro. Il riuso evita di perdere l'origine del rimedio e rende controllabile la sua nuova qualificazione; non elimina la rivalutazione locale. Le versioni sono immutabili: la ripetizione identica restituisce il record originale, un'origine diversa per la stessa versione è un conflitto.

Nuove sessioni e riavvio dei servizi confermano persistenza e idempotenza. Pubblicazioni basate su decisioni estranee o candidate rifiutate sono respinte. Le versioni sono visibili al consorzio: il registro non introduce riservatezza verso gli amministratori degli altri peer.

## 6.5 Feedback e nuova qualificazione

Il feedback riferisce l'esito ottenuto da un consumatore di una precisa versione. Il backend lo deriva dalla sua finalizzazione verificata: il chiamante non invia punteggi o giudizi arbitrari. Identità del consumatore, versione, documento e transazione rendono controllabile la relazione tra conoscenza riusata e decisione prodotta.

Tabella 23. Esempio di feedback nel contesto di B.

| Versione di A | Riscontro di B | Significato |
| --- | --- | --- |
| Upgrade 1.0.0 | Rifiutato | Incompatibile con la policy di B |
| Generatore sicuro 1.0.0 | Accettato e selezionato | Applicabile nel dry-run di B |

![Figura 8. Dal riuso alla derivazione: B produce feedback sulla propria decisione e una nuova qualificazione; le versioni di A restano immutabili e rileggibili.](plack-riuso.png)

Una nuova esecuzione ripete acquisizione, preparazione e tutte le fasi native mantenendo policy e algoritmo fissati. B può pubblicare il generatore sicuro 1.0.1, derivato dalla 1.0.0 di A e dai feedback. La provenienza conserva entrambi i legami. Il template rimane identico; cambia il record di qualificazione e l'organizzazione che lo sostiene.

Si dimostra così un ciclo di riuso, riscontro e riqualificazione, senza apprendimento dei pesi o miglioramento del contenuto della contromisura. Il feedback è un esito di rivalutazione simulata, non una misura dell'efficacia dopo un intervento. Il ciclo è separato dalla coorte comparativa, evitando che nuove versioni ne cambino gli input.

## 6.6 Composizione predefinita di due azioni

Il piano valuta una mitigazione temporanea seguita dall'aggiornamento: configurare il generatore sicuro sulla 0.34, poi passare alla 0.36 conservando l'override. Ordine, dipendenze e stati previsti sono espliciti. La compatibilità è sostenuta dalle prove locali dell'applicazione, riusate come evidenze preliminari e non come una nuova distribuzione.

Tabella 24. Piano di due passi e differenza tra i tenant.

| Passo | Stato previsto se accettato | A | B |
| --- | --- | --- | --- |
| Generatore sicuro | 0.34 con override attivo | Accettato | Accettato |
| Upgrade con override | 0.36 con configurazione conservata | Accettato | Rifiutato |

Tabella 25. Un prefisso ammissibile non equivale all'intero piano.

| Tenant | Passi ammissibili | Sequenza intera |
| --- | --- | --- |
| A | 2 su 2 | Accettata in dry-run |
| B | 1 su 2 | Rifiutata per il divieto di upgrade |

Le valutazioni native riguardano i singoli rimedi nel contesto originale. Un valutatore locale controlla le transizioni supportate: il primo passo accettato permette di considerare lo stato ipotetico successivo, mentre un rifiuto blocca i passi dipendenti. Gli effetti previsti non diventano fatti osservati né nuovi permessi. B non ottiene l'autorizzazione all'upgrade soltanto perché ha configurato il generatore.

La valutazione composta è locale e collegata tramite provenienza alle finalizzazioni native dei componenti; non costituisce una nuova decisione composta sul ledger. La scelta individuale del ranking rimane distinta dall'ordine del piano: A seleziona l'upgrade, pur ammettendo la sequenza che inizia con il workaround.

Non sono implementati pianificazione automatica o attuazione del piano. Non è misurato un beneficio rispetto al solo upgrade; continuità delle sessioni, migrazione dello store e hot reload restano non verificati. Le riletture indipendenti confermano l'identità dei risultati e delle evidenze usate, senza trasformare il dry-run in prova di efficacia.

## 6.7 Strumentazione e uso della dashboard

La strumentazione correla tenant, modalità e identità di ogni esecuzione. Il timer del workflow e quelli delle fasi usano un orologio monotono; eventi strutturati registrano strumenti, errori, tentativi e recuperi. Le richieste logiche al modello sono confrontate con le tracce SDK e con i token dichiarati dal provider.

Tabella 26. Metriche e uso della dashboard.

| Misura | Utilità | Confine |
| --- | --- | --- |
| Timer di run e fase | Individuare dove si concentra la durata | Timer monotono distinto dal tempo civile |
| Tool, LLM e recuperi | Rendere osservabile il coordinamento | Retry di trasporto non misurati |
| RSS campionata | Descrivere launcher e processi figli | Esclusi modello e servizi già avviati |
| Finestre Fabric | Controllare avanzamento e disponibilità | Traffico dei peer condiviso |

Exporter, Prometheus e Grafana mostrano diciotto pannelli con filtri per tenant, modalità, run e ambito della prova; sei target sorvegliano exporter, quattro peer e orderer. I dati di un run sono pubblicati alla sua conclusione. Import storici, collaudi e repliche comparative rimangono coorti distinte, senza ricostruire misure assenti.

Tabella 27. Esempi di consultazione e interpretazione.

| Esigenza | Lettura appropriata |
| --- | --- |
| Capire una fase lenta | Confrontare durata, tool e richieste LLM della stessa fase |
| Valutare un recupero | Distinguere retry interno da nuovo tentativo completo |
| Verificare l'esito | Correlare stato finale, strategia, ricevuta e rilettura |

La RSS campionata esclude Ollama e servizi già avviati e può perdere picchi brevi. Le finestre Fabric comprendono traffico condiviso: sommare i quattro peer conterebbe più volte le stesse transazioni. I retry di trasporto non osservati e le richieste interrotte senza usage restano ignoti. Zero misurato e dato mancante hanno significati distinti.

## 7. Risultati e metriche: metodo e componenti

### 7.1 Protocollo di valutazione

Le evidenze sono organizzate per livello: scenari simulati, componenti deterministici, launcher applicativi, ranking nativo e confronti controllati. Revisioni del motore, input, confini temporali e modalità di inferenza sono mantenuti distinti. Le copie degli artefatti non sono considerate nuove osservazioni e i tentativi tecnicamente falliti non vengono convertiti in successi di dominio.

Il campione di estrazione comprende 12 documenti: quattro esportazioni SDK e otto derivati controllati. Le etichette sono congelate e verificate dall’assistente sulle fonti; manca una revisione umana indipendente. Le metriche caratterizzano il componente deterministico e non l’accuratezza dell’intero sistema multi-agente.

La precisione è **TP**/(**TP**+**FP**), il richiamo è **TP**/(**TP**+**FN**) e **F1** è 2TP/(2TP+**FP**+**FN**). I conteggi micro delle entità sono **TP**=7, **FP**=1 e **FN**=3. L’esattezza documentale richiede la corrispondenza dell’insieme estratto secondo le regole di annotazione. Le accuratezze CTI usano denominatori espliciti e distinti.

Tabella 28. Metriche dei componenti su campione assistito.

| Misura | Conteggio / denominatore | Risultato |
| --- | --- | --- |
| Precisione delle entità | 7 / (7+1) | 0,8750 |
| Richiamo delle entità | 7 / (7+3) | 0,7000 |
| **F1** delle entità | 14 / (14+1+3) | 0,7778 |
| Esattezza documentale | 9 / 12 | 0,7500 |
| Accuratezza identità prodotto | 13 / 16 | 0,8125 |
| Accuratezza versione, tre classi | 10 / 13 | 0,7692 |
| Accuratezza versione, binaria | 7 / 8 | 0,8750 |

Nei quattro SDK originali precisione, richiamo e **F1** sono pari a uno; negli otto derivati valgono 0,75, 0,50 e 0,60. Gli errori riguardano informazioni parziali, vendor, certezza fuori intervallo e astensioni lessicali. L’assenza di errori tecnici non implica assenza di errori semantici. La classificazione binaria esclude casi non eleggibili e non sostituisce il risultato a tre classi.

## 7.2 Quattro casi applicativi reali

I quattro casi completi separano presenza di un finding, assenza di finding, identità insufficiente e vincoli operativi. Il componente positivo è Logback-core 1.5.24; il confronto negativo usa 1.5.25. Il caso ambiguo degrada soltanto il nome osservato in “logback”, mentre il caso operativo rimuove la disponibilità della finestra di manutenzione.

Tabella 29. Esiti primari della pipeline con backend reali.

| Caso | Stato tecnico | Esito applicativo | Durata [s] |
| --- | --- | --- | --- |
| **C1**: nominale | Otto nodi completati; finalizzazione verificata | Richiede prerequisiti; nessuna strategia scelta | 1.274,172 |
| **C2**: negativo | Assessment completato; fasi native non applicabili | Nessun finding | 298,132 |
| **C3**: identità degradata | Assessment completato; fasi native non applicabili | Evidenza insufficiente | 296,697 |
| **C4**: manutenzione assente | Otto nodi completati nello stesso launcher; rilettura verificata | Richiede prerequisiti; nessuna strategia scelta | 1.224,254 |

**C1** e **C4** individuano il rimedio relativo a `CVE-2026-1225` disponibile nel **KG** e pubblicano una decisione condivisa. Il successo tecnico attesta il completamento e la rilettura, non l’accettazione del rimedio. **Tiny-ME** restituisce un’ipotesi di abduzione con penalità 38 e affinità 0,62. La differenza tra profilo dell’asset e descrizione del rimedio mantiene l’esito condizionato.

**C4** conserva anche la capacità di manutenzione mancante e un limite lessicale: una formulazione testuale della capacità di aggiornamento non è riconciliata automaticamente con la capacità strutturata disponibile. I vincoli non mappati richiedono revisione. Il modello non è autorizzato a risolvere queste incongruenze inventando un’associazione.

Le durate includono il coordinamento e la chiusura dei gateway; non rappresentano il tempo trascorso dall’evento originale alla decisione. I tentativi interrotti per autenticazione, risorse o timeout rimangono separati dalle esecuzioni primarie. Cinque riletture indipendenti confermano l’identità di record, provenienza e ricevute dei casi finalizzati e dei replay controllati. Nessuna contromisura è applicata.

## 7.3 Stabilità del ranking e qualità delle spiegazioni

Il benchmark nativo impiega cinque grafi multicandidata, ciascuno in forma originale e riordinata, con tre ripetizioni per input: 30 esecuzioni, 30 confronti tra repliche e 15 confronti di permutazione. Gli input delle coppie sono verificati come strutturalmente equivalenti prima dell’analisi numerica.

Tabella 30. Dimensioni e mediane di storage e ranking nativi via **MCP**.

| Grafo | Nodi | Archi | n | Storage [s] | Ranking [s] |
| --- | --- | --- | --- | --- | --- |
| **G1** | 6 | 11 | 6 | 0,074017 | 0,115473 |
| **G2** | 8 | 20 | 6 | 0,070757 | 0,145062 |
| **G3** | 12 | 21 | 6 | 0,075862 | 0,131587 |
| **G4** | 24 | 43 | 6 | 0,074469 | 0,183548 |
| **G5** | 40 | 75 | 6 | 0,072857 | 0,290056 |

Score e pesi sono identici nei 45 confronti, con massima differenza osservata pari a zero. Gli insiemi dei massimi sono stabili; nei grafi maggiori esistono pareggi entro la tolleranza di 10 alla meno 6. La verifica della persistenza comprende 60 commit validi e 30 riletture indipendenti. I tempi includono chiamata **MCP**, trasporto, contratto e persistenza, non il solo calcolo C++.

### Difetto di associazione e adattamento verificato

L’analisi dei riordinamenti ha rilevato spiegazioni assegnate a una candidata diversa dal nodo raggiunto dai cammini. Un adattamento nel contratto Go controlla direzione degli archi, prodotto dei pesi e destinazione univoca, riassegnando soltanto prove non ambigue. Le prove ambigue non vengono esposte come validate; il risultato nativo originale e l’audit restano conservati. Il controllo raggiunge 60 cammini coerenti su 60, rispetto ai 30 su 60 osservati senza adattamento, senza modificare punteggi o libreria.

Rimangono 12 cammini classificati come opposizione con prodotto positivo e 156 occorrenze di candidate senza cammini su 186. Solo sei coppie su 15 conservano spiegazioni interamente identiche per etichette. La stabilità del ranking non dimostra quindi invarianza o completezza della spiegazione. Il sorgente integrale del core non è disponibile e l’equivalenza numerica alla semantica teorica non è certificata [9].

## 7.4 Pesi degli archi e servizi semantici

La sensibilità è valutata su **G1** mediante le proprietà degli archi esposte dall’SDK nativo. Cinque varianti sono ripetute tre volte: riferimento invariato e quattro interventi. Topologia, nodi e pesi non interessati rimangono identici; il getter e il grafo restituito confermano i valori imposti. Non si tratta di una nuova interfaccia applicativa di regolazione.

Tabella 31. Sensibilità al peso di un arco su **G1**.

| Intervento | Fattore | Massima variazione score | Vincitore |
| --- | --- | --- | --- |
| Riferimento | 1,00 | 0 | Invariato |
| Attacco ridotto | 0,50 | 0,009324670 | Invariato |
| Attacco aumentato | 1,50 | 0,011376977 | Invariato |
| Supporto ridotto | 0,50 | 0,005605340 | Invariato |
| Supporto aumentato | 1,05 | 0,000162482 | Invariato |

Gli score variano in modo ripetibile e il massimo rimane associato alla stessa candidata. Il risultato riguarda il grafo e gli interventi valutati, senza dimostrare una proprietà generale di monotonia. I pesi iniziali dei nodi non sono parametri configurabili esposti e rimangono non valutati.

Tabella 32. Diagnostiche native effettivamente invocate.

| Operazione | Coppia valutata | Esito in tre ripetizioni |
| --- | --- | --- |
| Abduzione | Asset e rimedio Logback | Ipotesi non vuota; penalità 38 |
| **Bonus** | Stessa coppia Logback | Surplus dell’asset osservato; incentivo 1 |
| Contrazione | Individui baseline esplicitamente disgiunti | Parti mantenute e rinunciate; penalità 2 |

Le sei query diagnostiche usano ontologie esistenti. **Bonus** è esercitato a livello nativo, ma non dal percorso applicativo di affinità; la contrazione del caso compatibile Logback non viene invocata. Un risultato vuoto di un ramo non eseguito non è una misura pari a zero.

Controlli aggiuntivi sul ranking persistito mostrano accettazione immediata e una sequenza di rifiuto, due condizioni e accettazione. Il controllo positivo usa lo stesso individuo come risorsa e richiesta: verifica riflessività, non applicabilità di una mitigazione a un asset reale. Questo controllo isolato non dimostra il fallback operativo, valutato separatamente nel caso Plack.

## 7.5 Prestazioni dei componenti e confini di misura

L’ambiente comprende un host ARM64 con 18 GiB di memoria, container Linux AMD64 emulati, modello locale e servizi CTI, **SaaS** e Fabric effettivi. I campioni sono piccoli e sequenziali. Le osservazioni iniziali sono incluse e non vengono eliminate come riscaldamento; le durate di fasi sovrapposte non sono sommate.

Tabella 33. Tempi isolati o esplicitamente delimitati.

| Operazione | n | Valori [s] | Confine |
| --- | --- | --- | --- |
| Gateway telemetria | 3 | Mediana 0,027668; min 0,019959; max 0,135874 | Richiesta HTTP su replay SDK |
| **TelemetryAgent** | 3 | Mediana 57,370528; min 56,668928; max 71,086058 | Step del worker, strumenti e pubblicazione |
| **OWL** osservato | 1 per braccio | 0,000322 / 0,000414 | Funzione generatrice |
| Proiezione **ALN** | 1 per braccio | 102,026871 / 105,498657 | Funzione di proiezione |
| Grafo e lookup **KG** | 1 per braccio | 8,542962 / 9,517914 | Costruzione e ricerca insieme |

Le tre esecuzioni isolate del **TelemetryAgent** usano il worker di produzione con Qwen da quattro miliardi di parametri tramite Ollama, contesto di 32.768 token, limite di 4.096 token in uscita e temperatura zero. La durata include chiamate al modello, strumenti e pubblicazione, mentre esclude la gestione complessiva della Workforce. Tutte le pubblicazioni corrispondono ai payload acquisiti; queste prove non ampliano il campione di precisione e richiamo.

I timer del generatore sono applicati a funzioni esistenti mediante wrapper sottili, senza cambiamenti alla logica. I due valori si riferiscono ai bracci con e senza contesto runtime. Il costo della costruzione del grafo comprende il lookup: non può essere interpretato come costo puro della topologia. Una singola osservazione per braccio non sostiene conclusioni inferenziali.

Tabella 34. Chiamate di dominio nei launcher reali; una osservazione per caso.

| Fase | C1 [s] | C4 [s] |
| --- | --- | --- |
| Matching CTI | 0,112060 | 0,166130 |
| Validazione semantica e operativa | 0,302031 | 0,260106 |
| Finalizzazione condivisa | 0,693981 | 0,677643 |

Questi timer includono client e trasporto. La finalizzazione comprende decisione, **PROV-O**, commit e verifiche: non isola il costo della sola provenienza. Restano non misurati l’intervallo originale evento-decisione e la sola acquisizione SDK; il tempo del modello non è ricavato per differenza.

## 7.6 Stima del costo del percorso blockchain

Il confronto off-chain esegue lo stesso contratto Go e la stessa libreria nativa, con ontologia e immagine equivalenti, usando uno stato in memoria al posto di Fabric. Tutti i 30 output adattati e i byte nativi coincidono con quelli on-chain. Il calcolo off-chain è quindi distinto dall’euristica del mockup. Le due coorti non sono intervallate e la differenza comprende client, trasporto e gestione dello stato, oltre a Fabric.

Tabella 35. Ranking nativo con stato distribuito e in memoria.

| Grafo | MCP [s] | In memoria [s] | Mediana differenze [s] |
| --- | --- | --- | --- |
| **G1** | 0,115473 | 0,032637 | 0,080185 |
| **G2** | 0,145062 | 0,061768 | 0,082569 |
| **G3** | 0,131587 | 0,045445 | 0,083831 |
| **G4** | 0,183548 | 0,092566 | 0,087453 |
| **G5** | 0,290056 | 0,196302 | 0,099257 |

Ogni riga riassume sei osservazioni. La mediana delle differenze appaiate è calcolata sulle coppie e può differire dalla sottrazione delle due mediane. L’equivalenza degli output rende il confronto utile come stima delimitata del percorso distribuito, senza isolarne il costo di consenso.

Tabella 36. Differenza REST tra invocazione con commit e sola valutazione.

| Grafo | Coppie | Minimo [s] | Mediana [s] | Massimo [s] |
| --- | --- | --- | --- | --- |
| **G1** | 3 | 0,002200 | 0,068940 | 0,068986 |
| **G2** | 3 | 0,063957 | 0,064593 | 0,068244 |
| **G3** | 3 | 0,060689 | 0,061327 | 0,076862 |
| **G4** | 3 | 0,063828 | 0,064111 | 0,071794 |
| **G5** | 3 | 0,062028 | 0,069293 | 0,073503 |

Il secondo confronto usa lo stesso client REST e lo stesso metodo di ranking, alternando l’ordine evaluate/invoke. La prima operazione non conserva gli stati derivati; la seconda verifica output, audit e commit. Le 15 differenze sono firmate e nessun valore viene eliminato. La misura include endorsement, invio e conferma, senza rappresentare un costo puro di consenso, una misura di throughput o una prova di scalabilità generale.

## 7.7 Confronti controllati e problematiche osservate

### Con e senza contesto runtime

Un replay dal confine degli artefatti rimuove riferimento, contesto e osservazioni di telemetria, mantenendo invariati inventario, CTI, candidate, binding e policy. Entrambi i bracci attraversano generatore, ranking e validazione reali, selezione e finalizzazione; non vengono rieseguiti gli agenti upstream. Le durate sono 205,544 e 209,080 secondi, con una esecuzione per braccio.

Grafo, richieste, **OWL** osservato e **ALN** risultano identici. Rimangono invariati rango, abduzione e decisione condizionata. A identità e conoscenza fissate, il contesto runtime rimosso non cambia l’esito del generatore. La conclusione riguarda questo confine sperimentale: non dimostra che la telemetria sia inutile nell’identificazione degli asset o nell’intera pipeline.

Tabella 37. Contenuto informativo runtime e inventario dichiarato.

| Policy di confronto | Componenti interrogati | Esiti CTI |
| --- | --- | --- |
| Solo intersezione positivamente osservata | 1 | 1 corrispondenza |
| Inventario SBOM esplicito | 14 | 1 corrispondenza, 1 senza finding, 12 ambigui |

Cinque log collegano positivamente Logback-core a uno dei 14 componenti dichiarati. Un componente non osservato non è necessariamente assente o sicuro; le ambiguità CTI non sono falsi positivi. Il confronto valuta contenuto e copertura, non accuratezza o completezza del monitoraggio.

### Prima e dopo la validazione

Sullo stesso insieme di artefatti, la proposta di aggiornamento è al rango uno con score convenzionale 1,0; la semantica richiede prerequisiti, la policy richiede revisione per un vincolo testuale non mappato e l’esito effettivo resta condizionato, senza selezione. La validazione impedisce di scambiare la testa del ranking con un’azione accettata. Non è stato disabilitato alcun controllo per generare un successo.

Le principali criticità sono copertura insufficiente del **KG**, descrizioni delle azioni poco discriminanti, vincoli lessicali non riconciliati, spiegazioni native parziali, timeout generativi e scadenza delle credenziali. Un arresto nativo sul caso a candidata singola è gestito riusando una convenzione già disponibile: score uno dichiarato, senza pesi o cammini inventati. Tale caso non dimostra una competizione multicandidata.

## 7.8 Plack: protocollo ed esiti comparativi

Due tenant, due modalità e tre ripetizioni definiscono dodici slot. Codice sperimentale, snapshot, catalogo, profili e modello sono fissati prima dei run. L'ordine è seriale e parzialmente alternato, senza suite concorrenti. Ogni slot ammette al massimo tre tentativi; i fallimenti rimangono osservazioni e una scelta completata non viene scartata per ripetere la prova.

Tabella 38. Completamento e conformità alle policy.

| Tenant | Modalità | Successi iniziali | Conclusi / slot | Scelte coerenti |
| --- | --- | --- | --- | --- |
| A | Deterministica | 3/3 | 3/3 | 3/3 |
| A | CAMEL | 2/3 | 2/3 | 2/2 |
| B | Deterministica | 3/3 | 3/3 | 3/3 |
| B | CAMEL | 2/3 | 3/3 | 3/3 |

![Figura 9. Tutti gli slot restano nel confronto: il successo al primo tentativo è distinto dal completamento entro il budget. I tentativi successivi non sostituiscono selettivamente i fallimenti.](plack-esiti.png)

Gli undici workflow conclusi scelgono il rimedio atteso. Il ranking presenta due score uguali, circa 0,98036, e pone prima l'upgrade per ordine stabile. A lo accetta; B lo rifiuta semanticamente e operativamente e sceglie il generatore sicuro. Il fallback è osservato senza modificare punteggi o topologia.

Il completamento della raccolta richiede dodici slot terminali, non dodici successi. Dopo l'esaurimento di un budget si prosegue con lo slot successivo mantenendo gli stessi eseguibili e input. Le tre osservazioni primarie per cella restano nel denominatore; latenze dei successi e costi di tutti i tentativi sono rendicontati separatamente.

## 7.9 Plack: durata e risorse dei completamenti

Tabella 39. Mediane condizionate al completamento, con n effettivo.

| Tenant | Modalità | n | Workflow [s] | LLM | Tool | RSS [MiB] |
| --- | --- | --- | --- | --- | --- | --- |
| A | Deterministica | 3 | 198,07 | 0,0 | 26 | 119,17 |
| A | CAMEL | 2 | 1.964,12 | 41,5 | 27 | 165,11 |
| B | Deterministica | 3 | 202,82 | 0,0 | 26 | 118,25 |
| B | CAMEL | 3 | 2.129,49 | 41,0 | 27 | 202,19 |

![Figura 10. Run individuali conclusi e mediane. La durata usa il timer monotono; la RSS riguarda launcher e discendenti, senza Ollama o servizi esterni. Le numerosità dei successi sono diverse.](plack-risorse.png)

Le durate dei soli successi usano n effettivo: tre osservazioni per ciascuna baseline, due per CAMEL A e tre per CAMEL B. I punti mostrano i run individuali e i tratti la mediana. Il modello locale è residente prima del timer, ma cache dei prefissi e del sistema operativo non sono svuotate. La preparazione dal **KG** è ripetuta in entrambe le modalità.

CAMEL richiede 39–42 chiamate LLM e 27 tool per completamento; la baseline usa 26 tool e nessuna inferenza. Quattro dei cinque workflow CAMEL conclusi recuperano un errore del **CountermeasureAgent** con retry interno. Le RSS descrivono il processo di orchestrazione e i discendenti, escludendo il costo del server del modello e dei servizi già avviati.

I tempi maggiori di CAMEL rendono osservabile il costo del coordinamento in questo campione, ma il confronto non isola causalmente il solo LLM. Tre condizioni dell'ambiente, interruzioni e cache non controllate impediscono di interpretarli come benchmark generale. Non sono misurati consumo energetico o costo totale di memoria dell'intero testbed.

## 7.10 Plack: lettura delle fasi e recuperi

La scomposizione per fase aiuta a interpretare la differenza tra le modalità. Le mediane seguenti aggregano i tenant soltanto a scopo descrittivo: sei completamenti deterministici e cinque CAMEL. I tempi comprendono i retry interni osservati. La somma delle mediane di fase non è la mediana della durata totale.

![Figura 11. Durate individuali dei completamenti per fase, in scala logaritmica. Punti e mediane separano i due percorsi; ogni fase include attività dell'agente, strumenti e pubblicazione.](plack-fasi.png)

Tabella 40. Mediane di alcune fasi, senza attribuzione al solo backend.

| Fase | Deterministica [s], n=6 | CAMEL [s], n=5 |
| --- | --- | --- |
| Telemetria | 0,07 | 62,40 |
| Preparazione **KG** | 194,12 | 232,73 |
| Fase di ranking | 1,55 | 335,49 |
| Finalizzazione | 0,34 | 592,55 |

La fase di ranking CAMEL include la richiesta del modello, le operazioni ammesse e la pubblicazione dell'artefatto; non misura soltanto l'algoritmo argomentativo. Lo stesso vale per validazione e finalizzazione. Questi tempi non sostituiscono i timer di dominio o i benchmark isolati del motore nativo presentati nelle sezioni precedenti.

Un esempio di recupero è una risposta del **CountermeasureAgent** priva della pubblicazione richiesta. Il coordinatore rileva l'artefatto mancante, ripete il task entro il budget e sblocca i discendenti solo dopo una pubblicazione valida. È un contributo verificabile dell'orchestrazione, distinto dai retry HTTP/SDK non osservati.

## 7.11 Plack: fallimenti e limiti sperimentali

Tabella 41. Costi osservati di tutti i tentativi, inclusi i fallimenti.

| Tenant | Modalità | Tentativi | Somma workflow [s] | LLM | Tool |
| --- | --- | --- | --- | --- | --- |
| A | Deterministica | 3 | 596,60 | 0 | 78 |
| A | CAMEL | 5 | 6.384,98 | 148 | 94 |
| B | Deterministica | 3 | 609,20 | 0 | 78 |
| B | CAMEL | 5 | 7.107,91 | 160 | 102 |

Tabella 42. Cause dei cinque tentativi falliti.

| Categoria | Tentativi | Riscontro |
| --- | --- | --- |
| Spegnimento esterno | 1 | Ricevuta presente, chiusura e rilettura del workflow incomplete |
| Tool calling | 2 | **VulnerabilityAgent** descrive la pubblicazione nel testo senza invocarla |
| Ripristino dell'ambiente | 2 | CA omesse e interruzione operativa per ripararle |

CAMEL A esaurisce uno slot; B conclude il proprio al terzo tentativo dopo il ripristino. Le cause ambientali non sono attribuite al ranking o al modello. Tutti i sedici tentativi sommano 14.698,69 s monotoni, 308 richieste LLM e 352 tool. I token osservati sono almeno 3.142.809 prompt e 26.319 completion: una richiesta interrotta ha uso ignoto.

Due run B mostrano scarti tra orologio civile e monotono compatibili con sospensione, senza causa verificata. Per B CAMEL le mediane sono 5.880,71 s civili del launcher e 2.129,49 s monotoni del workflow, con estremi diversi. I fallimenti e gli errori di campionamento sono conservati; nessuna interruzione viene cancellata per migliorare le statistiche.

Undici riletture indipendenti, idempotenza e rifiuti cross-tenant confermano gli artefatti; sedici processi e dieci comunità CAMEL sono distinti. CAMEL aggiunge revisione e coordinamento osservabili senza un miglioramento decisionale dimostrato. Un caso e tre osservazioni primarie per cella consentono conclusioni descrittive, non generalizzazioni.

## 8. Conclusioni, limiti e sviluppi futuri

Il prototipo collega osservabilità, collaborazione tra agenti, conoscenza CTI, validazione semantica e ledger. Il mockup verifica contratti e scelte controllate; la configurazione completa usa servizi effettivi. Il caso semantico esplicita asserzioni e decisione condizionata; Plack dimostra due comunità con policy differenti e una scelta tra due rimedi realmente validati.

Le richieste sperimentali sono implementate con comunità separate, percorso deterministico equivalente nei servizi e fallback alla seconda candidata per il tenant che vieta l'upgrade. Undici workflow conclusi su dodici slot rispettano le policy. Registro, feedback e nuova qualificazione rendono riusabile una strategia senza trasferire l'accettazione da un contesto all'altro. La composizione distingue ammissibilità dei passi e dell'intera sequenza.

### Limiti del lavoro

Il catalogo Plack contiene due rimedi fissati dall'operatore e non dimostra generazione libera di strategie. CAMEL coordina e recupera alcuni errori, ma non migliora la qualità decisionale misurata e introduce costi e fallimenti osservabili. Le interruzioni ambientali, le cache e i timer non equivalenti limitano i confronti prestazionali. Il campione assistito e le poche repliche non sostengono generalizzazioni statistiche.

Restano parziali la copertura CTI e le spiegazioni native. I nodi runtime non sono argomenti autonomi nei grafi applicativi; **ThreatAgent** non è un ruolo autonomo. D3FEND è annotazione e ATT&CK ipotesi, non rilevazione. Il feedback non aggiorna pesi; la composizione è locale e predefinita. Separazione dei tenant e integrità del ledger non attestano riservatezza amministrativa, veridicità delle fonti o efficacia dei rimedi. Le azioni restano in dry-run.

### Sviluppi futuri

Profili con requisiti ed effetti più discriminanti, cataloghi più ampi, vincoli formalizzati e campioni revisionati da annotatori umani potranno rafforzare la valutazione. Un ambiente continuo e più repliche consentiranno di isolare meglio i costi; una composizione automatica e l'attuazione dei rimedi richiederanno prove ulteriori, separate dalla raccomandazione simulata.

## Riferimenti bibliografici

[1] G. Li, H. A. A. K. Hammoud, H. Itani, D. Khizbullin, B. Ghanem. CAMEL: Communicative Agents for “Mind” Exploration of Large Language Model Society. Advances in Neural Information Processing Systems, vol. 36. DOI: 10.52202/075280-2264.

[2] T. Mossakowski, F. Neuhaus. Modular Semantics and Characteristics for Bipolar Weighted Argumentation Graphs. arXiv:1807.06685.

[3] **OpenTelemetry**. What is **OpenTelemetry**? Documentazione ufficiale sul modello di osservabilità e sui segnali di telemetria.

[4] Open Source Security Foundation. Open Source Vulnerability format. Specifica del modello degli advisory OSV. **CycloneDX**. Specifica Software Bill of Materials.

[5] W3C. **OWL** 2 Web Ontology Language: Document Overview; Direct Semantics. Raccomandazioni del World Wide Web Consortium.

[6] M. Ruta, F. Scioscia, I. Bilenchi, F. Gramegna, G. Loseto, S. Ieva, A. Pinto. A multiplatform reasoning engine for the Semantic Web of Everything. Journal of Web Semantics. DOI: 10.1016/j.websem.2022.100709.

[7] W3C. **PROV-O**: The PROV Ontology. Raccomandazione del World Wide Web Consortium.

[8] Hyperledger Fabric. Smart Contracts and Chaincode; Fabric Gateway. Documentazione ufficiale della piattaforma.

[9] C. Fasciano, G. Loseto, A. Pinto, M. Ruta, F. Scioscia. A propagation-based ranking semantics in Explainable Bipolar Weighted Argumentation. Engineering Applications of Artificial Intelligence. DOI: 10.1016/j.engappai.2024.109767.

[10] Model Context Protocol. Architecture. Specifica del protocollo client-server e delle interfacce di integrazione.

[11] Pydantic. Models. Documentazione tecnica dei contratti di validazione e serializzazione.

[12] Ollama. **OpenAI** compatibility; Qwen model library. Documentazione tecnica dell’inferenza locale.

[13] MITRE. D3FEND, ontologia 1.6.0: Software Update e Application Configuration Hardening. ATT&CK Enterprise, Web Cookies: classificazione difensiva e ipotesi contestuali distinte dalle osservazioni.

[14] CPAN Security Group. Advisory `CVE-2025-40923` su Plack::Middleware::Session; documentazione upstream del generatore di sessione e della configurazione alternativa.

### Materiali di progetto e attribuzioni

Il progetto riutilizza la pipeline CTI agentica e i servizi semantici con ledger distribuito messi a disposizione come basi sperimentali. I contributi di integrazione sono distinti nella Tabella 1. I dati sperimentali derivano dalle campagne controllate del prototipo e sono conservati con protocolli e verifiche di integrità. Le affermazioni sui singoli componenti sono limitate alle funzionalità effettivamente esaminate e collaudate.
