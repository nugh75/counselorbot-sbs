# Handoff — admin roles per profilo (#208)
Agente: s10-admin-208 · Branch: feature/admin-roles-per-profile-208
Task diario: 1aac771b-4a2c-444c-abf0-a10f6e4b3a4f · PR: https://github.com/nugh75/counselorbot-sbs/pull/1058
Aggiornato: 2026-11-28

## Stato
Implementato e testato. Pronto per revisione/PR.

## Fatto
- Profilo `school-server` in `backend/install_profile.py` (`school_server()`).
- `LocalSession.is_admin` (#208): sul server di scuola il docente non è admin;
  l'admin d'istituto è una sessione locale con il flag. `teacher-pc` e default
  restano invariati (docente = admin, ADR-0002 §3.3).
- Migrazione idempotente `20261128_local_session_admin_flag.py`.
- Matrice test in `backend/tests/test_admin_roles_profiles.py`:
  teacher-pc docente 200 / studente 403; school-server docente+studente 403,
  admin 200; Console/ai4auth docente+studente 403, admin 200.
- Documenti: `docs/operations/installation-profiles.md`, `.env.example`,
  sezione in `docs-counselorbot/funzionalita-counselorbot.md`.
- UI admin: nessuna modifica frontend; era già nascosta a docente/studente
  (`frontend/src/lib/header-navigation.ts`, test esistenti).

## Verifiche
- Pytest su Postgres isolato (s10-208-pg, poi rimosso): nuovo file 18 passati;
  `test_local_auth`, `test_teacher_profile`, `test_local_pairing` 74 passati;
  `test_portable_auth` 12 passati.
- `python3 scripts/check-platform-guidance.py --base origin/main` OK.
- Frontend non toccato: nessun npm/lint/tsc eseguito.

## Prossimi passi / limiti
- Creazione del primo admin d'istituto e provider `institute` = #209/#212
  (non in #208, per indicazione di sicurezza).
- Con auth locale le rotte admin restano solo da origine `local`
  (`require_local_origin_for_admin`): esposizione di rete del server = #212.
- Funzioni docente che oggi usano `is_admin` (es. `/local-auth/devices`)
  restano da rivedere per il server di scuola in #212.

## Blocchi e rischi
- Nessuno. Nessun deploy, sudo, segreto reale o DB di produzione usato.
- `opencode.json` era già modificato nel worktree: NON committato.
