# Server di scuola senza Console (#212)

Pacchetto Docker Compose autonomo per installare CounselorBot in una scuola,
senza ai4educ Console né ai4auth. Autenticazione con account d'istituto
(`institute`, #209), TLS automatico con Caddy e Let's Encrypt, backup e
ripristino di PostgreSQL, aggiornamenti con backup preventivo.

Il profilo è `COUNSELORBOT_PROFILE=school-server`: il docente **non** è admin;
l'admin d'istituto è un account con ruolo `institute_admin`, creato dal
terminale al primo avvio. Ruoli e limiti: [installation-profiles.md](installation-profiles.md).

Tutto vive in `deploy/school-server/`. Questo stack non si combina con il
`docker-compose.yml` principale e non tocca i container `counselorbot_*`.

## Requisiti

- Linux con Docker Engine e plugin `docker compose` v2 (o Docker Desktop).
- Utente che può lanciare `docker` (gruppo `docker`), `git`, `openssl`, `curl`.
- Porte **80 e 443** libere e raggiungibili da Internet (Let's Encrypt le usa).
- Un nome DNS pubblico, ad esempio `counselor.scuola.example`, con record
  **A** (e **AAAA** se il server ha IPv6) che punta all'indirizzo del server.
- Almeno 4 GB di RAM e 10 GB di disco liberi (i dati stanno nei volumi Docker).
- Accesso in uscita a Docker Hub (immagini) e all'API del provider AI scelto.
- Se usi un provider AI esterno, un **Ollama locale** raggiungibile dal backend
  (di solito sul server, su `host.docker.internal:11434`) con il modello NER
  installato: è il filtro che anonimizza i testi prima dell'invio. Senza host
  fidato o senza modello il gateway blocca le chat esterne (vedi sotto).

Nessuno script usa `sudo`: i passi privilegiati (porte basse) restano
all'operatore o al daemon Docker.

## 1. DNS

Prima di installare, crea il record DNS e verifica che risolva già al server:

```sh
dig +short counselor.scuola.example
```

Se il DNS non è pronto, Caddy non può ottenere il certificato e l'health check
finale fallisce. Sistema il DNS e rilancia `install.sh`.

## 2. Installazione

```sh
git clone https://github.com/nugh75/counselorbot-sbs.git
cd counselorbot-sbs
./deploy/school-server/install.sh counselor.scuola.example
```

`install.sh`:

1. crea `deploy/school-server/.env.school` con segreti casuali da `openssl`
   (password Postgres, `COUNSELORBOT_FRONTEND_SECRET`); se il file esiste **non
   lo sovrascrive**;
2. costruisce e avvia Postgres, backend, frontend e Caddy;
3. attende i health check dei container e verifica `https://<dominio>/api/health`;
4. esegue la diagnostica privacy del backend: se l'host Ollama non è fidato o
   il modello NER manca, stampa un avviso con i comandi da correggere (le chat
   esterne restano bloccate finché non lo sistemi);
5. stampa il comando per creare il primo admin.

`.env.school` contiene segreti: è in `.gitignore`, non va committato né copiato
in chiaro. Conservane una copia sicura: cambiare `COUNSELORBOT_FRONTEND_SECRET`
o le credenziali Postgres dopo l'installazione invalida sessioni e accesso al DB.

Variabili principali (`deploy/school-server/.env.school`):

| Variabile | Significato |
|---|---|
| `SCHOOL_DOMAIN` | dominio pubblico della scuola |
| `COUNSELORBOT_PUBLIC_ORIGIN` | URL pubblico, `https://<dominio>` |
| `COUNSELORBOT_FRONTEND_SECRET` | firma l'IP per il limite di login (#209), obbligatorio |
| `POSTGRES_*` | credenziali e nome del database |
| `BACKUP_KEEP` | quanti backup conservare (default 14) |
| `SCHOOL_NETWORK_SUBNET` | sottorete Docker, default `10.203.31.0/24` |
| `PRIVACY_LOCAL_HOSTS` | host considerati locali dal gateway privacy; default `host.docker.internal`, aggiungi gli altri host Ollama/Piper separati da virgola |
| `OLLAMA_BASE_URL` | indirizzo di Ollama vista dal backend; se Ollama è sul server usa `http://host.docker.internal:11434` |

`COUNSELORBOT_PROFILE=school-server` e `AUTH_PROVIDER=institute` sono impostati
dal compose, non vanno messi a mano.

**Senza `PRIVACY_LOCAL_HOSTS`** (o con un host Ollama non elencato) il gateway
tratta Ollama come esterno: il detector NER rifiuta i testi e ogni chat verso
un provider esterno viene bloccata. Non è un guasto del provider.

### Modello NER locale

Con un provider AI esterno il backend invia i testi solo dopo il filtro NER
locale su Ollama. Installa il modello configurato (`pii_ner_model`, default
`qwen3:0.6b`) e verifica la diagnostica:

```sh
ollama pull qwen3:0.6b
docker compose --env-file deploy/school-server/.env.school \
  -f deploy/school-server/docker-compose.school.yml \
  exec -T backend python -m backend.privacy.diagnostics
```

L'ultimo comando stampa un JSON con `ollama_local`, `ner_model_installed` ed
`error`: esce con codice 0 solo se il gateway può filtrare. Lo stesso stato è
leggibile dall'admin in `GET /api/admin/config/env-status` (chiave
`privacy_gateway`, nessun segreto). Se cambi host o modello in
Amministrazione, aggiorna `PRIVACY_LOCAL_HOSTS` in `.env.school` e ricrea il
backend (`install.sh`).

## 3. Primo admin d'istituto

La password viene chiesta due volte da terminale e non compare mai negli
argomenti, nella cronologia o nei log.

```sh
cd deploy/school-server
docker compose --env-file .env.school -f docker-compose.school.yml \
  exec backend python -m backend.manage create-admin --username dirigente
```

Poi apri `https://<dominio>/login`, entra come admin e da
**Amministrazione → Utenti d'istituto** crea docenti e studenti. Il primo
accesso con password temporanea richiede il cambio; il reset può usare una
password temporanea o un link monouso valido un'ora.

## 4. Backup e ripristino

Il backup è un `pg_dump` in formato custom (già compresso), verificato con
`pg_restore --list` prima di essere pubblicato, con rotazione configurabile.

```sh
./deploy/school-server/backup.sh          # scrive in deploy/school-server/backups/
BACKUP_KEEP=30 ./deploy/school-server/backup.sh
BACKUP_DIR=/mnt/backup ./deploy/school-server/backup.sh
```

Cron suggerito (utente nel gruppo `docker`, nessun sudo):

```cron
0 2 * * * cd /opt/counselorbot/deploy/school-server && ./backup.sh >> /var/log/counselorbot-backup.log 2>&1
```

Ripristino: ferma il backend, sostituisce le tabelle e lo riavvia. Chiede di
scrivere `RESTORE`; `--yes` salta la conferma (solo automazioni fidate).

```sh
./deploy/school-server/restore.sh /percorso/school-20260101T020000Z.dump
./deploy/school-server/restore.sh              # ultimo backup in backups/
```

Il backup copia **solo il database**: documenti caricati, indici RAG, memoria
sessioni e chiavi stanno nei volumi Docker. Salva anche
`deploy/school-server/.env.school`; per una copia completa archivia i volumi o
il disco del server.

## 5. Aggiornamenti

```sh
./deploy/school-server/update.sh
```

Lo script, nell'ordine: esegue un backup, `git pull --ff-only`, ricostruisce e
riavvia backend/frontend, attende l'health check. Le migrazioni del database
girano all'avvio del backend (`backend/main.py`), prima che il servizio risulti
pronto.

Se il checkout non è un repository Git (pacchetto copiato a mano) usa
`SKIP_GIT_PULL=1 ./update.sh` dopo aver aggiornato i file.

## 6. TLS

Caddy ottiene e rinnova automaticamente il certificato Let's Encrypt per
`SCHOOL_DOMAIN` quando le porte 80/443 sono raggiungibili. I certificati stanno
nel volume `caddy_data`: **non cancellarlo** durante gli aggiornamenti. Forza il
rinnovo solo se serve:

```sh
docker compose --env-file deploy/school-server/.env.school \
  -f deploy/school-server/docker-compose.school.yml exec caddy \
  caddy reload --config /etc/caddy/Caddyfile
```

Per una prova su una macchina senza DNS/TLS si usa HTTP su una porta alta,
cambiando `.env.school` prima di installare:

```sh
SCHOOL_SITE_ADDRESS=:18780 CADDY_AUTO_HTTPS_DIRECTIVE='auto_https off' \
CADDY_HTTP_PORT=18780 CADDY_HTTPS_PORT=18743 CADDY_BIND=127.0.0.1 \
COUNSELORBOT_PUBLIC_ORIGIN=http://127.0.0.1:18780 \
./deploy/school-server/install.sh localhost
```

## 7. Risoluzione dei problemi

- **Le chat rispondono «servizio di riserva» / provider bloccato**: il gateway
  privacy non riesce a filtrare. Controlla i log del backend (`docker compose
  ... logs backend`) per l'errore `Privacy gateway` e lancia la diagnostica del
  paragrafo «Modello NER locale». Di solito manca `PRIVACY_LOCAL_HOSTS` per
  l'host Ollama oppure il modello NER non è installato (`ollama pull
  qwen3:0.6b`).
- **`install.sh` si ferma sull'health check**: guarda `docker compose ... logs caddy backend`.
  Di solito è DNS non ancora propagato, porta 80/443 occupata, o certificato non
  emesso. Con DNS sistemato rilancia `install.sh` (riusa `.env.school`).
- **`all predefined address pools have been fully subnetted`**: imposta
  `SCHOOL_NETWORK_SUBNET` a una sottorete libera nel `.env.school`.
- **Login sempre bloccato (`429`)**: verifica che `COUNSELORBOT_FRONTEND_SECRET`
  sia lo stesso per backend e frontend (lo imposta il compose) e che
  `COUNSELORBOT_PUBLIC_ORIGIN` corrisponda all'URL reale.
- **Link di reset relativi**: manca `COUNSELORBOT_PUBLIC_ORIGIN`; correggilo in
  `.env.school` e ricrea il frontend (`install.sh`).
- **Backup vuoto o corrotto**: `backup.sh` non pubblica archivi illeggibili;
  controlla lo spazio disco e i log del container `postgres`.
- **Dopo il ripristino il servizio non risponde**: `restore.sh` riavvia il
  backend da solo; se è stato interrotto, `docker compose ... start backend` e
  controlla i log.

Test leggeri del pacchetto (senza stack di produzione, senza porte privilegiate):

```sh
./deploy/school-server/test.sh   # shellcheck se presente + docker compose config
```
