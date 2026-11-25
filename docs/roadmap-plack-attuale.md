# Roadmap del dimostratore Plack — 24 novembre 2026

Gli **otto punti della roadmap sono conclusi nel perimetro concordato**.
L'ultima raccolta osserva 12 slot: 11 workflow completati, uno slot con budget
esaurito e 16 tentativi conservati. La scelta dell'utente di mantenere il
codice fissato e includere i fallimenti è documentata nel protocollo.
Dodici slot osservati non significano dodici workflow riusciti.
[Sintesi sperimentale](tecnica/plack-sintesi-sperimentale.md),
[PDF di tre pagine](../evaluation/plack-comparison/results-20261124/figures/sintesi-sperimentale.pdf)
e [risultati riproducibili](../evaluation/plack-comparison/results-20261124/README.md).

Il perimetro resta un caso CTI, due tenant, due contromisure, confronto
CAMEL/deterministico, un ciclo separato di feedback e una composizione
predefinita di due azioni. Gli agenti usano MCP → SaaS → Fabric; le azioni
restano in dry-run. Repository dei servizi su `costa-thesis`, framework su
`full`, HEAD invariati. La raccolta non modifica il codice misurato.

## Sequenza concordata e stato finale

| Ordine | Attività | Evidenza di chiusura | Stato |
| --- | --- | --- | --- |
| 1 | Primo percorso nativo Plack sui due tenant | Snapshot v2, ranking e validazioni reali; A upgrade, B generatore sicuro; commit e riletture | Concluso |
| 2 | Due comunità CAMEL sul caso fissato | Modello locale effettivo, processi, sessioni, memorie, artefatti e provenance separati | Concluso |
| 3 | Baseline deterministica sugli stessi backend | Nessuna inferenza; stessi grafi, score, validazioni e scelte nei workflow conclusi | Concluso |
| 4 | Registro condiviso delle strategie e tool MCP | A pubblica due versioni qualificate; B le recupera e rivalida con le proprie policy | Concluso |
| 5 | Feedback sul riuso | Due feedback immutabili, nuova valutazione completa e versione derivata 1.0.1 con origine verificata | Concluso |
| 6 | Composizione predefinita di due azioni | Generatore sicuro → upgrade con override conservato; A accetta la sequenza, B rifiuta l'upgrade; valutazione locale collegata ai record nativi | Concluso |
| 7 | Metriche e dashboard | Timer di run/fasi, tool/LLM, retry/recuperi, RSS campionata, finestre Fabric; Grafana, sei target e 18 pannelli | Concluso |
| 8 | Repliche e sintesi sperimentale | 12 slot terminali con n effettivi, tutti i 16 tentativi, fallimenti e limiti dichiarati; ricevute, isolamento, CSV/PDF e ricalcolo offline | Concluso secondo la scelta dell'utente |

La ricerca iniziale, il mockup e la relazione di fine tirocinio restano
conservati. Sono già completati il porting selettivo da Principe, il workload
Plack osservato, la compatibilità del workaround e dell'upgrade 0.34 → 0.36,
le evidenze OTel/SBOM e il collegamento ai rimedi canonici e alle policy.
D3FEND è versionato nel percorso canonico/MCP/SaaS/provenance; ATT&CK resta
un'ipotesi contestuale, con copertura dichiarata.

## Risultati dell'ultima raccolta

| Tenant | Modalità | Successi iniziali | Workflow conclusi / slot | Mediana workflow monotono dei successi (s) |
| --- | --- | --- | --- | --- |
| A | Deterministica | 3/3 | 3/3 | 198,07 |
| A | CAMEL | 2/3 | 2/3 | 1.964,12 |
| B | Deterministica | 3/3 | 3/3 | 202,82 |
| B | CAMEL | 2/3 | 3/3 | 2.129,49 |

Le undici scelte concluse rispettano le policy: A seleziona l'upgrade, B
rifiuta la prima candidata e seleziona il generatore sicuro. I due score
nativi sono uguali; l'ordine stabile per ID pone prima l'upgrade. CAMEL
rivede il catalogo operatore fissato e coordina le fasi: quattro dei cinque
completamenti recuperano un errore del CountermeasureAgent. Le prove non
mostrano maggiore qualità decisionale rispetto alla baseline.

Lo slot CAMEL A r2 rimane esaurito dopo uno spegnimento Docker e due errori
di tool calling. Due ulteriori tentativi falliti di B r2 sono legati alle CA
inizialmente omesse dal ripristino e all'interruzione per correggere l'ambiente.
Tutti i costi sono conservati. Tre condizioni Docker (32, 18 e 20 container
attivi), cache non controllate e due scarti fra orologio civile e monotono
limitano l'interpretazione prestazionale. Si tratta di un confronto descrittivo
su un caso, con tre osservazioni primarie per cella e latenze condizionate
al completamento, senza generalizzazioni statistiche.

## Stato operativo ed evidenze

Snapshot `urn:costa:plack:snapshot:v2:0202bc974230e8a5` e bundle
`output/plack-taxonomy-20261121/bundle-r1/` rimangono fissati.
Configurazione applicativa in `output/plack-feedback-20261123/services/`,
monitoraggio in `output/plack-monitoring-services-20261123/`.
Sono attivi soltanto 20 dei 57 container conservati, incluse le due CA dei
tenant. Quattro peer Costa concordi all'altezza 92; rete storica mantenuta
spenta, ultima altezza verificata 203. Non sono state sostituite immagini,
volumi, libreria o ontologia native.

La dashboard [Grafana](http://127.0.0.1:33000/d/plack-runs-v1?var-scope=comparative_replication)
include tutti i sedici tentativi con scope dedicato; import storici e collaudi
restano separati. Le ricevute dei workflow conclusi sono rilette in nuove
sessioni MCP, con idempotenza e rifiuti cross-tenant. La ricevuta al blocco 73
del tentativo interrotto è confermata separatamente senza riclassificare il
workflow. La versione feedback 1.0.1 mantiene il commit 42 e non contamina
la coorte. Separazione applicativa non significa riservatezza dagli
amministratori dei peer.

Prove correnti: `output/plack-replications-20261124/`. Il manifest finale
verifica anche i 33.901 artefatti storici, 143 file protetti, 14 file del
registro metrico precedente e sei configurazioni di monitoraggio censiti
prima del task. La base include le anomalie storiche già dichiarate nel
[registro](integrazioni/plack-registro-strategie.md): non si riscrive la loro
storia. Le suite dei servizi non sono state ripetute nei repository originali.

## Lavoro successivo

Non restano task di implementazione obbligatori per chiudere questi otto
punti. Il passo successivo è la consegna: integrare la sintesi nella tesi,
preparare una dimostrazione con gli artefatti verificati e selezionare le
modifiche da registrare in commit. Non sono stati creati commit o push.

Un eventuale intervento sul tool calling richiederà una nuova revisione e
un nuovo protocollo prima di altre misure; non sostituirà i risultati di
questa campagna. Una nuova raccolta con ambiente continuo e più repliche
potrà rafforzare la valutazione, ma non è un requisito aggiunto alla chiusura
scelta dall'utente.

Restano sviluppi futuri: catalogo generale, generazione libera di strategie,
composizione automatica, integrazione ATT&CK estesa, apprendimento dei pesi,
attuazione automatica dei rimedi e riservatezza completa dello stato consortile.

Riferimenti: [resoconto operativo](../resoconto.md),
[protocollo delle repliche](integrazioni/plack-repliche-comparative.md),
[comunità CAMEL](integrazioni/plack-comunita-camel.md),
[baseline](integrazioni/plack-baseline-deterministica.md),
[registro](integrazioni/plack-registro-strategie.md),
[feedback](integrazioni/plack-feedback-riuso.md),
[composizione](integrazioni/plack-composizione.md),
[metriche](integrazioni/plack-metriche-dashboard.md).
