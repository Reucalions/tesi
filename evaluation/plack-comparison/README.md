# Confronto Plack: raccolta e sintesi riproducibile

Strumenti del punto 8 della [roadmap](../../docs/roadmap-plack-attuale.md).
La campagna del 24 novembre è conclusa: 12 slot osservati, 11 workflow
completati, uno slot esaurito e 16 tentativi. [Sintesi](../../docs/tecnica/plack-sintesi-sperimentale.md)
e [risultati/PDF](results-20261124/README.md).
Il [protocollo](../../docs/integrazioni/plack-repliche-comparative.md) definisce
due tenant × due modalità × tre ripetizioni, codice e input fissati, ordine
seriale e trattamento esplicito di fallimenti, recuperi e misure mancanti.

Le tracce integrali della campagna sono in
`output/plack-replications-20261124/`. Il protocollo e il digest sono congelati
prima dei run; le prove storiche e il feedback rimangono fuori dalla coorte.
Le statistiche descrivono un unico caso e non sostengono generalizzazioni o
significatività statistica con tre osservazioni per cella.

| Strumento | Funzione |
| --- | --- |
| `examples/observed-plack/prepare_replications.py` | Fissa protocollo, ordine, input, sorgenti, branch/HEAD e digest |
| `examples/observed-plack/run_replications.py` | Avvia processi nuovi in sequenza, conserva ogni tentativo e permette la ripresa senza sovrascritture |
| `verify_runs.py` | Verifica artefatti tipizzati, equivalenza degli esiti, isolamento, tracce SDK e ricevute rilette tramite nuove sessioni MCP |
| `continue_collection.py` | Usa i launcher congelati e registra gli slot esauriti, proseguendo sui dodici slot dopo la scelta esplicita dell'utente |
| `analyze.py` | Produce record individuali, CSV, statistiche descrittive e una prima sintesi Markdown |
| `plot_results.py` | Produce figure PNG/SVG/PDF e sintesi PDF usando PT Sans, lo stesso font dei materiali del progetto |
| `reproduce.py` | Controlla i digest e ricalcola statistiche e CSV senza servizi o inferenza |

La latenza principale di un run è `workflow_seconds`, distinta dal tempo
esterno del launcher. Le latenze dei completamenti sono condizionate alla
conclusione: la sintesi riporta anche tasso di completamento al primo
tentativo e tutti i costi osservati, inclusi i fallimenti. Ogni statistica
conserva il numero di valori osservati e dei mancanti. Zero misurato e dato
ignoto restano distinti.

Il precaricamento comune del modello usa un prompt vuoto e viene verificato
prima di ogni tentativo, fuori dal timer; non rappresenta una richiesta di
inferenza della baseline. La cache dei prefissi non è svuotata. API primarie:
[generate](https://docs.ollama.com/api/generate),
[stato dei modelli](https://docs.ollama.com/api/ps).

Raccolta di una nuova campagna, con cartella nuova e testbed già verificato:

```sh
.venv/bin/python examples/observed-plack/prepare_replications.py \
  --output output/plack-comparison-new \
  --profiles output/plack-camel-20261121/profiles \
  --registry output/plack-monitoring-services-20261123/registry
.venv/bin/python examples/observed-plack/run_replications.py \
  --root output/plack-comparison-new
```

Non modificare gli eseguibili congelati durante la raccolta. Non eseguire
suite di test o altri collaudi sul testbed mentre si misurano i run. Il runner
rifiuta cambi di codice/profili/revisioni, protegge la campagna con un lock e
non riavvia un processo ancora attivo. Ogni fallimento conserva i propri
artefatti; una nuova esecuzione completa è un nuovo tentativo identificato.
Una scelta inattesa a esecuzione completata non viene scartata e ritentata.

Dopo la raccolta, con destinazioni nuove:

```sh
.venv/bin/python evaluation/plack-comparison/verify_runs.py \
  --root output/plack-comparison-new \
  --bundle output/plack-taxonomy-20261121/bundle-r1 \
  --output output/plack-comparison-new/verification
.venv/bin/python evaluation/plack-comparison/analyze.py \
  --root output/plack-comparison-new \
  --output output/plack-comparison-new/analysis
```

Il codice statistico usa la libreria standard. I grafici richiedono
Matplotlib, installato in un ambiente separato dal framework; versioni e
hash dei pacchetti sono registrati nelle prove della campagna. La generazione
dei grafici e i controlli del report avvengono dopo le misure.


Per la campagna corrente l’utente ha scelto di mantenere il codice e
includere gli slot falliti: `continuation-policy.json` conserva la scelta
e il digest del controller. La ripresa usa quindi:

```sh
.venv/bin/python evaluation/plack-comparison/continue_collection.py \
  --root output/plack-replications-20261124
```

Il completamento della raccolta significa dodici slot con esito terminale,
non dodici workflow necessariamente riusciti. Il limite rimane tre tentativi
per slot. `primary-attempts.csv` include tutte le dodici osservazioni
primarie; `statistics.csv` distingue first_attempt, completed e all_attempts.
Gli n dei completamenti possono essere inferiori a tre, anche zero: una
mediana non osservata rimane null. Le figure degli esiti mantengono visibili
sia i fallimenti sia l’interruzione esterna causata dallo spegnimento Docker.

La dashboard usa il filtro `scope=comparative_replication`:
[Grafana](http://127.0.0.1:33000/d/plack-runs-v1?var-scope=comparative_replication).
Le quattro prove storiche e i collaudi metrici non appartengono alla coorte.
Le tre condizioni dell’ambiente (32 container prima dello spegnimento, 18
alla ripresa incompleta, 20 dopo il ripristino delle CA) e la cache non
controllata limitano i confronti dei tempi. `timing-observations.csv` conserva
gli scarti tra orologio civile e timer monotono: sono compatibili con
sospensione del computer, senza una verifica indipendente della causa.
Questa diagnostica a posteriori non elimina osservazioni dalla coorte.
