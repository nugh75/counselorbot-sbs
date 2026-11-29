# Installer Mac/PC (#210) — copertura dell'app desktop docente

Decisione del proprietario (29/11/2026): l'app desktop Tauri del docente
(profilo `teacher-pc`) copre l'installer di #210. Questo documento confronta i
criteri della issue con il codice e colma solo i buchi piccoli; la guida utente
completa resta in [desktop-teacher-guide.md](desktop-teacher-guide.md).

## Matrice criteri → copertura

| Criterio #210 | Dove è coperto | Buco |
|---|---|---|
| Genera la configurazione locale con segreti (equivalente del `.env`) | Il guscio imposta `COUNSELORBOT_PROFILE=teacher-pc`, `AUTH_PROVIDER=local`, porte, directory e `PYTHON_DOTENV_DISABLED=1` (`desktop/teacher/src-tauri/src/supervisor.rs:525-546`). I segreti shell/frontend sono casuali per processo, solo in memoria (`supervisor.rs:271-272`, `:207`). Le credenziali PostgreSQL sono generate e conservate nel portachiavi (`desktop/teacher/src-tauri/src/postgres_cluster.rs:287-292`, `credentials.rs`). Nessun `.env` scritto ([desktop-api-keys.md](desktop-api-keys.md)). | Nessuno: il profilo desktop non deve leggere `.env`. |
| Salva le chiavi API in locale in modo sicuro (portachiavi) | `keyring` OS — Keychain, Credential Manager, Secret Service — in `desktop/teacher/src-tauri/src/credentials.rs:9,94-121`; i provider e gli alias env sono a `:22-74`; l'ambiente del solo backend è costruito a `:223`. Pannello nativo, nessun valore alla webview ([desktop-api-keys.md](desktop-api-keys.md)). | Nessuno. |
| Avvia il sistema | Supervisore sulla sola `127.0.0.1`: PostgreSQL incorporato, backend, frontend, cloudflared opzionale, in ordine e con arresto inverso (`supervisor.rs:5-6`, `desktop/teacher/src-tauri/src/app.rs:157`). Nessun Docker sul PC del docente. | Nessuno. |
| Health check | Sonde HTTP minime (`desktop/teacher/src-tauri/src/health.rs`); backend `/health` e `/internal/ping` (`supervisor.rs:573-585`), frontend `/` (`:713`), PostgreSQL `probe` (`:401-419`). Il pannello mostra **Preparazione…/Pronto** (`desktop/teacher/src/panel.js:4`) e lo smoke attende `ready` (`app.rs:209-229`). | Nessuno. |
| Mac e Windows | Matrice CI con DMG macOS arm64/x64, NSIS Windows per utente e `.deb` Linux, più checksum SHA-256 (`.github/workflows/desktop-teacher.yml:40-55,145`). Tabella di scelta in [desktop-teacher-guide.md](desktop-teacher-guide.md) §1. | Firma/notarizzazione (#135) e pubblicazione in Release: fuori da #210, follow-up. |
| *Accettazione:* smoke test dell'installer | `check-lifecycle.sh --full` sul bundle installato su tutti i runner (`.github/workflows/desktop-teacher.yml:168-194`, [desktop-teacher-tests.md](desktop-teacher-tests.md)). | Nessuno. |
| *Accettazione:* `.env.example` aggiornato | Nota del bundle desktop e rimando a questa pagina in `.env.example:98-100`. | Colmato qui. |

## Uso per il docente

Dettagli, limiti e risoluzione problemi sono nella
[guida docente](desktop-teacher-guide.md). In breve:

1. **Scarica** l'artifact `teacher-<piattaforma>` da **Actions → desktop-teacher**
   e verifica il file `.sha256` prima di aprire l'installer.
2. **Installa** il `.dmg` (Mac) o il `.exe` NSIS per il proprio utente (Windows);
   se il sistema blocca un bundle non firmato, fai verificare la build.
3. **Primo avvio**: attendi **Pronto** (fino a ~3 minuti la prima volta). Il
   pannello mostra backend, frontend, tunnel, cartella dati e **Apri nel browser**.
4. **Chiavi API**: pannello **Chiavi API** → incolla la chiave → **Salva nel
   portachiavi** (mai in file). **Testa connessione** non salva la bozza;
   **Applica e riavvia servizi** rende effettive le modifiche.
5. **Backup**: chiudi con **Esci** e copia **tutta** la cartella dati mostrata nel
   pannello; lo snapshot automatico non include allegati e portachiavi. Guida a
   [backup e aggiornamenti](desktop-teacher-guide.md) §7.

## Follow-up (non bloccano #210)

- Pubblicare gli installer nelle GitHub Release (oggi solo artifact CI) con
  manifest `latest.json` firmato.
- Firma/notarizzazione macOS e Authenticode Windows: decisione in #135.
- Migrazione PostgreSQL/layout 2 già nei bundle distribuiti
  ([upgrade desktop](postgresql-desktop-upgrade.md)).
- Validazione su dispositivo reale con tunnel attivo (F1-17).
