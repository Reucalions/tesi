# Plack: composizione predefinita di due azioni

Il punto 6 aggiunge una valutazione locale e versionata di una sequenza
operativa, sostenuta dalle valutazioni native dei singoli rimedi e da prove
locali di compatibilità. I servizi restano su `costa-thesis`, il framework
su `full`. Non sono modificati SaaS, bridge, chaincode o deployment.

## Piano fissato

Il piano `PLACK_SECURE_SID_THEN_UPGRADE:1.0.0` è in
[`config/plack/composition-plan.json`](../../config/plack/composition-plan.json).

| Passo | Azione | Stato richiesto | Effetto previsto |
| --- | --- | --- | --- |
| 1 | Configurare il generatore SID sicuro | Session 0.34, generatore predefinito; prerequisiti nativi del workaround | Session 0.34 con override sicuro attivo dopo riavvio autorizzato |
| 2 | Upgrade della dipendenza, conservando la configurazione | Passo 1 ammissibile; Session 0.34 con override; prerequisiti nativi dell'upgrade; compatibilità verificata | Session 0.36 con lo stesso override applicativo |

Il significato è attivare una mitigazione temporanea prima dell'aggiornamento
della dipendenza. Il piano è una sequenza dimostrativa aggiuntiva; la scelta
del singolo rimedio rimane quella prodotta dal ranking e dalle validazioni.
Non è misurato un vantaggio di questa sequenza rispetto al solo upgrade.

Il contratto accetta soltanto questo piano di due passi: ordine inverso,
dipendenze mancanti, altre azioni o rimozione dell'override richiederebbero
un altro contratto/versione e nuove evidenze. Non viene introdotto un planner.

## Come viene valutato

Si esegue un nuovo percorso nativo completo per ciascun tenant sugli stessi
profili e sul catalogo fissato: fonti riacquisite, preparazione dal KG,
ranking, validazioni semantiche/operative, selezione e finalizzazione.
Le osservazioni sono riacquisizioni degli eventi SDK registrati, non nuovi
workload. Le due prove sono separate dalle 12 repliche comparative.

`NativeCompositionSession` verifica i digest del piano e delle evidenze,
correla la finalizzazione con il tenant e rilegge il record via MCP. La
risposta deve coincidere integralmente con il record e la ricevuta salvati.
Solo allora può pubblicare l'artefatto locale della composizione.

Il valutatore conserva l'esito nativo di ogni azione e controlla separatamente
ordine, dipendenze e stati prima/dopo i passi. Non ricalcola score, non
riordina il ranking e non considera gli effetti previsti come nuove capacità,
permessi o osservazioni. La semantica nativa riguarda le singole azioni nel
contesto originale; la sequenza è verificata dal valutatore esplicito del
framework, entro le transizioni supportate dal contratto.

Un passo non ammissibile non produce uno stato successivo e blocca i passi
dipendenti. Il rapporto distingue `whole_plan_acceptable` dal numero di passi
iniziali ammissibili, `acceptable_prefix_length`. Un prefisso valido non
rende valida l'intera sequenza. Senza le prove necessarie sulla configurazione
iniziale, il piano richiede revisione e il secondo passo resta bloccato.

## Evidenze di compatibilità

Il loader controlla i digest del bundle fissato
`output/plack-taxonomy-20261121/bundle-r1/`, del preflight di upgrade e dei
file richiamati. Correla applicazione, runtime Perl, istanza osservata e
file OTel con i nuovi input del tenant.

Le prove già raccolte comprendono l'override sulla 0.34 e sulla 0.36 nello
stesso prefisso di installazione: stesso modulo applicativo, attivazione in
processi nuovi, tre chiamate al generatore e sei richieste/cookie roundtrip
per fase, tutte riuscite. Il nuovo loader ne verifica anche la corrispondenza
fra callback e identificatori di sessione. Il riuso è dichiarato come
`reused_local_preflight_same_application`; non è una nuova applicazione del
piano ai servizi attivi. Non è verificata continuità delle sessioni attraverso
il riavvio o la migrazione di uno store persistente.

## Risultati del 23 novembre 2026

| Tenant | Passo 1 | Passo 2 | Intera sequenza |
| --- | --- | --- | --- |
| A / Org1MSP | Accettato | Accettato | Accettata in dry-run, stato previsto 0.36 con override |
| B / Org2MSP | Accettato | Rifiutato: upgrade proibito, `upgrade_permitted` mancante | Rifiutata, prefisso ammissibile di un solo passo |

Le finalizzazioni native dei componenti sono al blocco **45** per A e **48**
per B. A continua a selezionare il singolo upgrade; B continua a selezionare
il generatore sicuro. Gli score nativi restano in pareggio, circa 0,98036;
l'ordine temporale del piano è distinto dall'ordine del ranking.

Ogni run completa otto nodi con 26 chiamate, comprese otto letture di contesto,
e zero richieste LLM. La valutazione e le riletture sono deterministiche;
non viene dichiarato un nuovo collaudo CAMEL della composizione.

La valutazione locale è ripetuta in un processo indipendente con nuove
sessioni MCP: stessi record nativi, stessa valutazione, stessi byte degli
artefatti e provenance. Gli input copiati rimangono immutabili; cambiamenti
di fonte, risultato o provenance sono rifiutati.

## Provenance e confini

`native_predefined_composition.json` contiene piano, fonte runtime, evidenza
di compatibilità e finalizzazione verificata dei componenti. `provenance.json`
collega la valutazione a tale finalizzazione con `prov:wasDerivedFrom`, digest
del documento, transazione e blocco. Il manifesto finale conserva i digest
degli artefatti e i sorgenti effettivi del task.

La **composizione rimane un artefatto locale**: non è pubblicata come una
nuova strategia o una nuova decisione composta sul ledger. Il suo riferimento
Fabric è la finalizzazione delle valutazioni dei componenti. I campi dichiarano
`composition_ledger_publication=not_performed` e
`action_execution=not_performed`. Le versioni e i feedback dei task precedenti
restano invariati. Gli agenti continuano ad accedere a Fabric tramite MCP e SaaS.

## Riproduzione e verifiche

`assess_composition.py` richiede i due run nativi, i profili dei servizi,
il bundle e il piano con i rispettivi SHA-256 prefissati da `sha256:`.
Si usa sempre una nuova cartella `--output`. I digest vanno fissati prima
del collaudo; per questa prova sono nel rapporto e nelle copie dei sorgenti.

Esempio, dopo due nuove invocazioni di `run_baseline.py` con i profili comuni:

```sh
.venv/bin/python examples/observed-plack/assess_composition.py \
  --tenant-a /tmp/plack-composizione-a \
  --tenant-b /tmp/plack-composizione-b \
  --profiles output/plack-camel-20261121/profiles \
  --bundle output/plack-taxonomy-20261121/bundle-r1 \
  --bundle-sha256 sha256:d17122155519e25a64a982266d31269293e7c31b4925464ec47ada504dfbb794 \
  --plan config/plack/composition-plan.json \
  --plan-sha256 sha256:3335307cfea860138507f0843ec269def0c45ae3103bbc9992260ce53e1ed1ba \
  --output /tmp/plack-composizione-valutazione
```

Ripetere il comando con una destinazione nuova verifica le riletture senza
eseguire nuove mitigazioni. `verify_composition.py` confronta le due
valutazioni, i run nativi, gli input e la provenance in un processo separato.

Il collaudo è in `output/plack-composition-20261123/`: run in `tenant-a-r1/`
e `tenant-b-r1/`, valutazioni in `assessment-r1/` e `assessment-readback/`.
I test sono `tests/test_plack_composition.py`; le fixture offline dichiarano
l'origine registrata delle ricevute. I primi tentativi diagnostici restano
nei log. Nessun test SaaS è eseguito nel repository con i dati locali.

Il task successivo è il raccordo di metriche e dashboard, prima delle
repliche e della sintesi sperimentale.
