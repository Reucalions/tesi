# Report accademico completo

- [Report PDF](report.pdf): **40 pagine complessive**, comprese copertina,
  sommario, conclusioni e bibliografia.
- [PDF con nome completo](ReportFinale_AlessandroCosta.pdf): stessi byte del PDF di riferimento.
- [Word modificabile](report.docx): stessi contenuti e quattro varianti PT Sans incorporate.
- [Testo consultabile](report.md) e [contenuto strutturato](contenuto.json).
- [Anteprima generale](anteprima.png) e [sezioni Plack](anteprima-plack.png).

Frontespizio: Politecnico di Bari; insegnamento **Information Systems Design
and Big Data**; docente **Prof. Saverio Ieva**; autore Alessandro Costa.
Font PT Sans e logo ufficiale nelle proporzioni originali, coerenti con i
materiali del progetto. L'impaginazione non è presentata come modello ufficiale
di tesi dell'Ateneo.

## Organizzazione

| Parte | Pagine | Contenuto |
| --- | --- | --- |
| Introduzione e soluzione | 3–4 | Problema, contributi e domande sperimentali |
| Mockup | 5–7 | Ruoli, contratti, ranking illustrativo e casi controllati |
| Architettura completa | 8–15 | Fonti, preparazione, interoperabilità, validazione e provenienza |
| Caso semantico C1 | 16–20 | Evidenze, asserzioni OWL, ALN, grafo, Tiny-ME e finalizzazione |
| Dimostratore Plack | 21–27 | Fonti e policy, alternative, comunità, baseline, registro, feedback, composizione e dashboard |
| Valutazione | 28–38 | Metriche precedenti e confronto Plack: esiti, costi, fasi, recuperi e fallimenti |
| Conclusioni e bibliografia | 39–40 | Risultati sostenibili, limiti, sviluppi e riferimenti |

I capitoli architetturali e le precedenti campagne sono conservati. Il nuovo
caso è inserito nel percorso di lettura e raccordato a introduzione, sommario,
valutazione e conclusioni. Undici figure e quarantadue tabelle hanno numerazione
continua; il sommario aggiunge una tabella non numerata. Il capitolo C1 mantiene
le stesse asserzioni e gli stessi risultati verificati.

La narrativa evita cronologia operativa, date di esecuzione, nomi di file,
repository e comandi. Versioni, identificatori CVE e notazione semantica necessari
restano presenti. I percorsi e le istruzioni di questa nota sono materiale
editoriale separato dal report.

## Contenuti sperimentali aggiunti

Le tre richieste del docente sono collegate a implementazione e verifiche:
comunità separate con policy diverse, percorso deterministico sugli stessi
servizi e validazione di due contromisure prima della selezione. A accetta
l'upgrade; B lo rifiuta e passa al generatore sicuro. Registro e feedback
spiegano il riuso con rivalutazione; la composizione distingue il piano locale
dalle finalizzazioni dei componenti e dall'attuazione.

Il confronto conserva **12 slot, 11 workflow conclusi, uno slot esaurito e
16 tentativi**. Le tabelle distinguono successi iniziali, completamenti entro
il budget e costi di tutti i tentativi. I tre grafici quantitativi mostrano
esiti, risorse dei completamenti e fasi; punti, mediane e numerosità derivano
dai dati congelati. Sono dichiarati ambiente non uniforme, scarti fra orologi,
cache, RSS parziale, token non noti e assenza di efficacia operativa misurata.

## Tipografia e impaginazione

Ruoli e termini ontologici sono in grassetto petrolio; gli identificatori
hanno un fondo tenue; gli alias semantici usano grassetto corsivo. Le regole
sono condivise da PDF, Word, tabelle e diagrammi. I grafici usano PT Sans,
palette coerente e dati individuali verificati. La bibliografia usa un corpo
più compatto, mantenendo la stessa famiglia tipografica.

Il **limite di 40 pagine è verificato sul PDF**. Il Word mantiene interruzioni
esplicite e contenuti corrispondenti; non è dichiarato verificato il suo
conteggio nativo, che può dipendere dal renderer. Non sono disponibili sessioni
di documento connesse per un controllo nativo. PDF e DOCX incorporano i font;
le figure del PDF rimangono vettoriali.

## Generazione e controlli

Usare un ambiente separato dal prototipo:

```sh
python3.12 -m venv /tmp/tesi-report-venv
/tmp/tesi-report-venv/bin/python -m pip install -r docs/materiali/report-finale/requirements.txt
/tmp/tesi-report-venv/bin/python docs/materiali/report-finale/genera_report.py
```

La generazione esegue anche i controlli dei dati storici, del caso semantico
e del dimostratore Plack. Non interroga servizi e non esegue nuovi esperimenti.
Le dipendenze effettive sono registrate nelle prove editoriali.

- `verifica.json`: pagine, titoli, font incorporati, nove esempi di notazione,
  tabelle Word, glifi, limiti della pagina e riferimenti operativi esclusi.
- `fonti-dati.json`: tabelle numeriche confrontate con le campagne precedenti.
- `verifica-caso.json`: quindici fonti del caso C1, asserzioni, ALN, provenienza e ricevuta.
- `verifica-plack.json`: dati della nuova campagna, esempi di registro/feedback/
  composizione, sedici righe comparative e punti dei tre grafici.
- `dati-figure-plack.json`: valori individuali delle figure e digest delle fonti.

La versione precedente è conservata integralmente in
`output/report-plack-r1/precedente/`, con manifest SHA-256. I documenti manuali
e la relazione di fine tirocinio restano invariati. Le prove editoriali verificano
anche l'integrità degli archivi sperimentali, senza riscrivere i loro manifest.
Le revisioni precedenti rimangono nei rispettivi archivi editoriali.
