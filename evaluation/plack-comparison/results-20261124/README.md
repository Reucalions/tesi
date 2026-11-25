# Risultati comparativi Plack, 24 novembre 2026

12 slot osservati, due tenant × due modalità × tre ripetizioni programmate. Gli slot esauriti rimangono risultati falliti; completamento della raccolta e completamento dei workflow sono distinti. `summary.json` distingue completamento al primo tentativo, latenze condizionate al completamento e costi osservati di tutti i tentativi. I dati mancanti sono null.

`primary-attempts.csv` contiene i dodici primi tentativi; `attempts.csv` conserva anche tutti i tentativi successivi. `statistics.csv` distingue le popolazioni first_attempt, completed e all_attempts e contiene n, media, mediana, estremi e deviazione standard campionaria di ciascuna popolazione. `timing-observations.csv` conserva gli scarti fra orologio civile e monotono, compatibili con sospensione del computer ma senza verifica della causa. I token delle risposte ricevute nel tentativo interrotto sono inclusi come consumo osservato: la richiesta senza usage mantiene il totale reale ignoto. `candidates.csv`, `phases.csv`, `tools.csv` e `mcp.csv` dettagliano il percorso. `figures/sintesi-sperimentale.pdf` è la relazione di tre pagine in PT Sans.

Per ricalcolare le statistiche senza Ollama, MCP o Fabric, dalla radice del repository:

```sh
python3 evaluation/plack-comparison/reproduce.py --results evaluation/plack-comparison/results-20261124 --output /tmp/plack-offline-check-new
```

`manifest.json` verifica tutti i file del pacchetto. `evidence-index.json` collega i risultati alle tracce integrali preservate in `output/plack-replications-20261124/`. `proofs/` conserva ricevute dei controlli e riepiloghi metrici, senza copiare credenziali o conversazioni complete.

Un solo caso e tre osservazioni primarie per cella consentono un confronto descrittivo. I tempi dei soli successi non misurano la prestazione complessiva quando i tassi di completamento differiscono. Lo spegnimento esterno di Docker ha interrotto un tentativo: la ripresa conserva le prove precedenti. Il ripristino iniziale con 18 container ha omesso le due CA necessarie; dopo la correzione sono attivi 20 container. Le tre condizioni dell'ambiente e le interruzioni sono dichiarate nei record. Il modello è residente prima di ogni run; la cache dei prefissi non è svuotata. La RSS esclude il server Ollama e gli altri servizi. Il catalogo delle due candidate è fissato dall'operatore e le azioni restano in dry-run. La rilettura del feedback precedente è separata dalla coorte e non è un nuovo ciclo di apprendimento o una prova di efficacia dei rimedi.
