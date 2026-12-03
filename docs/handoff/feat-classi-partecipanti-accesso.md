# Handoff — Classi: link in Partecipanti, forum evidente, richiesta accesso

Branch: `feat/classi-partecipanti-accesso` (da `origin/main` @ 6fc9a0a2).
Milestone «Incontro 30/11 · Gestione delle classi».

## Stato
In corso. #1085 implementato; #1089 e #1086 da fare.

## Fatto
- #1085: nuovo `ClassShareLinkBlock` (link web + copia) estratto dalla
  Panoramica e riusato in `ClassStudentsTab` (tab «Partecipanti e risultati»).
  `ClassPeopleSection` ora usa lo stesso componente; nessun nuovo testo UI.

## Verifiche
- `npx tsc --noEmit` ok (con `next-env.d.ts` generato locale, gitignored).
- `npm run i18n:check` ok (4024 chiavi, 6 lingue).
- `node --test src/lib/class-settings.test.ts src/lib/class-overview-people.test.ts` 13/13.
- `npx eslint` sui file toccati: ok.
- `node_modules` nel worktree è un symlink al checkout principale.

## Prossimi passi
- #1089: voce forum più evidente nella classe (proposta issue: nav + unread).
- #1086: richiesta accesso docente → approvazione titolare/admin.
  Prima chiedere al Timoniere come si invia la richiesta e che permesso ottiene
  chi viene approvato (co_teacher o tutor). Riuso inviti co-docenti (#1072).

## Blocchi e rischi
- #1086 ha decisioni di prodotto aperte: attendere risposta del Timoniere.
- Test backend richiedono Postgres `counselorbot_test` (porta 5435, container
  `counselorbot_postgres`); nessun accesso browser/dev env.
