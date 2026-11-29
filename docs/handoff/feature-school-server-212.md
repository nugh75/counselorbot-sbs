# Handoff — pacchetto server di scuola (#212)
Agente: s19-school-212 · Branch: feature/school-server-212
Task diario: bb82da0c-e4cf-47f9-9cb0-7aeac54a6389
Aggiornato: 2026-11-29

## Stato
Implementato, testato end-to-end, PR aperta non mergiata.

## Fatto
- `deploy/school-server/docker-compose.school.yml`: Postgres, backend
  (`school-server` + `institute`, 1 worker per il rate limit in memoria),
  frontend (`COUNSELORBOT_AUTH_PROVIDER=institute`, `PUBLIC_ORIGIN`,
  `FRONTEND_SECRET`), Caddy. Progetto `counselorbot-school`, reti/volumi
  prefissati: non tocca `counselorbot_*`. Sottorete esplicita
  `SCHOOL_NETWORK_SUBNET` (default 10.203.31.0/24).
- `Caddyfile`: TLS Let's Encrypt automatico su `SCHOOL_SITE_ADDRESS`,
  `flush_interval -1` per SSE, body max 100MB, proxy a `frontend:3000` (che già
  inoltra `/api/*` e firma l'IP).
- Script bash `set -euo pipefail`, nessun sudo: `install.sh` (genera
  `.env.school` con openssl, non sovrascrive, build/up/health),
  `backup.sh` (pg_dump custom compresso + verifica + rotazione `BACKUP_KEEP`),
  `restore.sh` (confirma `RESTORE` o `--yes`, ferma il backend),
  `update.sh` (backup → git pull --ff-only → rebuild → health; migrazioni
  all'avvio; `SKIP_GIT_PULL=1` per simulazione offline), `common.sh`.
- `docs/operations/school-server.md` (requisiti, DNS, install, primo admin,
  backup/ripristino, update, TLS, troubleshooting); link da
  `installation-profiles.md`. Sezione school-server in `.env.example`.
- `.gitignore`: `.env.school` e `backups/`.
- Test leggeri `deploy/school-server/test.sh` + `tests/test_compose.py`
  (docker compose config; skip se manca Docker) — OK.

## Prova end-to-end (progetto `s19test`, porte 18780/18743, http no TLS)
- install → health 200 su `/api/health`; `/`, `/login`, `/runtime-config.js`
  (`authProvider: institute`) OK.
- `create-admin` da stdin → `dirigente`.
- probe in tabella `s19_probe` → backup → `DROP TABLE` → `restore.sh --yes` →
  probe tornata (`survives`), admin presente.
- `update.sh` simulato (`SKIP_GIT_PULL=1`) → backup, rebuild, health OK.
- `down -v` solo `s19test`: zero container/volumi/reti residui.
- Build: frontend ~90 s (cache parziale), re-import ~30 s. Container di
  produzione `counselorbot_*` mai toccati.

## Limiti / prossimi passi
- Nessun test TLS reale (richiede DNS pubblico e porte 80/443); Caddy valida il
  certificato solo in produzione.
- Backup/restore coprono il DB, non i volumi (upload, RAG, chiavi): documentato.
- `opencode.json` era già modificato: NON committato.
