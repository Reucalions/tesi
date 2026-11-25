# Workaround Plack: contratto operativo

Il supporto a **`configure_sid_generator`** è stato aggiunto a framework,
bridge MCP e SaaS sui working tree Costa. Il caso di riferimento resta
CVE-2025-40923. La modifica riguarda proposta e validazione della strategia;
non applica modifiche a un generatore o a un servizio.

La [verifica semantica preliminare](caso-plack-verifica-semantica.md) conserva
i 18 confronti Tiny-ME precedenti. In questo passo sono stati verificati i
contratti e i trasporti; non è stato eseguito un nuovo ragionamento Tiny-ME.

## Policy esplicita e prerequisiti

La nuova policy è `operational-action-policy-v2`, con digest:

```text
sha256:af4c010aa823e9d12698f2fa663fdd06b93fee8f21e1d2d945d4195c385c3b9d
```

Per il workaround impone cinque capacità:

| Capacità | Significato da attestare nel caso |
| --- | --- |
| `configuration_change_permitted` | La policy consente la modifica applicativa |
| `sid_generator_override_supported` | L'applicazione consente l'override di `sid_generator` |
| `system_entropy_available` | È disponibile una sorgente sicura di entropia del sistema |
| `secure_generator_implementation_verified` | L'implementazione del generatore è stata verificata |
| `configuration_activation_verified` | È stata verificata la modalità di attivazione della configurazione |

Sono nomi di condizioni del protocollo, collegati ai concetti del profilo
sperimentale precedente. La policy controlla le dichiarazioni ricevute:
**non esegue queste verifiche e non attribuisce capacità al workload**.
Le condizioni operative richiedono ancora evidenze o configurazioni esplicite.

L'LLM non può eliminare i requisiti omettendoli dalla candidata. Il SaaS li
unisce ai prerequisiti aggiuntivi e ai mapping dei vincoli. Un divieto esplicito
produce `rejected`; capacità mancanti producono `requires_prerequisites`;
un vincolo testuale senza mapping produce `requires_review` a requisiti
soddisfatti. Un'eventuale approvazione al riavvio deve essere espressa da un
requisito/mapping: la disponibilità di una finestra di manutenzione non è
presunta per il workaround.

L'accettazione operativa non supera un rifiuto o prerequisiti semantici
mancanti. Il risultato finale conserva la precedenza degli stati già prevista
dal contratto.

## Compatibilità mantenuta

La policy `operational-action-policy-v1` e il digest originale
`sha256:230d299b1f7732d6cf76aeceb14659482f5c32873aecd8e4d32262713dc5c423`
restano invariati. La v2 conserva i requisiti delle quattro azioni precedenti
e aggiunge il workaround. L'azione nuova è rifiutata sotto v1; digest errati,
versioni sconosciute e downgrade non sono accettati.

Gli oggetti mantengono le forme `operational-context-v1` e
`operational-assessment-v1`: la versione della policy è identificata da
`policy_id` e `policy_digest`. La risposta SaaS riporta la stessa policy della
richiesta, e il framework verifica digest del contesto e coerenza del risultato.

Anche il vecchio endpoint `semantic-validation-v1`, distinto dal SaaS condiviso,
conserva lo schema storico a quattro azioni. Il suo modello wire è congelato
separatamente dal modello applicativo esteso. Gli hash degli schemi storici e
il file `shared-mcp-schemas-v1.json` restano invariati.

## Attivazione nel prossimo profilo Plack

I profili precedenti conservano per default policy e discovery v1. Per il nuovo
caso occorrono tre scelte esplicite:

1. Nel processo bridge: `FABLO_OPERATIONAL_SCHEMA_VERSION=2`.
2. Nel profilo MCP condiviso: `operational_schema_version: 2`.
3. Nel profilo di validazione: `policy_id` v2 e il suo digest esatto.

Il frammento seguente indica i campi da aggiungere al futuro profilo completo;
non è un caso eseguibile da solo:

```json
{
  "shared": {
    "operational_schema_version": 2
  },
  "validation": {
    "policy_id": "operational-action-policy-v2",
    "policy_digest": "sha256:af4c010aa823e9d12698f2fa663fdd06b93fee8f21e1d2d945d4195c385c3b9d"
  }
}
```

Per passare la variabile al processo stdio, il suo `connection.env_from` deve
associare `FABLO_OPERATIONAL_SCHEMA_VERSION` a una variabile ambiente
dell'operatore valorizzata a `2`. La discovery v2 permette anche contesti v1.
Il framework controlla lo schema effettivamente esposto, senza accettare
implicitamente una discovery diversa.

I campi aggiuntivi con default v1 sono esclusi dalla serializzazione dei
profili storici. I nuovi contesti usano sempre ID e digest espliciti. Sono
ancora da fissare ontologia contestuale, chiave/digest, binding e capacità
osservate del workload Plack.

## Implementazione e verifiche

Nel framework: vocabolario delle candidate, prompt del CountermeasureAgent,
policy versionate, profili di esecuzione/validazione, costruzione delle richieste,
client condiviso e snapshot della discovery v2. Il mock locale riconosce la
nuova categoria, con gli stessi cinque requisiti; resta un controllo simulato.

Nella pipeline Costa: selettore di discovery e schema MCP dedicato. Il bridge
inoltra integralmente il contesto, senza valutare la policy. Nel SaaS Costa:
registro delle due policy, valutazione e correlazione dei metadati della risposta.
Nessuna modifica ai chaincode, alle librerie native o ai binding KG.

Le build TypeScript e le suite SaaS/bridge sono state eseguite in copie isolate,
senza usare le directory di stato dei servizi. Il runtime Node 22.12.0 è stato
verificato con i checksum ufficiali. I test coprono ogni prerequisito mancante,
divieti, vincoli non mappati, approvazione al riavvio e precedenza semantica.

Suite finali: **706 test Python, 181 test SaaS in 18 suite e 34 test bridge in
quattro file**, tutti passati. I due warning Python sono deprecazioni RDFLib
preesistenti. Passati anche i 38 controlli dedicati ai trasporti storici; sono
una verifica aggiuntiva degli stessi percorsi, non un nuovo campione sperimentale.

Il collaudo attraversa **MCP stdio e HTTP SaaS reali** su loopback, con 18 scenari
e discovery v1/v2. Identità, Fabric, ranking e Tiny-ME sono simulati nel
collaudo di trasporto. Non è una prova di ranking scientifico, inferenza nuova,
run CAMEL o efficacia sul campo. I processi di prova sono chiusi alla fine.

Evidenze e risultati completi in `output/plack-operational-action-20261119/`:
log delle suite, `transport/verification.json`, richieste/risposte,
discovery, copie collaudate, piano di applicazione, backup e verifica finale.
I tentativi diagnostici sono conservati, inclusi i problemi di ambiente di test.

Le modifiche esterne sono applicate solo ai file previsti, su `costa-thesis`.
I sorgenti applicati coincidono con quelli collaudati. Gli output compilati
restano nelle copie di prova: **la nuova versione non è distribuita ai servizi
attivi**. Store live, report e Word precedenti sono preservati.
La precedente immagine `costa-fablo-rest:20261119` conserva il codice originario:
prima dell'attivazione del caso Plack servirà una nuova build con tag separato.

Il passo successivo è stato completato con il
[workload Perl osservato](workload-plack-osservato.md): versione caricata,
richieste di sessione e prove locali delle condizioni tecniche del generatore.
Il permesso di configurazione resta una decisione di policy. Il collegamento
dei profili semantici ai rimedi canonici resta un raccordo successivo;
il fallback completo sui due tenant non è ancora dimostrato.
