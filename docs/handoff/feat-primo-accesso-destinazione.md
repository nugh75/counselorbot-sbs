# Handoff — S8 #1095 destinazione dopo il primo accesso

## Stato
Lavoro completo sul branch `feat/primo-accesso-destinazione`: modifiche e
verifiche fatte, PR da aprire (non in bozza) e da non mergiare.

## Fatto
- Nuova logica pura `frontend/src/lib/first-access.ts`:
  `isFirstAccess()` riusa `account_preferences.setup_completed`;
  `resolveAccessDestination()` restituisce `{ href, classView }`:
  - `next` esplicito e validato (loginReturnPath, #1101) vince sempre;
  - docente/ricercatore/admin → `/docente`;
  - studente al primo accesso da invito → `/profilo` con vista di quella
    classe (`classView` = id gruppo, da impostare con `saveClassView`);
  - studente al primo accesso senza invito → `/?view=intro`;
  - accessi successivi → area del ruolo (`/profilo`).
- `frontend/src/app/page.tsx`: sulla radice nuda, al primo accesso lo studente
  va alla Presentazione; dagli accessi successivi resta il comportamento #848
  (parametri e ancora compresi). `view=home|questionnaires` e le voci-strumento
  non cambiano.
- `frontend/src/app/gruppo/page.tsx`: dopo l'iscrizione, al primo accesso lo
  studente imposta la vista della classe e va a `/profilo`; il docente resta
  sulla conferma dell'invito.
- `frontend/src/app/unisciti/page.tsx`: al primo accesso l'abbinamento imposta
  la vista della classe al «Continua»; salvataggio del codice personale invariato.
- Guida `docs-counselorbot/funzionalita-counselorbot.md` aggiornata.

## Verifiche
- `npm run test:ci`: 1012 passati, 0 falliti.
- `npm run i18n:check`: 4024 chiavi in 6 lingue.
- `npx tsc --noEmit`: 0 errori (dopo `npm run build`).
- `npm run build`: completata.
- ESLint intero frontend: 0 errori (55 warning preesistenti).
- `python3 scripts/check-platform-guidance.py --base origin/main`: allineata.
- Nessuna modifica backend/DB/migrazione.

## Prossimi passi
- Aprire PR non in bozza verso `main`, aggiungerla al Project 5.
- Il Timoniere la controlla e la mergia; non mergiare da qui.

## Blocchi e rischi
- «Primo accesso» = onboarding non concluso (`setup_completed` falso): un
  account che non completa l'onboarding continua a vedere l'intro. Se serve un
  segnale diverso, va deciso dal proprietario.
- Conflitti futuri con `origin/main`: merge, mai rebase né force push.
