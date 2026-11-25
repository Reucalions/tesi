# Prerequisiti del testbed verificati — 19 novembre 2026

Completata la verifica infrastrutturale iniziale della roadmap. Il profilo Costa
è stato generato e controllato con Fablo reale, e le tre immagini sono state
costruite dai sorgenti correnti. **Il nuovo testbed non è stato avviato**:
la scelta del caso e dell'ontologia contestuale resta il prossimo task del giorno 1.
Entrambi i repository esterni sono rimasti su `costa-thesis`, senza commit,
push, fetch o modifiche a HEAD/riferimenti.

Aggiornamento successivo dello stesso giorno: completata la
[verifica semantica preliminare del caso Plack](caso-plack-verifica-semantica.md).
Il caso può proseguire nei raccordi applicativi; il nuovo testbed resta da avviare.

Aggiornamento del 21 novembre: avviato il testbed separato e i
[servizi Plack](plack-servizi-attivi.md), con nuova build SaaS per policy v2.
La descrizione sotto conserva le verifiche infrastrutturali del 19 novembre.

## Compatibilità Fablo risolta

Scaricati e confrontati schemi e launcher ufficiali delle release
[2.4.1](https://github.com/hyperledger-labs/fablo/releases/download/2.4.1/schema.json)
e [2.4.3](https://github.com/hyperledger-labs/fablo/releases/download/2.4.3/schema.json).
I due schemi differiscono soltanto nella costante dell'URL `$schema`; i launcher
differiscono soltanto nella variabile di versione. Il launcher locale coincide
con quello ufficiale 2.4.1.

Il profilo conserva quindi **Fablo 2.4.1** e usa lo schema corrispondente.
La generazione con l'immagine locale Fablo è riuscita sia nella prova isolata
sia nella destinazione definitiva, producendo 32 file. Non è necessario
sostituire il launcher della rete precedente per questo perimetro.

## Profilo che può affiancare la rete storica

Percorsi nel repository ledger Costa:

- `testbed/coexistence.py`: preparazione, generazione protetta, patch e verifica;
- `testbed/coexistence/`: configurazione Fablo, compose, Prometheus, manifesti e guida;
- `testbed/fablo-target/`: artefatti Fabric generati, esclusi da Git.

Topologia: Org1/Org2 con due peer ciascuna, un orderer, Fabric 2.5.5 e canale
`consortium`. Il dominio **costa.test**, il progetto **costa_cti_consortium** e
l'offset host **30000** separano nomi e porte dalla rete storica. Le porte sono
pubblicate su localhost; verificata anche la disponibilità di 8801/8802, 9090/3000.
Tutte le 25 porte del profilo risultavano libere al controllo.

La generazione reale ha confermato il difetto upstream nei comandi di avvio
CCaaS per Org2. Il nuovo helper ricava il container e la porta corretti dai
package generati, ottenendo otto istanze distinte per quattro peer e due contratti.
Corregge inoltre l'MSP del relativo processo CCaaS. I campi extra upstream
`environment`, `resources` e `env` sono accettati dallo schema ma non trasferiti
dal generatore: il profilo li rimuove e imposta i parametri peer necessari nei
file effettivamente generati. Non vengono rivendicati limiti di memoria ignorati.

Il marker di generazione verifica gli hash. Il helper rifiuta una generazione
su un target già presente, le sovrascritture del profilo e l'uso del target
Fabric storico. Il solo file preesistente modificato è il README del testbed,
con backup; tutti i sorgenti applicativi e le correzioni Costa sono invariati.

## Immagini costruite e controllate

| Componente | Nuova immagine | Piattaforma |
| --- | --- | --- |
| Tiny-ME / user-registry | `costa-cti-user-registry:20261119` | linux/amd64 |
| Argumentation | `costa-cti-argumentation:20261119` | linux/amd64 |
| SaaS | `costa-fablo-rest:20261119` | linux/arm64 |

Build concluse con exit code 0. Manifesti degli input, digest delle immagini e
label di origine sono conservati e verificati. I tag precedenti non sono stati
sostituiti. Controllati in container temporanei senza rete i digest dei binari,
la libreria nativa, Node 22.12.0 e il caricamento automatico delle sette
dichiarazioni del piccolo vocabolario D3FEND.

L'ontologia di base presente nella nuova immagine argumentation ha digest
`688c1944633cb03e24f503d8905c843d5ce771f6dc0aabc0b4d508b03f154625`.
Non equivale all'ontologia contestuale C1 e non viene presentata come caso
positivo già qualificato. Il collegamento D3FEND al percorso canonico è ancora
un task della roadmap.

## Riscontro sulla rete già attiva

Sole query Fabric hanno confermato `my-channel`, `argumentation` e
`user-registry` versione 1.0/sequenza 1. Il binario attivo e `libgraph.so`
coincidono con gli hash documentati nel collaudo del 13 novembre.

L'ontologia riletta tramite `ReadOntology`, chiave
`controlled-logback-83b4f9629816003e`, è identica nei 9280 byte al file montato
nel servizio argomentativo: SHA-256
`83b4f9629816003ed30eeab4b541d35450a4f39cf4efe317879ac019884e9ee9`.
La query aggiuntiva `ReadTBoxStatus` non trova il relativo stato TBox: l'esito
è conservato, non sostituito con metadati ricostruiti. La lettura del contenuto
ontologico è riuscita; il protocollo di registrazione del nuovo caso va fissato
quando si sceglieranno ontologia e snapshot.

Gli endpoint metrici del peer e dell'orderer storici rispondono HTTP 200. Il SaaS
risponde richiedendo l'autenticazione. Questo non prova la raccolta delle metriche
dei quattro nuovi peer o dei run CAMEL: i nuovi servizi non sono avviati.

Alla chiusura sono invariati tutti i 17 container preesistenti, quattro reti,
20 volumi e le immagini precedenti. Il ledger conserva altezza **203** e gli
stessi hash dei blocchi. Nessun avvio/stop/reset della rete, nuova transazione,
inferenza o suite SaaS negli store live. Verificati invariati 870 file preesistenti
del ledger salvo il README intenzionalmente aggiornato, 88 della pipeline,
38 materiali storici e i quattro file verificati della relazione breve.

## Ripresa operativa

Dalla root del repository ledger su `costa-thesis`:

```sh
python3 testbed/coexistence.py check
```

La generazione è già completata: non ripeterla sulla stessa destinazione.
L'avvio futuro del nuovo Fabric userà lo script generato nel target separato,
come indicato nel README del profilo; `./fablo up` dalla root continua a riferirsi
alla rete storica.

Il prossimo passo è scegliere **un caso CTI con due/tre alternative documentate
e profili semantici adeguati**, fissando chiave/digest ontologici, snapshot e
contesti dei due tenant. C1 rimane condizionato e non dimostra una selezione
accettata. Solo dopo si potrà distribuire il nuovo testbed e collegare le due
comunità CAMEL, senza modificare score o costruire accettazioni artificiali.

[Evidenze, manifesti e log](../../output/testbed-prerequisites-20261119/README.md).
