# Handoff — inviti co-docenti e ruolo tutor (diario 86ff6f8b)

## Stato
Backend completo (compito 1/2). Frontend 2/2 consumerà il contratto qui sotto.

## Fatto
- `GroupShare.role` (`co_teacher` default | `tutor`) e `GroupInvitation.kind`
  (`student` | `teacher`) + `role`; migrazioni idempotenti registrate in `main.py`.
- Inviti docente: crea (email+ruolo), lista (in attesa/accettati), sent/resend,
  annulla; email già nota → condivisione immediata; attivazione solo con email
  identità uguale (case-insensitive), al primo `GET /admin/groups`. Solo
  proprietario/admin. Niente email dal server.
- Co-docenti con username/email/ruolo; cambio ruolo condivisione; `my_role`
  (`owner|co_teacher|tutor`) nelle risposte classe.
- `GET /admin/groups/{id}/share-link`: origine pubblica fuori da teacher-pc.

## Design fail-closed tutor (una sola PR, zero modifiche alle 55 rotte)
`RequestMethodMiddleware` (ASGI puro) mette in una contextvar il metodo HTTP.
`group_visibility.share_visibility_condition()` include `tutor` solo per
GET/HEAD; con contextvar assente (job/CLI) tutor escluso. Tutti gli helper che
consultano `GroupShare` per l'accesso usano la condizione: `_visible_group_query`,
`owned_or_shared_group_query`, `has_group_share`, `teacher_context`,
`forum._access`, `_require_institution_membership`, privacy authz/consent,
`_validate_group_attach`. Quindi le rotte di scrittura esistenti e future
ricadono automaticamente su 403/404, senza toccarle una per una. `goals` e
`path_templates` hanno scope per autore: il tutor non ne riceve, invariato.

## Inventario rotte di scrittura docente/admin (esclusi `/user/`)
- groups.py 19: settings lock/unlock/PUT, PUT gruppo, image x2, DELETE gruppo,
  shares POST/DELETE, inviti studente POST/sent/DELETE, noticing POST x3,
  note POST/DELETE, messages POST.
- forum.py 12: topic/post POST/PATCH/DELETE, hide/restore/approve/reject,
  lock/unlock/pin/unpin, mutes POST/DELETE (`_access(write=True)`).
- class_meetings.py 9; class_paths.py 7; administration_plans.py 7;
  class_council.py 4; assignments.py 3; goals.py 4; path_templates.py 6;
  futuro.py 2. Tutte coperte dal filtro di visibilità.

## Contratto API (per il compito 2/2)
- `GET /admin/groups/{id}/share-link` → `{group_id,name,code,origin,tunnel_required,web_link}`.
- `POST /admin/groups/{id}/teacher-invitations` `{email, role}` →
  `{status:"invited", role, invitation}` oppure `{status:"shared", role, share, invitation}`.
- `GET /admin/groups/{id}/teacher-invitations` → inviti (pending+accettati).
- `POST .../{iid}/sent`, `POST .../{iid}/resend`, `DELETE .../{iid}`.
- `GET /admin/groups/{id}/co-teachers` → `[{username,email,display_name,role,granted_by_username,created_at}]`.
- `PUT /admin/groups/{id}/shares/{sid}` `{role}`.
- Classe: `my_role`; condivisione: `role`.

## Verifiche
- `backend/tests/test_class_teacher_invitations.py`: 10/10.
- Inviti/condivisioni/classi esistenti: 236 pass (1 fallimento pre-esistente
  `test_class_access.py::test_unowned_raw_prompt_selector_fails_closed_for_students[/chat]`,
  riprodotto identico su origin/main); paths/meetings/noticing/api-sharing 89/89.
- Postgres effimero `s22-pg`, poi rimosso. Mai produzione.

## Revisione indipendente (GLM-5.3): SUPERA
- NB-1 corretto: sui server senza `COUNSELORBOT_PUBLIC_ORIGIN` il backend restituisce `origin=""`
  e non legge più `X-Forwarded-Host`; il frontend (2/2) usa `window.location.origin`.
- NB-2 (stato `shared` vs `invited` rivela se un'email ha un account) e NB-3 (grant di lettura al tutor)
  accettati: impatto basso, coerenti col design.
