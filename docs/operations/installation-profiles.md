# Profili di installazione e ruoli admin

`COUNSELORBOT_PROFILE` sceglie il profilo (ADR-0001). Il default — variabile
vuota — resta invariato. Il codice è in `backend/install_profile.py`.

Il pacchetto Docker Compose del server di scuola (Caddy TLS, Postgres, backup,
aggiornamenti) è descritto passo per passo in
[school-server.md](school-server.md).

| Profilo | Chi | Auth | Admin |
|---|---|---|---|
| *(vuoto)* / `console` | server ai4educ e Console portabile | `ai4auth` (default) | gruppi ai4auth (`admins`, `admin-sync`), separato dal docente |
| `teacher-pc` | app desktop docente | `local` (obbligatorio) | il docente **è** admin: `groups=["docenti","admins"]`, `is_admin=true` |
| `school-server` | server di scuola senza Console | `institute` (#209) | il docente **non** è admin; l'admin d'istituto è un account d'istituto con ruolo `institute_admin` |

L'app desktop che usa `teacher-pc` copre i criteri dell'installer Mac/PC di
#210: configurazione locale e segreti, chiavi nel portachiavi, avvio, health
check. Matrice criterio → copertura: [desktop-installer-210.md](desktop-installer-210.md).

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

Con `COUNSELORBOT_PROFILE=school-server` il backend usa `AUTH_PROVIDER=institute`;
il frontend deve ricevere `COUNSELORBOT_AUTH_PROVIDER=institute` per mostrare il
login d'istituto invece del redirect ad ai4auth. La variabile `AUTH_PROVIDER`
con valore `institute` viene rifiutata all'avvio su ogni altro profilo.

Gli account d'istituto hanno tre ruoli: `institute_admin`, `teacher`, `student`.
Le password sono hash Argon2 con i parametri di `backend/auth.py`; le sessioni
riusano `cb_session` e `local_sessions` e il ruolo viene riletto a ogni richiesta,
quindi una disattivazione vale subito. Sul PC del docente il profilo forza
comunque admin (ADR-0002 §3.3).

### Primo admin

Nessun wizard e nessuna credenziale nel `.env`: l'installatore lancia da
terminale, sul server, con il profilo e il database già configurati:

```bash
COUNSELORBOT_PROFILE=school-server AUTH_PROVIDER=institute \
  python -m backend.manage create-admin --username dirigente
```

La password viene chiesta due volte con `getpass` (oppure letta da stdin quando
non c'è un terminale) e non compare mai negli argomenti né nei log. Il comando
crea una tabella `institute_accounts` se manca e rifiuta un username già usato.

### Utenti e reset

Dal pannello **Amministrazione → Utenti d'istituto** l'admin d'istituto crea
docenti e studenti con una password temporanea (obbligo di cambio al primo
accesso), cambia il ruolo e disattiva gli account. Per il reset può impostare una
nuova password temporanea oppure generare un **link monouso** valido un'ora:
il token sta nel frammento (`/reimposta-password#t=…`), nel database c'è solo lo
SHA-256, il confronto è in tempo costante e il link si consuma una sola volta.
Nessuna email è richiesta; il self-service via email resta #604.

Il login è limitato per IP e per username (finestra di 60 s, blocco temporaneo
dopo errori consecutivi) e risponde `429` con `Retry-After`.

Sul profilo `school-server` `COUNSELORBOT_FRONTEND_SECRET` è **obbligatorio**:
il frontend firma con quel segreto l'IP del client (`x-counselorbot-client-ip`).
Senza il segreto il limite per IP collassa su un unico contatore condiviso da
tutti gli utenti (fail-closed, non aggirabile, ma con rischio di blocchi
accidentali). Impostare anche `COUNSELORBOT_PUBLIC_ORIGIN` con l'URL pubblico
del server: i link di reset generati dall'admin diventano assoluti
(`https://…/reimposta-password#t=…`) invece che relativi.

Con il fornitore locale le rotte admin restano raggiungibili solo da
`X-CounselorBot-Origin: local` (difesa in profondità di teacher-pc, ADR-0002
§2.7). L'esposizione di rete del server di scuola è parte di #212.

## Migrazioni

- `backend/migrations/20261128_local_session_admin_flag.py` aggiunge
  `local_sessions.is_admin` (default `false`, idempotente).
- `backend/migrations/20261128_institute_accounts.py` crea in modo idempotente
  `institute_accounts` e `institute_password_resets` (#209).

Le installazioni esistenti non cambiano: gli altri profili non usano il
fornitore `institute`.
