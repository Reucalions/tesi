# Plack: rimedi canonici, profili e policy dei tenant

Il passo del 20 novembre 2026 collega le
[osservazioni del workload](workload-plack-osservato.md) a due profili di
applicabilità e alle policy esplicite dei tenant. È una preparazione verificata
di sorgenti e configurazioni; non produce risultati di ranking o inferenza.

## Associazioni esplicite

| Candidata del caso | Individuo originale nel KG | IRI di validazione |
| --- | --- | --- |
| `S_PLACK_UPGRADE` | `CVE-2025-40923_Containers_Cna_Solutions` | `urn:costa:plack:validation:v1#UpgradeRequest` |
| `S_PLACK_SECURE_SID` | `CVE-2025-40923_Containers_Cna_Workarounds` | `urn:costa:plack:validation:v1#SecureSidGeneratorRequest` |

Gli individui KG appartengono al namespace
`https://swot.sisinflab.poliba.it/cve#`. Restano gli ID usati dal ranking
canonico. Gli IRI nuovi descrivono invece i prerequisiti delle azioni:
non sono nuovi rimedi attribuiti alla fonte CTI e non dichiarano equivalenza
con i vecchi profili CVSS.

La relazione OWL `validatesCanonicalRemedy` e `bindings.json` conservano
l'associazione. I binding sono configurati dall'operatore. Il campo opzionale
`expected_action` fa rifiutare al costruttore delle richieste una candidata
con azione diversa da quella prevista, prima di chiamare i tool. Il campo
resta interno alla configurazione e non entra nel protocollo MCP. I profili
storici lo omettono e conservano la serializzazione precedente.

## Conoscenza comune e contesti distinti

Il catalogo ha due azioni, senza punteggi o pesi assegnati dal preparatore.
`ranking-ontology.owl` è la proiezione originale già verificata, riutilizzata
senza rigenerarla e senza modifiche:

```text
sha256:1fa6d8d62c376b1cff51200b7576e8272856e2368ed558b39be4ddbc061d5874
```

Entrambi i profili di ranking hanno lo stesso snapshot, digest del catalogo,
binding e ontologia; differisce l'identità dichiarata `Org1MSP`/`Org2MSP`.
Lo snapshot è un riferimento locale preparato, ancora da pubblicare e rileggere
dal backend. Non vengono costruiti pesi BWAF, classifiche o preferenze.

Per la validazione ogni tenant ha un file OWL, una chiave derivata dal digest,
un IRI di contesto e un manifesto distinti. Le asserzioni originarie della
proiezione sono conservate integralmente; vengono aggiunti profili d'azione
e il solo contesto del relativo tenant. La relazione `describesObservedInstance`
e il manifesto collegano il contesto all'istanza Plack realmente osservata.
È lo stesso carico di riferimento nei due scenari: non sono due nuovi workload
eseguiti né comunità CAMEL già avviate.

## Policy fissate per il dimostratore

Configurazione in
[`config/plack/tenant-policies.json`](../../config/plack/tenant-policies.json).

| Dichiarazione | Tenant A / Org1MSP | Tenant B / Org2MSP |
| --- | --- | --- |
| Upgrade consentito | sì | no |
| Modifica del generatore consentita | sì | sì |
| Finestra di manutenzione dichiarata | sì | sì |
| Riavvio controllato consentito | sì | sì |
| Percorso tecnico di upgrade verificato | ignoto | ignoto |
| Compatibilità della versione di upgrade verificata | ignoto | ignoto |

Questi permessi sono scelte dichiarate del caso locale. La disponibilità di
entropia, il supporto all'override, la verifica dell'implementazione e la prova
di attivazione provengono invece dagli artefatti osservati. Il modello delle
policy rifiuta campi che tentino di attribuire capacità tecniche, come
`system_entropy_available` o `upgrade_compatibility_verified`.

Il workaround richiede anche `controlled_restart_permitted`, collegato al
vincolo `fresh_process_activation_requires_permission`. Non si presume hot
reload o assenza di interruzioni. L'upgrade richiede `upgrade_permitted`,
`maintenance_window`, `package_upgrade` e `upgrade_compatibility_verified`.
Gli ultimi due non sono stabiliti dalla precedente prova del generatore.

Nel contesto semantico un divieto esplicito usa `ObjectComplementOf`; un fatto
ignoto non viene asserito né positivo né negativo. Il profilo operativo omette
le capacità ignote e riporta i divieti espliciti in `prohibited_actions`.
Entrambi i tenant selezionano policy operativa v2 e digest esatto. La verifica
non promuove il permesso di upgrade del tenant A a prova della sua applicabilità.

## Riproduzione e controlli

Il nuovo preparatore è
[`prepare_scenario.py`](../../examples/observed-plack/prepare_scenario.py).
Verifica nuovamente i digest del workload, le richieste/cookie, i test del
generatore e la correlazione con la risposta CTI reale già conservata.
Non interroga nuovamente il motore CTI e non importa un client Fabric.

Dalla radice del framework, scegliendo una destinazione nuova:

```sh
.venv/bin/python examples/observed-plack/prepare_scenario.py \
  --workload output/plack-observed-workload-20261119/run-r2 \
  --cti output/plack-observed-workload-20261119/cti/baseline-response.json \
  --projection output/plack-semantic-check-20261119/ontologies/kg-projection.owl \
  --policies config/plack/tenant-policies.json \
  --output output/plack-context-new-bundle
```

Il bundle finale della prova è
`output/plack-context-bindings-20261120/bundle-r2/`. Contiene catalogo, binding,
snapshot locale comune, copia delle fonti utilizzate e, per ciascun tenant,
`ranking-profile.json`, `validation-scope.json`, `validation-ontology.owl`
e `context-provenance.json`. `validation-scope.json` usa il modello esistente
`ValidationScope`; non contiene ID di ranking o risultati inventati.
Il profilo completo di esecuzione richiede ancora fonti e servizi collaudati.

I test controllano separazione delle identità, valori booleani rigorosi,
assenza di capacità tecniche inventate dalla policy, fatti ignoti e divieti,
correlazione delle richieste reali del framework, associazioni fra azioni
e profili, vincolo sul riavvio e compatibilità dei binding precedenti.
Il controllo strutturale OWL usa il parser già fissato della preparazione
canonica: legge tutte le asserzioni, confronta quelle originali e risolve i
riferimenti alle evidenze. È un controllo di struttura, non un'inferenza Tiny-ME
né un collaudo del caricamento on-chain.

Suite Python completa: **741 test passati**, con i due warning RDFLib già
presenti. Passati anche Ruff e `git diff --check`. Il controllo strutturale
legge 104 asserzioni per ontologia e conserva le tre asserzioni di classe
originarie senza modifiche; risolve tutti i riferimenti alle evidenze.

Log, conteggio finale della suite, controlli e inventario dei digest sono in
`output/plack-context-bindings-20261120/verification.json` e
`artifact-manifest.json`. I tentativi preliminari restano conservati.

## Confine dei tool e attività successive

Nessuna chiamata Fabric, pubblicazione ontologica, distribuzione o azione
operativa in questo passo. Il percorso degli agenti resta
`SharedServicesClient → MCP → SaaS → Fabric`. L'azione attesa nel binding viene
controllata nel framework; la decisione semantica rimane del backend.
Per questi profili serve la discovery MCP v2 già prevista dal contratto.

I due repository esterni restano su `costa-thesis`, con sorgenti, riferimenti
e stato dei working tree invariati. Materiali della relazione, Word e store
SaaS preservati. Sono cambiate soltanto la preparazione del caso nel framework,
la guardia opzionale sul binding, i relativi test e la documentazione.

Il prossimo passo tecnico è provare l'upgrade su una versione precisa e
osservarne compatibilità e modalità di installazione. Seguono collegamento
delle fonti OTel/SBOM, build SaaS aggiornata e distribuzione/rilettura delle
ontologie attraverso i tool, poi ranking e validazione reali per entrambi i
tenant. Restano da dimostrare scelta/fallback, separazione delle comunità CAMEL,
baseline deterministica e gli altri punti della roadmap.

Aggiornamento successivo del 20 novembre: completata la
[prova locale dell'upgrade 0.34 → 0.36](upgrade-plack.md).
Il bundle `output/plack-upgrade-check-20261120/bundle-r3/` qualifica i due
prerequisiti tecnici prima ignoti con evidenze verificate; le policy di A e B
restano invariate. Il bundle `bundle-r2` qui descritto conserva lo stato precedente.

Aggiornamento del 21 novembre: i
[contesti aggiornati con le evidenze OTel/SBOM](plack-source-rebinding.md)
collegano la nuova istanza e i sei evidence ID, conservando separatamente la
prova originaria di upgrade e la verifica del suo perimetro di riuso.
