# Istanza di test `counselorbot-test` (#1139)

Istanza sempre accesa su `https://counselorbot-test.ai4educ.org`, separata dalla
produzione: ci girano i test simulati notturni e le pagine di ricerca
(valutazioni, classifica, documentazione). Riavviarla o ricostruirla non tocca
mai la produzione (`counselorbot-10-step`).

## Componenti

| Cosa | Test | Produzione |
|---|---|---|
| Progetto Compose | `counselorbot-test` (`docker-compose.test.yml`) | `counselorbot-10-step` |
| Backend | `counselorbot_test_backend`, `127.0.0.1:8098` | `counselorbot_backend`, `127.0.0.1:8088` |
| Frontend | `counselorbot_test_frontend`, `127.0.0.1:3011` | `counselorbot_frontend`, `127.0.0.1:3000` |
| Database | `counselorbot_convsim_test` nel Postgres esistente | `counselorbot` |
| Volumi | `counselorbot-test_*` (session memory, indice RAG, upload, collezioni, credenziali) | bind `./session_memory`, `./uploads`, … |
| Codice | ramo `test-env` nel worktree `<checkout principale>-test-env` | `main` |
| Vhost | `nginx_counselorbot_test.conf` | `/etc/nginx/sites-available/counselorbot-sbs.ai4educ.org.conf` |

La porta 3010 proposta nella issue è già di `prin-frontend`: il frontend di test
usa 3011 (`TEST_FRONTEND_PORT`). Le porte si cambiano in `.env.test-instance`;
se cambia la porta del frontend va aggiornato anche `proxy_pass` nel vhost.

Reti: il backend di test è su `counselorbot-10-step_default` (Postgres, piper,
transcription della produzione per nome), `proxy-network` e la rete della Console
(ai4auth). Il frontend di test raggiunge il backend come `backend-test:8000`
(`BACKEND_ORIGIN`, fissato anche al build perché il rewrite `/api/*` di Next si
compila): il default `backend:8000` su `proxy-network` risolverebbe al backend
di produzione.

Variabili: le chiavi dei provider arrivano dal `.env` della produzione; il file
`.env.test-instance` (ignorato da git, modello `.env.test-instance.example`)
le sovrascrive con `DATABASE_URL`, `FORWARD_AUTH_SHARED_SECRET` proprio del test,
`RESEARCH_PAGES=true`, `RESEARCH_DOCS_DIR=/research-docs` e `RESEARCH_DOCS_SRC`
(cartella `docs/audit` del ramo `chore/conversation-simulation`, montata in sola
lettura su `/research-docs`). Telegram ed email sono forzati spenti nel compose:
restano della produzione.

Limiti: `docs/` e `docs-counselorbot/` sono montati in sola lettura dal worktree,
quindi niente upload di documenti RAG dal pannello admin del test.

## Solo ricerca

Con `RESEARCH_ONLY=true` (predefinito nel compose di test) l'istanza mostra solo
le pagine «Ricerca»: la home e ogni altra pagina portano a `/ricerca` (Valutazioni,
Classifica e confronti, Documentazione) e il menu elenca solo quelle. Il backend
resta completo, perché le chat simulate lo usano. In produzione il flag è spento.

## Ramo `test-env`

`test-env` = `main` + i rami elencati in `deploy/test-env-branches.txt`
(`pr:N` per una PR, oppure un nome di ramo). Si ricrea da zero a ogni `sync`,
non si pusha e non si modifica a mano.

## Comandi

```sh
scripts/test-instance.sh sync     # fetch, ricrea test-env nel worktree dedicato
scripts/test-instance.sh up       # avvia il progetto counselorbot-test
scripts/test-instance.sh rebuild  # build + ricrea i container del test (dopo sync)
scripts/test-instance.sh status   # container e commit di test-env
scripts/test-instance.sh down     # ferma il test, volumi conservati
```

Lo script usa sempre `-p counselorbot-test` e si rifiuta di partire se
`DATABASE_URL` punta al database `counselorbot` o se `RESEARCH_DOCS_SRC` non
esiste. Un conflitto in `sync` interrompe la fusione: togliere o aggiornare il
ramo nell'elenco e rilanciare.

Validazione senza avviare nulla:

```sh
docker compose -f docker-compose.test.yml --env-file .env.test-instance.example config
```

## Prompt promossi

Un prompt provato qui arriva in produzione solo con un piano versionato, prova a
secco e ok scritto dell'utente: `docs/operations/prompt-promotion.md`. Container
del test per `scripts/prompt-change.sh`: `counselorbot_test_backend`.

## Primo avvio

1. `cp .env.test-instance.example .env.test-instance` nella checkout principale;
   impostare utente e password Postgres della produzione, un segreto nuovo
   (`python3 -c "import secrets; print(secrets.token_hex(32))"`) e il percorso di
   `RESEARCH_DOCS_SRC`.
2. Creare il database se manca (nessun sudo):
   `docker exec counselorbot_postgres createdb -U <POSTGRES_USER> counselorbot_convsim_test`
   e impostare un tetto all'attesa dei lock (solo su questo database):
   `docker exec counselorbot_postgres psql -U <POSTGRES_USER> -d counselorbot -c "ALTER DATABASE counselorbot_convsim_test SET lock_timeout = '30s'"`.
   Senza, un riavvio durante una chat simulata può bloccare il backend: le migrazioni
   all'avvio (`ALTER TABLE logs ...`) aspettano la transazione aperta della chat, e la
   chat aspetta una query su `logs` in coda dietro l'`ALTER`. Con il tetto l'`ALTER`
   fallisce dopo 30 s (la colonna c'è già, l'errore è gestito) e tutto riparte.
3. `scripts/test-instance.sh sync && scripts/test-instance.sh up`
4. Controllo locale: `curl -s http://127.0.0.1:8098/health` e
   `http://127.0.0.1:3011` (tunnel SSH: `ssh -N -L 3011:127.0.0.1:3011 <user>@<server>`).

## Passi sudo (solo l'utente)

Nessun agente esegue questi passi. Servono una volta, dopo il primo avvio.

1. **Tunnel cloudflared**: in `/etc/cloudflared/config.yml`, prima della voce
   jolly `'*.ai4educ.org'`, aggiungere:

   ```yaml
     - hostname: counselorbot-test.ai4educ.org
       service: http://127.0.0.1:80
   ```

2. **DNS del tunnel**:
   `cloudflared tunnel route dns core-tunnel counselorbot-test.ai4educ.org`
3. **Riavvio cloudflared**: `sudo systemctl restart cloudflared`
4. **Vhost nginx** (la produzione usa l'nginx dell'host, non Nginx Proxy Manager):

   ```sh
   sudo cp nginx_counselorbot_test.conf /etc/nginx/sites-available/counselorbot-test.ai4educ.org.conf
   sudo sed -i 's/SOSTITUIRE_CON_SEGRETO_DEL_TEST/<FORWARD_AUTH_SHARED_SECRET del test>/' \
     /etc/nginx/sites-available/counselorbot-test.ai4educ.org.conf
   sudo ln -s /etc/nginx/sites-available/counselorbot-test.ai4educ.org.conf /etc/nginx/sites-enabled/
   sudo nginx -t && sudo systemctl reload nginx
   ```

   Con Nginx Proxy Manager invece: proxy host `counselorbot-test.ai4educ.org` →
   `127.0.0.1:3011` (o `counselorbot_test_frontend:3000` su `proxy-network`), con le
   due `location` del file incollate nella configurazione avanzata.
5. **ai4auth**: nella matrice accessi della Console aggiungere il servizio
   `counselorbot-test` (host `counselorbot-test.ai4educ.org`) per docenti,
   ricercatori e admin.

Verifica: `https://counselorbot-test.ai4educ.org/api/auth/me` mostra l'utente
con i suoi gruppi.

## Arresto

`scripts/test-instance.sh down` ferma solo il test; i volumi `counselorbot-test_*`
e il database restano. Per eliminarli serve un'approvazione esplicita.
