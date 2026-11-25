# Resoconto operativo

## Report accademico aggiornato con il dimostratore Plack

Integrata la nuova implementazione nel report, entro il massimo di quaranta
pagine richiesto dall'utente. Conservati i capitoli architetturali e le
precedenti valutazioni; introdotto un capitolo dedicato a fonti, profili,
comunità distinte, baseline, registro, feedback, composizione e dashboard.
La valutazione aggiunge quattro sezioni con esiti, risorse, fasi, recuperi
e fallimenti. Introduzione, sommario e conclusioni raccordano l'intero lavoro.

Le tre richieste sperimentali del docente sono collegate a realizzazioni
e verifiche concrete. Il caso distingue dodici slot osservati, undici
workflow conclusi e sedici tentativi, senza nascondere lo slot esaurito.
Grafici e tabelle derivano dai dati congelati; sono dichiarati limiti dei
timer, cause ambientali, costi osservati, riuso senza apprendimento e
composizione locale. Nessuna nuova inferenza o chiamata ai backend.

PDF e Word conservano PT Sans, gerarchia tipografica, didascalie e
numerazione coerenti. Il PDF conta quaranta pagine, undici figure e
quarantadue tabelle numerate; il Word mantiene contenuti e font incorporati.
Nella narrativa non compaiono date operative precise, comandi o nomi di
file; identificatori scientifici necessari restano presenti. La versione
precedente è conservata integralmente e i documenti manuali rimangono intatti.

[Report aggiornato e verifiche](docs/materiali/report-finale/README.md).

## Plack: repliche e sintesi sperimentale concluse — 24 novembre 2026

Concluso il punto 8 e tutti gli otto punti della
[roadmap concordata](docs/roadmap-plack-attuale.md), nel perimetro dichiarato.
Dodici slot osservati, undici workflow conclusi, uno slot esaurito e sedici
tentativi conservati. L'utente ha scelto di mantenere il codice fissato e
includere i fallimenti; il limite rimane tre tentativi, senza sostituzioni
selettive o modifiche a launcher, prompt, profili, modello, catalogo e snapshot.
Il protocollo originario e la politica di continuazione conservano digest
distinti. La chiusura della raccolta non equivale a dodici successi.

Baseline: sei slot conclusi al primo tentativo, 26 tool e zero richieste LLM.
CAMEL: quattro slot conclusi al primo tentativo e cinque entro il budget,
27 tool e 39–42 richieste LLM per completamento. Quattro dei cinque successi
CAMEL recuperano un errore del CountermeasureAgent con retry interno.
Tutte le undici scelte concluse rispettano le policy: A upgrade, B rifiuto
dell'upgrade e generatore sicuro. I due score nativi rimangono in pareggio;
l'ordine stabile per ID presenta prima l'upgrade, senza manipolazioni.

Mediane del workflow monotono, condizionate al completamento: A
deterministico 198,07 s (n=3), A CAMEL 1.964,12 s (n=2), B deterministico
202,82 s (n=3), B CAMEL 2.129,49 s (n=3). Tutti i sedici tentativi sommano
14.698,69 s monotoni, 308 chiamate LLM e 352 tool. I token osservati sono
almeno 3.142.809 prompt e 26.319 completion; una richiesta interrotta ha
uso ignoto. Le altre dodici risposte di quel tentativo rimangono conteggiate.

Lo slot CAMEL A r2 esaurisce il budget dopo spegnimento Docker e due errori
di pubblicazione CTI senza vera chiamata al tool. La ricevuta nativa al
blocco 73 del primo tentativo è riletta e confermata, ma il workflow resta
fallito. Due ulteriori tentativi B r2 falliscono per CA omesse nel ripristino
e interruzione operativa per ripararle; il terzo conclude. Cause ambientali
e limiti dell'orchestrazione restano distinti. Tre condizioni Docker
(32, 18 e 20 attivi) e due scarti tra orologio civile e monotono,
compatibili con sospensione ma senza verifica indipendente della causa,
limitano il confronto dei tempi. Nessuna generalizzazione statistica.

Verificati sorgenti identici, sedici processi distinti, dieci comunità CAMEL,
separazione di agenti/memorie/artefatti, equivalenza di grafi/score/validazioni
e scelte per tenant, undici riletture indipendenti e idempotenza, rifiuti
cross-tenant in entrambe le direzioni. Feedback 1.0.1 riletto separatamente
al commit originale 42, con contenuto invariato; nessun nuovo ciclo o
apprendimento. Azioni sempre in dry-run e Fabric accessibile tramite tool MCP.

Quattro peer Costa concordi all'altezza 92; venti container attivi sui
cinquantasette conservati. Rete storica spenta, ultima altezza verificata
203. Immagini, mount, reti, libreria, ontologia e tre gateway fonte verificati.
Tre campi DNS vuoti di docker inspect passano da null a [], senza valori
aggiunti; confronto esatto allo snapshot del ripristino. Grafana verifica
18 pannelli, sei target, sedici tentativi e scope separato dagli import.

970 test Python passati dopo le misure, inclusi dieci per l'analisi e quattro
per la continuazione. La prima suite finale nel sandbox è interrotta per
PermissionError sui socket locali; log conservato e suite completa passata
con accesso ai server di test. Nessuna suite dei servizi nei repository
originali. Artefatti storici e file protetti sono confrontati con i digest
prima del task; servizi su costa-thesis, framework full e HEAD invariati.

[Sintesi sperimentale](docs/tecnica/plack-sintesi-sperimentale.md),
[PDF di tre pagine in PT Sans](evaluation/plack-comparison/results-20261124/figures/sintesi-sperimentale.pdf),
[dati e ricalcolo offline](evaluation/plack-comparison/results-20261124/README.md).
Prove integrali in `output/plack-replications-20261124/` con manifest finale.
CAMEL dimostra revisione e coordinamento sul catalogo fissato, senza un
miglioramento decisionale dimostrato rispetto alla baseline. Restano attività
di consegna e redazione della tesi; eventuali correzioni del tool calling o
nuove campagne sono lavoro successivo e non riscrivono questi risultati.

## Plack: dipendenza CA ripristinata — 24 novembre 2026

Il ripristino iniziale a 18 container aveva omesso le due CA dei tenant,
necessarie all’enrollment di ogni nuova sessione del bridge MCP. Dopo
un errore HTTP al primo ranking B r2, il tentativo successivo è stato
interrotto e conservato; il controller è rimasto fermo durante la correzione.
Riavviate soltanto le due CA Costa esistenti e verificate due riletture
MCP autenticate dei record originali A/B prima della continuazione.
Ora sono attivi 20 container; rete storica, CA dell’orderer, CLI e
versioni precedenti restano spenti. Codice misurato e input sono invariati.

L’omissione dell’operatore e l’interruzione per il ripristino restano
classificate come cause ambientali, distinte dai fallimenti di tool calling.
Il budget di tre tentativi per slot non è esteso. Le tre condizioni
dell’ambiente, la pausa e i dati non osservati sono documentati nella
[guida delle repliche](docs/integrazioni/plack-repliche-comparative.md).
La raccolta dei dodici slot prosegue secondo la scelta dell’utente.

## Plack: continuazione sul codice fissato — 24 novembre 2026

L’utente ha scelto di mantenere il codice fissato e completare l’osservazione
di tutti i dodici slot, includendo gli esiti falliti. La raccolta prosegue
con lo stesso limite di tre tentativi: uno slot esaurito resta fallito e
si passa al successivo, senza un quarto tentativo dello slot 6. Controller
originale, launcher, prompt, profili, modello, catalogo e snapshot non sono
modificati. `continuation-policy.json` e il digest del controller esterno
fissano la variazione della sola regola di arresto globale prima della ripresa.
I quattro test della continuazione sono passati prima dei nuovi run.

La sintesi userà dodici osservazioni primarie e statistiche separate per
completamenti e costi di tutti i tentativi, con n effettivo. Un fallimento
rimane un risultato; non viene sostituito selettivamente fino a ottenere
successo. La [guida](docs/integrazioni/plack-repliche-comparative.md) documenta
la decisione e le due condizioni dell’ambiente Docker. Raccolta in corso:
lo stato numerico della sezione precedente alla decisione resta storico.

## Plack: ripresa Docker e raccolta parziale — 24 novembre 2026

Avviata la raccolta comparativa del punto 8, con protocollo e sorgenti
congelati in `output/plack-replications-20261124/`. Cinque repliche concluse:
A deterministico r1; B CAMEL r1; A CAMEL r1; B deterministico r1 e r2.
Sono preservati tre tentativi falliti dello slot CAMEL A r2. Il primo
ha incontrato lo spegnimento di Docker richiesto dall’utente per ridurre
il consumo del computer: ricevuta di pubblicazione al blocco 73 presente,
rilettura e chiusura del workflow non concluse. Il successivo preflight
ha fermato il runner senza avviare un altro processo misurato.

Su richiesta di ripresa sono stati riavviati soltanto 18 container
esistenti: orderer e quattro peer Costa, otto chaincode, due SaaS correnti
e tre servizi di monitoraggio. Rete storica, CA, CLI e versioni precedenti
restano spente; inventario di 57 container preservato. I peer Costa erano
concordi all’altezza 74 e i sei target di monitoraggio erano attivi.
Codice, profili, catalogo, modello e cinque prove concluse sono verificati.
I due repository dei servizi rimangono su `costa-thesis`; framework su `full`.
Nessuna immagine, volume o sorgente applicativo è stato sostituito.

I tentativi 2 e 3, a Docker disponibile, sono falliti dopo i retry interni:
VulnerabilityAgent ha descritto la pubblicazione nel testo della risposta,
senza emettere la chiamata al tool necessaria. Il controllo del contratto
ha bloccato le fasi dipendenti. Le tracce SDK distinguono `finish_reason=stop`
e assenza di `tool_calls` dalla vera invocazione. Si tratta di un limite
osservato dell’orchestrazione, separato dallo spegnimento esterno.
Il runner si è fermato al limite di tre tentativi stabilito dal protocollo;
le dodici repliche e la sintesi finale non sono ancora concluse.

Sono preparati analizzatore, verifiche delle ricevute, confezionamento,
ricalcolo offline e grafici/PDF in PT Sans in `evaluation/plack-comparison/`.
Nove test dell’analisi passati, a raccolta ferma e senza sovrapposizione alle
misure; la suite precedente alla raccolta contava 956 test passati.
Nessuna suite dei servizi è stata eseguita nei repository originali.

La [guida del protocollo](docs/integrazioni/plack-repliche-comparative.md)
e `restart-20261124/continuation-addendum.json` documentano le due condizioni
dell’ambiente, da 32 a 18 container attivi. Le durate non vanno presentate
come benchmark ininterrotto in condizioni identiche. La rete storica rimane
spenta: ultimo livello verificato 203, senza nuova lettura del ledger.
È richiesta una scelta sul seguito: osservare tutti i dodici slot includendo
gli esiti falliti, oppure correggere il tool calling e avviare una nuova
campagna fissata prima delle misure. Nessun tentativo oltre il budget è
stato avviato e nessuna modifica è stata introdotta nel codice congelato.

## Plack: metriche e dashboard concluse — 23 novembre 2026

Concluso il punto 7 della [roadmap](docs/roadmap-plack-attuale.md).
I launcher CAMEL e deterministico registrano tempi monotoni di run e fasi,
tool, richieste logiche LLM e token del provider, errori, tentativi e recuperi
del coordinatore, RSS campionata del launcher e figli, finestre metriche dei
quattro peer Fabric. Eventi JSONL e riepiloghi JSON/Prometheus correlano
run_id, tenant, modalità e ambito. Retry interni SDK/HTTP non osservati
restano null; RSS esclude Ollama già avviato e servizi esterni.

Nuova raccolta su B, distinta dalle repliche comparative:
deterministico run-bd129457f6e640698592161982dae7d5, 197,018 secondi,
26 tool, zero LLM, finalizzazione al blocco 52;
CAMEL run-6a88063659cf4ea7ad37272cfa0586df, 1.950,710 secondi,
27 tool, 41 LLM, finalizzazione al blocco 55. Entrambi completano otto nodi
e nove durate con il preflight. Stessi profili/catalogo/grafi, score,
validazioni e selezione del generatore sicuro. Nuove acquisizioni delle
osservazioni SDK registrate e preparazione dal KG; nessuna mitigazione.
Il CountermeasureAgent conclude il primo tentativo senza pubblicare
l'artefatto richiesto; il coordinatore recupera al secondo tentativo:
un errore di fase, un retry e un
recupero effettivamente osservati. Conteggi LLM e token coincidono con i file
SDK: 457.766 token prompt e 2.757 completamento per CAMEL.

Primo tentativo deterministico B fallito conservato:
run-c5948b0bc1a84f5e82c467ba1b6efacc. StoreGraph valido al blocco 49;
RankGraph incontra Org1 prima della propagazione del blocco e riceve risposte
di endorsement discordanti. Diagnosi con log dei peer, nessun retry nascosto
aggiunto e nessuna modifica al backend. Sei timeout ReadTimeout intermedi
nel campionamento Fabric CAMEL restano nei dati; estremi completi su tutti
i peer e delta di tre blocchi. Nessun valore mancante sostituito con zero.
Il primo controllo locale troppo restrittivo sui timeout è conservato;
la verifica finale controlla errori registrati ed estremi delle finestre.
Il collaudo CAMEL è in parte concorrente alla suite: questi tempi verificano
la raccolta, non costituiscono un confronto prestazionale controllato.

Exporter Node in sola lettura, Prometheus 3.16.0 e Grafana 13.3.1 aggiunti con
immagini per ID immutabile e progetto Compose separato. Dashboard locale
http://127.0.0.1:33000/d/plack-runs-v1: 18 pannelli, filtri tenant/modalità/run/
ambito, sei target attivi e query datasource effettiva verificati, anche nel
browser. Valori dei run pubblicati a esecuzione conclusa; metriche Fabric
correnti condivise distinte dalle finestre per run. La stessa transazione
non va sommata sui quattro peer. Provisioning corretto da .json a .yaml,
con contenuto JSON, riavviando solo la nuova Grafana; tentativo iniziale
conservato. Credenziale amministrativa locale esclusa dalle copie di evidenza.

Quattro import storici A/B CAMEL/deterministici in sola lettura, senza
retrodatare durate di fase o memoria non raccolte. Bundle di sette record
con digest delle fonti, JSON e cinque CSV; ambiti historical_integration e
metrics_smoke separati dalle future comparative_replication. Riletture MCP
indipendenti, idempotenza e rifiuti cross-tenant passati per entrambi i run.

947 test Python passati, inclusi 18 per le metriche; ultimo riordino dei
pannelli ricontrollato, Ruff e nuove righe verificati. Nessuna suite dei
servizi eseguita nei repository con dati locali. Tutti i 54 container
originali invariati per avvii, immagini, mount e reti; tre nuovi servizi con
volumi propri, totale 57 e 32 attivi. Quattro peer Costa ad altezza 56,
rete storica invariata a 203, tre gateway fonte invariati, libreria e
ontologia native invariate. Servizi sempre costa-thesis, framework full,
HEAD invariati e nessun commit/push. Tutti i 31.249 artefatti storici e i 143
file protetti censiti conservano i digest, sulla base accettata degli audit
precedenti; nessuna nuova eccezione di conservazione.

Prove in output/plack-metrics-20261123/, registro e configurazioni operative
di monitoraggio in output/plack-monitoring-services-20261123/.
Deployment applicativo sempre output/plack-feedback-20261123/services/.
[Guida delle metriche](docs/integrazioni/plack-metriche-dashboard.md).
Prossimo task: punto 8, 12 repliche comparative e sintesi, con protocollo
comune fissato, tutti i tentativi dichiarati e feedback separato.
Stima orientativa residua 0,5–1 giornata, salvo interventi sul testbed da
valutare prima della raccolta alla luce del ritardo di propagazione osservato.


## Plack: composizione predefinita conclusa — 23 novembre 2026

Concluso il punto 6 della [roadmap](docs/roadmap-plack-attuale.md).
Piano versionato PLACK_SECURE_SID_THEN_UPGRADE:1.0.0: configurare il
SID sicuro sulla 0.34, poi aggiornare a 0.36 conservando l'override.
Stati richiesti, effetti previsti e dipendenza fra i due passi espliciti;
ordine inverso, rimozione dell'override o altri passi non sono ammessi dal
contratto. Gli effetti ipotetici non assegnano capacità o permessi e non
modificano le osservazioni.

Due nuovi percorsi nativi completi sui profili comuni e sul catalogo fissato:
A run-45e4b01f675f410c9f47ea15919e6006, finalizzazione al blocco 45;
B run-e5061909c88a4a25bc686c9ea6b0138f, finalizzazione al blocco 48.
Ogni run completa otto nodi con 26 chiamate comprese otto letture di contesto,
zero richieste LLM. Acquisizioni dagli eventi SDK registrati e preparazione
dal KG ripetute; grafi, ranking, validazioni e scelte dei singoli rimedi
coerenti con i riferimenti CAMEL. Prove separate dalle repliche comparative.

NativeCompositionSession rilegge la finalizzazione via MCP e richiede record
e ricevuta identici prima di pubblicare la valutazione locale. Le valutazioni
native dei componenti rimangono quelle del contesto originale; il valutatore
del framework aggiunge i controlli sull'ordine e sulle transizioni ammesse.
I digest del bundle/preflight sono verificati: stesso modulo applicativo e
runtime, override osservato sulla 0.34 e sulla 0.36 nello stesso prefisso di
installazione, callback e sei richieste/cookie per fase. È riuso dichiarato
del preflight locale, senza continuità delle sessioni attraverso il riavvio
verificata e senza attivazione di mitigazioni sui servizi correnti.

A accetta entrambi i passi della sequenza. B accetta il primo, ma l'upgrade
rimane vietato con upgrade_permitted mancante: intera sequenza rifiutata,
prefisso ammissibile di un passo. Senza evidenze sufficienti sulla
configurazione iniziale la valutazione richiede revisione e blocca il passo
dipendente. La raccomandazione individuale resta upgrade per A e generatore
sicuro per B; il piano non modifica gli score né sostituisce queste scelte.

La composizione è un artefatto locale con input immutabili e PROV-O collegata
alla finalizzazione Fabric dei componenti. Non è pubblicata una nuova
strategia o decisione composta sul ledger: composition_ledger_publication
not_performed, action_execution not_performed. Ripetizione indipendente con
nuove sessioni MCP: stessi byte di valutazione, ricevute e provenance.
Il DAG comparativo resta invariato; nessun nuovo collaudo CAMEL della
composizione dichiarato e nessun planner generale introdotto.

929 test Python passati, inclusi 33 nuovi; Ruff e controlli sulle nuove righe
passati. I primi tentativi di test rimangono nei log: fixture A incompleta e
avvio pytest senza import dalla radice, corretti prima della suite completa
con python -m pytest. Nessun sorgente SaaS/bridge/Go modificato e nessuna
loro suite eseguita nei repository con dati locali. Servizi sempre
costa-thesis e framework full; HEAD invariati, nessun commit/push.

Tutti i 54 container invariati, 29 attivi, stessi avvii/immagini/mount/reti;
quattro peer Costa concordi ad altezza 49 e rete storica a 203. Gateway,
libreria nativa e ontologia invariati. Tutti i 28.955 artefatti storici
censiti, compresi workload e preflight di upgrade, e i 143 file protetti
conservano i digest. Nessuna nuova eccezione di conservazione.

Prove in output/plack-composition-20261123/ e
[guida della composizione](docs/integrazioni/plack-composizione.md).
Deployment corrente ancora in output/plack-feedback-20261123/services/.
Prossimo task: punto 7, raccordo delle metriche e della dashboard, seguito
dalle 12 repliche comparative e dalla sintesi dei risultati. Stima residua
orientativa 1–2 giornate di lavoro effettivo.



## Plack: feedback sul riuso e versione derivata conclusi — 23 novembre 2026

Concluso il punto 5 della [roadmap](docs/roadmap-plack-attuale.md).
Quattro nuovi tool MCP: record_strategy_feedback, get_strategy_feedback,
search_strategy_feedback e publish_derived_strategy_version. Feedback
immutabile derivato dagli esiti nativi della finalizzazione del consumatore,
con autore autenticato e riferimento alla versione originale; nessun esito
arbitrario inserito dal chiamante e nessuna mitigazione applicata.

B registra due feedback sulle versioni 1.0.0 di A: generatore sicuro accettato
al blocco 37 e upgrade rifiutato al blocco 38. A li recupera via MCP.
Nuovo run di B run-18b5f914c9624ba6bd366fb77b7f422e: fonti riacquisite,
preparazione dal KG, ranking, validazioni, selezione e finalizzazione ripetuti;
otto nodi completati, 26 chiamate comprese otto letture di contesto,
zero richieste LLM. Policy, capacità, punteggi ed esiti conservati:
upgrade rifiutato, S_PLACK_SECURE_SID selezionato. Finalizzazione al blocco 41.
Feedback e versioni originali sono legati a candidate, documento e PROV-O,
verificati da SaaS, chaincode e client.

B pubblica S_PLACK_SECURE_SID:1.0.1 al blocco 42, qualificazione
selected-validated, derivata dalla 1.0.0 di A. È una riqualificazione del
consumatore: contenuto del template invariato, nuova finalizzazione e
lineage esplicita; nessun apprendimento dei pesi o prova di efficacia.
Le versioni originali restano immutabili. Rifiuti attesi per autore diverso,
finalizzazione precedente, versione non consumata e candidata non accettata.
La pubblicazione ordinaria non può omettere la derivazione per un run con
feedback. Prova separata dalle 12 repliche comparative ancora da raccogliere.

Riletture a freddo da entrambi i tenant, ricevute e idempotenza verificate;
finalizzazione precedente di A ancora leggibile e rifiuto cross-tenant
confermato. Il primo tentativo diagnostico è conservato: il rifiuto della
candidata non accettata restituiva un errore generico; controllo SaaS
corretto e collaudato via MCP. Le due istanze SaaS intermedie del solo task 5
sono ricreate da Compose mantenendo i volumi; l'audit registra l'esito reale.
Tutti i 48 container presenti prima del task restano conservati: 42 invariati,
sei vecchi endpoint spenti, sei endpoint nuovi; totale 54. Quattro peer Costa
concordi ad altezza 43, rete storica a 203; libreria, ontologie e gateway
invariati. Servizi costa-thesis, framework full, HEAD invariati e nessun push.

896 test Python, 234 SaaS in copia isolata, 55 bridge e 27 test Go principali
(57 con i sottotest); build TypeScript, Ruff e nuove righe verificati.
Tutti i 6.354 artefatti storici e i 143 file protetti censiti all'avvio
conservano i digest: nessuna nuova eccezione di conservazione. La base del
confronto include lo stato accettato dopo le anomalie documentate del task 4.
Prove in output/plack-feedback-20261123/ e
[guida del feedback](docs/integrazioni/plack-feedback-riuso.md).
Deployment corrente in services/compose.{saas,ranking}.json dentro tale
cartella; profili in cycle-r1/profiles/.

Prossimo task: punto 6, composizione predefinita di due azioni, con ordine,
prerequisiti, effetti e compatibilità verificati per ciascun tenant.
Restano poi metriche e repliche; stima orientativa residua 1,5–3 giornate
di lavoro effettivo.


## Plack: registro condiviso e tool MCP conclusi — 23 novembre 2026

Concluso il punto 4 della [roadmap](docs/roadmap-plack-attuale.md).
Nuovi tool publish_strategy_version, search_strategy_versions e
get_strategy_version nel percorso MCP → SaaS → argumentation Fabric.
Versioni immutabili con proprietario derivato dall'identità Fabric,
visibilità consortile, digest e finalizzazione sorgente. Ammissione distinta
fra selected-validated e validated-alternative; nessuna contromisura applicata.

A pubblica upgrade 1.0.0 al blocco 32 e generatore sicuro 1.0.0 al blocco 33,
entrambe dalla propria finalizzazione della baseline. B le cerca in due
pagine, le recupera con i byte/digest originali e materializza requisiti propri
del template conservando policy e capacità del tenant. Nuovo run deterministico
run-a0be4244f5644b089f7685b08c8f9903: otto nodi completati, 26 chiamate comprese
otto letture di contesto, zero richieste LLM. Nuovi ranking e validazioni:
upgrade rifiutato, S_PLACK_SECURE_SID selezionato; finalizzazione al blocco 36.
Riferimenti alle versioni in candidate, documento finale e PROV-O, verificati
da SaaS, chaincode e client. Supportata anche la pubblicazione delle candidate
con revisione CAMEL; il collaudo del registro è deterministico e separato dalle
12 repliche comparative.

Riletture indipendenti prima/dopo il riavvio dei due SaaS: ricevute invariate,
idempotenza, conflitto di versione con diversa origine e rifiuti attesi.
Quarantadue container precedenti conservati (36 invariati e sei vecchi endpoint
spenti), sei nuovi endpoint attivi: totale 48. Peer Costa ad altezza 37,
rete storica invariata a 203; libreria nativa, ontologia e tre gateway invariati.
Servizi sempre costa-thesis, framework full; nessun commit/push.

874 test Python, 218 SaaS nella copia isolata, 47 bridge MCP e 22 test Go
principali (52 con i sottotest); Ruff e nuove righe verificati. Whitespace
preesistente del bridge conservato. Prove in
output/plack-registry-20261122/ e [guida del registro](docs/integrazioni/plack-registro-strategie.md).
I primi tentativi diagnostici restano archiviati.

Due anomalie registrate nell'audit: l'invocazione di un vecchio script con
--help ha rigenerato uno snapshot Docker della baseline (solo ordine dei
mount diverso, stato semanticamente identico); le prime suite SaaS nel
repository esterno hanno rigenerato benchmark locale e dati delle decisioni.
Quindici file storici sono ripristinati da copie con digest identico; il vecchio
benchmark locale non ha una copia recuperabile. Restano invariati 141 dei 142
file protetti e 5.721 dei 5.722 artefatti storici verificati; relazioni e
DOCX/PDF preservati. Test SaaS successivi sempre in copia isolata.

Prossimo task: punto 5, feedback riferito alla versione originale,
rivalutazione completa e nuova versione/adattamento tracciato. Stima residua
orientativa: 2–4 giornate di lavoro effettivo.


## Plack: baseline deterministica conclusa — 22 novembre 2026

Concluso il punto 3 della [roadmap](docs/roadmap-plack-attuale.md), completando
la prima milestone funzionale: stesso caso su due tenant, CAMEL e percorso
deterministico sui backend reali. La raccolta delle 12 repliche resta separata.

Nuova modalità run_real con inference_mode=deterministic: controllore fisso,
stessi otto nodi del DAG e sessioni native, modello/factory LLM vietati.
Nuove acquisizioni OTel/SBOM via HTTP e CTI via MCP; catalogo preservato senza
revisioni generative, origine tool_findings_with_operator_case_catalog.
Il generatore rigenera dal KG completo; MCP → SaaS → Fabric per ranking,
validazione e finalizzazione. Nessuna mitigazione applicata o memoria
conversazionale creata. Ogni tenant esegue 26 chiamate ai tool, con otto letture
di contesto e audit del controllore, senza inferenza.

A seleziona S_PLACK_UPGRADE e finalizza al blocco 28; B rifiuta l'upgrade e
seleziona S_PLACK_SECURE_SID, finalizzato al blocco 31. Confronto tipizzato
con i run CAMEL congelati: stessi profili, fatti osservati, catalogo, KG,
generatore, ontologia ALN, grafi/richieste native, score, annotazioni,
validazioni e scelte. Nuovi ID di run, decisione e finalizzazione; metadati di
acquisizione e digest specifici della modalità conservati. Riletture MCP
indipendenti, idempotenza e rifiuto cross-tenant ACCESS_DENIED verificati.
Il confronto collauda gli esiti; non costituisce un benchmark prestazionale.

Quattro peer Costa concordi ad altezza 32; rete storica invariata ad altezza
203, 42 container e tre gateway originari preservati.

855 test Python passati, inclusi 12 nuovi test della baseline; Ruff riuscito.
I primi avvii mirati con errori di import/fixture restano conservati come
diagnostica. Repository esterni sempre costa-thesis e invariati, framework
full; nessun commit/push. Prove in output/plack-baseline-20261122/ e
[guida di riproduzione](docs/integrazioni/plack-baseline-deterministica.md).

Prossimo task: punto 4, registro minimo di strategie condivise e tool MCP
per pubblicazione qualificata di A, recupero e rivalidazione da parte di B.
Stima residua orientativa dopo il punto 3: 3–6 giornate di lavoro effettivo.

## Plack: due comunità CAMEL concluse — 22 novembre 2026

Concluso il punto 2 della [roadmap aggiornata](docs/roadmap-plack-attuale.md).
Eseguiti due processi reali CAMEL/Ollama, con identità Org1MSP/Org2MSP,
run ID, sessioni, memorie, artefatti e provenance separati. Stessi fatti
osservati, catalogo e snapshot Plack v2; policy dei tenant preservate.
Gli agenti acquisiscono OTel/SBOM via HTTP e CTI via MCP, poi usano i tool
di dominio MCP → SaaS → Fabric per il percorso nativo. Nessuna mitigazione
applicata; entrambi i run sono dry_run_completed con otto nodi completati.

A sceglie S_PLACK_UPGRADE e finalizza al blocco 22. B rifiuta l'upgrade
(azione proibita e upgrade_permitted mancante), accetta S_PLACK_SECURE_SID
e finalizza al blocco 25. Rimane il pareggio del ranking nativo:
0.9803590774536133; il fallback deriva dalla validazione, senza nuovi pesi.
Riletture indipendenti via MCP confermano decisioni, provenance, finalizzazioni,
idempotenza e rifiuto cross-tenant ACCESS_DENIED. Quattro peer concordi ad
altezza 26, rete storica invariata ad altezza 203, 42 container e tre gateway
originari invariati.

Nuovo catalogo CAMEL opzionale: il modello pubblica revisioni delle due
candidate fissate, senza alterare azioni, prerequisiti o introdurre score.
Origine canonica distinta: camel_tool_findings_with_case_catalog. Audit e
log SDK verificano 85 richieste con risposta, 56 tool call e 19 consegne di
contesto con digest corrispondente. Memorie distinte anche nei cloni;
i coordinatori interni ricreati dall'SDK sono riconosciuti separatamente.

Conservato il tentativo diagnostico tenant-a-r1, fallito dopo una pubblicazione
emessa come testo e il successivo rifiuto per budget, senza finalizzazione.
I due run conclusi usano lo stesso modello Qwen3 4B fissato, temperatura 0,
contesto 32768, risposta massima 4096 e scelta esplicita dell'unico tool
autorizzato quando la fase ne espone uno. Nessun testo reinterpretato come
chiamata. Le fonti sono riacquisizioni degli eventi registrati, senza nuove
osservazioni applicative. L'assurance chaincode mantiene i limiti precedenti.

Test: 843 Python passati e controlli Ruff riusciti. Nessuna modifica ai
repository esterni, entrambi costa-thesis; framework full. Nessun commit/push.
Prove in output/plack-camel-20261121/; [guida e riproduzione](docs/integrazioni/plack-comunita-camel.md).
Prossimo task: punto 3, baseline deterministica sugli stessi backend reali.
Stima residua orientativa dopo il punto 2: 4–7 giornate di lavoro effettivo.

## Plack: primo percorso nativo concluso — 21 novembre 2026

Concluso il punto 1 della [roadmap aggiornata](docs/roadmap-plack-attuale.md).
Pubblicate/rilette tramite MCP le tre ontologie, verificati i byte effettivi
nei quattro ranking CCaaS e attivato lo snapshot Plack v2 nei due SaaS,
con registro persistente. Rigenerata la proiezione dal KG originale per A/B;
entrambi i digest coincidono con il bundle tassonomico precedente.

Ranking nativo in pareggio (0.9803590774536133 per entrambe le candidate),
ordinato stabilmente per ID: upgrade prima del workaround. A accetta entrambi
e sceglie l’upgrade. B rifiuta l’upgrade e seleziona il generatore sicuro:
fallback verificato in presenza di pareggio, senza cambiare pesi o topologia.
Finalizzazioni ai blocchi 14 e 17 con commit valido, provenance completa e
rilettura indipendente. Riavvio dei SaaS e ripetizioni idempotenti mantengono
record e commit originali; rifiuti cross-tenant e input alterati verificati.

Raccordi aggiunti: tre tool di dominio per la conoscenza, registrazione
snapshot limitata ai file/digest configurati e persistente, mount della vera
ontologia Plack, compatibilità delle annotazioni nella finalizzazione SaaS/Go.
Il primo tentativo A rifiutato e la ripresa esplicita restano archiviati.
Catalogo operatore senza score inventati; nessuna inferenza CAMEL o mitigazione
eseguita. Assurance chaincode ancora UNVERIFIABLE, con audit immagini/binari
separato e limiti espliciti.

Configurazioni correnti: `output/plack-native-20261121/services/`;
bundle immutato: `output/plack-taxonomy-20261121/bundle-r1/`.
Test: 830 Python, 200 SaaS, 40 bridge, 18 Go. Rete storica invariata ad altezza
203, quattro peer Costa concordi ad altezza 18, 32 container protetti invariati.
Repository esterni sempre costa-thesis, framework full; nessun commit o push.
[Dettagli, prove e riproduzione](docs/integrazioni/plack-primo-percorso-nativo.md).

Il prossimo task è il punto 2, collegare due comunità CAMEL al caso fissato.
Seguono baseline deterministica, registro condiviso, feedback, composizione,
metriche e repliche. Stima residua indicativa: 5–8 giornate di lavoro effettivo.

## Plack: D3FEND raccordato e ipotesi ATT&CK tracciata — 21 novembre 2026

Completato il raccordo tassonomico prima del primo ranking reale Plack.
Acquisita la distribuzione ufficiale D3FEND 1.6.0, con digest e verifica RDF
delle identità. Otto profili incorporati nel SaaS sono allineati ai nomi/ID
ufficiali; corrette anche le associazioni ConfigurationHardening/D3-CH e
CredentialHardening/D3-CRH. Le estensioni locali non ricevono più ID MITRE
inventati. Il vecchio vocabolario minimale resta conservato come artefatto
storico e non viene caricato automaticamente dal classificatore aggiornato.

Il catalogo Plack usa Software Update/D3-SU per l'upgrade e Application
Configuration Hardening/D3-ACH per l'override sid_generator. Mapping espliciti
dell'operatore, motivati dall'advisory e dalle definizioni MITRE. Aggiunta una
sola ipotesi contestuale ATT&CK T1606.001/Web Cookies, tecnica 1.1 nel catalogo
Enterprise 20: possibile costruzione di un cookie con identificativo indovinato.
Non è un mapping CVE ufficiale né un attacco osservato. observed=false è
obbligatorio; nessuna predizione, falsificazione o intrusione è stata eseguita.
Gli eventi OTel restano osservazioni delle richieste lecite già acquisite.

Nuovo contratto taxonomy-annotations-v1, con fonte, versione, digest, metodo
e motivazione. CandidateBinding trasferisce le annotazioni al payload canonico;
il generatore originale riceve soltanto il contratto topologico precedente.
Il nuovo schema MCP è opt-in, senza modificare la discovery v1/v2 predefinita
o la policy operativa v2. Il SaaS valida e conserva i metadati nelle decisioni
persistite e nella provenance come input submitted-operator-reviewed. Il client
verifica restituzione e riletture. Non vengono aggiunti pesi, archi o assiomi
D3FEND al reasoner ALN. Le policy A/B conservano i permessi precedenti.

Nuovo bundle output/plack-taxonomy-20261121/bundle-r1/, contratto
plack-context-bindings-v3. canonical-bindings.json è il raccordo aggiornato
per la preparazione; bindings.json conserva gli IRI operativi originali.
Le ontologie, le fonti osservate e le policy sono preservate. Nuovo snapshot
urn:costa:plack:snapshot:v2:0202bc974230e8a5, con digest del materiale esteso.
Non è ancora registrato nei SaaS: i due nodi mantengono lo snapshot bootstrap
seed, che non è presentato come conoscenza reale Plack.

Costruita e verificata costa-fablo-rest:plack-taxonomy-20261121, ID immutabile
sha256:12c00f711027f7192b2449e7183c7f60b0e173eeeadad4a0319bd7fbb182cbaa.
Aggiornati esclusivamente i due SaaS Plack su 8801/8802, con gli stessi volumi,
MSP, rete e chiavi ontologiche. Nuovi profili in
output/plack-taxonomy-20261121/services/ con taxonomy_schema_version=1 e bridge
aggiornato. Enrollment/discovery riusciti; mapping incoerente respinto con
INVALID_REQUEST tramite MCP. Altri 36 container invariati. Nessun ranking
valido, caricamento ontologico, mitigazione o inferenza LLM eseguiti qui.

Passati 819 test Python (due warning RDFLib preesistenti), 190 test SaaS e 40
test bridge, build TypeScript e controlli statici. Collaudo completo di
trasporto framework → MCP → HTTP SaaS su entrambe le identità: annotazioni e
provenance preservate, topologia e score identici con/senza annotazioni.
Fabric e autenticazione sono simulati in questa specifica prova di trasporto;
non sono risultati di ranking nativo. Le prime esecuzioni della suite sono
conservate come diagnostica: limite loopback del sandbox e regressione dei
campi opzionali dei binding, entrambi risolti prima dell'esito finale.
Repository esterni sempre costa-thesis, framework full; nessun commit o push.

**Prossimo task:** distribuire e rileggere le ontologie tramite tool, registrare
e verificare lo snapshot Plack v2 dei profili aggiornati; quindi ranking e
validazione reali per i due tenant. CAMEL, baseline deterministica e feedback
restano nei task seguenti.

[Guida, fonti e riproduzione](docs/integrazioni/plack-tassonomie.md).
Evidenze e backup: output/plack-taxonomy-20261121/.

## Plack: build SaaS aggiornata e servizi attivi — 21 novembre 2026

Costruita costa-fablo-rest:plack-20261121 dai sorgenti Costa correnti in una
copia isolata. Il runtime contiene Node 22.12.0 e policy operativa v2 con il
digest atteso. Il tag del 19 novembre è preservato. Nuovo prepare_services.py:
compila configurazioni con ID immutabile dell'immagine, MSP/peer, volumi,
porte loopback e chiavi ontologiche specifici dei tenant; non esegue lifecycle
o pubblicazioni. I profili MCP selezionano discovery v2 e canale consortium.

Avviato il nuovo Fabric dal target testbed/fablo-target/ già generato, senza
toccare quello storico. Dominio costa.test, rete costa_cti_consortium_basic,
quattro peer, canale consortium. Installati i due contratti 1.0/sequenza 1;
altezza 9 e hash concordanti su tutti i peer. Sono nuove transazioni di
bootstrap/lifecycle, non ranking o risultati semantici Plack.

Due nuovi SaaS su 8801/8802 con progetto plack-costa-saas e volumi distinti.
Enrollment e discovery riusciti da entrambe le organizzazioni; schema MCP v2
verificato tramite i client del framework. Le letture di decisioni assenti
producono errori attesi senza creare ranking. La rotta di finalizzazione
rifiuta l'MSP opposto con 403; il tenant corretto arriva alla verifica della
decisione assente (400). La cache asset conserva la lettura pubblica prevista
dal servizio: non è dichiarato isolamento uniforme di tutte le rotte o
riservatezza dello stato consortile dai peer degli altri membri.

Attivi anche CTI MCP HTTP su 8003, gateway OTel su 8004 e SBOM su 8005.
Collaudo reale tramite tool per A e B: stesso evidence ID e Session 0.34,
CVE-2025-40923 e OSV unsupported. Le fonti sono gli artefatti già acquisiti;
gli eventi non vengono presentati come nuove richieste applicative. Nuovi
timestamp delle acquisizioni gateway, directory di collaudo separate e
backend strategici disabilitati. Processi Python dedicati registrati per PID
e firma, bridge stdio avviati dal client quando servono.

I nuovi SaaS hanno ancora lo snapshot bootstrap seed del servizio originario;
non è lo snapshot del caso Plack e non è dichiarato come KG reale. Le chiavi
di validazione Plack sono configurate, ma le relative ontologie non sono ancora
caricate. Nessun ranking, validazione semantica, inferenza LLM o mitigazione
eseguiti. Il percorso degli agenti rimane MCP → SaaS → Fabric.

Passati build TypeScript, 181 test SaaS, 34 test bridge e otto test Python
del preparatore in copie isolate, Ruff e git diff --check. Il canale storico
mantiene altezza 203 e gli stessi hash. Repository esterni sempre costa-thesis,
framework sul full concordato; store live e materiali precedenti preservati.

**Prossimo task:** distribuire e rileggere le ontologie tramite tool, registrare
e verificare lo snapshot reale Plack nei nuovi SaaS; poi eseguire ranking e
validazione sui due tenant. Rimangono comunità CAMEL, baseline deterministica,
feedback e gli altri punti della roadmap.

[Stato dei servizi, file e ripresa](docs/integrazioni/plack-servizi-attivi.md).
Evidenze: output/plack-saas-services-20261121/.

## Plack: evidenze OTel/SBOM collegate ai contesti — 21 novembre 2026

Completato il riallineamento dei contesti alla baseline già osservata il 20
novembre: istanza plack-c522c956a76f9efb74a8168c2f7a5c74, Session 0.34,
sei evidence ID OTel. Nuovo source_binding.py e opzioni source-integration,
source-check e upgrade-reference in prepare_scenario.py. Verificata la catena
dal report nativo fino agli snapshot, al CTI reale e al contesto supply chain.
Il compilatore ricostruisce le proiezioni e verifica i digest, senza fidarsi
del solo flag di riuscita del collaudo precedente. Nessuna nuova acquisizione,
esecuzione del workload o riscrittura dei timestamp storici.

Bundle definitivo output/plack-source-rebinding-20261121/bundle-r2/, contratto
plack-context-bindings-v2. Ogni contesto collega istanza, sei evidence ID,
snapshot OTel e snapshot supply chain del tenant con relazioni di provenienza.
Catalogo, binding, proiezione e snapshot di ranking comune restano identici
al bundle qualificato dell'upgrade. Le acquisizioni storiche separate hanno
digest distinti, conservati senza forzarne l'uguaglianza. Copiati gli artefatti
di origine, gli input e le evidenze runtime per ogni tenant. Le nuove chiavi
ontologiche derivano dai digest aggiornati; il percorso v1 resta disponibile.

La prova separata di upgrade 0.34 → 0.36 conserva i digest del suo riferimento
originale. Il riuso richiede una dichiarazione esplicita del riferimento e
verifica runtime/eseguibile Perl, lock, applicazione, observer, versione Plack
e byte dei 104 moduli caricati. Tutti coincidono nel perimetro verificato.
Nuovo upgrade-reuse.json con riferimenti originali e destinatari distinti;
package_upgrade e upgrade_compatibility_verified hanno origine
reused-local-upgrade-preflight. Nessun upgrade eseguito sulla nuova baseline,
che resta 0.34. Non sono attestati intero host, estensioni native compilate
o deployment remoto. B continua a vietare upgrade; nessun permesso deriva
dalla telemetria o dalla compatibilità. Senza prova i prerequisiti restano ignoti.

Il vendor MIYAGAWA viene verificato nell'identità risolta dal KG, senza
aggiungerlo alla query OTel originaria che non lo osservava. CVE-2025-40923
resta il finding autorevole; OSV unsupported ed esposizione/deserializzazione
ignote conservano il loro significato. Il parser canonico fissato legge
123 asserzioni per tenant e conserva tutte le 81 della proiezione originale.
È un controllo strutturale, non un'inferenza Tiny-ME o una validazione SaaS.

Passati 85 test mirati, inclusi replay CTI, scambio di policy, capacità
iniettate, export/SBOM differenti, provenienza SDK e prove di upgrade non
equivalenti. Nessuna chiamata LLM, Fabric o avvio di servizi in questo passo.
I repository esterni restano costa-thesis; framework sul full concordato.
Suite completa: 791 test passati, due warning RDFLib preesistenti; passati
Ruff e git diff --check.

**Prossimo task:** build SaaS aggiornata e predisposizione dei servizi; poi
distribuzione/rilettura delle ontologie attraverso tool e ranking/validazione
reali per i due tenant. Le porte temporanee del precedente collaudo non sono
considerate attive; non è ancora un profilo completo di esecuzione.

[Guida e riproduzione](docs/integrazioni/plack-source-rebinding.md).
Audit, controlli strutturali e preservazione in
output/plack-source-rebinding-20261121/verification.json.

## Plack: fonti OTel e SBOM collegate — 20 novembre 2026

Completata l'integrazione delle fonti con nuove esecuzioni isolate del workload
Session 0.34. integrate_sources.py genera 12 log mediante OpenTelemetry SDK
Python 1.44.0 e una SBOM CycloneDX 1.6 con 39 distribuzioni CPAN, validata
contro lo schema ufficiale fissato. L'osservatore SDK è esterno al processo
Perl e acquisisce i report nativi dopo le richieste: timestamp dell'evento e
di osservazione restano distinti. Non è una strumentazione SDK Perl o Collector.
Moduli caricati, archivi, inventario, report e istanze sono correlati tramite
digest; gli hash degli archivi e quelli dei file .pm restano separati.

Il gateway SBOM ora accetta CPAN con contratto sbom-cpan-v1. La copertura OSV
è esplicitamente unsupported: nessuna query, endpoint nullo e nessuna pagina.
Non significa assenza di vulnerabilità. Il percorso Maven/OSV precedente
conserva i propri controlli. CountermeasureAgent riceve questo limite e il
client verifica origine, modalità, query e digest della SBOM fornita.

check_sources.py ha verificato HTTP effettivo per OTel/SBOM e MCP stdio per
il backend CTI esterno in sola lettura, sul dataset reale già fissato.
Tre sessioni: baseline tenant A e B, workaround A come controllo distinto.
La baseline condivide osservazioni, istanza, selettori e evidence ID; directory,
run ID e policy sono separati. I timestamp di acquisizione producono snapshot
distinti. B conserva il divieto di upgrade. Tutte le sessioni osservano 0.34 e
ottengono CVE-2025-40923: il workaround non cambia la versione della dipendenza.
Esposizione e deserializzazione restano ignote. Nessun ranking, validazione,
inferenza LLM, accesso Fabric o rimedio applicato; backend strategici disabilitati
nel collaudo. Gateway temporanei e processo CTI terminati.

Passati 19 controlli Perl, 86 test Python mirati e l'intera suite di 766 test;
due warning RDFLib preesistenti. Ruff e git diff --check passati.
Repository esterni sempre costa-thesis, senza modifiche a sorgenti, HEAD o
riferimenti. Framework sul full concordato; materiali Word e dati SaaS preservati.
Evidenze definitive: output/plack-otel-sbom-20261120/run-r2/ e http-check-r3/.
Le prove preliminari restano conservate come diagnostica.

**Prossimo task:** riallineare esplicitamente le nuove istanze/evidence ID ai
contesti dei tenant, preservando la provenienza della prova separata di upgrade;
poi build SaaS aggiornata, distribuzione/rilettura tramite tool e ranking/
validazione reali per entrambi i tenant. Restano gli altri punti della roadmap.

[Guida, comandi e limiti](docs/integrazioni/plack-otel-sbom.md).

## Plack: upgrade locale 0.34 → 0.36 qualificato — 20 novembre 2026

Proseguiti i task con la prova reale dell'upgrade, necessaria per qualificare
package_upgrade e upgrade_compatibility_verified. Nuovo check_upgrade.py e
cpan-upgrade-lock.json: archivio ufficiale CPAN 0.36 fissato, SHA
92a5831658810d23732e6e3bae7a44a1fa5a7d8a6a6e6dcd75b91c6a9c24b466.
Le altre 38 distribuzioni mantengono versioni e digest. Applicazione identica
a quella osservata, stesso macOS arm64/Perl 5.42.2/Plack 1.0057.

Installazione 0.34 nuova, raccolta e snapshot, quindi installazione 0.36 nello
STESSO prefisso e nuove osservazioni. Due configurazioni per versione, default
e workaround: 24 richieste riuscite e 12 sessioni create/riprese. Dieci moduli
Session e perllocal.pod sono i soli file installati con digest diversi.
Le osservazioni prima dell'upgrade conservano i percorsi runtime originali;
gli snapshot conservano i byte sostituiti. Nessun aggiornamento dell'ambiente
di riferimento o dei servizi attivi. Prova finale run-r2, preliminare conservata.

Passati 19 controlli del generatore prima dell'upgrade e otto nuovi controlli
della 0.36: default con byte Crypt::SysRandom effettivamente usati nel cookie,
lettura di 20 byte, ripresa della sessione e guasto di entropia senza cookie
di fallback. I test deterministici verificano il collegamento, non la qualità
statistica dell'entropia o la sicurezza globale. Test CPAN upstream esclusi.
Passati 67 test Python mirati e Ruff; la suite completa del precedente passo
sui binding rimane quella già documentata di 741 test. Nessun nuovo reasoner,
ranking o run CAMEL; nessuna interrogazione CTI o Fabric aggiuntiva.

prepare_scenario.py accetta upgrade-evidence opzionale. Verifica hash, lock,
versioni, snapshot, TAP, prefisso e correlazione con manifesto/istanza/applicazione
di riferimento. Solo con questa prova i due prerequisiti diventano fatti di
verifica locale; senza prova restano ignoti. La policy non può attribuirli.
Il catalogo fissa 0.36 e i profili aggiornati hanno nuova chiave/digest.
Nuovo bundle-r3 con stesso catalogo/snapshot/ranking per A e B, contesti di
validazione separati: upgrade tecnicamente qualificato, A lo permette e B
continua a vietarlo. Il workaround e il permesso di riavvio restano distinti.
Nessun esito semantico o fallback dichiarato prima del collaudo tramite tool.

Repository esterni sempre costa-thesis, sorgenti/HEAD/riferimenti/stati invariati;
materiali, Word e dati SaaS preservati. Nessun nuovo container, immagine,
servizio o accesso al ledger. I processi dimostrativi sono terminati.
Sessioni soltanto entro ciascun processo, store volatile: continuità durante
riavvio, migrazioni DBI, hot reload e indisponibilità non verificati.

**Prossimo task:** collegare il workload alle fonti OTel/SBOM con provenienza
esplicita; poi build SaaS aggiornata, distribuzione/rilettura delle ontologie
attraverso tool e ranking/validazione reali per entrambi i tenant. Restano
comunità CAMEL, baseline deterministica e gli altri punti della roadmap.

[Upgrade, risultati e riproduzione](docs/integrazioni/upgrade-plack.md).
Evidenze: `output/plack-upgrade-check-20261120/`, prova `run-r2/`, bundle `bundle-r3/`.

## Plack: binding semantici e policy dei tenant preparati — 20 novembre 2026

Proseguiti i task su richiesta dell'utente, mantenendo il confine Fabric
blackbox per gli agenti. Creato examples/observed-plack/prepare_scenario.py:
verifica gli artefatti del workload e la correlazione con il risultato CTI
reale già conservato, poi genera catalogo, binding e configurazioni distinte.
Nessuna nuova interrogazione CTI o Fabric, né inferenza o decisione locale.

Due candidate fisse: S_PLACK_UPGRADE e S_PLACK_SECURE_SID, associate agli
individui KG originali Solutions/Workarounds di CVE-2025-40923. Il ranking
conserva quegli ID e la proiezione originale, SHA 1fa6d8d6..., senza nuovi pesi.
Nuovi IRI urn:costa:plack:validation:v1#UpgradeRequest e
#SecureSidGeneratorRequest descrivono i prerequisiti delle azioni; la relazione
validatesCanonicalRemedy e il manifesto esplicitano l'associazione, senza
attribuire nuovi rimedi o equivalenze al KG sorgente.

I due profili ranking condividono snapshot, catalogo, binding e digest
dell'ontologia; differiscono le identità dichiarate Org1MSP/Org2MSP. Per la
validazione ogni tenant ha ontologia, chiave derivata dal digest, IRI di contesto
e provenance separati, riferiti allo stesso workload di riferimento osservato.
Le asserzioni originarie sono conservate; nessuna distribuzione o nuovo run.

Policy esplicite in config/plack/tenant-policies.json: A permette upgrade e
modifica del generatore; B vieta il cambio della dipendenza e permette il
workaround. Entrambi dichiarano finestra di manutenzione e permesso di riavvio
controllato. Queste sono scelte del dimostratore, non fatti di telemetria.
Quattro condizioni tecniche del generatore rinviano alle evidenze osservate;
package_upgrade e upgrade_compatibility_verified restano ignoti, senza
asserzioni positive o negative. Il modello di policy rifiuta tentativi di
attribuire direttamente capacità tecniche. Divieto esplicito in OWL mediante
ObjectComplementOf; capacità ignote omesse nel profilo operativo.

La configurazione del workaround richiede controlled_restart_permitted,
collegato al vincolo di attivazione tramite nuovo processo. I binding possono
fissare expected_action: una candidata con azione diversa viene rifiutata
prima della chiamata MCP. Campo interno alla configurazione, non inoltrato;
i vecchi binding conservano la serializzazione precedente. Policy v2 e
relativo digest invariati. Non cambia il percorso MCP/SaaS/Fabric.

Test e controllo strutturale verificano identità distinte, policy rigorose,
fatti ignoti, vincoli, richieste del framework e binding precedenti. Il parser
canonico controlla le asserzioni OWL e i riferimenti alle evidenze: non è una
nuova valutazione Tiny-ME. Conteggio completo e preservazione in verification.json.
Suite Python completa: 741 test passati, due warning RDFLib preesistenti;
Ruff e git diff --check passati. Parser strutturale: 104 asserzioni per tenant,
tre asserzioni di classe originarie preservate e riferimenti alle evidenze validi.
Repository esterni costa-thesis, HEAD/riferimenti/stati e sorgenti invariati;
materiali, Word e dati SaaS preservati. Nessun nuovo servizio, container,
immagine, scrittura ledger, pubblicazione o azione operativa.

**Prossimo passo tecnico:** verificare l'upgrade su una versione precisa e
osservarne compatibilità e percorso di installazione. Poi fonti OTel/SBOM,
nuova build SaaS, distribuzione e rilettura delle ontologie tramite tool,
ranking/validazione reali sui due tenant. Il bundle è pronto come preparazione,
non come profilo completo già eseguito; fallback e comunità CAMEL non ancora
dimostrati. Il giorno 1 della roadmap resta aperto.

[Profili, policy e riproduzione](docs/integrazioni/profili-plack-tenant.md).
Evidenze: `output/plack-context-bindings-20261120/`, bundle finale `bundle-r2/`.

## Workload Plack: prime evidenze reali completate — 19–20 novembre 2026

Completato il passo graduale autorizzato con «procedi»: piccolo workload Perl
in examples/observed-plack, separato dall'esempio Java. Middleware reale
Plack::Middleware::Session 0.34 e Plack 1.0057, Perl 5.42.2 su macOS arm64.
Lock di 39 distribuzioni CPAN con SHA-256 e 307 voci dell'indice congelato;
installazione locale senza moduli globali, 449 file installati nella prova
finale. Due nuove installazioni dal mirror congelato dopo la scoperta iniziale.

Eseguite due configurazioni in processi distinti: generatore originale
(baseline locale del generatore, NON baseline deterministica/CAMEL) e override
con Crypt::SysRandom 0.007. Tre sessioni create e riprese per configurazione,
sei richieste riuscite ciascuna tramite Plack::Test::MockHTTP. Middleware e
oggetti HTTP reali nello stesso processo; nessun server di rete. Nel workaround
tre invocazioni del callback corrispondono agli hash dei cookie effettivi.
Versione letta dal modulo caricato, identità dell'istanza, percorsi, hash e
timestamp verificati contro sorgenti congelati e finestra del processo.

Il generatore codifica 20 byte del sistema in 40 caratteri hex accettati dal
validatore originale. Letture tramite la libreria e direttamente da
/dev/urandom riuscite. Il backend della libreria è dedotto dal sorgente 0.007
verificato e dall'assenza dei backend XS/Win32, non dal nome anonimo del callback.
Quattro prerequisiti tecnici v2 hanno evidenze di verifica preliminare locale;
configuration_change_permitted resta ignoto e richiede una policy del tenant.
L'attivazione dimostrata è un nuovo processo di prova: nessuna prova di hot
reload, permesso di riavvio, continuità o migrazione delle sessioni.

Passati 19 controlli Perl, compresi sei guasti di entropia e un errore durante
una richiesta PSGI che non produce sessione/cookie. Nessun fallback debole.
Passati 48 test Python pertinenti, di cui 15 nuovi su integrità/provenienza,
e Ruff. Non ripetuta la suite completa precedente; test CPAN upstream saltati
durante l'installazione. Non è una certificazione crittografica.

Due lookup reali in-process con SQLite in sola lettura usano identità/versione
osservate, correlate al digest del report. Il vendor MIYAGAWA proviene dal
publisher dell'archivio, non dal runtime. Dataset/motore/assessment invariati
rispetto alla prova semantica: matched e unica CVE positiva CVE-2025-40923
in entrambe le configurazioni. Il workaround mantiene la versione 0.34,
quindi non elimina il finding nel motore che valuta le versioni.
Nessun MCP/HTTP, CAMEL, ranking o nuovo Tiny-ME in questo diagnostico.

Sorgenti eseguiti, inventario, report e capacità conservati in run-r2;
tentativi preliminari e archivi mantenuti. Sono osservazioni JSON native,
non export OpenTelemetry, e un inventario locale, non SBOM CycloneDX.
Repository esterni sempre costa-thesis e invariati; materiali, Word e dati
SaaS preservati. Nessun container, immagine, servizio, transazione o
riconfigurazione dei servizi attivi. Il workaround è attivo solo nella nuova
istanza dimostrativa temporanea, già terminata.

**Prossimo passo graduale:** raccordare queste evidenze ai profili semantici
dei rimedi canonici e fissare le policy dei due tenant, tenendo separati fatti
tecnici e permessi. L'upgrade richiede ancora una prova di compatibilità su una
versione fissata. Restano integrazione OTel/SBOM, nuova build SaaS, testbed,
comunità CAMEL e baseline deterministica, fallback completo. Il giorno 1
della roadmap non è dichiarato interamente concluso.

[Workload, risultati e riproduzione](docs/integrazioni/workload-plack-osservato.md).
Evidenze: `output/plack-observed-workload-20261119/`.

## Workaround Plack: supporto operativo implementato — 19 novembre 2026

Completato il passo successivo richiesto dall'utente: azione
configure_sid_generator nei contratti framework, MCP e SaaS. Aggiunta la policy
operational-action-policy-v2, digest
sha256:af4c010aa823e9d12698f2fa663fdd06b93fee8f21e1d2d945d4195c385c3b9d.
Richiede configuration_change_permitted, sid_generator_override_supported,
system_entropy_available, secure_generator_implementation_verified e
configuration_activation_verified. Sono condizioni dichiarate da attestare,
non verifiche eseguite dal validatore o capacità attribuite automaticamente.

Conservati policy/digest v1 e gli hash degli schemi storici. Il vecchio endpoint
semantic-validation-v1 mantiene quattro azioni tramite un modello wire
congelato, usato anche dal server e dalle fixture. La discovery condivisa v2
è esplicita: FABLO_OPERATIONAL_SCHEMA_VERSION=2 nel bridge e
operational_schema_version=2 nel profilo MCP; policy_id/digest v2 nel profilo
di validazione. I vecchi profili conservano la serializzazione precedente.
Digest errato, downgrade o azione fuori dalla policy sono rifiutati.

I requisiti restano obbligatori con prerequisites=[]; divieti, capacità mancanti,
vincoli da revisionare e priorità dell'esito semantico sono verificati. Il
SaaS restituisce la policy effettivamente valutata, correlata al contesto;
il framework verifica integralmente risposta e digest. Nessun nuovo reasoner,
peso di ranking, rimedio KG o binding ontologico introdotto.

Build TypeScript riuscite nelle copie isolate. Suite finali: 706 Python,
181 SaaS in 18 suite, 34 bridge in quattro file; due warning RDFLib preesistenti.
Verificate anche 38 regressioni dedicate ai vecchi trasporti. Collaudo con
MCP stdio e HTTP SaaS reali: 18 scenari, discovery v1/v2 corrispondente agli
snapshot, errori INVALID_REQUEST per digest/downgrade. Identità, Fabric,
ranking e Tiny-ME sono simulati nel collaudo di trasporto; nessuna nuova
inferenza nativa o run CAMEL reale. Diagnostica e tentativi falliti conservati.

Applicati otto file esterni, cinque nella pipeline e tre nel SaaS: tre nuovi
e cinque modificati con backup, identici ai sorgenti collaudati. Entrambi i
repository sempre costa-thesis, HEAD/riferimenti invariati; tutti gli altri
sorgenti preservati. Verificati invariati 142 file protetti tra materiali
della relazione e dati SaaS. Test eseguiti lontano dagli store live. Nessuna
modifica a chaincode/librerie native, compilati attivi, immagini o servizi;
nessuna transazione o contromisura. La nuova versione resta da distribuire.

**Prossimo passo graduale:** preparare il piccolo workload Perl e raccogliere
evidenze reali di identità/versione e delle capacità rilevanti. Restano il
raccordo dei profili semantici ai rimedi canonici, ontologia/chiave/digest,
nuova build SaaS e percorsi sui due tenant. Fallback completo non dimostrato;
il giorno 1 della roadmap resta aperto per scenario, metriche e ATT&CK.

[Contratto operativo e attivazione](docs/integrazioni/workaround-plack-contratto-operativo.md).
Evidenze: `output/plack-operational-action-20261119/`.

## Caso Plack: primo controllo semantico completato — 19 novembre 2026

Su richiesta dell'utente avviato gradualmente il caso CVE-2025-40923,
Plack::Middleware::Session 0.34. Confermati i due rimedi già nel KG: aggiornamento
alla 0.35 o successiva secondo l'avviso CPAN e override di `sid_generator` con
entropia sicura. Fonte ufficiale archiviata con provenienza e digest.

Due query in-process con LookupService reale e mapping del framework:
0.34 matched con la sola CVE-2025-40923; 0.35 no_findings nello snapshot.
Dataset, motore e assessment invariati rispetto al 6 novembre. Riusata la
proiezione ALN completa precedente, verificando il digest corrente del KG
originale da 5 GB e il proiettore fissato. Non sono osservazioni di un workload.

Eseguiti 18 confronti con Tiny-ME reale e parser SaaS Costa. Nel modello
originale entrambi i rimedi restano requires_prerequisites: abduzione 35,
contrazione 0, score 65. Creati quindi due profili sperimentali separati per
validare i prerequisiti delle azioni, associati ai rimedi originali. Contesti
dichiarati: A accetta entrambi; B con upgrade vietato accetta il workaround;
senza entropia sicura il workaround richiede prerequisiti. Verificati anche
permesso ignoto, entrambe le modifiche vietate, compatibilità non attestata e
target diverso. Tutti gli stati attesi verificati. Le capacità sono ipotesi
del dimostratore, non osservazioni runtime o prove di efficacia.

Provato il limite operativo: configure_sid_generator è rifiutato con
INVALID_REQUEST dal contratto attuale. Nessuna sostituzione con un'altra
categoria e nessuna modifica a sorgenti applicativi o ontologie attive.
Il ranking BWAF non è stato eseguito; non è dimostrato il fallback completo.

Entrambi gli esterni sempre costa-thesis: 105 file pipeline e 881 ledger,
HEAD/riferimenti/stato invariati. Tutti i 17 container, reti, volumi e immagini
precedenti conservati. Nuovo builder di prova materializzato dalla cache Costa;
test nativo e parser in container temporanei senza rete. Tentativi preliminari
falliti conservati. Nessun avvio del nuovo testbed, transazione, pubblicazione
ontologica, contromisura o modifica ai report/Word.

**Prossimo task circoscritto:** supportare l'azione operativa del workaround
nei contratti framework/MCP/SaaS. Restano workload Perl osservato, associazioni
canoniche dei profili ai rimedi, ontologia contestuale/chiave/digest e run reali.
Plack è confermato per proseguire, non ancora qualificato come caso end-to-end.
Il giorno 1 resta aperto anche per scenario definitivo, metriche e ATT&CK.

[Verifica semantica e riproduzione](docs/integrazioni/caso-plack-verifica-semantica.md).
Evidenze: `output/plack-semantic-check-20261119/`.

## Prerequisiti infrastrutturali verificati — 19 novembre 2026

Su richiesta dell'utente completata la prima verifica tecnica della roadmap.
Entrambi i repository esterni sempre **costa-thesis**, HEAD/riferimenti invariati.
Confrontati gli schemi e launcher ufficiali Fablo 2.4.1/2.4.3: gli schemi
differiscono solo nell'URL di versione richiesto. Conservato il launcher locale
2.4.1, identico all'ufficiale; generazione reale riuscita con schema corrispondente.

Nel ledger Costa applicati nove file: helper `testbed/coexistence.py`, profilo
`testbed/coexistence/` e aggiornamento del README del testbed. Quest'ultimo è
l'unico file preesistente modificato, con backup. Il target nuovo
`testbed/fablo-target/` contiene 32 file generati ed è separato da quello storico.
Org1/Org2, quattro peer, canale consortium; dominio costa.test, progetto
costa_cti_consortium e offset host 30000 evitano i conflitti con la rete attiva.
Verificate libere tutte le 25 porte. Confermato e corretto nei nuovi file generati
il difetto Org2 dei comandi CCaaS; otto istanze distinte, MSP corretti e porte
localhost. Campi upstream ignorati dal generatore non presentati come effettivi.

Costruite e controllate tre nuove immagini da sorgenti Costa, senza sostituire
i tag esistenti: costa-cti-user-registry:20261119 e costa-cti-argumentation:20261119
su amd64, costa-fablo-rest:20261119 su arm64. Manifesti/digest e label verificati;
SaaS Node 22.12.0 e sette dichiarazioni D3FEND caricate. Le build non sono un
deployment del nuovo testbed né un'integrazione D3FEND nel percorso canonico.

Sulla rete storica confermati in sola lettura my-channel e due contratti 1.0,
sequenza 1. Binario/libreria attivi coerenti con il collaudo del 13 novembre.
ReadOntology sulla chiave controlled-logback-83b4f9629816003e restituisce gli
stessi 9280 byte del file montato (SHA 83b4f962...). ReadTBoxStatus non trova il
relativo stato: diagnostica conservata senza ricostruirlo. Peer/orderer metrici
HTTP 200. Ledger ancora ad altezza 203 con gli stessi hash; 17 container,
quattro reti, 20 volumi e immagini precedenti invariati. Sorgenti applicativi,
report e Word preservati; nessun avvio/stop/reset, nuova transazione o inferenza.

**Prossimo task del giorno 1: scelta del caso CTI con due/tre contromisure
documentate e profili semantici adeguati**, quindi fissare ontologia, chiave/digest,
snapshot e contesti dei tenant. Il nuovo Fabric e i due SaaS non sono avviati.
L'immagine argumentation nuova include l'ontologia di base, diversa da quella
contestuale C1; non usare automaticamente la vecchia chiave per il nuovo caso.
C1 resta condizionato, senza candidata accettata. L'intero giorno 1 non è ancora
concluso: restano scenario, perimetro delle metriche e valutazione ATT&CK.

[Verifica e ripresa](docs/integrazioni/prerequisiti-testbed.md).
Evidenze: `output/testbed-prerequisites-20261119/`.

## Relazione breve di fine tirocinio — 18 novembre 2026

Prima di procedere alle nuove implementazioni, su richiesta dell'utente preparata
una relazione discorsiva dedicata soltanto alla prima parte del lavoro: ricerca
e studio delle tecnologie, poi sviluppo e verifica del piccolo prototipo mockup.
PDF verificato di **due pagine**, entro il massimo richiesto di tre; Word
modificabile e sorgenti disponibili nella nuova cartella
`docs/materiali/relazione-tirocinio/`. Font PT Sans come nei materiali precedenti,
corpo 12 punti, caratteri incorporati in PDF e nelle quattro varianti DOCX.

Contenuti ricavati dalla relazione storica del mockup, dalle fonti e dai quattro
scenari documentati. Verificati testo PDF/Word, font e margini; PDF ispezionato
visivamente. Paginazione nativa Word non verificata. Report completo e due Word
manuali preesistenti preservati; nessun backend, esperimento o nuovo sviluppo.
La roadmap e il prossimo passo tecnico restano quelli riportati sotto.

[Relazione e file per la consegna](docs/materiali/relazione-tirocinio/README.md).

## Aggiornamento di ripresa — porting preparatorio completato, 17 novembre 2026

Su nuova richiesta dell'utente, completate verifica, copia e applicazione
selettiva dei componenti Principe utili alla roadmap. Teste remote riconfermate:
pipeline `18384d7`, ledger `5a31ca8`. Archiviati 110 file originali con revisione,
hash e decisione per ciascun file; applicati 25 file nei due working tree
**costa-thesis**: 9 nella pipeline, 16 nel ledger. Sono 24 file nuovi e il solo
`.gitignore` del ledger aggiornato fra quelli esistenti. Nessun commit/push,
fetch nei repository esterni, cambio di branch o modifica dei riferimenti Git.

- Pipeline: `app/observability/principe_thesis/`, con tre moduli metrici originali,
  package marker, main/OTel di riferimento e manifesto. Copia disponibile per il
  raccordo successivo a CAMEL; sampler RSS originale ancora Linux-only.
- Ledger: testbed due org/quattro peer/un canale, helper Python postGenerate,
  setup circoscritto ai SaaS/monitoraggio, compose con volumi separati e binding
  Costa, Docker multi-stage Node 22.12.0, vocabolario D3FEND e manifesti.
- D3FENDEnricher e SelectiveRecomputationEngine già identici: riusati. Preservati
  codice Costa, preparazione canonica fissata, Identity/Ubuntu, bridge, contratti,
  validazioni, finalizzazione e correzioni native. Dashboard/monitoring precedenti
  conservati. Test generici Fablo/KV e altri sorgenti divergenti sono nell'archivio
  degli originali e non sostituiscono quelli applicativi collaudati.

Passati undici gruppi di verifiche isolate, inclusi generazione/guardie,
Compose, sintassi, compilazione TypeScript del SaaS e caricamento automatico
delle sette dichiarazioni D3FEND. Il primo tentativo ha rilevato una collisione
del namespace Python `utils`, risolta con il marker nel package copiato; moduli
originali invariati. Check ripetuto nella destinazione; 25 file visibili a Git,
hash applicati verificati e 41 file del report/Word protetti invariati.

**Prossimo passo: verifica dei prerequisiti del giorno 1.** Testbed copiato e
verificato staticamente, non distribuito: nessuna build Docker, esecuzione CAMEL,
transazione o avvio/stop/reset di servizi. Il testbed richiede di verificare
Fablo 2.4.3 contro il launcher locale 2.4.1, conflitti con la rete esistente,
immagini Costa e ontologia effettive. Restano scelta del caso semantico e tutti
i raccordi funzionali previsti dalla roadmap sotto.

[Porting e verifiche](docs/integrazioni/porting-testbed-principe.md).
Originali, staging, backup, piano e risultati:
`output/porting-principe-costa-20261117/`.

## Punto di ripresa: roadmap concordata nei tre punti del professore — 17 novembre 2026

**Questa sezione conserva la roadmap concordata; lo stato aggiornato è sopra.** Riassume le decisioni
della chat successive all'ispezione del 16 novembre; le sezioni sotto conservano
la cronologia e possono riportare stati precedenti. Il report accademico è
considerato soddisfacente dall'utente. Al momento dell'accordo le nuove
implementazioni non erano iniziate; allora era autorizzato solo l'aggiornamento
di `resoconto.md`, seguito dal porting richiesto e documentato sopra.

### Perimetro e decisioni concordate

Il professore chiede di mantenere come struttura i **tre punti iniziali**:

1. Stesso caso CTI su due tenant con comunità CAMEL distinte e contesti/policy
   differenti, verificando coerenza delle decisioni e separazione di workflow,
   artefatti e provenance.
2. Confronto tra esecuzione CAMEL effettiva e percorso deterministico/prefissato
   sullo stesso scenario: candidate, tool, retry/recuperi, esito e tempi.
3. Caso con due/tre contromisure: ranking, validazione semantica/operativa e
   prima candidata applicabile oppure astensione; se il caso lo consente,
   dimostrare il passaggio a una candidata successiva alla prima nel ranking.

D3FEND, conoscenza condivisa, feedback, riuso e composizione vanno integrati
**dentro questi tre punti**, non trasformati in ulteriori progetti autonomi.
Il professore richiede anche la valutazione di ATT&CK, da integrare se possibile,
e il monitoraggio delle metriche prestazionali, riusando l'osservabilità di
Principe. «Def3nder» è stato chiarito come MITRE D3FEND, non un altro strumento.

L'utente ha accettato una roadmap per un **dimostratore circoscritto in una
settimana lavorativa**, con un solo caso, due tenant, due/tre strategie, un ciclo
di feedback e una composizione dichiarata di due azioni. È un obiettivo
condizionato, non una garanzia di completamento già verificata. Le stime di
10–15 giornate della sezione successiva riguardano l'estensione più generale.

### Riscontri disponibili: non ripetere l'ispezione completa

Teste remote ricontrollate in sola lettura il 17 novembre, invariate dal 16:

| Repository locale | Branch di lavoro da conservare | Testa remota `principe-thesis` verificata |
| --- | --- | --- |
| `/Users/reucalion/Desktop/agent-based-cti-argumentation-pipeline` | `costa-thesis` | `18384d7c168225deacb347c5218e10f897b2a6c3` |
| `/Users/reucalion/Desktop/semantic-cti-ledger-argumentation` | `costa-thesis` | `5a31ca8403bf34f6344683787412be0967936d89` |

Il framework è sul branch `full`. Qualsiasi integrazione nei due repository
esterni deve avvenire esclusivamente su `costa-thesis`; lo switch mockup/reale
resta un comando applicativo e non richiede cambi di branch.

Il riferimento locale ledger `origin/principe-thesis` è obsoleto (`a16be9e`).
Usare per la lettura della revisione verificata la copia bare esistente
`output/integration-inspection-20261116/ledger.git`, ref `audit-principe`, oppure
i sorgenti estratti. Non sovrascrivere il codice Costa con quello upstream:
vanno conservate le correzioni di contratti, identità, parsing, commit,
validazione operativa e finalizzazione. Il connettore GitHub non vede i due
repository; l'accesso Git remoto configurato ha funzionato. Non eseguiti fetch
nei repository esterni né cambi di branch.

Materiali da consultare con letture mirate:

- [Ispezione tecnica dettagliata](docs/tecnica/ispezione-d3fend-conoscenza-condivisa.md).
- [Indice delle evidenze](output/integration-inspection-20261116/README.md):
  revisioni, manifest, sorgenti, differenze dal porting e prova D3FEND.
- `output/integration-inspection-20261116/principe-ledger/testbed/`: configurazione
  consortile, due org/quattro peer, un channel `consortium`, due SaaS su 8801/8802.
- D3FENDEnricher e SelectiveRecomputationEngine di Costa sono già identici alle
  versioni remote verificate. Il classificatore mappa upgrade/isolamento, mentre
  monitoraggio generico resta `unmapped`; mapping e confidenza non provano
  applicabilità o efficacia. Il grafo canonico attuale salta l'arricchimento
  automatico e non trasferisce le annotazioni D3FEND nelle candidate native.
- L'asset store SaaS esistente descrive software in RAM/disco; non è ancora un
  catalogo ledger di strategie. Le finalizzazioni hanno lettura di dominio
  riservata al proprietario: la condivisione richiede una pubblicazione esplicita.
- ATT&CK è predisposto nell'ontologia di base (`AttackPattern`,
  `hasMITREATTCKID`, `hasSubTechniqueID`), ma non è operativo nel percorso canonico
  collaudato. Le caratteristiche CVSS `hasAttackVector`/`AttackVectorLocal`
  non sono tecniche ATT&CK; C1 non contiene questi mapping ATT&CK.

### Osservabilità verificata il 17 novembre

Nella pipeline di Principe, lettura con `git show origin/principe-thesis:<path>`:

- `app/src/utils/e2e_metrics.py`: timer delle quattro fasi e campionamento RSS
  del solo processo Python; è collegato a `app/src/main.py`. Il sampler usa
  `/proc/self/statm`: va adattato o eseguito in ambiente compatibile per macOS.
- `app/src/utils/monitoring.py`: contatori e durate dell'estrazione per chunk.
- `opentelemetry/otel-collector-config.yaml`: acquisizione di log ed export su
  file; non equivale al monitoraggio delle prestazioni delle comunità CAMEL.

Nel ledger di Principe, lettura della copia bare `audit-principe`:

- `testbed/docker-compose.monitoring.yaml` e `testbed/prometheus.yml`:
  Prometheus/Grafana, scraping di orderer e dei quattro peer. Non comprende
  ancora le metriche dei nostri run CAMEL o dei due SaaS.
- `monitoring/` include anche Pushgateway e un target REST; la presenza di un
  target configurato non prova l'esistenza dell'endpoint applicativo `/metrics`.
- Esiste una dashboard Fabric con 16 pannelli, intitolata per la versione 1.4:
  verificare query/compatibilità con i servizi effettivi prima di riutilizzarla.
- Nel framework `RunAudit` e il client MCP registrano già run, stati, errori e
  `elapsed_seconds`. Da raccordare all'esposizione delle metriche e alla dashboard.

Quindi la base di osservabilità esiste; resta l'integrazione con tenant,
modalità, fasi, tool e run del framework. Nessuna nuova rete, dashboard o
esecuzione sperimentale è stata avviata durante questa verifica.

### Task di implementazione dentro i tre punti

**Punto 1 — Tenant e comunità.** Riusare il testbed e le indicazioni che darà il
professore; collegare due Workforce, identità, sessioni MCP e memorie separate.
Conservare artefatti/provenance distinti; aggiungere volumi SaaS separati e
verificare accessi incrociati, commit e riletture. Il nuovo script di setup ha
operazioni di pulizia ampie e il generatore multi-channel ha raccordi mancanti:
non avviarlo senza circoscrivere la rete e seguire la configurazione confermata.

Per il piano settimanale l'ipotesi è un canale consortile con dati controllati e
schede strategiche pubblicate esplicitamente, mantenendo separazione applicativa
dei tenant. La visibilità va fissata al giorno 1: lo stato pubblico del canale
è visibile ai peer membri. La riservatezza rispetto ai loro amministratori
richiederebbe collection/transient e non è inclusa nella settimana proposta.

**Punto 2 — Confronto e metriche.** Realizzare una baseline deterministica sui
medesimi backend reali, con scenario, fonti, policy e catalogo fissati. La CLI
attuale impone CAMEL per `--backend-mode real`; le fixture mock non costituiscono
la baseline richiesta. Riutilizzare sessioni e operazioni esistenti, mantenendo
esplicita l'assenza di inferenza nel percorso prefissato.

Integrare Prometheus/Grafana con durata end-to-end e delle fasi, tool invocati,
errori, retry/recuperi, memoria del processo osservato e metriche Fabric già
disponibili. Correlare tenant/modalità/run e conservare gli eventi originali.
Verificare la raccolta effettiva, non la sola presenza della dashboard.

**Punto 3 — Candidate, semantica e feedback.** Scegliere due/tre alternative
documentate, raccordare D3FEND al preparatore canonico e mantenere ranking,
validazioni e prima selezione applicabile effettivi. Inserire un piccolo
registro ledger di strategie/versioni con condizioni, annotazioni e provenance
pubblicabile; recuperarle tramite MCP come input del CountermeasureAgent.
A pubblica una strategia qualificata, B la istanzia/rivalida nel proprio contesto
e può pubblicare un adattamento collegato all'origine. Un template riusabile
richiede individui contestuali: il proiettore oggi rifiuta lo stesso individuo
strategico condiviso tra CVE differenti. Non indebolire silenziosamente i binding
KG e i controlli canonici per introdurre candidate arbitrarie.

Per la composizione limitarsi a una sequenza predefinita di due azioni, con
ordine, precondizioni, effetti e compatibilità espliciti. Per ATT&CK valutare
subito una/due associazioni documentabili, versionate e pertinenti al caso;
integrare soltanto se supportate dalle fonti. Una CVE non dimostra che una tecnica
sia stata osservata; distinguere contesto ipotizzato da evidenza osservata.
Riutilizzare i ruoli esistenti, senza aprire un progetto autonomo ATT&CK.

### Sequenza settimanale accettata

| Giorno | Attività | Risultato atteso |
| --- | --- | --- |
| 1 | Fissare perimetro/visibilità; verificare rete, caso semantico e metriche; valutare ATT&CK | Prerequisiti verificati e scenario fissato |
| 2 | Collegare i tenant, raccordare D3FEND e avviare strumentazione delle metriche | Primo percorso completo sui due contesti |
| 3 | Pubblicazione, recupero e riferimenti versionati delle strategie | Primo riuso A → ledger → B |
| 4 | Baseline deterministica, fallback, composizione limitata e dashboard | Quattro condizioni principali eseguibili |
| 5 | Repliche, ciclo di feedback, isolamento e sintesi | Evidenze e confronto conclusivo |

Raccolta minima proposta: due tenant × due modalità × tre ripetizioni (12 run),
più una dimostrazione separata del feedback. Le sei esecuzioni CAMEL, ai tempi
storici di circa 20–21 minuti ciascuna, richiedono già circa due ore, oltre a
baseline e controlli. Tenere fisso lo snapshot del catalogo nei confronti ed
evitare che il feedback di una replica contamini le successive.

**Primo passo alla ripresa: giorno 1, verifica dei prerequisiti, prima di nuovi
sviluppi.** Il caso C1 attuale rimane semanticamente condizionato e non dimostra
una candidata accettata: serve scegliere un caso con profili adeguati e fonti
verificabili per mostrare selezione, alternativa e pubblicazione qualificata.
Se rete o caso semantico richiedono interventi sostanziali, rivalutare subito
la fattibilità settimanale. Non fabbricare accettazioni o modificare gli score.

### Vincoli da mantenere nella ripresa

- Nuove integrazioni esterne solo su `costa-thesis`; ispezionare prima i
  componenti disponibili e riusare framework, backend, contratti e osservabilità.
- Separare attività proposte, implementate e collaudate. La roadmap è accettata;
  il porting preparatorio è descritto nell'aggiornamento iniziale e non attesta
  il collaudo sperimentale o l'avvio dei servizi.
- Lo stato resta dry-run: strategia proposta/validata/selezionata o riusata nel
  ragionamento non significa azione applicata né efficacia misurata sul campo.
- Fuori dal dimostratore settimanale: catalogo generale, composizione automatica,
  integrazione estesa ATT&CK e riservatezza completa sul ledger.
- Preservare report approvato, Word manuali, risultati/log/snapshot storici e
  ledger esistente. Non eseguire test SaaS negli store live o reset distruttivi.

## Ispezione D3FEND, multi-tenant e feedback condiviso — 16 novembre 2026

Esaminate le nuove richieste del professore: due comunità CAMEL, confronto con
percorso deterministico sugli stessi backend, più candidate e riuso/composizione
delle strategie come conoscenza condivisa sul ledger. D3FEND confermato come
significato di «Def3nder». Analisi e proposta, senza implementazione delle nuove
funzioni o modifica del report accademico.

Verificate le teste remote: pipeline `18384d7`, ledger `5a31ca8`. Il riferimento
locale ledger era fermo a `a16be9e`; la revisione aggiornata è stata acquisita
soltanto nella copia di ispezione nel workspace. Entrambi gli esterni restano su
costa-thesis, senza merge, porting o aggiornamento dei loro riferimenti Git.
Individuato il testbed consortile già predisposto: due organizzazioni, quattro
peer, un channel e due SaaS. D3FENDEnricher e SelectiveRecomputationEngine correnti
coincidono con quelli remoti. Prova isolata: upgrade e isolamento mappati,
monitoraggio generico non mappato; le tecniche custom non sono classi MITRE
automaticamente certificate. Nessun SaaS, Fabric o LLM invocato.

Mancano un catalogo ledger di strategie versionate, pubblicazione/visibilità
esplicite, recupero negli agenti e riqualificazione nel contesto destinatario.
L'asset store esistente descrive software e usa RAM/disco del SaaS. Il grafo
canonico salta l'arricchimento D3FEND automatico e vincola oggi le candidate ai
rimedi KG. I template riusabili devono avere istanze ontologiche contestuali.
Distinta separazione API tenant da riservatezza del ledger consortile; rilevati
volumi SaaS mancanti, raccordi di configurazione e limiti del generatore multi-channel.

Proposta circoscritta: D3FEND per classificazione/ricerca, selezione dopo ranking
e validazione del nuovo contesto, pubblicazione autorizzata di asset qualificati,
feedback con provenance e una composizione di due passi. Lo stato corrente
resta dry-run: nessuna efficacia operativa o azione eseguita viene rivendicata.
Effort indicativo 10–15 giornate-persona per demo con visibilità consortile;
riservatezza ledger con collection/transient richiede ulteriori 5–8 giornate,
da affinare sulla configurazione che fornirà il professore. Le stime precedenti
riguardavano il perimetro sperimentale più ristretto.

[Ispezione e proposta dettagliata](docs/tecnica/ispezione-d3fend-conoscenza-condivisa.md).
Evidenze, sorgenti congelati e verifiche in `output/integration-inspection-20261116/`.

## Nomenclatura tecnica riconoscibile nel report

Uniformata la tipografia di testo, tabelle, didascalie e sei diagrammi: ruoli e
termini ontologici in grassetto petrolio; identificatori, stati e capacità con
fondo tenue; alias come a, c e r in grassetto corsivo. PT Sans conservato in
tutte le varianti. Le lettere comuni del testo non sono trattate come simboli.

Rigenerati PDF, Word, Markdown e anteprime. PDF sempre di 29 pagine entro il
limite di 30. Controllati gli stili effettivi PDF/Word su dieci esempi, font
incorporati, impaginazione e integrità delle fonti. Testo della narrativa,
testo Word e contenuto testuale delle 29 pagine PDF identici alla revisione
precedente; verifiche delle metriche e del caso C1 superate. Nessuna modifica
ai dati scientifici o ai backend. Copia precedente e confronto conservati in
`output/report-tipografia-r1/`.
[Report aggiornato](docs/materiali/report-finale/README.md).

## Dettaglio semantico del report: caso C1 completo

Integrato il report con un capitolo di cinque pagine, basato esclusivamente
sulla stessa run C1 completata negli otto nodi del DAG. Mostrati dati iniziali,
regola di versione, arricchimento SBOM/OSV, alias degli individui effettivi,
tre asserzioni ABox, estratti ALN e conseguenze della TBox. Esplicito il limite:
il collegamento al pacchetto non trasferisce automaticamente all'asset il
contesto del rimedio. Il grafo effettivo ha due nodi e un arco, con score singolo
convenzionale distinto dall'affinità Tiny-ME 62/100 e dalla penalità 38.

C1 conserva entrambe le capacità operative, ma un vincolo testuale non mappato
richiede revisione; lo stato semantico condizionato prevale. Inclusi esempi PROV-O,
otto digest, commit e rilettura. Estratti verificati contro 15 sorgenti immutate,
senza nuove inferenze, esperimenti, assiomi o modifiche ai backend.

PDF corrente: 29 pagine entro il nuovo massimo di 30, sei figure e 26 tabelle
numerate. Aggiornati DOCX, Markdown, indice e segnalibri. Font PT Sans e metadati
accademici conservati; i due DOCX manuali intatti. Versione di 24 pagine salvata
separatamente; la sezione seguente ne conserva il resoconto storico.
[Report e verifiche](docs/materiali/report-finale/README.md).

## Nuovo report accademico completo

Realizzato un documento autonomo in italiano formale, con PT Sans, frontespizio
per il prof. Saverio Ieva e il corso Information Systems Design and Big Data.
PDF verificato di 24 pagine complessive, quattro figure e venti tabelle numerate;
DOCX modificabile con font incorporati e testo Markdown disponibili nella stessa
cartella. Struttura: introduzione, problema/soluzione, mockup, architettura
completa, risultati/metriche, conclusioni con limiti e sviluppi futuri.

[Report e note editoriali](docs/materiali/report-finale/README.md).
Le tabelle numeriche sono confrontate con le misure congelate; nessun nuovo
esperimento o modifica ai backend. I due DOCX manuali rimangono invariati.
Conteggio e resa PDF verificati; il riscontro nativo Word non e disponibile per
timeout dell'applicazione. Nel testo del report sono esclusi cronologia operativa,
nomi di file e nomi interni dei repository/branch; le basi software sono descritte
per funzione. I limiti scientifici rimangono espliciti.

## Valutazione finale consolidata — 13 novembre 2026

Conclusa la raccolta nel perimetro concordato: sensibilita degli archi (15 prove),
stesso contratto nativo in memoria contro MCP (30 confronti), costo del percorso
REST invoke/evaluate (15 coppie), Bonus/contrazione reali e controlli semantici
baseline. Completati due replay con/senza runtime a inventario/CTI fissati,
confronto inventario osservato/dichiarato e tre step TelemetryAgent reali.
Grafo, OWL e ALN identici nei due replay: limite del contributo contestuale attuale.
Nessuna estensione architetturale, modifica al core o nuova accettazione artificiale.

[Report finale](docs/tecnica/valutazione-finale.md),
[conformita e contributi](docs/tecnica/conformita-proposta.md),
[riproduzione](docs/tecnica/riproduzione-finale.md).
Catalogo v2: 32 criteri; sintesi con 227 timer, 45 confronti appaiati e inventario
3293 file. Dati essenziali e ingressi compatti in evaluation/final-results-v1,
ricalcolabili offline; vecchie raccolte e fallimenti conservati. Cinque nuove
riletture ledger identiche e sei metadati SaaS autentici salvati.

La raccolta e conclusa; la proposta resta parziale per revisione umana del
campione, pesi dei nodi, accepted/fallback applicativi, ThreatAgent separato
e nodi runtime espliciti. Pesi/overhead/Bonus prima indicati come non misurati
sono ora documentati entro i rispettivi confini. Restano stesura manuale della
relazione e registrazione delle modifiche locali in commit; nessun commit/push
eseguito. Le sezioni seguenti conservano gli stati storici.

## Associazione delle spiegazioni corretta e collaudata: 13 novembre 2026

Su autorizzazione dell'utente, implementato l'adattamento circoscritto nel
chaincode Go esistente, esclusivamente sul repository ledger costa-thesis.
Nuovo native_explanation.go applicato nel punto RankGraph: controlla topologia,
nodi/label/candidate, archi orientati, prodotti (tolleranza assoluta 1e-5) e
concordanza di tutti i cammini su una destinazione univoca. Nessun cambio a
libgraph.so, algoritmo, score, ordine delle candidate, pesi, cammini o categorie.
Le spiegazioni ambigue/invalide sono escluse dal ranking esposto e segnalate
come unvalidated con motivo; restano integre nell'output originale.

Per ogni nuovo ranking nativo, nella stessa transazione si conservano
<graphKey>_native_output (JSON esatto) e <graphKey>_explanation_audit (metodo
native-explanation-destination-v1 e digest), oltre a ranking e annotato.
Lettura con il tool get_graph gia esistente, usando la chiave completa.
Nessun nuovo endpoint, agente o servizio. Convenzione a candidata singola
separata e invariata; elimina eventuali vecchie evidenze native su chiavi riusate.

Nuova campagna congelata prima della raccolta: 30/30 prove reali e riletture,
cinque originali/riordinati con tre repliche. Score e pesi identici nei 45
confronti e identici a quelli del 12 novembre. Tutti i 60 cammini ora associati
alla candidata raggiunta (prima 30/60): 15 spiegazioni riordinate riassociate,
15 originali conservate. Verificati 30 digest originali e 60 commit VALID nei
blocchi 89–148 con tutti i write set. Controllo live singola candidata separato
confermato; nessuna nuova esecuzione completa CAMEL.

Limiti distinti conservati: 12 against con prodotto positivo; 156/186
occorrenze di candidate senza cammini. Solo 6/15 coppie hanno explanation
identiche anche per label: nei casi 3–5 puo variare la scelta dei cammini o
della candidata spiegata, pur rimanendo l'associazione verificata. Non si
certifica invarianza dell'intero output o equivalenza al paper. Sensibilita
ai pesi, overhead equivalente e ablation runtime non misurati.

Diciassette test Go principali con sottocasi passati, inclusi i dieci output
reali archiviati e i casi ambigui/malformati. Build offline dal repository
montato in sola lettura. Immagine attiva argumentation-chaincode:explanation-20261113-r1;
binario SHA 272f2780a2b83b019bd24e39680805355232244989e65f49b516597f8311ff92.
Container precedente conservato per rollback, rete/ledger esistenti mantenuti.
A fine benchmark nuovo binario attivo con ontologia Logback invariata; nessuna
suite SaaS nello store live. Assurance SaaS ancora distinta dall'impronta reale.

1.662 file precedenti protetti invariati, incluse evidenze del benchmark
originale, Word e metadati; C1/C4-r2/C4-r3 riletti con record, provenance e
ricevute identici. Framework full e due esterni costa-thesis, head invariati.
Prossimo passo: sintesi finale delle metriche, confronti sostenibili, limiti e
procedura dimostrativa. Non ampliare il lavoro per rendere identici tutti i cammini.

[Sintesi versionata](docs/tecnica/correzione-spiegazioni-native.md),
[implementazione e deployment](output/native-explanation-fix-20261113-r1/report.md),
[nuovo benchmark](output/native-explanation-benchmark-20261113-r1/report.md),
[verifica completa](output/native-explanation-benchmark-20261113-r1/verification.json).
Le sezioni successive conservano i precedenti esiti, incluso il difetto ora
corretto nell'output adattato; nessun dato storico e stato riscritto.

## Benchmark nativo completato: 12 novembre 2026

Eseguite 30/30 prove tecniche tramite MCP stdio/SaaS/Fabric: cinque coppie di
grafi esistenti, tre repliche per originale e riordinato, 6–40 nodi. Protocollo,
input e hash fissati prima della raccolta, nessun retry di scrittura o warm-up
escluso. Raccoglitore di misura riusato dallo smoke e dalla sequenza del client;
nessuna modifica del ranking o dei repository esterni, entrambi costa-thesis.

Punteggi e pesi esattamente identici nei 45 confronti (30 fra repliche, 15 fra
permutazioni); massimi stabili, con pareggi/tolleranza dichiarati. Verificati
60 commit VALID nei blocchi 29–88 e relativi write set, 30/30 riletture da una
nuova sessione dopo ripristino del container Logback originale. Ontologia del
benchmark: client_final_ontology.owl originale, distinta dalla generata C1/C4;
stesso binario e immagine immutabile, selezione temporanea senza reset Fabric.

Nuovo limite osservato: gli score sono stabili, ma le spiegazioni non sono
invarianti. I 30 cammini degli originali hanno destinazione coerente; i 30 dei
riordinati sono associati a una candidata diversa da quella raggiunta. Archi e
prodotti numerici validi 60/60; nessuna rimappatura per far passare il controllo.
Dodici cammini against hanno prodotto positivo, limite gia noto. Solo 30/186
occorrenze di candidate hanno explanation. Controllo completo: 15/15 originali
passati, 0/15 riordinati. Nessuna patch al core, Graph.cpp non disponibile.

Mediane RankGraph originali/riordinati: circa 122/121, 152/156, 135/135,
181/190 e 266/294 ms; i valori precisi sono nella tabella del report. Tempi MCP
comprendono OWL/core, REST e consenso: C++ puro e overhead off-chain/on-chain
non isolati. Sensibilita ai pesi non valutata, API priva di pesi impostabili.
Non sono run CAMEL, né una prova di accettazione semantica delle strategie.

1.336 file protetti invariati, incluso codice, Word e metadati live; riletture
C1/C4-r2/C4-r3 identiche per record, provenance e ricevute. Dodici test numerici
del raccoglitore e Ruff passati. Nessuna suite SaaS nello store live. Risultati
assistiti e inventario storico restano immutati. Prossimo lavoro: sintesi finale
delle misure e dei confronti sostenibili, limiti e procedura dimostrativa;
l'eventuale correzione del core resta distinta da questa campagna conclusa.

[Report completo](output/native-ranking-benchmark-20261112-r1/report.md),
[sintesi versionata](docs/tecnica/risultati-benchmark-ranking.md),
[metriche e latenze](output/native-ranking-benchmark-20261112-r1/metrics.json),
[verifiche](output/native-ranking-benchmark-20261112-r1/verification.json).
Le sezioni successive conservano la cronologia precedente.

## C4-r3 completato in un unico launcher: 12 novembre 2026

L'ultimo tentativo integrale real/camel/pipeline e terminato con exit code 0,
`dry_run_completed` e `shared_finalization=completed`. Tutti gli otto nodi
del DAG originale C4-r3 sono `completed` nella stessa invocazione, senza
riprese da checkpoint esterni. Durata osservata: 1224,254 s (20 min 24 s).
I normali recuperi automatici CAMEL su qualita CTI e binding restano nel log.

Usato il runner esistente in una nuova directory con timeout LLM 600 s,
modello/context/output/temperatura invariati, fonti SDK originali e backend reali.
Nessuna modifica dei componenti, della semantica o dei risultati per ottenere
il successo. Framework full e repository esterni costa-thesis, head invariati.

Nuovo commit nel blocco 28, validation_code=0, transaction ID
`220b4df9cc71cbd8b85fd005a06b42443650016073f200a892342196c80c725c`.
Riletture indipendenti MCP di record/provenance/ricevuta e grafi verificate;
anche il rinnovo dopo rifiuto controllato 403 restituisce lo stesso record.
Backup byte per byte dei tre metadati SaaS, 789 file precedenti e metadati
live C1/C4-r2 invariati. Nessuna suite SaaS nello store live o reset Fabric.

Esito di dominio `requires_prerequisites`, `selected_strategy_id=null`,
nessuna remediation. Manca `maintenance_window`; il testo del prerequisito
`package_upgrade capability` e inoltre trattato letteralmente come distinto
dalla capacita `package_upgrade` disponibile. Questo limite lessicale resta
visibile nei risultati. Tiny-ME: abduzione 38, contrazione 0, score 62.
Ranking singola candidata con convenzione Bottalico, senza pesi BWAF calcolati.

C1 e C4 hanno ora un launcher completo con finalizzazione/rilettura; C2/C3
conservano gli assessment conclusi, con fasi native non applicabili.
Il collaudo non sostituisce benchmark nativi, repliche o i restanti criteri
scientifici della proposta. I tentativi falliti e la ripresa restano conservati.
[Report C4-r3](output/c4-collaudo-20261112-r2/report.md) e
[verifica completa](output/c4-collaudo-20261112-r2/verification.json).
Le sezioni sotto descrivono la cronologia precedente, ora superata da C4-r3.

## Ripresa C4 verificata: 12 novembre 2026

Completata la finalizzazione C4-r2 tramite ripresa CAMEL dell'ultimo nodo:
exit code 0, `dry_run_completed`, finalizzazione condivisa `completed`.
Il launcher originale resta `failed` per APITimeoutError di Ollama, con sette
nodi del DAG completati e finalizzazione gia registrata; il suo DAG non e stato
riscritto. La ripresa riusa checkpoint, NativeFinalizationSession e agente esistenti,
con timeout LLM 600 s invece di 180 s. Non e un nuovo launcher integrale riuscito.

Commit originale conservato: blocco 25, validation_code=0, transaction ID
`b5db2d62657d1c3d4931b51ef7efa254c12da1a8e594ff213ffaec782ef42639`.
Record, provenance e ricevuta identici nella rilettura MCP indipendente; grafo
originale coerente con il canonico, grafo annotato verificato. Anche il rinnovo
client dopo rifiuto controllato 403 e la rilettura con nuova identita sono passati.

Esito: `requires_prerequisites`, `selected_strategy_id=null`; manca la capacita
operativa `maintenance_window`. Tiny-ME: abduzione 38, contrazione 0, score 62.
Ranking della sola candidata con convenzione Bottalico, senza pesi BWAF calcolati.
Nessuna remediation o estensione semantica. Durate separate: launcher fallito
3385,390 s; ripresa 256,003 s. Condizioni locali e timeout conservati nei log.

Salvati i tre metadati SaaS realmente scritti; verificati invariati 550 file
precedenti, 164 file C4-r2 e i metadati live C1. Nessuna suite SaaS nello store
live, reset Fabric, modifica dei componenti o cambio branch. Framework full;
entrambi i repository esterni costa-thesis. Le misure del campione restano separate.

[Report e limiti](output/c4-collaudo-20261112-r1/report.md),
[verifica](output/c4-collaudo-20261112-r1/verification.json) e
[copertura dei nodi tra launcher e ripresa](output/c4-collaudo-20261112-r1/case-stage-verification.json).
Le sezioni successive conservano gli stati precedenti; una riuscita C4 in un
unico launcher resta non dimostrata.

## Metriche dei componenti: 12 novembre 2026

Aggiornato al 12 novembre 2026. **Prima raccolta delle metriche dei componenti completata.**

Eseguito il calcolo sul campione assistito v2 congelato, con ingressi separati
dalle etichette. L'estrazione usa la funzione di produzione del gateway OTel
identify(resource,record), non CAMEL/LangExtract. CTI: sedici nuove query via MCP
al servizio reale 127.0.0.1:18043, pin del dataset e hash del motore verificati.
Protocollo e hash del codice fissati prima delle predizioni; scoring successivo.

Risultati: 7 TP, 1 FP, 3 FN; precisione 87,50%, recall 70%, F1 77,78%; documenti
esatti 9/12. Quattro SDK originali: 4/4; otto derivati controllati: 5/8 documenti
esatti, precisione 75%, recall 50%, F1 60%. Matching 13/16 (81,25%); versioni
a tre classi 10/13 (76,92%), binarie 7/8 (87,50%). Zero errori tecnici in raccolta.
Sei test delle formule e dei casi limite passati; frazioni e conteggi verificati
indipendentemente. Nessun test SaaS o intervento sulla directory del servizio.

Errori/disaccordi conservati: vendor E05 omesso; identita parziali E06/E12
omesse; C04/C05 diventano not_vulnerable nel backend nonostante default unknown
del riferimento; C11 alias non risolto; C15/C16 restano ambiguous invece di
not_found. Queste ultime sono astensioni prudenti, non finding inventati.
Matching diretto 12/13, casi di policy 1/3. Nessun caso eliminato a posteriori.

Artefatti in output/component-metrics-20261112-r1/: risposte e audit per query,
predizioni, protocollo, metriche JSON, CSV, report e manifest. Raccoglitore/scorer
evaluation/run_metrics.py; test tests/test_evaluation_metrics.py. Nessuna etichetta,
input gold, backend esterno, Word o archivio precedente modificato. Nessuna inferenza
LLM, Tiny-ME, ranking o chiamata Fabric; C1/C4 restano nello stato precedente.
Riferimento assistito e campione piccolo: corpus manuale umano, holdout cieco e
generalizzazione statistica non dimostrati. Restano le altre misure della sezione 15.

[Risultati e limiti](docs/tecnica/risultati-metriche-componenti.md),
[report completo](output/component-metrics-20261112-r1/report.md),
[metriche JSON](output/component-metrics-20261112-r1/metrics.json),
[CSV sintetico](output/component-metrics-20261112-r1/metrics-summary.csv).

## Revisione tecnica del campione: 12 novembre 2026

L'utente ha chiesto di svolgere direttamente i controlli sulle annotazioni.
Riesaminati i 28 casi: quattro sorgenti SDK originali, dodici ingressi di
estrazione, righe e regole grezze delle tre CVE; hash completi dell'OWL da 5 GB
e dell'indice SQLite nuovamente verificati. I 33 literal OWL/SQLite concordano.
Verificati alias Maven, due identita letterali logback e vendor sintetico assente.

Congelata `evaluation/annotated-sample-v2/`, con 33 file hashati, scheda compilata
dall'assistente, rapporto caso per caso e manifest collegato alla v1 immutata.
Nessuna etichetta o ingresso modificato. Chiariti C08/C11/C16: ambiguita sotto
policy, alias documentato e vendor come vincolo; nessuna pretesa di organizzazioni
realmente diverse. Le categorie descrivono la risoluzione, non matching.status
letterale. Errori tecnici/risposte assenti/identita sbagliate non valgono come
unknown corretto. Denominatori invariati: documenti 12, matching 16, versioni
a tre classi 13, binarie 8; riportare anche i tre casi matching di policy separati.

Campione pronto per uno studio controllato con riferimento assistito verificato
sulle fonti. Non e una revisione umana indipendente, un blind holdout o un accordo
tra annotatori; human_review_completed=false. Non dichiarare soddisfatto il requisito
di annotazione manuale umana della proposta. Non chiedere all'utente di rifare la
verifica tecnica gia delegata. Nessuna inferenza, misura o accesso ai servizi;
restano da raccogliere le predizioni e calcolare le metriche. Backend, semantica
C1, Word manuali e archivi precedenti invariati.

[Protocollo v2](evaluation/annotated-sample-v2/README.md),
[rapporto](evaluation/annotated-sample-v2/review-report.md),
[scheda compilata](evaluation/annotated-sample-v2/review.csv),
[manifest](evaluation/annotated-sample-v2/manifest.json).

## Preparazione della bozza: 12 novembre 2026

Preparata `evaluation/annotated-sample-v1/`: 12 documenti per l'estrazione
(4 raccolte SDK originali, 8 variazioni sintetiche dichiarate), 10 entita gold
proposte, 3 documenti negativi e 16 query CTI. Per la versione: 5 vulnerable,
3 not_vulnerable, 5 unknown, 3 not_evaluable. Denominatori prefissati: matching
16, accuracy versione a tre classi 13, binaria 8. Niente score o predizioni.

Le annotazioni sono una bozza assistita da fonti, **non una revisione umana gia
effettuata** e non un blind holdout: il disegno usa i casi diagnostici noti.
Nessuna risposta dei servizi e usata per generare il gold. Verificato SHA del KG
originale completo e del database; 33 campi grezzi OWL/SQLite concordano.
Ingressi separati, puntatori ai literal, sorgenti copiate, `review.csv` e manifest
con 31 file verificabili. I cinque log di una build non valgono come cinque
osservazioni indipendenti; le variazioni sintetiche non sono nuovi run reali.

Importante: per CVE-2026-1225 il default e unknown; versioni fuori dalle due
regole esplicite non sono automaticamente negative. Un nome ambiguo o assente
non produce una CVE negativa. Nessun matcher, evaluator, agente o servizio e
stato eseguito; backend esterni, originali, esportazioni dell'8 novembre e Word
manuali restano invariati. Prossimo passo: revisione umana e congelamento delle
etichette in una nuova revisione approvata, poi raccolta degli output.

[Protocollo e campione](evaluation/annotated-sample-v1/README.md),
[annotazioni](evaluation/annotated-sample-v1/annotations.json),
[scheda revisione](evaluation/annotated-sample-v1/review.csv),
[manifest](evaluation/annotated-sample-v1/manifest.json),
[preparazione/verifica offline](evaluation/prepare_annotated_sample.py).

## Inventario delle metriche: 8 novembre 2026

L'utente mantiene il limite semantico di C1 e passa alla valutazione finale della
proposta, sezioni 15.1–15.5. Raccolta offline completata: 698 file univoci con
SHA-256 in 14 gruppi, 32 voci di copertura, 30 durate esplicite, 9 eventi senza
timer isolato e 42 controlli di integrita coerenti. Cinque tentativi Logback
(tre launcher completati), due riprese della sola finalizzazione e cinque tentativi
Log4j precedenti sono separati; nessuna media fra revisioni/casi differenti.

La copertura contiene 8 voci disponibili entro limiti dichiarati, 14 parziali,
6 mancanti, 3 coperte solo da test/mock e 1 non eseguita. Precisione, recall, F1,
accuratezze e overhead blockchain restano non misurati; nessun valore inventato.
Servono corpus annotato indipendente, repliche omogenee e confronti controllati.
Nuovo raccoglitore offline standard library, nessun import degli agenti o contatto
con servizi; catalogo versionato e JSON/CSV conservati in output. Nessuna modifica
ai backend esterni, alle fonti dei run o ai Word manuali; nessun nuovo esperimento.

[Guida e copertura](docs/tecnica/valutazione-metriche.md),
[report corrente r2](output/metrics-inventory-20261108-r2/report.md),
[manifest](output/metrics-inventory-20261108-r2/manifest.json),
[catalogo](config/metrics-evidence.v1.json),
[raccoglitore](evaluation/collect_inventory.py).
La prima esportazione `output/metrics-inventory-20261108/` resta conservata;
r2 aggiunge le osservazioni di decisione e usa il raccoglitore consolidato.

## Stato C1 e collaudo precedente: 7 novembre 2026

C1-r2 ha completato il launcher reale CAMEL/Ollama e tutti gli otto nodi del DAG
con `dry_run_completed` e finalizzazione condivisa `completed`.
Esito decisionale: **requires_prerequisites**, con `selected_strategy_id=null`.
Tiny-ME restituisce abduzione 38 e score 62; il controllo operativo restituisce
`requires_review`. Il completamento tecnico non attesta una contromisura accettata.
C2/C3 restano completati; C4 e i suoi tentativi di ripresa restano non completati.
[Report C1](output/case-improvements-20261106/report-C1.md),
[verifica](output/case-improvements-20261106/verification-C1.json).

Corrette pubblicazioni degli agenti, cache Gateway su scadenza/cambio certificato,
rinnovo bridge sul rifiuto auth esplicito e viste compatte dei tool finali, con
archivi completi. Verifiche: 667 Python, 169 SaaS, 25 bridge e 13 Go.
Incidente dichiarato: test SaaS eseguiti nella directory live hanno pulito
metadati locali precedenti; ledger e archivi conservati, nuovi dati C1 protetti
con backup SHA. Ulteriori test SaaS richiedono una copia isolata. Restano i limiti
semantici e scientifici dichiarati; nessuna nuova estensione richiesta.

## Workspace e ultime decisioni

- Ultima richiesta del 7 novembre: concludere il task per C1 e verificarne
  l'esito effettivo. Completato il launcher C1-r2 e le riletture; nessun altro run C4
  da avviare durante questa chiusura. C4 originale resta failed, con commit
  conservato sul ledger e copie degli output. Run/diagnostiche in
  `output/case-improvements-20261106/`; non sovrascrivere i tentativi falliti.
- Ultima richiesta del 5–6 novembre: primo collaudo reale dei quattro casi, con
  avvio Fabric dalla root del repository costa-thesis seguendo i README. Autorizzato
  l'avvio della configurazione fablo-config.json esistente dopo aver verificato che
  Docker non contenesse una rete Fabric. Rete/SaaS lasciati attivi e gestibili con
  i tool applicativi MCP; start/stop container restano comandi Fablo. Il precedente
  rinvio dei servizi e stato superato da questa richiesta esplicita.
- Decisione dell'utente dopo il consolidamento scientifico del 5 novembre:
  **concludere quanto prima, senza ulteriori estensioni**. Nessun nuovo profilo
  semantico d'azione, topologia alternativa, nodo runtime o componente da introdurre
  come requisito aggiuntivo. I limiti ALN/anello e la copertura parziale della proposta
  restano documentati; non dichiarare risolta la discriminazione semantica fra azioni.
  Priorita a scenari controllati, collaudo esistente, misure e relazione; sole correzioni
  necessarie. Servizi reali sempre a fine progettazione. La proposta di arricchimento
  semantico descritta sotto e uno sviluppo futuro, non il prossimo task.
- Vincolo ribadito dall'utente il 1 novembre: **qualsiasi integrazione nei due
  repository esterni deve essere effettuata sul branch costa-thesis**.
  Altri branch/riferimenti possono essere letti come sorgenti. Verificare il
  branch prima di ogni scrittura; nessun checkout/commit/push implicito.
- Framework `/Users/reucalion/tesi`, branch `full`, ultimo HEAD verificato `32e6dbc`
  (avanti di un commit). Pulizia nel working tree; cancellazioni spesso dovute
  a spostamenti intenzionali. Solo rimozione dal versionamento del lock Word staged.
  Nessun commit/push dell'assistente; ricontrollare Git prima di modificare.
- Dopo l'ispezione in sola lettura di `principe-thesis`, l'utente ha richiesto il
  porting selettivo sui due `costa-thesis` in `/Users/reucalion/Desktop/`:
  `agent-based-cti-argumentation-pipeline` (MCP, sorgente `4410132`) e
  `semantic-cti-ledger-argumentation` (SaaS `fablo-rest`, sorgente `023b711`).
  Modifiche esterne locali; Identity/Ubuntu, credenziali e rete preservati.
- Porting verificato: build, discovery di 19 tool, 66 test/13 suite con Fabric simulato.
  Corretti build/dipendenze e collisioni ID mediante UUID; richiesto Node >=22.12.
  Il framework non e ancora collegato. [Dettagli](docs/porting-principe-costa.md).
- Concordata la roadmap e completata la pulizia: nove documenti consolidati,
  23 guide spostate, 12 riepiloghi chat rimossi; Markdown principali da 38 a otto.
  Liberati circa 820 MiB di temporanei. Verifica: 400 test Python, Ruff senza errori,
  459 link validi; hash invariati per 160 file applicativi e 63 materiali.
  Registro: `output/pulizia-20261030/`.

## Ripresa del 31 ottobre: agenti e contratti

- L'utente ha richiesto di iniziare da contratti/backend, verificando e
  consolidando prima gli agenti e collegandoli successivamente ai servizi.
- I quattro ruoli ora condividono `thesis_agents/agents/contracts.py`: task,
  input/output, moduli prompt/tool, produttori e DAG derivato. Handler CAMEL,
  policy e attribuzioni dei tre produttori usano le stesse definizioni.
- Corretta una lacuna riprodotta: un backend Python poteva restituire finding
  con evidenza estranea. La sessione ricontrolla modelli annidati, pacchetto,
  versione, evidence ID, asset e osservazione CTI prima di memorizzare il lookup.
  Un errore non inquina la cache e non pubblica un'astensione.
- `prepare_package_verification` esposto soltanto ai profili con lookup runtime;
  prompt Strategic allineato al rifiuto del ranking vuoto con candidate presenti.
- Aggiunti 12 test su tool/handler dei cloni CAMEL, finding incoerenti, mutazioni,
  timeout, retry e blocco dei discendenti. Nessuna nuova inferenza LLM.
- Verifica finale: 412 test passati (400 iniziali), Ruff senza errori e 122
  destinazioni di link locali valide nei documenti controllati. Due warning
  di deprecazione RDFLib gia presenti. I test HTTP/MCP richiedono porte loopback,
  bloccate dal sandbox: la suite completa e passata con tali porte abilitate.
  Evidenze: `output/consolidamento-agenti-20261031/verification.json`.
- Confrontati in sola lettura i contratti SaaS/MCP nei due repository esterni.
  Restano mapping per singola CVE, grafo canonico, IRI e condizioni operative,
  identificatori/snapshot e finalizzazione. Confermati nel SaaS parsing con
  ripiego su ranking vuoto/score zero, valori semantici favorevoli predefiniti
  e conversione degli errori tecnici in rifiuti: correggerli prima del collegamento.
  [Matrice dei contratti](docs/tecnica/architecture.md#consolidamento-degli-agenti-prima-del-collegamento-saas).
- Il framework non e ancora collegato ai servizi condivisi. Le modifiche della
  sessione sono locali al framework; nessun commit/push o modifica alla rete.

## Backend SaaS/MCP: modifiche applicate il 31 ottobre

- Applicati 23 file verificati nei due repository esterni `costa-thesis`, con
  backup e controllo degli hash. Nessun commit/push; 24 file protetti invariati,
  inclusi configurazione di rete, riferimenti Git, credenziali e sorgenti CTI.
- Binding configurabili: `ARGUMENTATION_CHAINCODE=argumentation`,
  `SEMANTIC_CHAINCODE=user-registry`; default coerenti con fablo-config.json,
  deployment effettivo ancora da verificare. ExplainAffinity riceve chiave
  ontologica esplicita/configurata e i due IRI; preservato l'ordine storico
  asset/resource e contromisura/request, da verificare sul caso ontologico reale.
- Risposta nativa Go verificata: score 0..100, penalita di abduzione/contrazione,
  topPenalty e spiegazioni. Affinita esposta score/100, penalita conservate native;
  condizioni mancanti distinte dall'accettazione. Nessun servizio Bonus implicito.
- Ranking con ID/nome esatti e score finiti; nessuna sottostringa, lista vuota
  o score zero di ripiego. Conferme StoreGraph/RankGraph controllate; niente
  record decisionale dopo risposte non valide. Score di ranking non normalizzati.
- Errori HTTP/MCP espliciti: 400 input non valido, 502 risposta backend incoerente,
  503 guasto tecnico; rifiuto semantico distinto. Snapshot sconosciuto/revocato
  rifiutato, riferimenti snapshot/ontologia propagati dal bridge, timeout HTTP
  configurabile e rotte legacy allineate al REST.
- Corretta l'assenza di dotenv nel package/lock del SaaS. Digest dell'input
  calcolato prima dell'arricchimento; assurance originale conservata nella
  decisione e riletta nella provenance. Nessun verified=true inventato per
  codice non verificato o vecchi record privi di assurance.
- Verifiche su Node 22.12.0: entrambe le build, 105 test Jest/14 suite e 12 test
  del bridge. Prova effettiva REST/MCP stdio: 19 tool, ranking, get_graph,
  rilettura decisione/provenance, tre esiti semantici e guasti 502/503. Fabric
  e autenticazione simulati; nessuna nuova prova LLM o commit reale sul ledger.
- Docker daemon non raggiungibile; porte localhost 8800, 7040 e 7041 rifiutano
  connessioni. Le configurazioni esistenti indicano servizi locali e TLS.
  Node di sistema e 20.12.2: usare >=22.12 per questi componenti. Non modificati
  rete o ambiente globale. Restano ontologia/IRI reali, TLS, adapter del grafo,
  client framework stdio e finalizzazione della raccomandazione.
- Evidenze: `output/backend-contracts-20261031/` contiene patch, backup,
  manifest, test e smoke test (incluso il primo avvio fallito per dotenv).
  Runner: `tests/support/saas_contract_smoke.py`; fixture Fabric esplicitamente
  simulata in `tests/support/saas_fixture.cjs`.
  Dipendenze npm, cache, runtime Node temporaneo e build isolati rimossi dopo
  la verifica; sorgenti della copia di collaudo e risultati conservati.

## Collegamento MCP stdio del framework: 31 ottobre

- L'utente ha rinviato la verifica dei servizi disponibili alla fine della
  progettazione, chiedendo prima stdio e poi generazione/grafo canonico.
- `MCPClient` supporta HTTP e stdio tramite SDK MCP e portal sincrono compatibile
  con CAMEL. Comando/argomenti configurati dall'operatore senza shell; `cwd`
  opzionale assoluto, credenziali tramite `env_from`, stderr separato per backend.
  Nessun retry automatico o fallback locale. Test verificano la rimozione dei
  processi dopo chiusura, discovery fallita, timeout e crash.
- Profilo MVP eseguibile `config/backends.mcp-stdio-mock.json`: quattro backend
  remoti collaudati con CAMEL programmato e backend locali del processo padre
  disabilitati. I profili HTTP esistenti restano compatibili.
- Client di dominio `SharedServicesClient` e profilo
  `config/mcp.shared-stdio.example.json`: un processo/sessione per
  `rank_remediations`, `validate_countermeasure`, `get_decision`, `get_provenance`.
  Probe senza LLM: `python -m thesis_agents.mcp.shared_probe`; handshake/discovery
  con `--check-config`, chiamata esplicita con `--tool`, `--request`, `--output-dir`.
- Discovery effettiva del bridge: 19 tool, schemi di input dei quattro tool
  congelati in `thesis_agents/data/shared-mcp-schemas-v1.json`; outputSchema
  assente, risposte validate con modelli Pydantic dedicati. Envelope/azione,
  ID/nome/CVE, digest REST equivalente, snapshot, IRI/ontologia e assurance delle
  riletture controllati. Score ranking nativi preservati anche oltre 1;
  `accepted`, `requires_prerequisites`, `rejected` distinti dagli errori tecnici.
- Collaudo effettivo framework -> bridge stdio -> SaaS REST: nove chiamate,
  parita ranking REST/MCP, decisione/provenance rilette, tre esiti semantici,
  errori 502/503 e ranking malformato rifiutato. Fabric e autenticazione simulati;
  nessuna prova di commit reale o disponibilita della rete. Node 22.12.0 isolato,
  nessun cambiamento all'ambiente globale o ai repository esterni in questa fase.
- Il collegamento dei contratti nativi e completo al livello di client/probe.
  La traduzione degli artefatti MAS richiede ancora perimetro per CVE, generatore,
  grafo canonico e vincoli operativi rappresentati nell'ontologia. Non convertire
  silenziosamente il grafo mock o usare `get_provenance` come finalizzazione MAS.
- Evidenze e log, inclusa la discovery iniziale fallita per configurazione REST
  assente: `output/mcp-stdio-20261031/`. Runner:
  `tests/support/saas_stdio_framework_smoke.py`. Guida:
  [MCP strategico](docs/integrazioni/mcp-strategic.md).
- Verifica finale: 454 test Python passati, di cui 42 nuovi, Ruff senza errori,
  66 link locali controllati. Rimangono soltanto i due warning RDFLib gia presenti.
  Build dei due componenti riuscite su Node 22.12.0; hash di 49 file sorgenti delle
  copie di collaudo corrispondenti ai repository esterni. Dettagli in
  `output/mcp-stdio-20261031/verification.json`. Rimossi circa 606 MiB di runtime,
  dipendenze npm, cache e build temporanei; sorgenti, risultati e fallimenti conservati.

## Individuazione del generatore e ispezione dei grafi: 31 ottobre

- Su richiesta dell'utente esaminati approfonditamente entrambi i repository
  locali: working tree, file applicativi aggiunti/ignorati, tutti i branch locali
  e riferimenti remoti disponibili, 70 commit raggiungibili (28 pipeline, 42 ledger)
  e 236 versioni di sorgenti applicativi storici. Esaminati anche prompt, import
  AST, documenti ODT/PDF, archivio RAR e quattro pacchetti Fabric storici.
  Nessun fetch, checkout, modifica esterna o avvio dei servizi.
- Pipeline individuata in `agent-based-cti-argumentation-pipeline/app/`:
  `ProductionExtractor.extract_chunk` in `app/src/extractor/engine.py` invoca
  LangExtract per vendor/product/version e relativi attributi. Nella versione
  recente supporta Ollama/Gemini e grounding delle estrazioni nel testo.
- Le versioni piu recenti non sono nel working tree costa-thesis: main locale
  `9b68780`, origin/principe-thesis `4410132` e origin/main `090b684` contengono
  grafi per CVE e `app/tools/build_aln_projection.py`. Origin/main aggiunge
  estrattore aggiornato, metriche/e2e e anello diretto tra strategie. Riferimenti
  gia presenti sul disco, nessuna verifica dello stato remoto attuale.
- I costruttori identificati sono `build_observed_asset_axioms` (OWL),
  `build_argumentation_graphs_from_assessment_data` (grafo), `build_projection`
  (profili ALN VulnerabilityArgument/Solutions/Workarounds). Questi moduli sono
  deterministici: non trovato un generatore LLM separato di argomenti BWAF,
  supporto/attacco o pesi. La pipeline riutilizzabile e dunque ibrida.
- Trovato anche un vecchio agente Agno/Gemini in ledger.py (introdotto da
  `314bf60`, rimosso da `62c04ab`): riceveva grafi gia costruiti e orchestrava
  store/rank/get. Non generava le annotazioni o gli argomenti. Nel repository
  ledger origin/bottalico-thesis coincide con la baseline `a3dab4a`; non contiene
  un generatore LLM ulteriore.
- Prova offline sui moduli originali copiati da `090b684`: fixture sintetica,
  una CVE/tre strategie, 4 nodi, 6 archi, 11 asserzioni OWL e proiezione ALN
  ripetibile; CVE assente rifiutata e versione non valutata esclusa dall'append.
  Nessuna nuova chiamata LLM/rete/Fabric o verifica del ranking. Esempi e2e gia
  versionati esaminati separatamente come evidenza storica, incluso un ranking
  locale convenzionale per una sola strategia, da non importare nel nostro MAS.
- Ispezione preliminare dei dieci grafi baseline: la coppia 4 original/reordered
  differisce di due archi (43/41). Non usarla come prova dell'indipendenza
  dall'ordine prima di correggere una copia controllata. Topologia della pipeline
  CVE -> strategie, mentre il costruttore SaaS usa strategie -> CVE: il mapping
  canonico richiede una scelta esplicita. L'anello lessicografico e una convenzione
  tecnica del generatore recente, non una relazione di dominio dimostrata.
- Rapporto, sorgenti/versioni/hash, ricerca storica e risultati:
  [ispezione del generatore](output/generator-inspection-20261031/report.md).
  Conservati anche i tentativi falliti: fixture iniziale senza evaluated=true e
  lettura PDF Swift fallita; corretti rispettivamente la fixture e il metodo
  locale di lettura PDF, senza modificare sorgenti o toolchain di sistema.
- Prossimo lavoro: progettare il ruolo/contratto della pipeline ibrida e il
  mapping canonico, riusando moduli selezionati senza duplicare telemetria/CTI o
  il percorso SaaS condiviso. L'eventuale intenzione di richiedere un generatore
  LLM diretto di argomenti distinto dalla pipeline resta da confermare con un
  riferimento preciso; non corrisponde a un altro modulo trovato qui.

## Checkpoint canonico e porting selettivo: 1 novembre

- Implementati `thesis_agents/canonical/` e SemanticPreparationAgent. Il checkpoint
  autonomo riprende i tre artefatti MAS, verifica hash/schemi/evidenze e richiede
  binding espliciti candidata/CVE -> individuo KG. L'agente CAMEL e i cloni hanno
  soltanto get_context e prepare_argumentation, senza argomenti scelti dal modello.
  La Workforce principale conserva quattro ruoli; il raccordo e il prossimo task.
- Applicati 12 file con controllo di branch/hash e backup: 10 nuovi sotto
  `pipeline/app/semantic_preparation/` e due nel ledger (grafo 4 riordinato e README).
  Entrambi i repository su costa-thesis prima/durante/dopo l'applicazione. Nessun
  commit/push o avvio servizi. Preservati app/src, Identity/Ubuntu, MCP/SaaS,
  credenziali e rete. Cinque file originali riusati da `090b684`, con hash/manifest.
- Profilo topologico bottalico-directed-ring-v1: archi CVE -> strategia dal KG,
  anello di confronto fra strategie dalla policy del generatore, ordine canonico
  di serializzazione. Origine degli archi esplicita; polarita rinviata al reasoner,
  nessun peso BWAF inventato/importato dalle stime LLM. ID nativi KG distinti da
  quelli MAS, con tabella di corrispondenza. Il profilo non prova ancora la
  correttezza scientifica della topologia o del ranking reale.
- Copertura esatta di CVE, coppie candidata/CVE e remediation KG; verificati asset,
  software/versione/evidenza, ownership degli affected e link alle versioni.
  I verdetti CTI sono riusati; i binding rimangono configurazioni dell'operatore.
  Nessun fuzzy matching, scarto implicito, ranking locale o fallback tecnico.
- CLI `python -m thesis_agents.canonical`, modalita tool/camel. Output:
  canonical_preparation.json, frammento observed_assets.owl, ALN completo,
  ranking-requests/<CVE>.json, ingressi/richiesta/profilo e audit. KG e ALN hanno
  digest distinti; deployment_verified=false e pesi non calcolati. Restano
  vincoli operativi/IRI della validazione e corrispondenza col backend distribuito.
- Corretta la coppia 4 original/reordered (43 archi in entrambi) e il README per
  gli 11 archi del grafo 1; backup degli originali conservati.
- Verifica: 482 test Python passati, 28 nuovi, Ruff senza errori; due warning
  RDFLib gia presenti. Demo CLI contro il generatore davvero installato su
  costa-thesis: fixture sintetica, una CVE/quattro strategie, cinque nodi/otto
  archi e richieste native rilette. Test CAMEL programmato; nessuna nuova
  inferenza LLM, rete/Fabric o valutazione dei pesi.
- Evidenze: `output/canonical-preparation-20261101/`, con piano/applicazione,
  backup, manifest, demo e log anche dei test inizialmente falliti e poi corretti.
  [Guida del checkpoint](docs/integrazioni/canonical-preparation.md).

### Raccordo del checkpoint con lo Strategic nativo (1 novembre 2026)

- Aggiunto il profilo Strategic nativo in `thesis_agents/strategic/`: sessione,
  contratti, ruolo CAMEL con policy e CLI. Consuma realmente il checkpoint
  SemanticPreparationAgent; prompt e tool del ruolo in `agents/strategic_native.py`.
  Non usa lo schema MVP con score limitati a [0,1]. Il DAG principale conserva
  il percorso precedente; integrazione automatica dopo il contratto semantico.
- Sequenza per CVE: rank_remediations -> get_decision -> get_provenance, poi
  publish_native_ranking dopo copertura completa. Un processo MCP condiviso,
  grafo/richiesta immutabili risolti dal tool; il modello passa soltanto la CVE.
  Cloni e risposte testuali premature non aggirano la policy di pubblicazione.
- Preservati run/asset, CVE, associazioni ID MAS/KG, score nativi e pareggi per
  ID KG. Il SaaS non riceve un run ID MAS nel contratto attuale: la correlazione
  e nel checkpoint locale. Anche una sola candidata passa dal servizio, senza
  score convenzionale; nessuna aggregazione di punteggi tra CVE diverse.
- Verifica di richiesta/profilo/digest e tre ingressi MAS, OWL/ALN ed esportazioni;
  copie conservate e ricontrollate a ogni fase. Tenant, snapshot ID/digest e digest
  ontologico del backend sono pin espliciti dell'operatore. Non attestano da soli
  deployment del KG/ALN. Duplicati ID SaaS, rilettura STALE o dati alterati falliscono.
- Risposte native, audit e diagnostica rimangono anche in caso di errore. Nessun
  retry/fallback automatico dopo errore remoto, nessuna astensione tecnica.
  Chiamate concorrenti duplicate non possono inviare due ranking della stessa fase.
- Output `native_strategic_ranking.json`: deployment_verified=false,
  semantic_validation/recommendation=pending, provenance_scope=saas_ranking_record,
  action_execution=not_performed. La provenance del ranking non certifica la
  raccomandazione finale o il commit on-chain. Vincoli operativi e IRI rimangono
  necessari prima di collegare validate_countermeasure e selezione.
- Demo CLI sul checkpoint prodotto dal generatore esterno installato su
  costa-thesis: una CVE/quattro strategie, tre chiamate MCP native e score originali;
  server stdio effettivo, SaaS simulato. Nessuna inferenza o rete Fabric reale.
- Nessuna scrittura nei due repository esterni; entrambi verificati su costa-thesis.
  Nessun commit/push e nessuna modifica ai Word manuali.
- Verifica: 522 test Python passati (40 nuovi), due warning RDFLib preesistenti,
  Ruff e git diff --check senza errori; 185 link locali verificati. I 40 test
  nativi sono stati rieseguiti dopo il riordino finale del modulo prompt/tool.
  La suite completa usa `.venv/bin/python -m pytest -q`: il primo lancio tramite
  entrypoint pytest non risolveva services; quello in sandbox non poteva aprire
  porte loopback. Riesecuzione con permesso locale passata, log precedenti conservati.
- Evidenze, inclusi tentativi iniziali falliti, in `output/strategic-native-20261101/`.
  [Guida del profilo nativo](docs/integrazioni/strategic-native.md).

### Vincoli operativi e IRI nella validazione (2 novembre 2026)

- Esteso validate_countermeasure con operational_context opzionale nel bridge,
  inoltrato integralmente come operationalContext al SaaS. Le chiamate precedenti
  senza contesto mantengono il contratto originario. Discovery aggiornata dal
  bridge effettivo compilato: 19 tool, quattro autorizzati. Nessun tool duplicato.
- Nuovo profilo Strategic di validazione: legge ranking/preparazione e i tre input
  MAS, controlla digest/copertura, associa run/asset/CVE/ID MAS/KG e IRI assoluti.
  CLI `python -m thesis_agents.strategic.validation`, modalita tool/camel.
  Profilo operatore in `config/strategic-native-validation.example.json`, da
  compilare sul ranking gia pubblicato. Nessuna invenzione/espansione fuzzy di IRI.
- Capacita e divieti sono configurazioni esplicite dell'operatore (policy_source),
  non campi osservati di RuntimeEvidence. Il contesto conserva prerequisiti e caveat
  originali delle candidate, digest delle fonti/policy e decision ID SaaS del ranking.
  Il backend controlla tenant, stato CURRENT, CVE e presenza della candidata nel
  ranking applicativo prima di interrogare ExplainAffinity.
- Policy SaaS operational-action-policy-v1: requisiti fissi per upgrade/isolate/
  block_deployment/monitor, uniti a prerequisiti e mapping espliciti dei caveat.
  Requisiti versionati del caso di tesi, non leggi universali. I vincoli testuali
  senza mapping restano unassessed_constraints e richiedono revisione. Nessuna
  interpretazione automatica del linguaggio naturale o asserzione OWL inventata.
- Risposta: valid/status/reasoning.native restano Tiny-ME; operational descrive i
  controlli del SaaS; effectiveStatus combina rejected, requires_prerequisites,
  requires_review, accepted in quest'ordine. Un valid=true semantico non supera
  un blocco operativo. Il framework verifica il contratto senza usare un fallback.
  Tiny-ME continua a ricevere i due IRI: le liste JSON sono valutate dal SaaS,
  non presentate come vincoli inferiti dall'ontologia.
- Individuato/corretto nel chaincode il lookup che confrontava solo il frammento
  dopo #. Ora gli IRI completi (anche URN e con rendering tra <>) sono confrontati
  esattamente, senza fallback per namespace diversi. API legacy per frammenti
  univoci mantenuta; nomi locali ambigui rifiutati. Helper Go verificato su 12 casi;
  compilazione CGO/Tiny-ME e deployment reali ancora nel collaudo finale.
- Il checkpoint valida tutte le candidate in ordine nativo per CVE e conserva
  richieste, esiti, ingressi copiati, profili e audit. Modifiche degli input,
  omissioni/incoerenze del backend e guasti bloccano la pubblicazione; nessun
  retry o astensione tecnica. Cloni CAMEL e chiamate concorrenti non aggirano le fasi.
  native_strategic_validation.json lascia recommendation/shared_finalization
  pending, deployment_verified=false e action_execution=not_performed.
- Applicati 10 file sorgente/test nei due repository esterni solo su costa-thesis:
  7 ledger (4 SaaS, 3 chaincode) e 3 pipeline (bridge/schema/test). Backup/hash e
  refs verificati, nessun commit/push. Nessuna modifica ai Word manuali.
- Verifica: 562 test Python passati (40 nuovi; due warning RDFLib preesistenti),
  Ruff e diff workspace senza errori. Build Node 22 passate; 131 test SaaS e 13
  bridge passati. Le nuove righe della patch esterna non introducono whitespace;
  il diff globale pipeline conserva whitespace preesistente del porting.
- Smoke framework -> bridge stdio -> SaaS HTTP effettivi: 24 chiamate, quattro
  casi operativi da quattro candidate, condizioni/conflitti semantici, parita
  REST/MCP, IRI relativo e contesto estraneo respinti. Smoke legacy di nove chiamate
  passato. Fabric, Tiny-ME e autenticazione simulati; snapshot sintetico registrato
  esplicitamente nella fixture. Non e prova del deployment del KG/ALN o del commit.
- Evidenze in `output/operational-validation-20261102/`: manifest, stage, piano,
  applicazione, backup, patch incrementale, discovery, test e fallimenti conservati.
  [Guida della validazione](docs/integrazioni/strategic-validation.md).

## 3 novembre: selezione, DAG e switch applicativo

- Chiarimento dell'utente: il professore richiede un comando che cambi i backend
  della stessa architettura tra solo mock e servizi reali, non uno switch di branch.
  Implementato `main.py --backend-mode mockup|real`; `--mode camel|fixtures`
  resta la scelta dell'inferenza. Il percorso reale richiede CAMEL e profilo/input
  espliciti; non costruisce mock e non fa fallback. I profili storici senza il nuovo
  switch mantengono il comportamento precedente.
- `execution_profiles.py` valida il profilo `real-execution-v1`: OTel HTTP, CTI
  MCP atteso reale, SBOM fornita/OSV atteso live, preparazione Bottalico,
  snapshot/digest, bridge condiviso stdio, binding MAS/KG/IRI e policy operatore.
  Controlli locali prima dei processi: coerenza delle policy input/profilo,
  ontologia/manifest e branch costa-thesis del generatore. Nessuna disponibilita
  remota verificata. Il profilo di esempio contiene placeholder da compilare.
- `execution_runtime.py` collega i tre produttori, preparazione, ranking/riletture,
  validazione e selezione. Run ID e digest dei profili di fase sono derivati dagli
  artefatti realmente pubblicati. Il CountermeasureAgent riceve i binding configurati
  e deve preservare gli ID, senza inventare candidate per colmare un perimetro errato.
- DAG eseguibile in `orchestration/native_dag.py`: sette contratti, cinque ruoli
  di dominio (Strategic in tre fasi). E un DAG composto: Workforce CAMEL dei tre
  produttori e successivi agenti CAMEL con tool/policy native. Non una singola
  Workforce a sette worker. Le dipendenze derivano dai produttori degli artefatti;
  input e pubblicazioni sono verificati prima/dopo ogni nodo, errori bloccano i
  discendenti. `dag.json` conserva ruoli, input/output, archi e stati.
- `NativeSelectionSession` verifica l'intero checkpoint archiviato: digest,
  ranking/preparazione, profilo, backend atteso, richieste esatte, IRI, risposte e
  ordine/copertura dei tentativi. Copia e protegge gli input, non contatta servizi.
  La stessa costruzione delle richieste e riusata dalla sessione di validazione.
- Policy `first-effective-accepted-per-cve-v1`: prima `effectiveStatus=accepted`
  nel ranking nativo di ciascuna CVE, senza modificare score, pari merito o binding.
  Si mantengono tutte le validazioni anche dopo la scelta. Esiti: recommended,
  requires_review, requires_prerequisites, no_valid_strategy. Nei casi misti senza
  accettazione la revisione prevale sui prerequisiti; tutti i dettagli restano
  disponibili. Non e una nuova precedenza interna alla singola validazione.
  Un guasto tecnico/checkpoint incompleto non produce astensione o raccomandazione.
- `native_strategic_recommendation.json` conserva ogni ranking e tentativo, scelta
  per CVE e lineage locale; `status=dry_run_completed`, shared_finalization=pending,
  provenance_scope=local_artifact_lineage, deployment_verified=false,
  action_execution=not_performed. Ranking e validazione storici non vengono
  riscritti: i loro precedenti campi pending restano corretti per quella fase.
  CLI offline: `python -m thesis_agents.strategic.selection --validation-run ...
  --output ...`; modalita CAMEL opzionale con tool, senza ID scelti dal modello.
- Candidate vuote: conserva evidenza/rapporto/candidate, salta i nodi nativi e
  conclude assessment_completed con no_findings o insufficient_evidence secondo
  la copertura. Il contratto lookup-v1 esprime solo matched/unsupported:
  unsupported non viene convertito in assenza di vulnerabilita.
- Verifica: **617 test Python passati, 55 nuovi rispetto ai 562 del 2 novembre**;
  due warning RDFLib preesistenti. Ruff, pip check e diff workspace passati.
  SDK CAMEL, tool, MCP stdio e HTTP loopback effettivi; inferenza e servizi
  CTI/OSV/Fabric/Tiny-ME sintetici. Il launcher attraversa i moduli Bottalico
  installati e copiati in repository temporanei costa-thesis. Provati prima
  accettata, alternativa operativa/semantica, CVE indipendenti, prerequisiti,
  revisione, tutte rigettate, score negativi/pari merito, alterazioni e fallimenti.
- Evidenze in `output/selection-dag-20261103/`: verification.json, log completi
  e intermedi, source-snapshot, nove esempi launcher con DAG/esiti/diagnostica,
  quattro selezioni offline dai checkpoint del precedente smoke SaaS.
  [Guida e comandi](docs/integrazioni/strategic-selection-dag.md).
  Nessuna modifica ai repository esterni in questo incremento: entrambi verificati
  ancora su costa-thesis. Nessun nuovo avvio di servizi reali, commit/push o modifica
  dei Word manuali. Restano i limiti scientifici/ontologici e la finalizzazione
  condivisa elencati sotto. La verifica dei servizi rimane a fine progettazione.

## 3 novembre: pipeline confermata e ispezione della finalizzazione

- L'utente conferma di usare la pipeline ibrida Bottalico disponibile: non resta
  da cercare o concordare un diverso generatore diretto LLM di argomenti.
- Autorizzata l'ispezione approfondita per finalizzazione/provenance, con richiesta
  esplicita di non creare funzionalita da zero prima di aver controllato entrambi
  i repository e di chiedere il permesso nel caso serva aggiungere quanto manca.
- Ispezione completata senza modifiche al codice applicativo: working tree e
  file non versionati pertinenti, 15 riferimenti locali complessivi, 28 commit
  pipeline e 42 ledger, 371 versioni uniche di sorgenti/documentazione, reflog e
  ricerca di oggetti Git non raggiungibili (nessun oggetto aggiuntivo trovato).
  Nessun accesso ai servizi reali o ai repository remoti. Entrambi i branch
  esterni restano costa-thesis, HEAD/working tree/riferimenti invariati.
- Da riusare SaaSServiceAdapter, ProvenanceService, store decisionale, NetworkPool,
  rotte/bridge MCP e ArgumentationContract. Trovato anche KVContract storico con
  Put/Get generici in 01c7cae; a3dab4a lo rimuove. Pattern di persistenza utile,
  non una finalizzazione gia implementata. FinalizeNegotiation/SelectService
  attivano accordi e servizi, PerformAndStoreDiscovery salva discovery: non sono
  la raccomandazione dry-run. StoreGraph elimina i metadati estranei al grafo.
- Mancano un'operazione di finalizzazione e la persistenza backend delle validazioni
  eseguite. NetworkPool attende gia il commit valido, ma restituisce solo il payload
  e perde la ricevuta. persistDecision nasconde gli errori di scrittura. La
  provenance usa la testa del ranking e un graphId costruito, non la scelta MAS
  e la chiave GRAPH effettiva. La nuova finalizzazione deve legare il tenant
  all'identita autenticata, preservando digest e riferimenti originali.
- Probe locale del ProvenanceService esistente: cinque attivita anche senza
  validationReport; con report l'entita e scollegata. L'export opzionale toJsonLd
  riletto da RDFLib produce 1 tripla, solo Bundle, 0 entita/attivita/agenti.
  Il GET attuale restituisce il record strutturato, non quell'export: gli array
  JSON del GET non sono vuoti. Usata la build gia collaudata il 2 novembre,
  con sorgente TypeScript identico a quello corrente; nessuna nuova build/installazione.
- Rapporto, proposta circoscritta, inventari/hash, scansioni storiche e probe in
  `output/finalization-inspection-20261103/`. Proposta: estendere i componenti
  condivisi esistenti, con scrittura/lettura finale nel contratto argumentation,
  ricevuta di commit, correlazione delle validazioni, provenance corretta e nodo
  Strategic di finalizzazione/rilettura. Nessun nuovo servizio/chaincode autonomo.
  **Al termine dell'ispezione l'estensione attendeva il permesso; successivamente
  autorizzata e implementata come descritto nella sezione seguente.**
  [Rapporto e proposta](output/finalization-inspection-20261103/report.md).
  Nessun commit/push, avvio di servizi reali o modifica ai Word manuali; i 617 test
  rimangono l'ultima regressione del codice, non sono stati rieseguiti per questa ispezione.

## 3-5 novembre: finalizzazione e provenance condivise completate

- L'utente ha autorizzato l'estensione proposta dopo l'ispezione approfondita dei
  due repository e ha richiesto di terminarla. Riutilizzati SaaSServiceAdapter,
  ProvenanceService, NetworkPool, bridge MCP e ArgumentationContract. Nessun nuovo
  servizio o chaincode autonomo; nessun riuso improprio delle negoziazioni che
  modificano lo stato dei servizi.
- Aggiunti finalize_recommendation(document_json) e get_finalization(decision_id,
  finalization_id). Discovery effettiva: 21 tool; client base ancora limitato ai
  quattro precedenti, opt-in finale a sei. Schemi aggiuntivi congelati. I vecchi
  get_decision/get_provenance restano riferiti al ranking.
- Documento per CVE fissato dal checkpoint verificato: tenant/run/asset/CVE,
  decisione e chiave GRAPH effettiva, snapshot/digest ontologico, scelta MAS o
  astensione, score originali e tutte le validazioni. Otto digest SHA-256 legano
  i byte originali dei produttori, preparazione, ranking, validazione, profilo e
  raccomandazione. JSON originale preservato per evitare normalizzazioni numeriche
  diverse tra Python, JavaScript e Go. Gli artefatti sorgente restano off-chain;
  il manifesto non equivale a una firma dei produttori.
- Ranking e validazioni contestuali conservati atomicamente dal backend prima
  della risposta; errori I/O propagati. Finalizzazione ammessa soltanto con
  evidenze effettivamente registrate e coerenti. Tenant dall'identita autenticata;
  header estranei rifiutati. Record storici senza evidenze: FINALIZATION_NOT_READY.
- StoreRecommendation/ReadRecommendation nello stesso contratto argumentation:
  riusato pattern KV storico, controllo MSP, ranking su ledger, identita FIN_
  deterministica e JSON immutabili. Namespace recommendation: riservato rispetto
  ai metodi generici dei grafi. Stessa richiesta idempotente; contenuto diverso
  per la stessa identita in conflitto. Nessun retry automatico di commit incerti.
- Ricevuta: transaction ID, blocco decimale, validation code 0 e successo. API
  pubblica Gateway 1.8.0 per lo stato; readback ledger; successivo tool MCP di
  rilettura confrontato con la prima risposta e il documento originale. Cache
  Gateway isolata per MSP, utente e canale con chiave non ambigua.
- PROV-O estende il builder esistente: scelta effettiva, otto artefatti, attivita,
  produttori e ogni valutazione backend; Tiny-ME e policy operativa distinti.
  Rimosse attivita non osservate del template, graphId inventato e falsa assurance
  da snapshot attivo. JSON-LD con termini e riferimenti RDF espliciti e named graph:
  roundtrip Dataset RDFLib, 184 triple, 17 entita, 10 attivita, 10 software agent.
- NativeFinalizationSession e quarta fase Strategic nel DAG (otto nodi, stessi
  cinque ruoli di dominio): finalize -> read -> publish per CVE. Input/risposte
  immutabili, policy CAMEL/clone e chiamate reali dei tool; guasti impediscono il
  checkpoint finale, conservando diagnostiche ed eventuali record gia registrati.
  CLI dedicata per selezioni archiviate; launcher real completa la fase finale.
  Candidate vuote: finalizzazione non applicabile e backend condiviso non avviato.
- Collaudo: 640 test Python, due warning RDFLib preesistenti; 163 test Jest in
  17 suite SaaS, 19 Vitest bridge; build Node 22.12.0, Ruff e pip check passati.
  Metodi Go testati con contract-api/MockStub, inclusi MSP, serializzazione reale
  del contratto e protezione del namespace. Il boundary CGO e escluso nell'harness:
  non e una build o una prova del reasoner nativo.
- Smoke framework -> stdio -> HTTP SaaS effettivi: accettazione, alternativa,
  prerequisiti, revisione e nessuna valida; cinque record e riletture, ripetizione
  idempotente, conflitto su contenuti cambiati, header spoof rifiutato. Riavvio
  effettivo del processo backend: stessi record/ricevute, zero nuove scritture.
  Autenticazione, Fabric e Tiny-ME sono fixture: nessuna prova di deployment/live.
- Applicazione controllata: 28 file nei due repository esterni, entrambi sempre
  costa-thesis; HEAD/riferimenti invariati, originali e backup confrontati con hash.
  Framework rimasto full. Preservati Identity/Ubuntu, credenziali, rete, dati
  storici e Word manuali. Nessun commit/push, deployment o probe di servizi reali.
- Risultato esplicito: shared_finalization=completed dopo tutte le riletture;
  verification_scope=backend_reported_commit_and_readback; deployment_verified=false,
  action_execution=not_performed. Il framework non verifica indipendentemente firme
  dei blocchi o endorsement. I controlli tenant sono applicativi, non privacy tra
  organizzazioni che condividono il ledger di canale.
- [Guida](docs/integrazioni/strategic-finalization.md),
  [report ed evidenze](output/shared-finalization-20261103/report.md).
  Directory avviata il 3 novembre e completata il 5: conserva log falliti, backup,
  sorgenti collaudati, piano/applicazione, smoke e manifest di verifica.

## Consolidamento scientifico del grafo e della semantica: 5 novembre

- Riletti proposta, moduli e storia dei due repository, proiezioni ALN e risultati
  e2e gia versionati; riutilizzati parser, builder, client di test e servizi esistenti.
  Nessun nuovo generatore, reasoner, ranking o assegnazione manuale di pesi.
- Riferimento specifico verificato: Fasciano et al., 2025, *A propagation-based
  ranking semantics in Explainable Bipolar Weighted Argumentation*, DOI
  10.1016/j.engappai.2024.109767. Il grafo esplicito indica interazioni orientate;
  segno e peso spettano al core su descrizioni OWL. Ranking reale finito distinto
  da affinityScore e dallo UnitScore mock. Aggiornata la bibliografia senza
  rigenerare i Word manuali.
- Nella storia locale manca Graph.cpp: disponibili header e libreria ELF Linux
  x86-64. Firme e dati storici non attestano equivalenza del binario al paper.
  Nessuna esecuzione numerica della libreria o build CGO del reasoner effettuata.
- Cinque coppie originali/riordinate: 6/11, 8/20, 12/21, 24/43, 40/75 nodi/archi,
  stessi insiemi orientati e tutti gli ID dichiarati/asserti nella baseline OWL.
  Catalogo `config/scientific-graph-cases.v1.json` con hash e 13 archi complessivi
  con clash diretto documentabile, attesi come attacchi se il core adotta il mapping
  pubblicato. Le altre polarita non sono dedotte dall'assenza di clash.
  Ranking numerici attesi null: nessun output del servizio ricopiato come oracle.
- La policy bottalico-directed-ring-v1 e conservata e qualificata come sperimentale.
  Riordinare gli array non cambia il grafo; riassegnare etichette puo cambiare
  l'anello lessicografico. Questo prova una dipendenza topologica, non una variazione
  del ranking reale. Il fallback SaaS con direzione opposta resta legacy, escluso
  dalla qualificazione; il percorso MAS invia sempre il grafo esplicito.
- Le quattro candidate della demo hanno la stessa descrizione ALN asserita:
  il proiettore copia contesto CVE/prodotto/vendor/CWE/CVSS, senza requisiti o effetti
  distinti delle azioni. Nel caso simmetrico una semantica indipendente dalle
  etichette deve produrre pareggio; spareggio tecnico per ID non e preferenza.
  Verificata anche la presenza della coppia esistenziale/universale sui ruoli CVSS.
- Nove run storici upstream S/M/L: 162 record, 69 scorciatoie locali score 1,
  93 etichettati MCP e 81 completamente in pareggio. Sono osservazioni archiviate,
  non prove attuali. Nel caso CVE-2024-8695 due Workarounds con profili asseriti uguali
  e posizioni diverse hanno score registrati 0.9962096214 e 0.9964718819; nessuna
  attribuzione causale a effetti dell'azione.
- Corretto il client Go esistente: confronto assoluto simmetrico con tolleranza
  1e-6, nomi/score univoci e finiti, input originali/riordinati realmente equivalenti,
  errori propagati e label mancanti senza panic. Cammini forniti verificati per
  archi orientati, destinazione, C1, prodotto dei pesi (1e-5) e segno favor/against.
  Assenza di explanation conteggiata; non sono verificati C2, fading o ranking
  completo. Conservato il probe che dimostra il falso positivo del confronto vecchio.
- ExplainAffinity cached/uncached richiedono una sola penalita numerica finita e
  non negativa. Mancante, duplicata o malformata: errore tecnico, non penalita 100
  trasformata in rifiuto. Discovery legacy separata e invariata. SaaS e client
  controllano anche la formula v1 gia esistente: abduction se positiva, altrimenti
  contraction, score max(0,100-penalita), tolleranza 1e-9; nessuna formula modificata.
- Verifiche: 652 test Python (due warning RDFLib preesistenti), 167 Jest/17 suite,
  nove client Go e tre parser numerico Go; build SaaS, Ruff e pip check passati.
  Collaudo framework -> bridge stdio -> HTTP SaaS con cinque esiti, 61 chiamate MCP,
  cinque record, idempotenza, conflitto e riavvio effettivo: cinque riletture e zero
  nuove scritture. Fabric/Tiny-ME/autenticazione simulati; bridge invariato rispetto
  ai 19 test del task precedente. Nessuna verifica di disponibilita reale anticipata.
- Applicati soltanto dieci file nel ledger su costa-thesis, con backup/hash e
  controllo di branch/HEAD/riferimenti prima delle scritture. Pipeline Bottalico
  invariata, entrambi gli esterni ancora costa-thesis, framework full; nessun
  commit/push/deployment o modifica a Identity/Ubuntu, credenziali, rete o Word.
- Copertura da estendere: il canonico contiene CVE e strategie; runtime e vincoli
  nella provenance/policy non sono ancora nodi indipendenti del ranking previsti
  dalla proposta. Per preferenze fra azioni occorrono profili distinti e fonti per
  requisiti/effetti/relazioni. Il modulo corrispondente non e emerso dall'ispezione:
  estensione non implementata, schema/fonti da concordare secondo il vincolo utente.
  Versione/parametri del core, ontologia realmente caricata, ranking e binding IRI
  restano al collaudo finale. Bonus non valutato dal percorso corrente.
- [Contratto scientifico e limiti](docs/tecnica/consolidamento-scientifico-grafo.md),
  [report](output/scientific-consolidation-20261105/report.md),
  [manifest di verifica](output/scientific-consolidation-20261105/verification.json).
  Directory con sorgenti, patch, backup, cataloghi e log, inclusi i fallimenti iniziali.

## Preparazione dei quattro casi controllati: 5 novembre

- L'utente ha chiesto di iniziare dai casi e confrontarne la struttura con i mock.
  Preparati `config/controlled-cases.v1.json` e `docs/tecnica/casi-controllati.md`:
  input/fonti, variazione, esiti separati per modalita e materiale ancora necessario.
  Nessuna nuova funzione applicativa, servizio, schema di dominio o integrazione esterna.
- C1 nominale e C4 senza manutenzione riusano demo_01/demo_02; C3 riusa demo_04
  come analogo mock e la cattura CTI ambigua del nome log4j-core. C2 e un negativo
  nello snapshot, distinto dal vecchio caso di tutte le azioni vietate.
- Il mock riconosce soltanto log4j-core 2.14.1: l'input di confronto C2, con sola
  versione cambiata a 2.26.1, produce unsupported/insufficient_evidence. Non e
  no_findings e il mock non viene esteso. C2 reale riusa l'applicazione Java e le
  fonti coerenti archiviate in observed-app-sources-20261007-02, con cattura negativa
  della stessa versione, identita risolta e regole complete. Replay esplicito.
- Le catture CTI positive Apache Log4j Core 2.14.1 contengono tre finding
  (CVE-2025-68161, CVE-2026-34477, CVE-2026-34480); non forzare la CVE-2021-44228
  della fixture o i binding illustrativi del profilo reale di esempio.
- Verificati quattro run CLI mockup e quattro mapping offline delle catture:
  C1 selected/S_UPGRADE, C2 e C3 insufficient_evidence, C4 selected/S_ISOLATE.
  Controllati hash del manifest Java archiviato, JAR/SBOM, cinque record OTel,
  versione, finestra, selettore e binding con inspect_sources esistente.
  Passati i 30 test esistenti di demo, adapter CTI e fonti, senza nuovi test o codice
  applicativo; git diff --check senza errori.
- Fonti ancora da materializzare: build vulnerabile coerente C1; C4 riusa gli
  stessi dati cambiando soltanto maintenance_window; C3 con degradazione dichiarata
  dell'identita. Non chiamare quattro run reali pronti/eseguiti la sola matrice.
  Servizi reali, configurazione, digest e IRI rimangono alla fase finale.
- Esiti reali senza candidate: assessment_completed con no_findings oppure
  insufficient_evidence, fasi native skipped e finalizzazione not_applicable.
  Nessuna ricevuta inventata. C4 prova fallback soltanto se viene scartata una
  candidata precedente e accettata una successiva; non imporre ordine o ID del mock.
- Evidenze: `output/controlled-cases-20261105/report.md`, verification.json,
  source-hashes.json, copie delle fonti, quattro output completi e log. Conservato
  primo tentativo fallito del verificatore; corretto il riuso a hash identico
  della cattura condivisa C1/C4. Nessuna inferenza, nuova build o query live.

## Primo collaudo reale, rete Fabric e MCP: 5–6 novembre

- L'utente ha richiesto i primi quattro tentativi reali per rilevare problemi,
  poi precisato che Fabric va avviata dalla root del repository costa-thesis,
  seguendo i README. Docker Desktop era spento e non esisteva una rete Fabric,
  neppure arrestata. Autorizzato l'avvio della configurazione esistente.
- Avviata Docker Desktop; Fablo 2.4.1 installato nella root del ledger come nella
  guida di argumentation/schema. Build delle due immagini originali linux/amd64
  e `./fablo up fablo-config.json` dalla root costa-thesis. Nessun clone isolato
  usato per la rete; nessun prune/reset o cancellazione di dati.
- Il primo hook e fallito con BSD sed del Mac: compilato GNU sed 4.9 soltanto
  nella directory del collaudo, poi rieseguito l'hook originale con quel PATH.
  Configurazione, README, .env e compose originale preservati. Canale my-channel;
  argumentation e user-registry committed versione 1.0, sequenza 1.
- La prima vera build CGO ha trovato import strconv rimosso ma ancora necessario
  e un booleano Go da convertire esplicitamente in C.bool nel callback IRI.
  Due correzioni minime su costa-thesis, backup e patch. Ora entrambe le immagini
  compilano e sono effettivamente distribuite nella rete locale.
- SaaS compilato con Node 22.12.0 e avviato con PM2 come da guida, porta 8800,
  peer grpcs e certificato generato da Fablo. PM2 locale alla directory di output,
  senza installazione globale o modifica ai file .env. Bridge compilato sul
  secondo costa-thesis, discovery di 21 tool.
- Sei chiamate MCP reali passate: get_active_snapshot, store_graph, get_graph,
  rank_graph, get_rank_result, get_annotated_graph. Primo grafo di benchmark
  esistente, nuova chiave, autenticazione/Fabric/core nativo reali. Roundtrip,
  candidati, score finiti, clash negativo e prodotti dei cammini controllati.
  Non e ancora finalizzazione MAS/ExplainAffinity reale o prova di tutti i grafi.
- Nuovo limite osservato: il core restituisce un against con prodotto positivo,
  coerente con i pesi dei suoi archi. Il significato della categoria non e quindi
  attestato dalla semplice regola di segno dei controlli offline. Non modificato
  il binario per soddisfare il verificatore; evidenza conservata e limite aperto.
- Due build isolate del workload Java esistente, 2.14.1 e 2.26.1, con JAR caricato,
  SBOM, cinque log SDK, hash, istanza e finestra coerenti. POM originale invariato.
  C4 riusa la raccolta vulnerabile senza maintenance_window; C3 cambia il solo
  nome prodotto su una copia dei log, dichiarandola degradazione sintetica.
- CTI reale avviato in sola lettura dal database locale e3566009..., KG originale
  ritrovato in Downloads (5 GB, sha256 0ffa87d0...). Il probe MCP conferma tre CVE
  per Apache Log4j Core 2.14.1; il builder Bottalico sul KG non trova rimedi collegati
  a nessuna delle tre. Nessun binding/rimedio nuovo inventato per aggirare il blocco.
- Primo C1 interrotto da un errore nel launcher: il parametro del costruttore CTI
  era dataset_sha256 anziche expected_dataset_sha256. Corretto il collegamento;
  aggiunte due regressioni HTTP/MCP su pin corretto e digest diverso. Suite Python
  completa: 654 passati, due warning RDFLib preesistenti; quattro test Go helper.
  Build SaaS/bridge passate, sorgenti SaaS/bridge invariati e suite non rieseguite.
- Tentativi diagnostici con CAMEL, modello locale tesi-apache-qwen3:4b-32k e
  servizi CTI/OSV reali. Eseguita la Workforce dei tre produttori, senza mock o
  modello programmato. Non sono quattro run completi del launcher fino alla
  finalizzazione: C1 fallisce sulla pubblicazione di verifiche Ubuntu prive di
  evidenza; C2 completa l'assessment con no_findings e candidate vuote; C3 trova
  identita ambigua ma fallisce sulla pubblicazione. C4 fallisce in VulnerabilityAgent:
  Ollama HTTP 500 per JSON incompleto di publish_vulnerability_report anche dopo
  retry; CountermeasureAgent bloccato, vincolo operativo non ancora verificato live.
  Fallimenti non trasformati in astensioni o raccomandazioni.
- Rete Fabric, backend SaaS e CTI lasciati attivi. Gestione applicativa via MCP;
  start/stop dei container tramite Fablo. Conservare fablo-target, dati SaaS e
  runtime/PM2 locali. Nessun commit/push, esecuzione di contromisure o modifica ai Word.
- [Guida operativa](docs/integrazioni/collaudo-reale.md),
  [report](output/real-cases-20261105-r1/report.md),
  [verifica conclusiva](output/real-cases-20261105-r1/verification.json).
  Avviato il 5 e concluso il 6 novembre: directory conserva anche i fallimenti,
  sorgenti collaudati, backup, patch, log SDK e ricevute del collaudo MCP.

## Audit della copertura KG e alternative: 6 novembre

- Esaminati anche i file ignorati dei due working tree costa-thesis, le ontologie
  del ledger e i riferimenti locali origin/main e origin/principe-thesis, senza
  checkout, modifiche esterne, fetch o nuovi componenti di produzione.
- Scansione integrale del cve2owl originale di 5.062.301.486 byte, digest
  0ffa87d0ff610cd7860dc3cae4bd84e65ab223569ba19ef2f4240fba6da59350.
  Riconosciute con il formato del generatore 18.758 asserzioni di rimedio per
  16.502 CVE, 2.107 con almeno due rimedi. I conteggi sono strutturali, non
  attestano azioni applicabili o distinte. Alcuni Workarounds dichiarano assenza
  di mitigazioni. Il piccolo seed storico non sostituisce il dataset reale.
- Indice reale: 352.234 record CVE, 584.678 affected_product e 1.134.883 versioni.
  Il file omonimo Downloads e un puntatore LFS, non un secondo database; digest
  e dimensione dichiarati corrispondono al database effettivo della pipeline.
- Confermati zero rimedi per CVE-2025-68161, CVE-2026-34477 e CVE-2026-34480.
  Anche il proiettore ALN esistente, eseguito sul file originale completo senza
  arresto anticipato, rifiuta le tre CVE per assenza di Solution/Workaround.
- Eseguite 20 query diagnostiche in-process con LookupService reale e indice
  invariato; risposte validate anche da map_assessment del framework. Non sono
  chiamate MCP di rete o nuove osservazioni SDK. Commons IO, MINA, Jena e Velocity
  non risolvono la copertura congiunta CTI/rimedi; Kubernetes Java Client resta
  parziale e la CVE positiva non ha un CVSS supportato dal proiettore.
- Individuata coppia Logback-core, vendor QOS.CH Sarl: 1.5.24 produce soltanto
  CVE-2026-1225, 1.5.25 produce no_findings; identita risolta e copertura regole
  completa in entrambi. La CVE possiede un rimedio esplicito di aggiornamento e
  CVSS proiettabile; ALN generata dai moduli originali senza correzioni semantiche.
  Non e ancora verificata la nuova build/SBOM/telemetria o il manifest del JAR.
- Alternativa Plack::Middleware::Session 0.34/0.35 verificata per CTI e ALN, ma
  richiede workload Perl e un workaround fuori dalle categorie operative correnti;
  meno adatta alla chiusura rapida. Logback e consigliato per riusare il workload
  Java con adattamenti circoscritti e senza nuovo KG. Una sola candidata significa
  nessun confronto/fallback: C4 puo concludere senza upgrade accettabile quando
  manca maintenance_window. Nessuna sostituzione del protocollo gia applicata.
- Se fosse necessario conservare Log4j, alternativa da discutere: supplemento
  KG minimo con fonti ufficiali, IRI, provenance e nuovo snapshot verificato;
  originali preservati. Nessun arricchimento implementato o nuova estensione
  autorizzata. Conservare il limite senza raccomandazione e corretto, ma non
  sostituisce la prova del percorso positivo.
- Nessuna modifica a sorgenti applicativi/esterni, rete o ledger. Audit e prove
  in [output/kg-coverage-20261106/report.md](output/kg-coverage-20261106/report.md).
  Da risolvere: scelta finale del caso, identita osservata e binding/distribuzione
  nativa, affidabilita delle pubblicazioni LLM e run completi con ricevute.

## Miglioramenti e verifica C1: 6–7 novembre 2026

- Riusati Logback-core 1.5.24/1.5.25 e il rimedio CVE-2026-1225 gia nel KG,
  senza arricchimenti o nuovi profili d'azione. Fonti reali in
  `output/case-improvements-20261106/sources/`; v1 controllato resta immutato,
  protocollo attuale in `config/controlled-cases.v2.json`.
- Pubblicazione CTI acquisita con chiamata esplicita senza argomenti; controlli
  originali di snapshot/evidenza/immutabilita preservati. CountermeasureAgent
  deve pubblicare anche strategies=[]; nessuna richiesta Ubuntu senza contesto.
  Candidate incompatibili con binding/CVE rifiutate prima del commit.
- OWL originale hashato in streaming. Ontologia ALN + asserzioni osservate
  riusate, SHA 83b4f962..., distribuita e riletta; Tiny-ME reale: abduzione 38,
  contrazione 0, score 62, requires_prerequisites. Resta un limite semantico.
- C++ SIGSEGV su una sola strategia: portata la convenzione esistente Bottalico
  origin/main 090b6844...::_single_strategy_outcome. Metodo e fonte espliciti;
  score 1 convenzionale, weightsComputed=false, nessun cammino inventato.
- Correzioni su costa-thesis: CachedNetwork.gateway.close() su scadenza;
  chiave cache include SHA del certificato per associare identita e firmatario;
  bridge rinnova una sola volta dopo l'esatto rifiuto auth prima dell'esecuzione.
  Timeout, ACCESS_DENIED e guasti backend non vengono reinviati automaticamente.
- C4 ha evidenziato il token opaco SaaS (TTL 600 s), poi il riuso improprio del
  firmatario dopo nuovo enrollment. Ricevute CAMEL ora in vista ID/digest/commit;
  get_context e documenti registrati restano integrali. Due regressioni dedicate.
- Suite eseguite: 667 Python, 169 SaaS/17 suite, 25 bridge/3 file, 13 Go.
  La suite SaaS usa clearStore su directory predefinite in alcuni test: eseguirla
  nella directory live e stato un errore operativo e ha rimosso metadati locali.
  Non ricostruire evidenze backend inventate per mascherarlo. Ledger e archivi
  del framework conservati; prova di lettura del record C4 in
  `ledger-C4-readback-after-metadata-loss.json`. C4 non e completato.
- Docker recuperato senza reset/prune/volumi cancellati dopo esaurimento swap;
  C1-r1 interrotto e conservato. Binario nativo recuperato da sorgenti reali
  montati read-only sul builder integro; hash confrontato con il container.
- C1-r2 concluso: launcher real/camel/pipeline, otto nodi completati, commit e
  rilettura verificati. Esito requires_prerequisites; nessuna scelta accettata.
  Backup dei nuovi metadati SaaS C1 con hash. Report C1 e manifest sono i
  riferimenti correnti; non dichiarare completati C4 o tutti i criteri nominali.
- Framework full; due repository esterni costa-thesis. Nessun commit/push,
  nuova UI o modifica ai Word manuali. Le sezioni precedenti sono cronologia.

## Indicazioni del professore

- Riutilizzare servizi, rete/chaincode, dashboard e casi di argumentation esistenti.
  Strategic -> MCP/REST di dominio -> SaaS -> Fabric; dettagli infrastrutturali nel backend.
- Adapter BWAF canonico: semantica nodi/archi, supporto/attacco, origine dei pesi
  e ranking atteso espliciti. Nessun ranking/reasoner/provenance parallelo.
- Integrare la pipeline Bottalico LLM per annotazioni/argomenti come agente.
  Ispezione completata: pipeline e moduli individuati; l'LLM estrae asset e le
  fasi OWL/grafo/ALN sono deterministiche. Il 3 novembre l'utente ha confermato
  l'uso di questa pipeline disponibile; non serve un diverso generatore diretto.
- Tiny-ME dietro validazione di dominio con condizioni, conflitti e spiegazione.
- Demo dry-run: strategia raccomandata, mai dichiarata applicata; commit e rilettura
  verificati oltre al transaction ID.

## Stato funzionale

Quattro agenti CAMEL/Ollama nel percorso mock; preparazione canonica aggiuntiva
e quattro fasi Strategic nel DAG nativo composto, fino alla finalizzazione per CVE.
Switch applicativo mockup/real indipendente dai branch e dall'inferenza.
OTel/CTI e SBOM/OSV disponibili in profili distinti; caso Java con fonti della build.
Apache: identita v2 risolta, 120 CVE Ubuntu (34 fixed, 28 not_affected,
46 potentially_affected, 12 unknown); quattro richieste su 58 CVE uniche, non strategie.
Stato runtime storico non verificato: `insufficient_evidence` legittimo.
Ollama r1 fallito; r2 con audit, due retry, 1.284,92 s e 28 richieste; nessuna remediation.
PROV-O riletto da archivio su file; BWAF/Tiny-ME/ledger reali ancora aperti.
Gateway Fabric sperimentale e chaincode PROV-O separato conservati per test/confronto,
fuori dal percorso principale. [Esperimenti](docs/esperimenti.md).

## Prossimi passi ordinati

1. C1 e completato tecnicamente e documentato; valutare i limiti decisionali
   effettivi senza forzare l'accettazione o introdurre nuove estensioni.
2. C2/C3 completati. C4 resta distinto e non completato; i suoi dati ledger sono
   conservati, i metadati SaaS precedenti richiedono ripristino o un nuovo run.
3. Consolidare misure sostenibili e relazione; riusare la dashboard esistente.
   I Word manuali restano sotto controllo dell'utente. Nessun nuovo profilo
   semantico d'azione o topologia richiesto per la chiusura concordata.
4. Non eseguire test SaaS nella directory live. Conservare il backup C1, i
   dati Fabric e le directory usate da servizi, runtime e montaggi ontologici.

[Report conclusivo C1](output/case-improvements-20261106/report-C1.md).

## Conservazione e letture mirate

Non sovrascrivere/rigenerare `docs/materiali/relazione.docx` e
`docs/materiali/relazione-aggiornata-20261029.docx`: revisioni manuali.
Lock Word conservato sul disco, escluso da Git; binari invariati nella pulizia.
Non eliminare snapshot, log LLM o run falliti in `output/`, assenti nei cloni.
`output/porting-principe-costa-20261030/` conserva patch, backup, manifest e risultati;
dipendenze, cache, runtime Node e copie temporanee del collaudo sono stati rimossi.

[Indice](docs/README.md), [stato](docs/stato-progetto.md),
[architettura](docs/architettura-implementata.md), [codice](docs/reading-guide.md).
Guide in `docs/integrazioni/`, approfondimenti in `docs/tecnica/`, storia in `docs/archivio/`.
Vecchio piano MCP assorbito nella roadmap, cronache in `docs/esperimenti.md`;
originali recuperabili da Git `32e6dbc`.
