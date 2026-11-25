# Plack: sintesi sperimentale — 24 novembre 2026

Concluso il punto 8 della [roadmap](../roadmap-plack-attuale.md): **12 slot
osservati, 11 workflow completati, uno slot con budget esaurito e 16 tentativi
complessivi**. L'utente ha scelto di mantenere il codice fissato e includere
i fallimenti. La chiusura della raccolta non equivale a dodici workflow riusciti.

Il [PDF di tre pagine in PT Sans](../../evaluation/plack-comparison/results-20261124/figures/sintesi-sperimentale.pdf)
presenta gli esiti e le misure principali. Il
[pacchetto dei risultati](../../evaluation/plack-comparison/results-20261124/README.md)
conserva JSON, CSV, grafici, ricevute e manifest dei digest. Le tracce integrali
sono in `output/plack-replications-20261124/`; il
[protocollo](../integrazioni/plack-repliche-comparative.md) descrive preparazione,
ordine dei run, budget e variazione autorizzata della regola di arresto.

## Disegno e perimetro

La raccolta comprende due tenant × due modalità × tre ripetizioni, in processi
nuovi e in sequenza. Il caso è CVE-2025-40923 su
`Plack::Middleware::Session` 0.34. A consente l'upgrade; B lo vieta e permette
la configurazione di un generatore di session ID sicuro. Il catalogo operatore
contiene soltanto `S_PLACK_UPGRADE` e `S_PLACK_SECURE_SID`.

Entrambe le modalità riacquisiscono via HTTP/MCP le stesse osservazioni SDK
registrate, preparano l'ingresso dal KG e usano gli stessi servizi di ranking,
validazione, selezione e finalizzazione. Fabric resta accessibile attraverso
MCP → SaaS: l'orchestrazione non ne modifica direttamente il core.
CAMEL usa realmente il modello locale `tesi-apache-qwen3:4b-32k`, temperatura
zero e contesto 32.768; la baseline deterministica non richiede inferenza.
Il precaricamento comune del modello è fuori dal timer. Cache dei prefissi e
cache del sistema operativo non sono svuotate.

Snapshot `urn:costa:plack:snapshot:v2:0202bc974230e8a5`, catalogo, profili,
prompt, modello e sorgenti di esecuzione rimangono fissati. Il protocollo ha
SHA-256 `8086c821709214c80c799beed3331c275b861af35cbf1a552d4fd8240234be5d`;
la politica di continuazione ha SHA-256
`759c19aadda0ca50101a6312f3603b1e037f54c4de28c90a7fcf3a3fa0e17579`.
Questa seconda politica permette di passare allo slot successivo dopo tre
tentativi falliti; non cambia launcher, input o limite dei tentativi.
Nessun quarto tentativo è stato avviato e nessuna scelta completata è stata
scartata per ripetere la prova. Le azioni rimangono in dry-run.

## Esiti osservati

Le durate e le risorse della tabella sono **condizionate al completamento**.
Il timer del workflow è monotono; gli n effettivi sono espliciti.

| Tenant | Modalità | Successi al primo tentativo | Workflow conclusi / slot | Mediana workflow (s) | Min–max (s) | Mediana chiamate LLM | Tool per workflow | Mediana picco RSS (MiB) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | Deterministica | 3/3 | 3/3 | 198,07 | 197,40–201,14 | 0 | 26 | 119,17 |
| A | CAMEL | 2/3 | 2/3 | 1.964,12 | 1.948,25–1.979,99 | 41,5 | 27 | 165,11 |
| B | Deterministica | 3/3 | 3/3 | 202,82 | 200,22–206,16 | 0 | 26 | 118,25 |
| B | CAMEL | 2/3 | 3/3 | 2.129,49 | 2.052,72–2.170,26 | 41 | 27 | 202,19 |

La baseline completa 6/6 slot al primo tentativo; CAMEL ne completa 4/6 al
primo tentativo e 5/6 entro il budget. Complessivamente sono 10/12 successi
iniziali e 11/12 slot completati. I cinque tentativi falliti rimangono nel
dataset: due errori di tool calling e tre esiti legati all'ambiente o alla
sua riparazione. Questi conteggi non stimano l'affidabilità intrinseca delle
modalità, perché l'esposizione alle interruzioni non è bilanciata.

Le undici scelte concluse rispettano tutte le policy. A seleziona l'upgrade
in cinque workflow; B seleziona il generatore sicuro in sei. Le due candidate
hanno lo stesso score nativo, `0.9803590774536133`: l'ordine stabile per ID
presenta prima l'upgrade. A accetta entrambe e sceglie la prima; B rifiuta
l'upgrade sia semanticamente sia operativamente e valuta la successiva.
Il fallback è quindi osservato senza alterare score o grafo.

Tra i cinque workflow CAMEL conclusi, quattro recuperano un errore di
pubblicazione del CountermeasureAgent attraverso un retry interno del
coordinatore; uno termina senza retry. Le richieste logiche LLM sono 39–42
per completamento. Questi recuperi interni sono distinti dai nuovi tentativi
completi dello slot e dai retry di trasporto SDK/HTTP, non misurati.

## Fallimenti e condizioni dell'ambiente

| Slot/tentativo | Esito e trattamento |
| --- | --- |
| CAMEL A r2, a1 | Docker viene spento dall'utente. Pubblicazione nativa al blocco 73 presente, ma rilettura finale e workflow non conclusi. La ricevuta è confermata dopo la raccolta; il tentativo resta fallito. |
| CAMEL A r2, a2 e a3 | VulnerabilityAgent descrive la pubblicazione nel testo senza emettere la chiamata al tool. Il controllo del contratto blocca le fasi dipendenti dopo i retry interni. Slot esaurito dopo tre tentativi. |
| CAMEL B r2, a1 | Il ripristino iniziale omette le due CA dei tenant; la nuova sessione MCP non completa l'enrollment e il ranking incontra un errore HTTP. È un errore ambientale dell'operatore, distinto dal tool calling. |
| CAMEL B r2, a2 | Interruzione esplicita per ripristinare le CA a controller fermo. Manifest, metriche e richiesta SDK incompleta conservati; il tentativo conta nel budget. |
| CAMEL B r2, a3 | Dopo il ripristino delle CA e due riletture autenticate tra finestre misurate, il nuovo tentativo completa il workflow. |

Il client congelato richiede l'enrollment per ogni nuova sessione: lo stato
delle CA e il successo dopo il ripristino sostengono la diagnosi ambientale.
La traccia originale dell'errore HTTP è generica; non contiene un corpo di
risposta che da solo dimostri la causa. Non si attribuisce questo episodio
a un difetto del ranking o a un ritardo di propagazione Fabric.

La campagna attraversa tre condizioni: 32 container attivi prima dello
spegnimento, 18 nel ripristino incompleto, 20 dopo il riavvio delle due CA.
Tutti i 57 container rimangono nell'inventario; rete storica, CLI e vecchie
versioni restano spenti. Queste condizioni limitano il confronto dei tempi.

Gli eventi metrici mostrano anche scarti tra orologio civile e monotono in
due workflow CAMEL B. Per r2 a3 la finestra osservata è 5.878,51 s civili
contro 2.170,35 s monotoni, con scarto di 3.708,17 s; per r3 a1 è
10.169,49 s contro 2.129,59 s, con scarto di 8.039,90 s. Sono compatibili
con sospensioni del computer; la causa non è verificata indipendentemente.
La soglia diagnostica di cinque secondi è definita a posteriori e non serve
a escludere run. Le finestre dell'osservatore sono distinte dal timer del
workflow e dall'intero processo launcher: i valori non hanno estremi identici.

Per B CAMEL la mediana civile dell'intero launcher è 5.880,71 s; quella del
workflow monotono è 2.129,49 s. I CSV conservano entrambe. Nel tentativo
interrotto per riparare le CA il tempo civile del controller include la pausa
dell'operatore: `launcher_wall_seconds` resta null e il tempo osservato del
controller è conservato separatamente. Non si presenta la raccolta come
benchmark ininterrotto in condizioni identiche.

## Costi di tutti i tentativi

Le somme seguenti includono anche i fallimenti e sono distinte dalle mediane
dei soli successi. Le durate sono la somma dei timer monotoni dei workflow,
non il tempo civile totale della campagna.

| Tenant | Modalità | Tentativi | Somma workflow (s) | Chiamate LLM | Chiamate tool |
| --- | --- | --- | --- | --- | --- |
| A | Deterministica | 3 | 596,60 | 0 | 78 |
| A | CAMEL | 5 | 6.384,98 | 148 | 94 |
| B | Deterministica | 3 | 609,20 | 0 | 78 |
| B | CAMEL | 5 | 7.107,91 | 160 | 102 |
| Totale | Entrambe | 16 | 14.698,69 | 308 | 352 |

Le tracce SDK registrano almeno 3.142.809 token di prompt e 26.319 di
completamento. La richiesta interrotta di B r2 a2 non ha risposta con usage:
il totale reale resta ignoto. I 68.265 token prompt e 1.240 completion delle
altre dodici richieste dello stesso tentativo sono inclusi come consumo
osservato, con `token_counts_complete=false` e una richiesta ignota.
I token prompt sono conteggi del provider e non quantificano il costo
computazionale effettivo della cache.

Sono registrati 186 errori di campionamento Fabric: 172 nel tentativo colpito
dallo spegnimento e 14 nei workflow conclusi. Gli estremi prima/dopo delle
finestre sono verificati separatamente; nessun timeout è sostituito con zero.
La RSS riguarda launcher e discendenti: esclude il server Ollama già avviato,
SaaS e peer. La somma dei contatori dei quattro peer non misura transazioni
uniche e le finestre condivise non forniscono attribuzione esclusiva al tenant.

## Verifiche e contributo dimostrato

I controlli dopo la raccolta verificano sorgenti identici, profili/catalogo,
grafi, score, validazioni e scelte. Sedici identità di processo e dieci
comunità CAMEL rimangono distinte, con agenti, memorie e artefatti separati.
Undici finalizzazioni sono rilette tramite nuove sessioni MCP e ripubblicate
in modo idempotente; entrambi i tentativi di finalizzazione cross-tenant
sono rifiutati. La ricevuta parziale al blocco 73 è riletta separatamente.
La replica deterministica A r2 usa come riferimento funzionale un altro
completamento CAMEL A: non viene inventata una coppia temporale con il run fallito.

Le finalizzazioni dei workflow conclusi occupano i blocchi
58, 61, 64, 67, 70, 76, 79, 82, 85, 88 e 91. I quattro peer Costa sono
concordi all'altezza 92. La rete storica è mantenuta spenta: 203 è l'ultima
altezza verificata, non una nuova lettura. Immagini, mount, reti, libreria
nativa, ontologia e tre gateway fonte sono verificati; la rappresentazione
Docker di tre campi DNS vuoti passa da null a [], con configurazione esatta
rispetto allo snapshot del ripristino. La causa di questa differenza di
rappresentazione non è verificata; non contiene nuovi valori DNS.

Il feedback precedente è riletto fuori dalla coorte: versione 1.0.1 e commit
originale al blocco 42, contenuto invariato. Non viene creato un nuovo ciclo,
né modificato il ranking. Grafana verifica 18 pannelli, sei target e tutti
i 16 tentativi sotto `scope=comparative_replication`; gli import storici e
i collaudi metrici rimangono separati.

Rispetto ai tre punti del professore, il dimostratore sostiene: comunità
separate con policy differenti; confronto reale con percorso deterministico;
due contromisure alternative e fallback sulla seconda per B. CAMEL aggiunge
revisione motivata e coordinamento osservabili, con recuperi e costi maggiori
in questo campione. Le prove non mostrano un miglioramento della qualità
decisionale: il catalogo è fissato e gli esiti dei completamenti coincidono
con quelli deterministici. Non dimostrano generazione libera di strategie,
apprendimento dei pesi o efficacia operativa dei rimedi.

Un solo caso e tre osservazioni primarie per cella, ambiente non uniforme,
cache non controllate e latenze condizionate al successo consentono una
valutazione descrittiva. Non si stimano significatività statistica, consumo
energetico o overhead causale isolato di CAMEL/Fabric. La separazione
applicativa dei tenant non implica riservatezza dagli amministratori dei peer.

## Riproduzione

`primary-attempts.csv` mantiene tutte le dodici osservazioni primarie;
`attempts.csv` e `records.json` comprendono i sedici tentativi.
`statistics.csv` distingue first_attempt, completed e all_attempts, con n,
mancanti, media, mediana, estremi e deviazione standard campionaria.
`timing-observations.csv`, `candidates.csv`, `phases.csv`, `tools.csv` e
`mcp.csv` rendono ispezionabili scarti temporali e percorso decisionale.

```sh
python3 evaluation/plack-comparison/reproduce.py \
  --results evaluation/plack-comparison/results-20261124 \
  --output /tmp/plack-offline-check-new
```

Il ricalcolo controlla i digest e le statistiche senza Ollama, MCP o Fabric.
L'audit finale conserva esiti dei test, integrità degli artefatti storici e
branch: servizi su `costa-thesis`, framework su `full`, HEAD invariati.
Le prove sono chiuse con un manifest SHA-256; non occorre una nuova
raccolta per chiudere il punto 8 nel perimetro scelto dall'utente.
