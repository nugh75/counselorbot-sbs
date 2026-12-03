# Handoff — Iscrizione studenti, inviti (issue #1090–#1094)

## Stato
Lavoro sul branch `feat/iscrizione-inviti`, PR non in bozza verso `main`.

## Fatto
- #1090: accanto al `mailto`, campo con gli indirizzi in attesa e pulsante
  «Copia indirizzi»; ogni invito in attesa ha «Copia messaggio» (oggetto + testo).
  `navigator.clipboard`, con `mailto` sempre disponibile.
- #1091: `parseEmails` accettava già virgola, spazio, punto e virgola e a capo;
  aggiornati segnaposto e testo d'aiuto in tutte e 6 le lingue e aggiunto test
  con separatori misti e duplicati.
- #1092: blocco `<details>` «Modello di email di invito» con testo leggibile e
  copiabile; segnaposto compilati.
- #1093: `invitationMailBody` apre con il nome del docente che invia
  (`{teacher}`, fallback proprietario classe) e nome classe; test i18n per tutte
  le lingue.
- #1094: documentato il flusso `/gruppo?g=CODICE` (accesso, ritorno alla pagina,
  `POST /groups/join`, nuovo account → `joined_via=teacher`, account esistente →
  `joined_via=web`, riapertura idempotente). Aggiunto test HTTP con entrambi i
  casi in `backend/tests/test_group_invitations.py`.

## File chiave
`frontend/src/components/teacher/ClassEmailInvitations.tsx`,
`frontend/src/lib/class-invitations.test.ts`,
`frontend/src/lib/i18n-class-settings.ts`,
`backend/tests/test_group_invitations.py`,
`docs-counselorbot/funzionalita-counselorbot.md`,
`docs-counselorbot/counselorbot-guide-teachers.md`.

## Verifiche
- `npm test` (944 pass), `npm run i18n:check` (4024 chiavi), build Next verde,
  `npx tsc --noEmit` senza errori nei file toccati (restano i soli errori
  preesistenti su `public/guide/**` non generati in questo worktree).
- ESLint sui file toccati: 0 errori (3 warning preesistenti in ClassSettingsPage).
- `python3 scripts/check-platform-guidance.py --base origin/main` verde.
- Test backend NON eseguiti: manca `DATABASE_URL` del Postgres di test
  (`counselorbot_test`); il file compila e viene collezionato.

## Prossimi passi / limiti
- E2E nel browser (studente nuovo ed esistente) resta manuale: sessione senza
  browser. Il test HTTP copre la parte server.
- Il Timoniere controlla e mergia la PR.
