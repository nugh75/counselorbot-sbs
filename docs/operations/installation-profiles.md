# Profili di installazione e ruoli admin

`COUNSELORBOT_PROFILE` sceglie il profilo (ADR-0001). Il default — variabile
vuota — resta invariato. Il codice è in `backend/install_profile.py`.

| Profilo | Chi | Auth | Admin |
|---|---|---|---|
| *(vuoto)* / `console` | server ai4educ e Console portabile | `ai4auth` (default) | gruppi ai4auth (`admins`, `admin-sync`), separato dal docente |
| `teacher-pc` | app desktop docente | `local` (obbligatorio) | il docente **è** admin: `groups=["docenti","admins"]`, `is_admin=true` |
| `school-server` | server di scuola senza Console | `local` oggi, `institute` in #209 | il docente **non** è admin; l'admin d'istituto è una sessione locale con il flag `is_admin` |

## Matrice ruoli × rotte admin (#208)

Le rotte `get_current_active_admin` (es. `/admin/config/env-status`,
`/admin/personal-api-policy`) rispondono:

| Profilo | Docente | Studente | Admin |
|---|---|---|---|
| `teacher-pc` | 200 | 403 | 200 (il docente stesso) |
| `school-server` | 403 | 403 | 200 (sessione con flag admin) |
| Console / `ai4auth` | 403 | 403 | 200 (gruppo `admins`) |

Test: `backend/tests/test_admin_roles_profiles.py` (matrice completa) e
`backend/tests/test_teacher_profile.py` (funzioni di laboratorio e origine).

## Admin d'istituto sul server di scuola

Il flag `local_sessions.is_admin` distingue l'admin d'istituto dal docente
(vedi `backend/local_auth.py`). Sul PC del docente il profilo forza comunque
admin (ADR-0002 §3.3). La **creazione del primo admin d'istituto** non è in
#208: arriva con il fornitore `institute` (#209) e con l'installazione del
server di scuola (#212). Fino ad allora il server di scuola non ha un admin;
il flag è solo il meccanismo di ruolo, testato senza flusso di provisioning.

Con il fornitore locale le rotte admin restano raggiungibili solo da
`X-CounselorBot-Origin: local` (difesa in profondità di teacher-pc, ADR-0002
§2.7). L'esposizione di rete del server di scuola è parte di #212.

## Migrazione

`backend/migrations/20261128_local_session_admin_flag.py` aggiunge
`local_sessions.is_admin` (default `false`, idempotente). Le installazioni
esistenti non cambiano perché il profilo `teacher-pc` ignora il flag.
