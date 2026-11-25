# Plack: primo percorso nativo sui due tenant — 21 novembre 2026

Il punto 1 della [roadmap](../roadmap-plack-attuale.md) è concluso.
Ontologie pubblicate/rilette, snapshot v2 registrato e attivo nei due SaaS,
ranking nativo, validazioni Tiny-ME e operative, selezione e finalizzazione
con commit e rilettura sono stati eseguiti sui servizi reali.
Il tenant A sceglie l'upgrade; il tenant B sceglie il generatore sicuro.
Le azioni restano in dry-run.

## Esiti effettivi

| Tenant | Upgrade | Generatore sicuro | Selezione |
| --- | --- | --- | --- |
| A / Org1MSP | Semantica e policy accettano | Semantica e policy accettano | `S_PLACK_UPGRADE` |
| B / Org2MSP | Semantica e policy rifiutano | Semantica e policy accettano | `S_PLACK_SECURE_SID` |

Il ranking nativo assegna a entrambe le candidate **0.9803590774536133**,
in entrambi i tenant. Il servizio ordina i pareggi per ID: `..._Solutions`
precede `..._Workarounds`. La selezione percorre questo ordine e sceglie la
prima candidata con stato effettivo `accepted`. Per B il fallback è quindi
verificato in presenza di un pareggio; non dimostra una preferenza numerica
stretta per l'upgrade. Nessuno score o arco è stato modificato per ottenere
questo esito. Topologia: `bottalico-directed-ring-v1`.

Tiny-ME restituisce score 100 e penalità nulle per i due rimedi in A e per il
workaround in B. L'upgrade in B ha score 99 e contraction penalty 1; la policy
operativa rileva anche il divieto di upgrade. Il contesto ontologico rappresenta
i prerequisiti dichiarati e verificati nelle prove precedenti: il reasoner
non osserva autonomamente un'applicazione della mitigazione.

Le finalizzazioni hanno validation code 0 e commit riuscito:

| Tenant | Decisione | Blocco, indice da zero | Finalizzazione |
| --- | --- | --- | --- |
| A | `DEC_CVE-2025-40923_5e19af5b-d825-42fe-8ba0-645106ef09cc` | 14 | `FIN_f113849e37c8703223caa997d0662756a90a196d607f96e7d0e53361e98d0e46` |
| B | `DEC_CVE-2025-40923_74707c2b-896f-4c1f-a7a4-616d7f6df9e5` | 17 | `FIN_548e536b36404c1117c8ac348a2236e15408880e25eea260481e553f30b5970a` |

JSON originali di raccomandazione e provenance, digest e transaction ID sono
conservati nei checkpoint. Rilettura separata via MCP e ripetizione idempotente
restituiscono lo stesso record e commit anche dopo il riavvio dei due SaaS.
Le verifiche non hanno prodotto nuovi blocchi: i quattro peer sono all'altezza
18, con gli stessi hash di blocco. Il ledger storico resta all'altezza 203.

## Conoscenza effettivamente usata

Bundle immutato: `output/plack-taxonomy-20261121/bundle-r1/`.
Snapshot comune: `urn:costa:plack:snapshot:v2:0202bc974230e8a5`.
Manifest digest:
`sha256:0202bc974230e8a5ea628ecca561e0e03c0d25f1e458f3f56e77c69322ccbcdf`.

La preparazione ha riletto il KG originale di 5 GB e rigenerato per ciascun
tenant la proiezione ALN. Entrambe coincidono byte per byte con il bundle:
`sha256:1fa6d8d62c376b1cff51200b7576e8272856e2368ed558b39be4ddbc061d5874`.
Gli individui delle due strategie provengono dal KG originale.

Il manifesto di deployment verifica sette file reali: proiezione di ranking,
indice affected SQLite, catalogo, binding operativi e canonici, riferimento
tassonomico e materiale JSON canonico che determina l'identità dello snapshot.
La registrazione accetta soltanto il record configurato e verificato; registro
e puntatore attivo persistono nei volumi separati dei due SaaS. Questo registro
degli snapshot è nel SaaS; il registro condiviso delle strategie della roadmap
non è ancora implementato.

Le ontologie sono invece pubblicate sul ledger mediante le funzioni esistenti
`StoreTBoxTest` e `ReadOntology`, dietro tool di dominio:

- comune: `costa-plack-ranking-1fa6d8d62c376b1c`, creata al blocco 9 da A e
  ritrovata identica da B senza una seconda scrittura;
- contesto A: `costa-plack-tenant-a-1c5dcfb8d97e5700`, blocco 10;
- contesto B: `costa-plack-tenant-b-56c409159b7c59d8`, blocco 11.

I quattro server CCaaS di ranking montano in sola lettura la stessa proiezione
Plack e usano `ARGUMENTATION_ONTOLOGY_PATH`. Una verifica dell'operatore ha
riletto digest del file e del binario in tutti e quattro i container.
La copia su ledger non sostituisce il file usato dal ranking: entrambe le
collocazioni sono state controllate. Tiny-ME usa la chiave del contesto
specificata nelle richieste di validazione.

## Modifiche necessarie

Aggiunti al bridge `publish_ontology`, `read_ontology` e
`verify_knowledge_deployment`, con API SaaS corrispondenti. Il SaaS limita le
scritture alle chiavi e ai byte configurati, verifica l'MSP autenticato,
richiede commit valido per una nuova pubblicazione e rilegge i byte dal ledger.
Una chiave con contenuto diverso non viene sovrascritta. L'attivazione dello
snapshot richiede anche il controllo delle ontologie pubblicate.

Il nuovo `KnowledgeDeploymentClient` autorizza separatamente questi tre tool e
quattro tool di gestione snapshot, con schemi MCP fissati. I normali agenti
conservano i quattro tool decisionali; i due di finalizzazione restano opt-in.
Il percorso applicativo usa MCP → SaaS → Fabric, senza SDK Fabric negli agenti.
Le letture Docker/peer qui documentate sono verifiche infrastrutturali
esplicite dell'operatore.

Il primo tentativo di finalizzazione A ha evidenziato che il vecchio contratto
rifiutava `taxonomyAnnotations`. Corretto il validatore SaaS, che confronta
anche le annotazioni con il ranking salvato; aggiunto al documento Go il campo
opzionale di metadati, conservato nei byte originali e nei digest. Le identità
MITRE sono validate dal SaaS; il chaincode conserva il JSON e verifica il
ranking nativo. Non è stata estesa la semantica di ranking del chaincode.

A è stata finalizzata riprendendo esplicitamente la selezione originale dopo
la correzione, senza ripetere il ranking. Il tentativo rifiutato resta archiviato
in `tenant-a/finalization/`; quello completato è in
`tenant-a/finalization-completed/`. Il percorso B è in `tenant-b/finalization/`.

Questo collaudo è guidato dall'operatore: contratto
`operator-case-candidates-v1`, `inference=not_performed` e nessuna stima numerica
inventata nelle candidate. Le annotazioni D3FEND e l'ipotesi ATT&CK restano
metadati. La provenance esplicita che i ruoli produttori del workflow non sono
un'attestazione dell'esecuzione di agenti CAMEL. Le comunità CAMEL sono il punto 2;
questo collaudo non è ancora la baseline sperimentale del punto 3.

## Servizi e prove conservate

Configurazioni correnti: `output/plack-native-20261121/services/`.
Usare `compose.saas.json`, `compose.ranking.json` e i profili `tenant-*/shared-mcp.json`
di questa directory. Le configurazioni dei passi precedenti descrivono i
rispettivi deployment storici. Non rilanciare l'inizializzazione Fablo, che
rigenererebbe il materiale della rete già avviata.

Immagini finali, per ID Docker immutabile:

- SaaS `costa-fablo-rest:plack-native-r2-20261121`:
  `sha256:ae60d9a3c09bd7cff4ac358d1a3927f4b3ac692cbe6cafed81d267020539fdc3`;
- argumentation `costa-cti-argumentation:plack-native-20261121`:
  `sha256:f88d621e3ee85cbe840a08a660101f50e4bcfc4f190bc253d978c916939b1b18`.

L'aggiornamento riguarda le immagini dei server CCaaS sugli endpoint del
package di connessione esistente; la definizione Fabric resta versione 1.0,
sequenza 1. Il package CCaaS non attesta il contenuto dell'immagine: ID e file
misurati sono registrati separatamente nell'audit dell'operatore.
Sorgenti dell'algoritmo e librerie native invariati; il binario include ora
anche il campo opzionale per la raccomandazione. La rete storica, i quattro
user-registry, i peer e gli altri servizi non sono stati ricreati. I quattro
precedenti container di ranking Plack restano spenti come backup; immagini,
ledger, file e relazioni precedenti sono conservati.

Prove in `output/plack-native-20261121/`:

- `verification.json`, `artifact-manifest.json`: sintesi e integrità delle prove;
- `knowledge-{a,b}/` e `knowledge-{a,b}-after-restart/`: pubblicazione, digest,
  registrazione, attivazione e ripristino;
- `tenant-{a,b}/`: preparazione, risposte native, validazioni, selezione e
  finalizzazione con audit MCP e durate per chiamata;
- `final-readback/`: riletture a freddo, idempotenza e cinque rifiuti attesi;
- `native-runtime-attestation.json`, `runtime-verification.json`,
  `ledgers-after.json`: digest nei container, risorse conservate e ledger;
- `source-change-plan*.json`, `source-backup*/`: modifiche circoscritte e originali.

Verifiche concluse: **830 test Python, 200 SaaS, 40 bridge e 18 Go**.
I test unitari/di contratto usano fixture dichiarate; le prove native descritte
sopra usano il Fabric reale. Due deprecazioni RDFLib già presenti.
Le prove MCP reali rifiutano la finalizzazione del tenant estraneo, le letture
dell'ontologia di contesto dell'altro tenant attraverso queste API, un'ontologia
alterata e uno snapshot inventato. Non dimostrano riservatezza dello stato
replicato dagli amministratori dei peer.

L'assurance del servizio mantiene `verified=false`: la sua identità chaincode
precedente è ancora `UNVERIFIABLE`. Non si presenta il relativo digest di label
come hash del binario. La verifica dei file e delle immagini del deployment è
un'evidenza separata. Anche `deployment_verified=false` e
`action_execution=not_performed` restano espliciti nei contratti di risposta.
Non sono stati aggiornati o riconfigurati i workload Plack dei tenant.

## Riproduzione del collaudo

Gli script in `examples/observed-plack/` separano preparazione e deployment:
`prepare_native.py` prepara un checkpoint da KG originale e catalogo fissato;
`deploy_native_config.py` genera solo configurazioni revisionabili;
`run_native.py --mode deploy|verify|run|finalize` usa i tool;
`verify_native.py` controlla run salvati, idempotenza e rifiuti attesi.
Le directory di output devono essere nuove; `finalize` è una ripresa esplicita
dalla selezione già verificata. Le variabili pubbliche dei profili sono in
`services/services.env`; non servono token persistiti negli artefatti.

Per rileggere le prove senza rieseguire ranking o mitigazioni:

```sh
.venv/bin/python examples/observed-plack/verify_native.py \
  --services output/plack-native-20261121/services \
  --root output/plack-native-20261121 \
  --output /tmp/plack-native-readback-nuovo
```

Il prossimo task è collegare due comunità CAMEL allo stesso caso e agli stessi
servizi, mantenendo separate identità, sessioni, memoria e artefatti dei tenant.
