# Handoff — Privacy dei partecipanti della classe (#1087)

Agente: s7 · Branch: `feat/classe-partecipanti-privacy` · Task diario: 71ba67fc-c8e1-4e9a-9aee-a4b4b990de10 · PR: —
Aggiornato: 2026-12-03

## Stato
fatto — nessuna falla trovata; test di regressione e nota di guida pronti per la PR.

## Fatto
- Verificato che gli studenti vedono solo le proprie iscrizioni e il proprio lavoro:
  `/user/groups`, `/user/access`, `/user/goal-groups`, `/user/paths`,
  `/user/assignments`, `/user/meetings` non contengono nomi/usernames dei compagni.
- Endpoint docente/admin (`/admin/groups`, `/admin/groups/{id}/students`, note,
  inviti, impostazioni, percorsi, incontri, `/teacher/assignment-targets`) danno 403
  allo studente e restano 200 a titolare, co-docente e admin.
- Aggiunto `backend/tests/test_class_participants_privacy.py` (4 test).
- Aggiunta la nota «Privacy dei partecipanti» a
  `docs-counselorbot/funzionalita-counselorbot.md` e alla sezione 15 della guida
  in tutte e sei le lingue (`frontend/src/lib/i18n.ts`). Forum invariato: autori
  dei messaggi visibili, da segnalare nella PR come scelta del proprietario.

## Verifiche
- `pytest` nuovo file + `test_teacher_class_compilations.py` → 13 passed.
- `npm run i18n:check` → 4024 chiavi, 6 lingue.
- `npx next typegen && npx tsc --noEmit` → ok.
- `npm run test:ci` → 1005 passed.
- `npx eslint` intero frontend → 0 errori, 40 warning.
- `npm run build` → ok.
- `python3 scripts/check-platform-guidance.py --base origin/main` → ok.

## Prossimi passi
- Commit atomici, push del branch, `gh pr create` non in bozza verso main,
  aggiunta al project board 5. Non mergiare.

## Blocchi e rischi
- `node_modules` del worktree è un symlink al checkout principale (non committare).
