# Handoff — Primi passi / Riprendi il filo

## Stato
Implementazione completa sul branch `feature/primi-passi-filo`; commit e PR ancora da creare.

## Fatto
- Rotta `/filo` (pagina spostata da `/bussola`); `/bussola` redirect permanente con query preservata (`legacy-routes.ts`).
- Nome visibile dinamico: «Primi passi» / «Riprendi il filo», con entrambi i nomi per docente/admin/guida. Icona fissa `Route` in header e pagina.
- Endpoint `GET /api/orientation/resume` (`backend/resume.py`): `started` + schede deterministiche e sola lettura da sessioni sospese, Idea, Tavoli, compiti, passi dei piani (incl. somministrazioni in-app), incontri, timeline futura, revisioni obiettivi, forum non letto. Privacy: solo studente corrente e sue classi; `TeacherNote` e altre classi/studenti mai.
- Chat (`backend/orientation.py`): contesto compatto delle schede e nome dinamico nel prompt; riferimenti Compass/Bussola sostituiti.
- Pagina: schede «Da riprendere» in cima, benvenuto al primo accesso, scheda per la chat interrotta salvata nel browser.
- Header: rimossi pulsante «Riprendi» e lista mobile; eliminato `HeaderResume.tsx`; `useResumeEntries` resta per catalogo/Area/ClassPath.
- Traduzioni 6 lingue aggiornate (nuove chiavi senza perderne nessuna), guide e testi guida.
- Documentazione: `docs-counselorbot/funzionalita-counselorbot.md` + riga Quick Reference e riga endpoint in `CONTEXT.md`.

## Verifiche
- `backend/tests/test_resume.py` e `test_orientation.py` verdi su Postgres sintetico.
- `npm test` (frontend unit) verde; `npm run i18n:check` verde; `npm run build` verde (`/filo` presente, `/bussola` assente dal route manifest).
- `make guidance-check` da eseguire prima della PR.

## Prossimi passi
1. `make guidance-check`.
2. Commit atomici + push + PR non in bozza + `gh project item-add 5`.
3. Segnalare nel corpo PR eventuali valori DB di fabbrica che citano «Bussola» (il DB resta la fonte runtime, non viene modificato).

## Blocchi e rischi
- Dipendenza da `origin/main` per `guidance-check`.
- Nessun blocco funzionale noto.
