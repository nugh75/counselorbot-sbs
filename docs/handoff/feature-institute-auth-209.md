# Handoff — provider di autenticazione d'istituto (#209)
Agente: s12-auth-209 · Branch: feature/institute-auth-209
Task diario: b9c5b919-697f-4860-aebb-c115c9d7d16e
Aggiornato: 2026-11-28

## Stato
Implementato e verificato. PR aperta, non mergiata.

## Fatto
- Fornitore `institute` (`backend/institute_auth.py`), attivo solo con
  `COUNSELORBOT_PROFILE=school-server` + `AUTH_PROVIDER=institute`; ogni altro
  profilo resta invariato. Ruoli: `institute_admin`, `teacher`, `student`.
- Tabelle idempotenti `institute_accounts` e `institute_password_resets`
  (`backend/migrations/20261128_institute_accounts.py`), registrate in `main.py`.
  Password Argon2 con gli helper esistenti di `auth.py`.
- CLI primo admin `python -m backend.manage create-admin --username X`
  (`backend/manage.py`): password da getpass/stdin, mai argomento o log.
- Login con rate limit per IP e username (`RateLimiter` esteso in
  `local_pairing.py`), sessione `cb_session`/`local_sessions` riusata, ruolo
  riletto a ogni richiesta (disattivazione immediata). Password temporanea
  obbliga al cambio (guard in `auth.get_current_user`).
- Reset: password temporanea o link monouso (SHA-256 nel DB, confronto in tempo
  costante, scadenza 1 h, uso singolo). Gestione utenti admin: crea, cambia
  ruolo, disattiva, reset (`/institute-admin/users`).
- Frontend: login d'istituto (`/login`), cambio obbligato (`/cambia-password`),
  riscatto link (`/reimposta-password`), pannello utenti in
  `/admin?tab=instituteUsers`, i18n a 6 lingue (`i18n-institute-auth.ts`),
  runtime-config/logout per `institute`.
- Documenti: `docs/operations/installation-profiles.md`, `.env.example`,
  `docs-counselorbot/funzionalita-counselorbot.md`.

## Verifiche
- Review indipendente GLM-5.3 superata (nessun finding bloccante); i quattro
  finding non bloccanti N1–N4 sono corretti in questo branch: cambio password
  self-service revoca le altre sessioni (tiene la corrente), ogni cambio
  password consuma i link di reset pendenti, login con hash fittizio per gli
  account inesistenti/disattivati, obbligo di `COUNSELORBOT_FRONTEND_SECRET` e
  `COUNSELORBOT_PUBLIC_ORIGIN` documentato per `school-server`.
- Postgres effimero `postgres:16-alpine` (s12-209-pg, porta 55432, rimosso).
- Backend: `test_institute_auth.py` 14 passati (login/ruoli, 403 admin, rate
  limit, reset temp/link scaduto e riusato, CLI stdin, provider su profilo
  sbagliato). Regressione: `test_local_auth`, `test_admin_roles_profiles`,
  `test_portable_auth`, `test_teacher_profile`, `test_local_pairing`.
- Frontend: `npm ci`, `npm run lint` (0 errori), `npx tsc --noEmit`,
  `npm test` (924 passati). Nessun dev server/browser.
- `python3 scripts/check-platform-guidance.py --base origin/main` OK.

## Prossimi passi / limiti
- Esposizione di rete del server di scuola (origin, reverse proxy, TLS) = #212.
- OIDC ai4auth e self-service password via email (#604) fuori scope.
- Funzioni docente che oggi usano `is_admin` restano da rivedere per il server
  di scuola in #212.

## Blocchi e rischi
- Nessuno. Nessun deploy, sudo, segreto reale o DB di produzione.
- `opencode.json` era già modificato nel worktree: NON committato.
