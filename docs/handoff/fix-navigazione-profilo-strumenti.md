# Handoff — navigazione Profilo/Strumenti (#1096) e verifica accesso (#1097)

## Stato
Lavoro completo sul branch `fix/navigazione-profilo-strumenti`: verifiche frontend
verdi, PR #1101 aperta e non in bozza verso `main`, aggiunta al Project 5. Non
mergiata: la controlla e la mergia il Timoniere.

## Fatto
- #1096, decisione owner (opzione A): le card di `IntroScreen`
  - Bussola: avvia la conversazione (invariato)
  - Analisi questionari («Profilo») → `/profilo/taccuino`
  - Percorsi guidati → `/profilo#tools-guided`
  - Area studente e strumenti («Strumenti») → `/profilo#profile-instrument-catalog`
  - «Vedi tutte le attività e i percorsi» → `/profilo` (invariato)
  - Mappa pura in `frontend/src/lib/intro-entries.ts`, letta da `IntroScreen`.
  - Non creata `/strumenti`: resta il redirect legacy (come da decisione).
- #1097 (indagine read-only, auth forward ai4auth):
  - Catena nginx → ai4auth con `rd=<host><request_uri>` e ritorno corretto nel
    percorso normale (`SignInCard`/`HeaderAccount` ricalcolano il path al click).
  - Difetto certo trovato: `/login` in modalità ai4auth forzava `rd=/admin`.
    Corretto con `loginReturnPath()` (percorso interno `next` validato, altrimenti
    radice → atterraggio per ruolo #848). Bug registrato nel Diario
    `173d8c60-c0f3-42bf-b825-d36093909a73` (triage sospetto, sync not-linked).
  - Non riprodotti i casi specifici dell'incontro: la issue non riporta browser,
    dispositivo o percorso. Possibile causa dei casi «invito»: l'iscrizione alla
    classe richiede `Remote-Email` uguale all'invito (ai4auth non verifica
    l'email) → tema di #1094, non corretto qui.

## Verifiche
- `npm test` frontend: 943 passati, 0 falliti.
- `npm run i18n:check`: 4024 chiavi in 6 lingue.
- `npx tsc --noEmit`: 0 errori (dopo build, che genera `next-env.d.ts`).
- `npm run build`: completata.
- `npx eslint` sui file toccati: 0 errori.
- `python3 scripts/check-platform-guidance.py --base origin/main`: allineata
  (`docs-counselorbot/funzionalita-counselorbot.md` aggiornato).
- Test browser aggiornati ma non eseguiti (vietato dev/browser in questo task):
  `account-onboarding`, `personal-pqbl`. Da far girare in CI.

## Prossimi passi
- Aprire PR non in bozza verso `main`, aggiungere al Project 5, non mergiare.
- Far girare in CI i test browser aggiornati.

## Blocchi e rischi
- Nessun blocco. Conflitti su `main` (S1 i18n): si risolvono con merge di
  `origin/main`, mai rebase/force push.
