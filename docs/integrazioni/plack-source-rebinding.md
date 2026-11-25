# Plack: evidenze OTel/SBOM e contesti dei tenant

Il passo del 21 novembre 2026 collega le fonti già acquisite ai contesti di
validazione. Il nuovo bundle è
`output/plack-source-rebinding-20261121/bundle-r2/`.
La baseline descritta resta Session **0.34** sull'istanza
`plack-c522c956a76f9efb74a8168c2f7a5c74`, osservata il 20 novembre.
Non viene eseguito nuovamente il workload né aggiornata la data di acquisizione.

## Cosa viene collegato

`prepare_scenario.py` accetta ora `--source-integration` e `--source-check`.
Il verificatore aggiuntivo `source_binding.py` controlla la catena completa:
report nativo, export SDK, snapshot del gateway, runtime evidence, assessment
CTI reale, vulnerability report, SBOM e contesto supply chain.
I digest del manifesto e le proiezioni vengono ricalcolati; non basta un flag
`passed` nel resoconto del collaudo precedente.

Per ogni tenant il compilatore conserva gli artefatti acquisiti e produce:

- `telemetry-input.json`: selettore storico dell'istanza e della finestra,
  con capacità vuote e divieti dichiarati; non concede capacità tecniche.
- `runtime-evidence.json`: copia dell'evidenza pubblicata nel collaudo HTTP/MCP.
- `validation-ontology.owl` e `validation-scope.json`: contesto aggiornato,
  prerequisiti, policy operativa v2 e nuova chiave basata sul digest.
- `context-provenance.json`: evidence ID, hash degli snapshot, SBOM, assessment,
  riferimenti alle fonti e origine di ogni fatto.
- `ranking-profile.json`: stesso catalogo e snapshot comune del bundle
  precedente, con identità MSP del relativo tenant.

Nelle ontologie il contesto conserva `describesObservedInstance` e aggiunge
`groundedInRuntimeEvidence` verso tutti i sei evidence ID OTel,
`usesTelemetrySnapshot` e `usesSupplyChainSnapshot` verso i digest degli
snapshot del relativo tenant. Sono collegamenti di provenienza; non attribuiscono
un nuovo rimedio al KG né un'equivalenza ontologica.

I tenant condividono osservazioni, istanza, evidence ID, CTI, SBOM, catalogo e
snapshot di ranking. Le acquisizioni dei gateway hanno timestamp distinti:
gli snapshot e i relativi digest restano quelli effettivamente acquisiti per
ciascun tenant. Non vengono forzati a essere uguali. Ontologie, contesti,
chiavi e policy restano distinti; B continua a vietare `upgrade`.

La query CTI usa il nome osservato e il suo evidence ID OTel. Il vendor non era
un attributo runtime: `MIYAGAWA` viene verificato nell'identità risolta dal KG,
senza aggiungerlo retroattivamente alla query. Il risultato rimane
`CVE-2025-40923` sul dataset già fissato. La copertura OSV resta `unsupported`;
esposizione di rete e deserializzazione restano ignote.

## Come si conserva la prova di upgrade

La prova **0.34 → 0.36** appartiene al workload di riferimento precedente.
Per riutilizzarla il comando deve indicare esplicitamente `--upgrade-reference`.
Il controllo originario della prova rimane rigoroso: non si sostituiscono i
digest del riferimento con quelli del nuovo workload.

Il nuovo `upgrade-reuse.json` confronta il perimetro della prova locale:
runtime Perl e digest dell'eseguibile, lock CPAN, applicazione, script osservatore,
versioni Session/Plack e nomi, dimensioni e hash dei **104 moduli caricati**.
I due perimetri coincidono. Percorsi di installazione e identità dei processi
restano distinti e sono conservati nelle fonti originali.

I due fatti `package_upgrade` e `upgrade_compatibility_verified` hanno origine
`reused-local-upgrade-preflight`, con riferimenti sia alla prova originaria sia
al controllo di equivalenza. Il manifesto distingue riferimento e destinatario
e dichiara `upgrade_executed_on_target: false`: Session osservato resta 0.34.
Non vengono attestati tutti i binari delle estensioni native, l'intero sistema
operativo o un deployment remoto. La qualificazione vale per il dimostratore
locale e non concede permessi al tenant B.

Senza prova opzionale i due prerequisiti restano ignoti. Una differenza nel
perimetro, nei riferimenti o nei byte della prova interrompe la preparazione.

## Riproduzione

Eseguire dalla radice del framework, usando una destinazione nuova:

```sh
PYTHONPATH=. .venv/bin/python examples/observed-plack/prepare_scenario.py \
  --workload output/plack-otel-sbom-20261120/run-r2/workload \
  --cti output/plack-otel-sbom-20261120/http-check-r3/baseline/tenant-a/cti_assessment.json \
  --projection output/plack-semantic-check-20261119/ontologies/kg-projection.owl \
  --policies config/plack/tenant-policies.json \
  --source-integration output/plack-otel-sbom-20261120/run-r2 \
  --source-check output/plack-otel-sbom-20261120/http-check-r3 \
  --upgrade-evidence output/plack-upgrade-check-20261120/run-r2/upgrade-evidence.json \
  --upgrade-reference output/plack-observed-workload-20261119/run-r2 \
  --output output/plack-rebound-new
```

Il nuovo contratto di preparazione è `plack-context-bindings-v2`. Il percorso
precedente, senza gli argomenti delle fonti, conserva il contratto v1.
Il bundle contiene copie delle fonti usate, dei due collaudi baseline, della
prova originaria e del relativo riferimento, oltre ai digest di tutti i file.
I percorsi runtime riportati nelle osservazioni restano quelli storici.

## Verifiche e passo successivo

I test controllano replay di vecchi evidence ID CTI, scambio di policy,
capacità iniettate nell'input, export o inventari diversi, query supply chain
non corrispondenti, timestamp e puntatori nativi errati, ed equivalenza della
prova di upgrade. Il parser canonico fissato legge **123 asserzioni per tenant**
e verifica la conservazione delle 81 asserzioni della proiezione originale.
Il controllo strutturale non è un'inferenza Tiny-ME.
Passati **85 test mirati** e l'intera suite di **791 test**, con due warning
RDFLib preesistenti. Ruff e `git diff --check` passati. Audit e digest sono in
`output/plack-source-rebinding-20261121/verification.json` e
`artifact-manifest.json`.

Nessun nuovo servizio, accesso Fabric, ranking o esecuzione CAMEL in questo passo.
Il percorso degli agenti resta `SharedServicesClient → MCP → SaaS → Fabric`.
I repository esterni restano su `costa-thesis`; il framework resta sul `full`
concordato. Il passo successivo è la build SaaS aggiornata e la predisposizione
dei servizi, poi distribuzione/rilettura delle ontologie e ranking/validazione
attraverso i tool. I vecchi endpoint temporanei non sono dichiarati attivi e
il bundle non è ancora un profilo completo di esecuzione.
