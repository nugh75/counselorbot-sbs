# Handoff — feat/research-chat-playground (#1232)

## Stato
PR aperta verso main, da controllare e mergiare dal Timoniere.

## Fatto
- Sezione `playground` in `RESEARCH_SECTIONS` (backend) e `ResearchSection` (frontend).
- Pagina `/ricerca/prova` «Prova chat»: avviso istanza di test, scelta strumento
  (attivi tranne RIASEC) e counselor (`CounselorSelector`), salva la preferenza
  counselor e apre `/?start=<id>&from=student`.
- Scelta (b): `ResearchOnlyRedirect` + `researchOnlyTarget()`; un segno in
  sessionStorage lascia aperte `/`, `/counselor`, `/inizia`; ogni altra uscita
  torna a `/ricerca/prova`; un'altra pagina «Ricerca» toglie il segno.
  `app/page.tsx` invariata.
- Voce di menu in 6 lingue, card nella home «Oggi», guida funzionalità.

## Verifiche
- `npm run lint` 0 errori; `npm test` 1109/1109; `npm run build` ok;
  `make guidance-check` ok.
- Test backend `test_research_evaluations.py` non girato in locale: serve
  `DATABASE_URL` da `.env` (vietato leggerlo). Lo copre la CI backend-db.

## Prossimi passi
- Rebuild dell'istanza di test dopo il merge; prova a mano del giro.

## Blocchi e rischi
- Primo `next build` fermato da avviso di sicurezza Next.js (bug locale nel Diario).
- Studente simulato: i punteggi inseriti finiscono nelle Compilazioni
  dell'account di prova (istanza di test).
