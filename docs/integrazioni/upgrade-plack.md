# Plack: upgrade locale 0.34 → 0.36 verificato

Il 20 novembre 2026 è stato verificato un upgrade reale in un'installazione
Perl locale nuova. Il workload, il runtime e le altre dipendenze restano
fissati; viene sostituita la distribuzione Plack::Middleware::Session.
La prova qualifica due prerequisiti tecnici del caso: `package_upgrade` e
`upgrade_compatibility_verified`, nell'ambito dell'applicazione osservata.

## Versione e perimetro

L'[avviso CPAN](https://lists.security.metacpan.org/cve-announce/msg/31223483/)
indica l'aggiornamento alla 0.35 o successiva. Per la prova è stata scelta
**0.36**, fissata nell'archivio ufficiale e nel nuovo
[`cpan-upgrade-lock.json`](../../examples/observed-plack/cpan-upgrade-lock.json).
Il changelog incluso nell'archivio registra il passaggio al generatore sicuro
nella 0.35 e gli interventi sullo store DBI nella 0.36. La
[correzione upstream](https://github.com/plack/Plack-Middleware-Session/commit/1fbfbb355e34e7f4b3906f66cf958cedadd2b9be.patch)
usa `Crypt::SysRandom::random_bytes(20)` e codifica esadecimale.

```text
Plack-Middleware-Session-0.36.tar.gz
sha256:92a5831658810d23732e6e3bae7a44a1fa5a7d8a6a6e6dcd75b91c6a9c24b466
```

Ambiente: lo stesso macOS arm64, Perl 5.42.2, Plack 1.0057 e
Crypt::SysRandom 0.007 del workload precedente. Il lock sostituisce un solo
archivio; le altre **38 distribuzioni** conservano versioni e digest.
Il modulo applicativo è identico a quello della prova di riferimento.

## Procedura e risultati

Il nuovo [`check_upgrade.py`](../../examples/observed-plack/check_upgrade.py)
installa la 0.34 in un prefisso isolato, raccoglie le osservazioni, ne conserva
una copia dei file installati e installa la 0.36 **nello stesso prefisso**.
Raccoglie poi nuove osservazioni e un secondo snapshot dei file.
La 0.34 di riferimento del caso resta nella sua precedente directory.

Per ciascuna versione vengono eseguite entrambe le configurazioni del workload:
generatore predefinito e workaround esplicito. Ogni configurazione crea tre
sessioni e le riprende con il cookie: sei richieste per processo, **24 richieste
riuscite** nell'intero controllo. Le versioni vengono lette dai moduli caricati;
hash, percorsi e finestre temporali sono verificati prima del passaggio seguente.

I file effettivamente cambiati sono dieci moduli della distribuzione Session
e `perllocal.pod`, registro dell'installazione Perl. I digest delle copie
prima/dopo permettono di ricostruire esattamente il confronto. I report prima
dell'upgrade conservano il percorso runtime originale, che dopo l'installazione
punta ai file nuovi: per controllarne i vecchi byte si usa `installed-snapshot/`.

Passati i **19 controlli del generatore del workload** prima dell'upgrade e
**otto controlli aggiuntivi della 0.36** dopo l'upgrade. Questi ultimi verificano
versione caricata, nuova sessione, corrispondenza dei byte del sistema con il
cookie prodotto dal generatore predefinito, lettura di 20 byte e ripresa della
sessione senza nuova generazione. Un errore di entropia iniettato nel default
impedisce una richiesta riuscita e non produce un cookie di fallback.
Gli input deterministici del test servono a verificare il collegamento delle
funzioni, non a misurare statisticamente la qualità dell'entropia.

Passati anche **67 test Python mirati** su osservazioni, policy v2, binding
e ingestione delle nuove evidenze. I controlli rifiutano versione diversa,
permessi presentati come capacità tecniche, applicazione di riferimento
diversa, hash o lock alterati, prefisso diverso, runtime diverso e test
incompleti. Ruff e `git diff --check` passano. La suite completa del precedente
passo sui binding aveva 741 test passati; per questa estensione sono stati
eseguiti i test mirati indicati. I test dei pacchetti CPAN upstream restano esclusi.

## Collegamento alle policy

`prepare_scenario.py` accetta facoltativamente `--upgrade-evidence`. Senza quel
parametro i due prerequisiti di upgrade restano ignoti. Con un'evidenza valida,
correlata al manifesto e all'istanza di riferimento, diventano fatti di verifica
preliminare locale. Il modello delle policy continua a rifiutarli come campi
assegnabili dall'operatore.

Il nuovo bundle è `output/plack-upgrade-check-20261120/bundle-r3/`.
Conserva catalogo e snapshot comuni ai due tenant, proiezione originale
immutata e contesti di validazione distinti. Il catalogo fissa **0.36** come
versione bersaglio dell'upgrade. Le ontologie asseriscono i due prerequisiti
tecnici con riferimenti alle nuove evidenze; le policy restano quelle concordate:

| Tenant | Verifica tecnica dell'upgrade | Permesso di upgrade |
| --- | --- | --- |
| A / Org1MSP | Confermata nel workload locale | Consentito dalla policy dichiarata |
| B / Org2MSP | Stessa verifica locale comune | Vietato dalla policy dichiarata |

La verifica tecnica non rimuove il divieto di B. Entrambi mantengono il
workaround e il requisito di autorizzazione al riavvio controllato.
Non sono ancora risultati di accettazione Tiny-ME, una classifica o un fallback.
Il percorso degli agenti rimane `MCP → SaaS → Fabric`; questo preparatore non
accede a Fabric né decide l'esito semantico.

## Riproduzione

Con gli archivi della prova conservati, dalla radice del framework:

```sh
.venv/bin/python examples/observed-plack/check_upgrade.py \
  --reference-workload output/plack-observed-workload-20261119/run-r2 \
  --archive-cache output/plack-upgrade-check-20261120/archive-cache \
  --output output/plack-upgrade-new-run
```

La destinazione deve essere nuova. La cache contiene gli archivi verificati dei
due lock; l'installazione usa soltanto il mirror locale congelato.
La prova finale conservata è `run-r2`; la prima esecuzione resta in `run-r1`.

Per rigenerare i profili del caso con l'evidenza finale:

```sh
.venv/bin/python examples/observed-plack/prepare_scenario.py \
  --workload output/plack-observed-workload-20261119/run-r2 \
  --cti output/plack-observed-workload-20261119/cti/baseline-response.json \
  --projection output/plack-semantic-check-20261119/ontologies/kg-projection.owl \
  --policies config/plack/tenant-policies.json \
  --upgrade-evidence output/plack-upgrade-check-20261120/run-r2/upgrade-evidence.json \
  --output output/plack-upgraded-context-new-bundle
```

## Limiti e attività successive

È una prova dell'applicazione dimostrativa con sessioni in memoria e
`Plack::Test::MockHTTP`, senza listener. Le richieste entro ciascun processo
funzionano; conservazione delle sessioni durante il riavvio, store persistenti,
migrazioni DBI, hot reload, tempi di indisponibilità e sicurezza dell'intera
applicazione non sono verificati. Non è una certificazione crittografica né
un'attestazione di capacità su host remoti.

Nessun servizio attivo è stato aggiornato. I repository esterni restano su
`costa-thesis`, con sorgenti e riferimenti invariati; materiali, Word e store
SaaS sono preservati. Nessun nuovo container, immagine o accesso al ledger.

Il prossimo task è collegare il workload alle fonti OTel/SBOM con provenienza
esplicita. Poi occorrono build SaaS aggiornata, distribuzione e rilettura delle
ontologie tramite tool, ranking e validazione reali dei due tenant.
