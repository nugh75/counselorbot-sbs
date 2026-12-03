# Handoff — Classi: link in Partecipanti, forum evidente, richiesta accesso

Branch: `feat/classi-partecipanti-accesso` (da `origin/main` @ 6fc9a0a2).
Milestone «Incontro 30/11 · Gestione delle classi».

## Stato
#1085 e #1089 implementati; #1086 su branch separato (decisione owner ricevuta).

## Fatto
- #1085: nuovo `ClassShareLinkBlock` (link web + copia) estratto dalla
  Panoramica e riusato in `ClassStudentsTab` (tab «Partecipanti e risultati»).
  `ClassPeopleSection` ora usa lo stesso componente; nessun nuovo testo UI.
- #1089: voce «Forum delle classi» in Area studente (`/profilo/forum`) e Area
  docenti (`/docente/forum`); `ClassForumDirectory` elenca i forum delle classi
  (studenti: iscrizioni; docenti: titolare/co-docente) con badge non letti dal
  già esistente `/user/forum/unread`. Tab e scorciatoie Forum esistenti restano.

## Verifiche
- `npx tsc --noEmit` ok (con `next-env.d.ts` generato locale, gitignored).
- `npm run i18n:check` ok (4024 chiavi, 6 lingue).
- `npm test` 943/943; test dedicati `class-forum-directory.test.ts`,
  `forum.test.ts`, `teacher-area.test.ts`, `personal-area.test.ts`.
- `npx eslint` sui file toccati: ok.
- `python3 scripts/check-platform-guidance.py --base origin/main`: ok.
- `node_modules` nel worktree è un symlink al checkout principale.

## Prossimi passi
- #1086 (branch `feat/classi-richiesta-accesso`): richiesta accesso docente da
  codice/link in Area docenti → approvazione titolare/admin → co-docente;
  esito visibile al richiedente. Backend già impostato nello stash.
- PR1 (#1085+#1089) da aprire e non mergiare.

## Blocchi e rischi
- Test backend richiedono Postgres `counselorbot_test` (porta 5435).
- Niente browser/dev env: i test di navigazione sono unit test sui link.
