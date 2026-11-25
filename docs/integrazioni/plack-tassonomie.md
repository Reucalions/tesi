# Plack: raccordo D3FEND e contesto ATT&CK

Aggiornamento successivo: [primo percorso nativo Plack concluso e servizi correnti](plack-primo-percorso-nativo.md).
Questo documento conserva lo stato del passo precedente.

Implementato il 21 novembre 2026. Le annotazioni accompagnano i rimedi del KG
nel percorso canonico, nel trasporto MCP/REST, nelle decisioni SaaS e nella
provenance. Gli agenti continuano a usare MCP → SaaS → Fabric. I due repository
esterni rimangono su `costa-thesis`; il framework rimane su `full`.

## Associazioni del caso

| Candidata | Individuo KG | Classificazione difensiva |
| --- | --- | --- |
| `S_PLACK_UPGRADE` | `CVE-2025-40923_Containers_Cna_Solutions` | Software Update, `D3-SU` |
| `S_PLACK_SECURE_SID` | `CVE-2025-40923_Containers_Cna_Workarounds` | Application Configuration Hardening, `D3-ACH` |

Sono classificazioni esplicite dell'operatore, motivate dalle azioni
dell'[advisory CPAN](https://lists.security.metacpan.org/cve-announce/msg/31223483/)
e dalle definizioni MITRE di
[Software Update](https://d3fend.mitre.org/technique/d3f:SoftwareUpdate/) e
[Application Configuration Hardening](https://d3fend.mitre.org/technique/d3f:ApplicationConfigurationHardening/).
MITRE non viene presentato come autore del mapping di questa CVE o come
certificatore dell'implementazione del workaround.

Per ATT&CK è annotata una sola **ipotesi contestuale**,
[T1606.001, Web Cookies](https://attack.mitre.org/versions/v20/techniques/T1606/001/),
versione della tecnica 1.1 nel catalogo Enterprise 20. L'advisory documenta
identificativi prevedibili e il possibile accesso non autorizzato: costruire
un cookie contenente un identificativo indovinato è un'ipotesi dell'analista.
Il workload non ha esercitato predizione, falsificazione di cookie o accesso
all'account altrui. `observed` è obbligatoriamente `false`; gli evidence ID OTel
continuano a identificare richieste applicative lecite. Non è asserita una
relazione ufficiale CVE–ATT&CK. T1550.004 è stata consultata, ma non viene
associata automaticamente: la sua descrizione riguarda cookie sottratti,
mentre il caso riguarda identificativi prevedibili.

## Identità e versioni delle fonti

La distribuzione ufficiale
[D3FEND 1.6.0 in Turtle](https://d3fend.mitre.org/ontologies/d3fend/1.6.0/d3fend.ttl)
è stata acquisita e letta con RDFLib: 47.397 triple, `owl:versionInfo` 1.6.0,
SHA-256 `4909a5bb66b75d2c359624398848936fb56a6b246bcd5cfcd277977a1277753a`.
Sono conservati anche HTML delle tecniche ATT&CK consultate e dell'advisory,
URL, timestamp di acquisizione e digest dei byte.

`thesis_agents/data/mitre-taxonomy-plack-v1.json` conserva la selezione
controllata delle identità. `reviewedTaxonomy.ts` contiene gli stessi dati nel
SaaS. La selezione comprende otto profili, non tutta l'ontologia MITRE.
Il classificatore generico usa ora nomi e identificativi verificati, fra cui
Execution Isolation (`D3-EI`), Credential Hardening (`D3-CH`), Account Locking
(`D3-AL`) e Local File Permissions (`D3-LFP`). Le vecchie associazioni
`ConfigurationHardening`/`D3-CH` e `CredentialHardening`/`D3-CRH` sono corrette.
Classi locali aggiuntive e nomi personalizzati non ricevono più ID MITRE
inventati. Il file OWL storico di 846 byte resta un artefatto precedente;
il classificatore non lo carica automaticamente come vocabolario ufficiale.

## Percorso e compatibilità

Il contratto `taxonomy-annotations-v1` contiene CVE, mapping difensivo,
release, URL/digest delle fonti, metodo, motivazione e ipotesi ATT&CK.
`effect: annotation-only` esplicita il perimetro. Non contiene pesi o confidenze
euristiche. Python e SaaS rifiutano identità/versioni discordanti, campi
aggiuntivi e la promozione di un'ipotesi ad attacco osservato.

`CandidateBinding` accetta descrizione e annotazioni opzionali. L'adapter le
trasferisce alle candidate native conservando ID/nome KG. Al generatore
Bottalico viene inviata la proiezione del contratto originario; le annotazioni
restano legate alla richiesta completa tramite digest. Topologia, archi,
proiezione ALN e score non vengono modificati. Non sono introdotti assiomi
D3FEND nell'ontologia Tiny-ME: questa fase implementa classificazione e
tracciabilità, senza attribuire al reasoner nuove deduzioni.

L'estensione MCP richiede `taxonomy_schema_version: 1` nel profilo e
`FABLO_TAXONOMY_SCHEMA_VERSION=1` nel bridge. Il default è 0. La discovery
originaria v1/v2 e la policy operativa v2 mantengono i contratti precedenti.
Il nuovo schema è fissato in `shared-mcp-taxonomy-v1.json`.
Quando assenti, i nuovi campi dei binding non vengono serializzati.

Il SaaS conserva le annotazioni nelle righe del ranking e nelle decisioni
persistite. La provenance le registra come entità di origine
`submitted-operator-reviewed`; non inventa un'attività SaaS di arricchimento
per il grafo canonico fornito. Il client controlla input digest, restituzione
delle annotazioni e riletture di decisione/provenance. La classificazione non
concede permessi: A continua a consentire l'upgrade, B continua a vietarlo.

## Preparazione riproducibile

```bash
.venv/bin/python examples/observed-plack/annotate_scenario.py \
  --bundle output/plack-source-rebinding-20261121/bundle-r2 \
  --sources output/plack-taxonomy-20261121/sources \
  --output output/plack-taxonomy-20261121/bundle-r1
```

L'output deve essere nuovo. Il compilatore verifica i file del bundle padre e
le fonti fissate, conserva osservazioni/ontologie/policy e produce un bundle
`plack-context-bindings-v3`. Il catalogo contiene le annotazioni;
`canonical-bindings.json` è l'input aggiornato per la preparazione canonica.
Il precedente `bindings.json` mantiene il raccordo operativo e gli IRI.

Lo snapshot condiviso riceve una nuova identità v2, che include nel materiale
catalogo, binding canonici e riferimento tassonomico. I profili di ranking dei
due tenant sono aggiornati allo stesso snapshot. Le ontologie di ranking e di
validazione e le osservazioni restano byte per byte quelle del bundle padre.
La preparazione non registra automaticamente lo snapshot e non produce ranking.
`prepare_services.py` riconosce il bundle v3 e abilita esplicitamente il nuovo
schema nei profili MCP.

## Verifiche ed evidenze

Evidenze in `output/plack-taxonomy-20261121/`: fonti, bundle, piano di
applicazione, backup dei file modificati, build isolate e log.
Il collaudo `tests/support/taxonomy_saas_smoke.py` attraversa il client Python,
il bridge stdio e le API HTTP SaaS per Org1MSP e Org2MSP. **Fabric e
autenticazione sono simulati in questo collaudo**. Il confronto verifica
topologia/score invariati e annotazioni/provenance preservate; un'annotazione
incoerente produce HTTP 400 senza una terza scrittura nel ledger simulato.
Questa verifica non costituisce il primo ranking reale Plack.

Il prossimo incremento distribuisce/rilegge le ontologie e registra/verifica
il nuovo snapshot reale attraverso i tool, prima del ranking e della
validazione dei due tenant. Comunità CAMEL, baseline deterministica e feedback
restano nei task successivi.

## Servizi aggiornati

I due SaaS Plack sono aggiornati all'immagine
`costa-fablo-rest:plack-taxonomy-20261121`, fissata tramite ID immutabile nel
compose. I profili da usare ora si trovano in
`output/plack-taxonomy-20261121/services/tenant-a/` e `tenant-b/`;
le variabili non segrete sono in `services/services.env`.
Il bridge è compilato in `services/bridge/build/index.js`.
Restano le porte 8801/8802, i volumi distinti e le stesse chiavi ontologiche.
Le fonti su 8003/8004/8005 continuano a servire gli artefatti già acquisiti.

La readiness effettiva verifica enrollment/discovery e discovery MCP estesa,
con rifiuto di un mapping incoerente tramite tool. I 36 container estranei
all'aggiornamento dei due SaaS sono invariati. Lo snapshot
`urn:costa:plack:snapshot:v2:0202bc974230e8a5` è ancora da registrare; i nodi
mantengono il seed bootstrap. Questo incremento non invia ranking validi.
Passati 819 test Python, 190 SaaS e 40 bridge.
