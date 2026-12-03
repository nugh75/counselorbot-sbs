# Handoff — Testo accogliente inviti a studenti e co-docenti

## Stato
Branch `feat/inviti-testo-accogliente`, creato dal commit locale `4693e448` e
allineato con `git merge origin/main` (PR #1100 già mergiata). Lavoro pronto per
commit, push e PR non in bozza.

## Fatto
- Testo approvato dall'owner applicato in `frontend/src/lib/i18n-class-settings.ts`
  (unico punto) in tutte e 6 le lingue: oggetto con docente e classe, saluto,
  tre passi numerati, firma, tono informale.
- Variante co-docenti identica tranne la frase centrale di collaborazione;
  `{role}` non serve più nel corpo e resta solo nei dati del ruolo.
- Segnaposto: `{teacher_name}`, `{class_name}`, `{email}`, `{link}` (studenti);
  stessi più nessun `{role}` nel testo per i co-docenti.
- Il `mailto` usa l'oggetto approvato e codifica gli a capo (`%0A`); la copia
  conserva gli a capo e il testo completo.
- Test aggiornati per conteggio segnaposto e per il testo approvato; guida
  funzionalità e guida docenti aggiornate.

## Verifiche
- `npm test`, `npm run i18n:check`, `npm run build`, ESLint sui file toccati,
  `npx tsc --noEmit` (nessun errore nei file toccati; restano i soli errori
  preesistenti su `public/guide/**` non generati nel worktree) e
  `python3 scripts/check-platform-guidance.py --base origin/main`.

## Prossimi passi / limiti
- Push del branch e `gh pr create` non in bozza verso `main`, poi item nel
  progetto 5. Non mergiare.
- Nessuna modifica backend: il contratto `fillTemplate`/`invitationMailto` è
  invariato. `{role}` non compare più nel corpo ma viene ancora passato.
