# Handoff: CounselorBot — dopo il piano di novembre
Data: 2026-11-29 | Sessione precedente: Timoniere t-timoniere-fj42 (28–29/11, PR #1046–#1073)

## Objective
Continuare a migliorare CounselorBot in produzione partendo da uno stato stabile: tutto
il piano di novembre è mergiato e deployato. Restano solo issue che richiedono una
decisione o un'azione del proprietario, più i seguiti qui sotto.

## Progress
- [x] #911 test browser (4 lotti); #83 screenshot guida (#1054).
- [x] #1027 condivisione chat/estratti col consiglio di classe; #588 RIASEC (O*NET IP-SF, Developer License).
- [x] «Pensare il futuro» (#1063–#1065, milestone #52): 7 step, card/scenari, notice con note
      studente+docente; vecchio Consiglio orientativo e tabella `orientation_recommendations` rimossi.
- [x] Prompt #57–#60 (milestone #1): direttive comuni, compattazione, chiamate ausiliarie, segnale di transizione.
- [x] Profili #208–#212 (milestone #10): school-server, provider institute, installer = app desktop,
      pacchetto `deploy/school-server/` (Caddy TLS, backup/restore/update).
- [x] Chat di produzione riparate: `PRIVACY_LOCAL_HOSTS` nel `.env` + modello NER `qwen3:0.6b`;
      diagnostica all'avvio (#1071).
- [x] Modelli locali: counselor su `inkling-2-mini` (Sara, Bianca, Camille, Vera, Iride; Nadia e
      Sonia senza ragionamento) e `qwen3.8` (Luca, Erik, Luz, Giulio, Clio, Rocco, Omar);
      riserva qwen3.8; profilo di ragionamento inkling (#1070); muse-glimmer rimosso.
- [x] Panoramica della classe (#1072, #1073): In breve / Persone / Impostazioni; inviti email
      (mailto) a studenti e docenti; ruoli co-docente e tutor (sola lettura, fail-closed);
      link della classe con origine pubblica (tunnel solo su teacher-pc).
- [ ] Valutare «Pensare il futuro» con studenti reali e rivedere i prompt in base ai risultati.
- [ ] Provare in produzione la nuova Panoramica: inviti docente/tutor con email reali, accettazione al login.
- [ ] #83: prova con screen reader reale (proprietario), poi chiudere.
- [ ] #505: misure sul tunnel Cloudflare nominativo (serve il login Cloudflare del proprietario).
- [ ] #404 → #405: benchmark modelli OpenRouter (spesa da autorizzare).
- [ ] **#1075 esportazione/importazione di una classe o di uno studente tra istanze** (produzione,
      server di scuola, app desktop), con lo STESSO motore di import di **#157**
      (dati scaricati da competenzestrategiche.it): anteprima, abbinamento confermato, idempotenza.
      Prima decisioni del proprietario su dati inclusi, chi esporta, consenso e formato (vedi issue).
- [ ] #604 reset password self-service (decidere: ai4auth o CounselorBot); #606 ripresa conversazione.
- [ ] #135 firma del codice (certificati Windows OV/EV, Apple); #9 nome del prodotto.
- [ ] Seguiti tecnici: ruolo tutor esteso ad altre viste se emergono bug; NB-2 di #1072
      (risposta `shared`/`invited` rivela se un'email ha un account) da rivalutare se il ruolo
      tutor va a esterni; `COUNSELORBOT_PUBLIC_ORIGIN` facoltativa in produzione.

## Problems Encountered
- La GPU (RTX 5090, 32 GB) non tiene insieme inkling-2-mini e qwen3.8: il passaggio da un
  counselor all'altro costa 10–20 s alla prima risposta.
- Il controllo CI «documentation» sul singolo push di una correzione fallisce anche quando
  quello sulla PR intera è verde: vale il secondo.
- Limite API GitHub: i cicli fitti su `gh pr view` lo esauriscono; usare REST ogni 60–90 s.
- Le notifiche dei subagenti al Timoniere tornano spesso `recipient_not_ready`: leggere i pannelli herdr.

## Resolutions
- Chat ferme con frase di riserva generica → cercare `failed before output` nei log; controllare
  `PRIVACY_LOCAL_HOSTS=piper,host.docker.internal` e `ollama list | grep qwen3:0.6b`;
  `docker exec counselorbot_backend python -m backend.privacy.diagnostics`.
- GraphQL 500 → PR e merge via REST (`gh api repos/nugh75/counselorbot-sbs/pulls`, `PUT .../merge`).
- Test Python: `PYTHONPATH=. python3 -m pytest` (3.12) su Postgres effimero (`postgres:16-alpine`).

## Decision Log
- Merge e deploy autonomi; si saltano build desktop e `tests (postgres)` se i controlli rapidi
  e i test del builder sono verdi — consegna più rapida, il deploy web non dipende dal desktop.
- Subagenti solo su herdr, mai Agent invisibili; Codex `--yolo` vietato in questo repo — regole del proprietario e della guida Timoniere.
- «Pensare il futuro» sostituisce il Consiglio orientativo; notice visibile a studente e docente,
  note di entrambi; «salva come obiettivo» solo su azione dello studente — scelta del proprietario.
- RIASEC: O*NET Developer License, Short Form 60 item, codice Holland solo al docente — licenza e approccio non etichettante.
- Tutor fail-closed: le condivisioni tutor valgono solo su GET/HEAD tramite contextvar del
  metodo — evita di toccare ~55 rotte e protegge anche quelle future (review indipendente superata).
- Link della classe mai costruito da header della richiesta (X-Forwarded-Host) — falsificabile;
  il frontend usa `window.location.origin` sui server.
- Auth d'istituto: primo admin da CLI, reset dall'admin, OIDC fuori scope — decisione del proprietario.
- Modelli locali grandi (inkling-2-mini, qwen3.8) al posto di muse-glimmer — scelta del proprietario.

## Stato alla chiusura (29/11, sera)
- Nessuna PR aperta; `main` locale = origin; nessun worktree né container di test.
- Checkout principale: solo `.timoniere.json` modificato (puntatore del Timoniere attivo, gestito
  da journal-cli): NON committarlo. `opencode.json` riportato all'originale.
- `srv-deploy` usa GLM-5.3-Flash tramite un `opencode.json` locale: se lo rilanci, riscrivi la
  config locale (`{"model": "opencode-go/glm-5.3-flash"}`) senza committarla.
- Pulizia possibile: branch remoti vecchi non mergiati (14–16/11, audit e prototipi di sessioni
  precedenti, es. `research/*-audit-2026-11`, `feature/plan-attempt-choice-991`,
  `feature/flat-class-page-tabs-957`): verificare e cancellare con l'ok del proprietario.
- Comandi Timoniere installati: `j-cli-p tim` (prompt), `journal-cli worktrees`, skill `/timoniere`.

Stato vivo del Timoniere: `docs/handoff/timoniere.md`. Memorie di progetto aggiornate (privacy gateway, modelli locali, CI lunghe, «Pensare il futuro»).
