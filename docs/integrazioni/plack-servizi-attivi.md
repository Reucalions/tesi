# Plack: build SaaS e servizi predisposti

Aggiornamento successivo: [primo percorso nativo Plack concluso e servizi correnti](plack-primo-percorso-nativo.md).
Questo documento conserva lo stato del passo precedente.

Aggiornamento successivo del 21 novembre: i due SaaS e i profili MCP sono stati
aggiornati per il [raccordo D3FEND/ATT&CK](plack-tassonomie.md). Per proseguire
usare `output/plack-taxonomy-20261121/services/` e il nuovo bundle/snapshot v2.
Le sezioni seguenti documentano l'avvio iniziale, conservato nelle evidenze.

Il 21 novembre 2026 è stata costruita e attivata una nuova immagine SaaS,
`costa-fablo-rest:plack-20261121`, dai sorgenti del working tree ledger su
`costa-thesis`. Il tag precedente resta invariato. Il compose generato usa
l'ID immutabile dell'immagine; digest, input e log sono in
`output/plack-saas-services-20261121/`.

La build contiene Node 22.12.0 e `operational-action-policy-v2`, con digest
`sha256:af4c010aa823e9d12698f2fa663fdd06b93fee8f21e1d2d945d4195c385c3b9d`.
La verifica è stata eseguita anche in un container temporaneo senza rete.
Suite TypeScript eseguite in copie isolate: **181 test SaaS in 18 suite**,
**34 test bridge in quattro file**. Passati anche otto test Python del nuovo
preparatore, Ruff e `git diff --check`. Non sono state eseguite suite negli
store live dei repository esterni.

## Servizi attivi al collaudo

| Componente | Indirizzo o nome | Scopo |
| --- | --- | --- |
| SaaS tenant A | `http://127.0.0.1:8801` | Org1MSP, volume e contesto dedicati |
| SaaS tenant B | `http://127.0.0.1:8802` | Org2MSP, volume e contesto dedicati |
| CTI MCP | `http://127.0.0.1:8003/mcp` | Query sul dataset reale fissato |
| OTel | `http://127.0.0.1:8004/v1/observations` | Export SDK baseline già acquisito |
| SBOM | `http://127.0.0.1:8005/v1/enrichment` | SBOM CPAN fornita, OSV unsupported |
| Fabric | `costa_cti_consortium_basic` | Canale `consortium`, quattro peer |

Il nuovo Fabric usa il target separato `testbed/fablo-target/`, il dominio
`costa.test` e le porte già predisposte. I quattro peer riportano gli stessi
hash e altezza **9** dopo bootstrap e installazione dei due chaincode,
`user-registry` e `argumentation`, versione 1.0/sequenza 1.
Sono transazioni di inizializzazione sulla nuova rete, non ranking o risultati
del caso Plack. Le istanze CCaaS sono distinte per peer e contratto.

I due SaaS usano il progetto compose `plack-costa-saas`, con volumi
`plack-costa-saas_saas-org1-data` e `plack-costa-saas_saas-org2-data`.
Le chiavi ontologiche configurate sono quelle del
[bundle aggiornato](plack-source-rebinding.md):

- A: `costa-plack-tenant-a-1c5dcfb8d97e5700`;
- B: `costa-plack-tenant-b-56c409159b7c59d8`.

I file di preparazione registrano le chiavi effettive: verificarli prima di
riusare un bundle rigenerato. La chiave configurata non prova che l'ontologia
sia già caricata.

## Verifiche effettuate

Enrollment e discovery Fabric tramite i due nuovi SaaS sono riusciti.
Entrambi vedono Org1MSP/Org2MSP e i quattro peer del canale consortile.
La discovery dei due bridge è stata controllata dal client del framework
contro gli schemi MCP v2. Le letture di una decisione assente restituiscono
l'errore HTTP previsto; non è stato creato un ranking per rendere positiva
una verifica di disponibilità.

Sulla rotta di finalizzazione, una richiesta con il tenant opposto viene
respinta con HTTP 403. La richiesta del tenant autenticato procede fino alla
verifica della decisione assente, che restituisce HTTP 400. La cache asset
conserva invece il comportamento pubblico del servizio originario: la prova
non dichiara un controllo uniforme di autorizzazione su tutte le rotte o
riservatezza dello stato pubblico Fabric fra membri del consorzio.

I client del framework hanno inoltre acquisito OTel, CTI MCP HTTP e SBOM per
entrambi i tenant in due directory di collaudo separate. Il pacchetto resta
`Plack::Middleware::Session` 0.34, l'evidence ID primario resta
`otel:8bb619ed2e84ff1300b01580` e il CTI restituisce `CVE-2025-40923`.
Le letture dei gateway hanno nuovi timestamp di acquisizione; i byte delle
fonti e i timestamp degli eventi del 20 novembre restano invariati.
OSV unsupported ed esposizione/deserializzazione ignote sono preservati.

Il canale storico `my-channel` mantiene altezza **203** e gli stessi hash
dei blocchi. Container, reti, volumi e tag delle immagini preesistenti sono
verificati separatamente nell'audit; nessun reset o sostituzione della rete
storica. I repository esterni restano su `costa-thesis`, il framework sul
`full` concordato. Nessuna chiamata LLM o mitigazione applicata.

## File e ripresa

Il nuovo [`prepare_services.py`](../../examples/observed-plack/prepare_services.py)
verifica branch, bundle, ID dell'immagine, MSP, peer, porte, volumi e chiavi
distinte. Genera configurazioni senza avviare servizi o inserire credenziali.
Il risultato usato è `output/plack-saas-services-20261121/services/`:

- `compose.saas.json`: due servizi con immagine fissata e chiavi distinte;
- `services.env`: variabili non segrete per i bridge;
- `bridge/`: copia isolata e compilata del bridge Costa;
- `tenant-a/`, `tenant-b/`: profili `shared-mcp.json`, `sources.json` e input;
- `manifest.json`: input della preparazione; non attesta una distribuzione.

Per leggere lo stato SaaS:

```sh
docker compose --project-name plack-costa-saas \
  -f output/plack-saas-services-20261121/services/compose.saas.json ps
```

I bridge sono processi MCP stdio avviati dal client quando servono. Per usare
i profili, caricare le variabili non segrete in `services.env` nell'ambiente
del processo del framework. Le identità dei due SaaS provengono dai rispettivi
CA del testbed; token e chiavi private non sono salvati nei log di collaudo.

I tre servizi Python sono processi dedicati. PID, comando e firma di avvio
sono in `output/plack-saas-services-20261121/runtime/processes.json`;
`start_sources.py` documenta il lancio e rifiuta porte occupate. I log runtime
possono cambiare con le richieste e sono esclusi dal manifesto delle evidenze
immutabili. Prima di terminare un processo verificare PID e firma, per evitare
di agire su un PID riutilizzato dal sistema.

Il bootstrap Fabric è già eseguito: non ripetere `up`, `reset`, prune o
generazione dei certificati sul target popolato. Il comando root `./fablo up`
continua a riferirsi alla rete storica. Il nuovo profilo non avvia in questo
passo Prometheus/Grafana; le metriche restano un'attività della roadmap.

## Passo successivo

Le ontologie Plack non sono ancora distribuite/rilette e lo snapshot Plack
non è ancora registrato nei SaaS. Lo snapshot iniziale esposto dal servizio è
quello seed di bootstrap: non è lo snapshot scientifico fissato per il caso.
I profili prodotti sono configurazioni dei componenti, non un profilo completo
che autorizzi a usare implicitamente lo snapshot iniziale.

Il prossimo task è caricare e rileggere le ontologie attraverso i tool,
registrare esplicitamente lo snapshot del caso e completare i profili per
ranking e validazione reali dei due tenant. Il percorso applicativo resta
`SharedServicesClient → MCP → SaaS → Fabric`. Le verifiche CLI sui peer in
questo passo sono diagnostica infrastrutturale, non accesso diretto degli agenti.
