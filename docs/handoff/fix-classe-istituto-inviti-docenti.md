# Handoff — fix/classe-istituto-inviti-docenti (S15, #1084)

## Stato
Lavoro completo su branch, verifiche frontend verdi, in attesa di commit/push/PR.

## Fatto
- Creazione classe (`GroupsPanel`): un solo campo «Istituto» con selettore degli
  istituti registrati, «Nessun istituto» e «Altro (non in elenco)» in fondo.
  Scegliendo «Altro» compare il testo libero «Scuola/ente»; con un istituto
  registrato il testo libero è nascosto e `school` salva il nome dell'istituto.
  Senza istituti registrati resta solo il testo libero «Scuola/ente».
- Modifica classe (`ClassOverviewTab`): stesso campo unico; una classe con solo
  testo libero e senza istituto si apre su «Altro» col testo già compilato.
  Nessuna modifica a backend o schema.
- Tab «Partecipanti e risultati» (`ClassStudentsTab`): aggiunto il blocco
  `ClassTeacherColumn` (co-docenti, invito e-mail, inviti in sospeso), con
  `canInvite = canManage && !local` e tutor in sola lettura; props passate da
  `ClassSettingsPage`.
- Banner «Classe creata» (`ClassCreatedBanner`): pulsante «Invita docenti» verso
  il blocco docenti della Panoramica; nascosto con provider locale.
- Testi nuovi in 6 lingue (`class-group-texts.ts`, `i18n-class-settings.ts`) e
  chiavi i18n aggiunte a `groups-directory.test.ts`.
- Guida funzionalità aggiornata (`docs-counselorbot/funzionalita-counselorbot.md`).

## Verifiche
- `npm run i18n:check`: pass (4025 chiavi, 6 lingue).
- `npx next typegen && npx tsc --noEmit -p .`: pass.
- `npm test`: 966 pass, 0 fail.
- `npx eslint` intero frontend: 0 errori, 55 warning preesistenti.
- `npm run build`: pass.
- `make guidance-check`: documentazione allineata.
- Non eseguiti: browser, dev env, Docker (vietati dal compito); nessun test backend toccato.

## Prossimi passi
- Commit atomici: `fix: merge the two institute fields in class creation` e
  `feat: show teacher invitations in class participants`.
- Push del branch e PR non in bozza `fix: clearer class creation and teacher invitations (#1084)`
  con `Refs #1084` (non `Closes`); poi `gh project item-add 5 --owner nugh75 --url <pr-url>`.
- Non mergiare: la PR la rivede il Timoniere.

## Blocchi e rischi
- Nessun blocco.
- La issue #1084 risulta CLOSED: il lavoro è una correzione chiesta dal titolare,
  quindi il corpo PR usa `Refs #1084`, non `Closes`.
