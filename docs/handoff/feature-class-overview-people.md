# Handoff — Panoramica classe con Persone e inviti email (diario 8508bbd0)

## Stato
Frontend 2/2 completo sul contratto backend della PR #1072; PR aperta, non mergiata.

## Fatto
- `ClassOverviewTab` riorganizzata: riga di sintesi, **In breve** (scorciatoie
  Studenti/Strumenti/Piani/Forum/Assegnazioni), **Persone**, **Impostazioni della
  classe** (anagrafica, obiettivi targeted, stato), **Zona pericolosa** `<details>`
  chiusa di default con archivia/elimina.
- `ClassPeopleSection`: due colonne piatte. Studenti: codice, link, invito email,
  in attesa. Docenti/tutor: proprietario, elenco con ruolo, invito email con ruolo,
  in attesa. Con provider locale resta `ClassPairingSection`; niente email docenti.
- Multi-email in un solo form (`parseEmails`: virgola/spazio/a capo). `mailto:` con
  oggetto/corpo localizzati e più destinatari; poi `sent`/`resend`. Pending con
  Reinvia (riapre mailto) e Annulla. Nessuna email dal server.
- `ClassTeacherInvitations.tsx`: merge `/shares` + `/co-teachers` per l'id;
  cambio ruolo (`PUT /shares/{id}`) e rimozione solo proprietario/admin.
- Ruoli: `group.my_role` + `classOverviewRole()`. Tutor = avviso «sola lettura»,
  azioni di modifica nascoste; backend resta il guardiano.
- `useClassShareLink` + `resolveClassShareLink`: legge
  `GET /admin/groups/{id}/share-link`; se `origin` è vuoto e
  `tunnel_required=false` usa `window.location.origin`; avviso tunnel solo se
  `tunnel_required=true`. Usato anche in `ClassStudentsTab`.
- Accessibilità: h2 di sezione, liste `ul/li`, focus visibile, comandi 44 px,
  griglia 1 colonna a 390 px. Testi in `i18n-class-settings.ts` (6 lingue).

## File chiave
Componenti in `frontend/src/components/teacher/` (`ClassOverviewTab`,
`ClassPeopleSection`, `ClassTeacherInvitations`, `ClassEmailInvitations`,
`ClassStudentsTab`, `ClassPairingSection`, `class-group-types`) e librerie
`frontend/src/lib/{class-invitations,class-share-link,use-class-share-link,i18n-class-settings}`.

## Verifiche
- `npm ci --no-audit --no-fund`, `npx eslint <file>`, `npx tsc --noEmit`,
  `npm test` (940 pass), `npm run i18n:check` (4024 chiavi), tutto verde.
- `python3 scripts/check-platform-guidance.py --base origin/main` passa.
- Test aggiunti: mailto multi-destinatario, `parseEmails`, ruolo tutor/owner/
  co-teacher, fallback `location.origin`, avviso tunnel solo se richiesto.
- Test browser aggiornati (non eseguiti qui): `frontend/tests/local-pairing.test.mjs`
  ora simula `/share-link`.

## Note
`next-env.d.ts` è generato (`npx next typegen`) e resta fuori dal commit; nessuna modifica a backend o contratti API.
