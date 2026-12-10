# Review incrociata PR #1121 — Primi passi / Riprendi il filo

- **PR**: https://github.com/nugh75/counselorbot-sbs/pull/1121 (branch `feature/primi-passi-filo`, base `main`, merge-base `2d52fec9`)
- **Review**: read-only, senza commit, senza commenti sulla PR. Revisione incrociata su worktree già sul branch.
- **Verdetto: SUPERA** — privacy integra su ogni query, redirect e rinomina verificati end-to-end, test pertinenti verdi. Nessun finding bloccante; restano un bug di correttezza sulle schede dei piani (auto-completamenti ignorati), efficienza migliorabile e alcuni link/testi residui che fanno affidamento sul redirect.

## 1. Privacy (requisito bloccante) — OK

Ogni fonte di `backend/resume.py` filtra per lo studente corrente e le sue classi attive:

| Fonte | Filtro | Prova |
|---|---|---|
| Classi | `GroupMembership.username == username` + `StudentGroup.is_active` (identico a `membership_ids` di goals.py:148-153) | resume.py:36-46 |
| Sessioni sospese | `FrozenSession.username` | resume.py:63 |
| Idea | `IdeaMapRevision.username` | resume.py:79 |
| Tavoli | `Tavolo.username` | resume.py:94 |
| Compiti | `group_id IN (sue classi)` + `(recipient_username IS NULL OR esiste AssignmentRecipient per lui)` + non revocato — regola identica a `/user/assignments` | resume.py:103-114; routes/assignments.py:244-253 |
| Passi piani | `ClassPath.group_id IN (sue classi)` + `status == "published"`; progressi filtrati per username | resume.py:133-152 |
| Incontri | stessa visibilità di `/user/meetings` (`group_id IN classi` ∪ `ClassMeetingGroup`) | resume.py:169-186; routes/class_meetings.py:395-403, class_meetings.py:23-28 |
| Timeline | ultima `Log` dell'utente con azione `personal_timeline_workspace` | resume.py:221-223 |
| Obiettivi | `PersonalGoal.username` | resume.py:250-254 |
| Forum | argomenti delle sue classi in cui è autore o ha scritto | resume.py:267-280 |
| `started` | tutte le query per `username` | resume.py:301-335 |

- `TeacherNote` non è mai interrogato: `grep -rn "TeacherNote" backend/resume.py backend/orientation.py backend/routes/orientation.py` → solo il docstring dichiarativo (resume.py:5). Test dedicato: backend/tests/test_resume.py:92-114.
- Prova a runtime (script temporaneo su Postgres sintetico, poi cancellato): compito "tutta classe" presente; compito individuale di un ALTRO studente della stessa classe e compito di una classe abbandonata **esclusi** → output `OK: ['Compito tutta classe']`.
- Autorizzazione endpoint `GET /api/orientation/resume` (routes/orientation.py:166-172): `auth.get_current_user`, dati sempre di `_owner(current_user)`; nessun percorso cross-utente. Il docente in prova non passa da qui per dati simulati: in `analyze_turn` le schede si calcolano solo se `practice_notebook is None` (orientation.py:788-792), quindi nella chat di prova il contesto resta vuoto e i dati personali del docente non entrano mai. Nessuna scrittura su `models.Config`/prompt DB nell'intero diff del backend (verificato: le 5 righe del diff backend non toccano Config/registry).
- Nota: l'endpoint non chiama `require_tool('bussola')` — ogni utente autenticato legge la **propria** panoramica (stesso pattern di `/user/meetings`); le scritture restano dietro `require_tool`.

## 2. `started` e schede — sostanzialmente corretto, un gap reale

- `started` coperto da: risultati questionari, letture, revisioni profilo (esclusa source "orientation"), portfolio, obiettivi, strategie, pQBL, Idea, Tavoli, sessioni congelate, lavori compiti, prenotazioni/presenze incontri, MemorySessionOwner, log chat/lavori visivi/timeline, post/argomenti forum, progressi piani (resume.py:301-335) + qualsiasi scheda aperta (resume.py:364). La sola chat di orientamento **non** fa scattare il nome (nessun Log/`MemorySessionOwner` da quel flusso; `GuidedChatInterface` è l'unico chiamante di `/api/memory/event`). Il cambio è deterministico e a senso unico salvo cancellazione di ogni traccia.
- `href` verificati: `/?frozen=` (page.tsx:429), `/?session_id=&instrument=` (page.tsx:557-559), `/tavolo/[id]`, `/profilo/piani-operativi/[pathId]/[stepId]`, `/profilo/assegnazioni`, `/profilo/timeline`, `/profilo/obiettivi`, `/profilo/forum`, `/profilo` (incontri visibili via `ClassPathHeroList` → `MeetingDetails`, PersonalAreaHome.tsx:18-190).
- Scadenze: compiti da `AssignmentLearningSettings.due_date`; passi da `ClassPathStep.due_date`; revisioni obiettivi = `review_date <= oggi` (colonna String ma scritta sempre in ISO validato, goal_draft.py:115-116). Stati: todo/submitted/in_progress/saved/booked/to_book/unread/due/planned.

**Finding NON BLOCCANTE 1 — passi completati automaticamente restano "Da fare".**
`_class_path_steps` salta solo i passi con esplicito `ClassPathProgress` "done" (resume.py:148-157); la vista autorevole del piano calcola il completamento anche **da evidenza** (risultato inviato dopo `published_at`, chat guidata completata, consegna compito, risposta forum, presenza incontro — routes/class_paths.py:296-301, `completion_evidence` in path_step_types.py:492-517, `has_automatic_evidence` in class_path_completion.py:120-185), e quella evidenza **non** scrive `ClassPathProgress` (survey.py:251-274 scrive solo `QuestionnaireResult`). Quindi una somministrazione in-app già conclusa compare lo stesso come «Somministrazione · Da fare», in contrasto con il brief («somministrazioni in-app non concluse») e con la pagina di destinazione che la mostra come fatta. Anche i passi non disponibili (`step_descriptor["available"] == False`, path_step_types.py:295-356) generano schede. Fix consigliato: riusare `completion_evidence`/`_resolve_cells` (o almeno `has_automatic_evidence` per le somministrazioni) in `_class_path_steps`.

**Finding NON BLOCCANTE 2 — efficienza.**
N+1 in `build_resume`: `db.get(AssignmentLearningSettings)` per compito (resume.py:118); `db.get(ClassMeetingSlot)` per incontro prenotato + query slot aperto per incontro individuale (resume.py:199, 205-209); `db.get(ForumRead)` + aggregato `max` per argomento (resume.py:283-290). Query sorgente senza LIMIT (tutte le sessioni congelate, tutti i Tavoli, tutti i compiti della classe, tutti i passi) con cap a 24 applicato solo in Python (resume.py:362-363); `_has_completed_activity` è una sequenza di ~17 query (solo quando non ci sono schede). Il calcolo gira a ogni pagina autenticata (header, Header.tsx:41-44) e di nuovo su `/filo` (nessuna cache condivisa), oltre che a ogni turno di chat (orientation.py:792) e fino a 3 volte in `start_orientation` (`_tool_name` a righe 239, 256, 267 di routes/orientation.py). Funziona, ma è il primo candidato a un passaggio di ottimizzazione.

**Finding NON BLOCCANTE 3 — link interni residui che puntano a `/bussola`.**
`grep -rn "/bussola" frontend/src backend` (esclusi asset immagine e la mappa del redirect stesso) lascia: `frontend/src/app/filo/page.tsx:184` (`router.push('/counselor?next=%2Fbussola')`) e `:217` (`'/inizia?next=%2Fbussola'`) — il `next` usa la rotta vecchia, funzionante via 308 ma con un hop in più (`safeAccountNext` la ammette, account-preferences.ts:28-31); e `backend/routes/class_paths.py:89` (`"bussola": "/bussola"` nella mappa `get_tool_start_href` usata per gli `start_href` dei passi). Il redirect li tiene validi, ma il brief chiedeva tutti i link interni aggiornati.

**Finding NON BLOCCANTE 4 — testi rivolti al modello ancora col nome vecchio.**
`backend/orientation.py:472-473` (`_INTERFACE_HELP`: "The introduction offers Compass… The full catalog starts with Compass") e il seme di fabbrica `backend/prompts/default_counselorbot_chat_context.md:6,15` ("The Compass at /bussola", "starts with Compass") non sono stati aggiornati: su una installazione nuova il valore di default mantiene il nome vecchio (il DB runtime è fonte separata, come da #775, e la PR dichiara il controllo manuale — ma il seme resta stantio). Anche la guida di piattaforma conserva ~15 riferimenti prosaici a «Bussola» (docs-counselorbot/funzionalita-counselorbot.md:4,426,468-469,476,574,746,768-769,810,829,947,963,970,1000,1004) accanto alla sezione di rinomina aggiornata (righe 920-926); `make guidance-check` verifica solo che la guida sia stata toccata, non l'allineamento dei contenuti.

## 3. Redirect `/bussola` → `/filo` — OK

- `frontend/src/lib/legacy-routes.ts:5` (`permanent: true`), cablato in `next.config.ts:33` via `redirects()`.
- Docs Next.js in `frontend/node_modules/next/dist/docs/01-app/03-api-reference/05-config/01-next-config-js/redirects.md`: "any query values provided in the request will be passed through to the redirect destination" e `permanent: true` ⇒ 308; i redirect vincono sul filesystem e non esiste più `frontend/src/app/bussola/` (nessun shadowing).
- Prova di build: `npm run build` verde; `routes-manifest.json` → `redirects: [('/bussola', '/filo', 308), …]`, `/filo` tra le rotte, `/bussola` assente.
- Nessun link interno residuo alla rotta vecchia oltre ai casi del finding 3 (grep riportato sopra).

## 4. Header/menu e orfani — OK

- `HeaderResume.tsx` eliminato e nessun riferimento residuo (`grep -rn "HeaderResume" frontend` → vuoto); pulsante «Riprendi» e sotto-pannello mobile rimossi (Header.tsx, HeaderMenu.tsx nel diff).
- `useResumeEntries` resta dove serve: InstrumentCatalog, ClassPathHeroList, PersonalAreaHome, filo/page.tsx (grep). `ResumeEntry`/`ResumeLoadError` ancora usati da PersonalAreaHome.tsx:23-24.
- Nome dinamico: header mappa l'etichetta con `orientationLabelKey(started, staff)` (Header.tsx:50-56); docente/admin/ricercatore e guida mostrano entrambi i nomi (`nav.orientation.both`, `app.intro.action.compass.label`, `orientation.title.both`); la pagina usa `orientationTitleKey(started, isTeacherUser)` (filo/page.tsx). Nessun import rotto: `npx eslint` sulle cartelle cambiate → pulito.

## 5. Prompt — OK (con la riserva del finding 4)

- Nessuna scrittura su valori DB di prompt nel diff (verificato: `git diff 2d52fec9..HEAD -- backend` non tocca `models.Config`, `prompt_registry`, seed).
- Testo di codice aggiornato dove serve: system prompt con `{tool_name}` dinamico, blocco `RESUME CARDS (computed by the code, read-only)` (orientation.py:753-770) con istruzione di non inventare/modificare le schede, riferimenti "Resume in the header" sostituiti ("appears among the resume cards", test_orientation.py:911).
- Benvenuti localizzati per 6 lingue con nome dinamico (routes/orientation.py:26-42, `TOOL_NAMES` 35-42).

## 6. Test eseguiti

| Comando | Esito |
|---|---|
| `.venv/bin/python -m pytest backend/tests/test_resume.py backend/tests/test_orientation.py -q` (DATABASE_URL su Postgres sintetico `counselorbot_test` :5435) | **51 passed** in 103.90s, 0 falliti, ratchet 0 |
| `cd frontend && npm test` | **969 pass / 0 fail** |
| `cd frontend && npm run i18n:check` | **4060 chiavi, 6 lingue, ok** |
| `cd frontend && npm run build` | verde; manifest come al §3 |
| `cd frontend && npx eslint src/app/filo src/components/layout src/lib/resume-overview.ts src/lib/orientation-name.ts src/components/home/CompassEntry.tsx src/components/goals/GoalsPanel.tsx` | nessun errore |
| `node --test tests/compass-entry-flat.test.mjs` | 3 pass |
| `make guidance-check` | «Funzionalità CounselorBot: documentazione allineata.» |

Note: `cd backend && ../.venv/bin/python -m pytest` fallisce per `ModuleNotFoundError: No module named 'backend'` — il runner corretto parte dalla root del repo.

## Osservazioni minori

- Nessun test copre il blocco `RESUME CARDS` del prompt (grep: presente solo in orientation.py:763); test_orientation.py copre solo la frase sostituita.
- Incontri di classe sempre con stato «Prenotato» (resume.py:195) pur non richiedendo prenotazione: etichetta semanticamente imprecisa.
- In `analyze_turn` il nome nel system prompt è solo inglese ("First steps"/"Pick up the thread", orientation.py:796): il modello potrebbe echeggiarlo in una risposta italiana invece di «Riprendi il filo».
- Titolo delle schede "chat" dal codice strumento grezzo (`FUTURO`, `EVENTO_STUDIO`) invece di un nome localizzato.
- Chiave i18n orfana `orientation.resume.kind.questionnaire` (nessun kind "questionnaire" emesso).
- In modalità prova docente, `start_orientation` sceglie il nome del benvenuto dal resume del docente stesso (routes/orientation.py:256) mentre la chat vede "First steps": mismatch cosmetico solo nella prova.
- Evento/Futuro "aperti" affiorano tramite FrozenSession (nessuna tabella dedicata) e la chat interrotta da browser come scheda locale `/?resume=1` (orientation-name.ts:26-34): coerente col design dichiarato nella PR.

## Cosa NON ho potuto verificare

- I 12 file Playwright modificati in `frontend/tests/*.test.mjs` (account-onboarding, chat-*, class-path-placement, class-support-access, design-usability, teacher-practice-notebooks, voice-reader): l'ambiente ha solo `chromium_headless_shell-1248`, il Playwright del repo richiede la build 1234 (`browserType.launch: Executable doesn't exist`). Il costruttore li dichiara verdi nel corpo della PR.
- Il valore DB runtime di `counselorbot_chat_context` in Amministrazione › Salute dei prompt (passo manuale già dichiarato nella PR).
- La risposta HTTP 308 dal vivo (nessun frontend in esecuzione qui): verificata tramite `routes-manifest.json`, build e docs Next.js.
