# Sintesi sperimentale Plack — raccolta comparativa

Caso CVE-2025-40923; 12 slot osservati, 11 workflow conclusi, 1 slot con budget esaurito e 16 tentativi.
Due tenant × due modalità × tre ripetizioni; azioni in dry-run. Il feedback è separato.

| Tenant | Modalità | Primo tentativo completato | Concluse/slot | Scelte coerenti | Mediana workflow (s) | Min–max (s) | Mediana tool | Mediana LLM | Mediana RSS launcher+figli (MiB) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tenant-a | camel | 2/3 | 2/3 | 2/2 | 1964.12 | 1948.25–1979.99 | 27.00 | 41.50 | 165.11 |
| tenant-a | deterministic | 3/3 | 3/3 | 3/3 | 198.07 | 197.40–201.14 | 26.00 | 0.00 | 119.17 |
| tenant-b | camel | 2/3 | 3/3 | 3/3 | 2129.49 | 2052.72–2170.26 | 27.00 | 41.00 | 202.19 |
| tenant-b | deterministic | 3/3 | 3/3 | 3/3 | 202.82 | 200.22–206.16 | 26.00 | 0.00 | 118.25 |

Un arresto esterno di Docker ha interrotto il primo tentativo dello slot 6. Le cinque repliche già concluse sono preservate; la ripresa usa gli stessi eseguibili e input ma riduce i container attivi da 32 a 18. `external_interruption` ed `environment_epoch` distinguono causa e condizioni nei dati individuali. Il fallimento resta nel denominatore operativo e nei costi, senza interpretarlo come guasto intrinseco dell'orchestrazione.
Le due CA dei tenant, inizialmente lasciate spente dall'operatore, sono necessarie all'enrollment di ogni sessione MCP. Un errore HTTP e un'interruzione preventiva per il ripristino rimangono nei costi. Il successivo gruppo di 20 container include le CA e due riletture autenticate hanno verificato entrambi i tenant, tra finestre misurate. Il tempo del controller del tentativo interrotto include la pausa di ripristino: launcher_wall_seconds resta null, workflow_seconds è osservato.

Le latenze della tabella riguardano i run completati. `attempts.csv` conserva anche i fallimenti; `summary.json` riporta separatamente i costi osservati di tutti i tentativi e i denominatori dei mancanti.
`primary-attempts.csv` contiene tutte le dodici osservazioni primarie. `statistics.csv` distingue first_attempt, completed e all_attempts. Confrontare solo i tempi dei successi, quando le percentuali di completamento sono diverse, non dimostra quale percorso sia complessivamente più rapido.

Il catalogo, il ranking e la scelta ammissibile sono condivisi: CAMEL aggiunge revisione motivata, chiamate al modello e coordinamento con possibili recuperi. Queste prove non misurano generazione libera di nuove strategie.

## Limiti

- La campagna attraversa uno spegnimento esterno e un ripristino incompleto: 32 container iniziali, 18 con CA mancanti, poi 20 con CA ripristinate. Le cause ambientali sono distinte dagli errori di esecuzione; non è un benchmark ininterrotto in condizioni identiche.
- Un caso CTI fissato, due rimedi del catalogo operatore e tre ripetizioni per cella: risultati descrittivi, senza significatività statistica dichiarata.
- CAMEL rivede e coordina un catalogo circoscritto; ranking, validazione e policy di selezione restano nativi e condivisi.
- Le latenze dei run conclusi sono condizionate al completamento; fallimenti iniziali e costi osservati di tutti i tentativi sono riportati separatamente.
- Ordine seriale parzialmente alternato, senza randomizzazione o confronto a freddo; cache dei prefissi Ollama non svuotata.
- RSS campionata di launcher e discendenti, esclusi Ollama e servizi esterni; le pagine condivise possono essere contate più volte e i picchi brevi possono sfuggire.
- Le finestre Fabric includono tutto il traffico dei peer condivisi; i quattro contatori non vanno sommati come transazioni uniche.
- Retry interni SDK/HTTP non misurati; dati mancanti conservati come null.
- workflow_seconds usa il timer monotono, launcher_wall_seconds l'orologio civile. Scarti superiori a cinque secondi sono una diagnostica a posteriori, senza esclusioni: sono compatibili con sospensione del computer, ma la causa non è verificata.
- I token sono conteggi osservati del provider: richieste interrotte senza risposta possono avere uso non noto, indicato da llm_usage_unknown_calls.
- Le osservazioni del workload sono eventi SDK registrati e riacquisiti via HTTP/MCP; non è una nuova prova di attacco o attuazione operativa del rimedio.
- Gli amministratori consortili possono ispezionare lo stato condiviso; la separazione applicativa dei tenant non dimostra riservatezza dagli amministratori.
- Il feedback è una prova separata di riuso e riqualificazione immutabile; non aggiorna i pesi del ranking e non misura efficacia operativa.

## Riproduzione offline

`records.json` conserva i dati individuali; `summary.json` e i CSV sono calcolati da questi artefatti. Riferimenti e digest consentono di risalire alle tracce SDK, agli eventi metrici e alle ricevute native. Non servono nuove chiamate al modello o scritture Fabric per ricalcolare le statistiche.
