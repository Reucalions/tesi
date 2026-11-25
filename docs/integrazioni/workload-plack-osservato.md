# Workload Plack: identità e capacità osservate

Il 19–20 novembre 2026 è stato completato il piccolo workload Perl per
**CVE-2025-40923**, dopo l'estensione del
[contratto operativo](workaround-plack-contratto-operativo.md).
L'identità ora proviene da un modulo effettivamente caricato, e le condizioni
tecniche del workaround hanno evidenze locali riproducibili.

## Applicazione e configurazioni

Sorgenti in [`examples/observed-plack/`](../../examples/observed-plack/README.md).
Applicazione PSGI con middleware Plack e sessioni in memoria. Il preparatore
crea una nuova directory, verifica gli archivi ufficiali e installa le
dipendenze esclusivamente al suo interno. Il lock fissa 39 distribuzioni CPAN
e 307 voci dell'indice; nella prova finale risultano 449 file installati.
Le dipendenze di build sono incluse nel lock ma non tutte sono caricate a runtime.

Ambiente collaudato: macOS arm64, Perl 5.42.2, Plack 1.0057,
Plack::Middleware::Session 0.34, Crypt::SysRandom 0.007.
Eseguite una prima installazione di scoperta e due installazioni nuove dal
mirror locale congelato. La prova finale è `run-r2`; i tentativi precedenti
restano conservati.

Due istanze indipendenti eseguono gli stessi sorgenti e la stessa dipendenza:

| Configurazione | Richieste riuscite | Sessioni create e riprese | Invocazioni dell'override |
| --- | --- | --- | --- |
| `baseline`, generatore originale | 6 | 3 | 0 |
| `workaround`, generatore configurato | 6 | 3 | 3 |

Il termine `baseline` qui riguarda la configurazione del generatore, non il
confronto deterministico/CAMEL previsto dalla roadmap.

Le richieste attraversano il middleware reale con `Plack::Test::MockHTTP`:
oggetti HTTP e applicazione PSGI nello stesso processo, senza server di rete.
Per ciascuna sessione il contatore passa da 1 a 2 con lo stesso cookie.
Nel workaround gli hash degli ID restituiti dal callback coincidono con quelli
dei cookie creati dal middleware. La prova verifica quindi l'uso del generatore
da parte dell'applicazione, oltre alla sua configurabilità.

Il generatore richiede 20 byte a `Crypt::SysRandom::random_bytes` e li codifica
in 40 caratteri esadecimali. Il validatore della 0.34 li accetta senza modifiche.
L'[avviso ufficiale CPAN](https://lists.security.metacpan.org/cve-announce/msg/31223483/)
prescrive questo tipo di override per chi non può aggiornare; la libreria
di entropia è quella utilizzata anche nella
[correzione upstream](https://github.com/plack/Plack-Middleware-Session/pull/52).

## Evidenze e ambito delle capacità

Versione letta da `$Plack::Middleware::Session::VERSION`, percorso da `%INC`,
hash dei file caricati e inventario dei moduli. Il preparatore confronta i
moduli critici con i sorgenti degli archivi CPAN congelati. Non ricava la versione
dal solo nome della cartella o da un parametro del caso.

| Condizione della policy v2 | Evidenza e limite |
| --- | --- |
| `sid_generator_override_supported` | Override passato all'oggetto Cookie ereditato da State; tre invocazioni corrispondenti ai cookie effettivi |
| `system_entropy_available` | Lettura riuscita di 20 byte tramite la libreria e prova diretta sul dispositivo a caratteri `/dev/urandom` |
| `secure_generator_implementation_verified` | Sorgente CPAN e codice applicativo verificati con hash, codifica senza perdita, controlli su lunghezza/byte e guasti; verifica locale, non certificazione crittografica |
| `configuration_activation_verified` | Processo nuovo con configurazione sicura e richieste riuscite; procedura di avvio verificata esclusivamente per questa applicazione di prova |
| `configuration_change_permitted` | **Ignoto**: deve essere dichiarato dalla policy del tenant, non osservato dal runtime |

Il backend `/dev/urandom` della libreria è una **deduzione dal sorgente
verificato di Crypt::SysRandom 0.007** e dall'assenza dei backend XS/Win32
nell'inventario, insieme alle letture riuscite. Il nome del callback a runtime
è anonimo e da solo non identifica il backend. La selezione dei backend è
descritta nella [documentazione ufficiale](https://metacpan.org/pod/Crypt::SysRandom).
Non sono usati test statistici sulla casualità come prova di sicurezza.

I quattro nomi tecnici in `capabilities.json` sono qualificati come verifiche
preliminari locali della configurazione proposta. Non attestano che il
generatore sicuro sia attivo nell'istanza `baseline`, che resta con il default
originale. Non vengono trasferiti automaticamente a un contesto di tenant.
L'attivazione richiede un nuovo processo: hot reload, autorizzazione al riavvio,
finestre di manutenzione, disponibilità e conservazione delle sessioni durante
una distribuzione non sono stati verificati. I due store di sessione sono
distinti e temporanei. Nessun servizio attivo è stato riconfigurato.

## Verifiche e CTI

Passati **19 controlli Perl**: richiesta di 20 byte, codifica, validatore
originale, callback e sei errori di entropia — eccezione, undef, stringa vuota,
lettura corta, lunga e stringa Unicode. Anche un guasto iniettato durante una
richiesta PSGI impedisce di creare una sessione riuscita e un cookie.
La generazione interrompe l'operazione senza fallback debole.

Passati **48 test Python pertinenti**, comprendenti 15 nuovi test di integrità
e regressioni dei contratti operativi e del precedente workload Java.
Le prove di integrità rifiutano osservazioni vecchie, sorgenti alterati,
dipendenze critiche esterne all'installazione, callback non usato, cookie
discordanti, backend non verificato e archivi corrotti. Ruff e controllo degli
spazi superflui passano. Non è stata ripetuta l'intera suite Python, già
verificata nel passo precedente; questa modifica riguarda l'esempio separato.
I test upstream delle 39 distribuzioni CPAN non sono stati eseguiti.

Due query diagnostiche usano nome e versione dei processi osservati con il
**LookupService reale in-process** della pipeline Costa e il suo SQLite in sola
lettura. Il vendor `MIYAGAWA` deriva dal publisher dell'archivio CPAN fissato,
non da un attributo runtime. Ogni richiesta è associata al digest del relativo
report. Dataset, hash del motore e assessment coincidono con la precedente
verifica semantica:

```text
cve2owl_20260523_143950
sha256:e3566009408385c7aea7901a9e6499132f0ae4bb07ccbd80d22e2171e5f7990c
```

Entrambe le query producono `matched`, con la sola CVE-2025-40923 positiva e
CVE-2013-10031 negativa. Il workaround mantiene versione e sorgenti della 0.34:
il lookup basato sulle versioni continua quindi a segnalare la CVE.
Il lookup non valuta l'override. Non viene presentata una scomparsa del finding
come prova dell'efficacia del workaround. Il diagnostico non usa MCP/HTTP,
CAMEL, ranking o un nuovo ragionamento Tiny-ME.

## Artefatti, conservazione e passo successivo

Evidenze in `output/plack-observed-workload-20261119/`:

- `run-r2/`: sorgenti copiati, lock, inventario installato, report dei due
  processi, test TAP, capacità e `source_manifest.json`;
- `cti/`: richieste, risposte integrali, mapping framework e correlazione alle
  osservazioni; `check_cti.py` conserva il diagnostico eseguito;
- `sources/`, `archive-cache/`, `discovery-*`, `run-r1/`: fonti e preparazione;
- `python-tests.log`, `verification.json`, `artifact-manifest.json`: controlli
  finali, conservazione e digest.

Le osservazioni sono **JSON nativo dell'applicazione**, non export di un SDK
OpenTelemetry. L'inventario locale non viene etichettato come SBOM CycloneDX.
Il precedente esempio Java e i gateway restano invariati.

Entrambi i repository esterni sono rimasti su `costa-thesis`: nessuna modifica
ai loro sorgenti, HEAD, riferimenti o working tree. Materiali della relazione,
Word e dati SaaS preservati. Nessun nuovo container, immagine, servizio,
transazione o rimedio applicato a un servizio attivo.

Il prossimo passo graduale è collegare queste evidenze ai profili semantici
dei due rimedi canonici e definire esplicitamente le policy dei tenant.
Prima di dichiarare applicabile l'upgrade serve inoltre la sua prova di
compatibilità su una versione fissata. Restano l'integrazione delle fonti
OTel/SBOM, la nuova build SaaS, il testbed e il fallback completo; le comunità
CAMEL e la baseline deterministica non sono ancora eseguite sul caso Plack.

Aggiornamento del 20 novembre: preparati i
[binding ai rimedi canonici e le policy dei tenant](profili-plack-tenant.md),
con evidenze distinte dalle dichiarazioni e upgrade ancora da qualificare.
