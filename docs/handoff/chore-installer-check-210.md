# Handoff — verifica installer Mac/PC (#210)
Agente: s20-installer-210 · Branch: chore/installer-check-210 · Issue: #210
Aggiornato: 2026-11-29

## Stato
Lavoro completo, pronto per PR. Nessun buco grande nei criteri di #210.

## Fatto
- Confrontata l'app desktop Tauri (`teacher-pc`) con i criteri di #210.
- Matrice criterio → copertura in `docs/operations/desktop-installer-210.md`
  (config locale/segreti, portachiavi, avvio, health, Mac/Windows, smoke,
  `.env.example`).
- Collegata da `installation-profiles.md`; nota in `.env.example`.
- Nessuna modifica a codice: nessun buco piccolo oltre la documentazione.

## Verifiche
- `node --test desktop/teacher/sidecar/server-wrapper.test.js desktop/teacher/src/*.test.js`: 18/18.
- `python3 scripts/check-platform-guidance.py --base origin/main`: atteso verde.

## Follow-up (fuori da #210)
- Pubblicare installer in Release + `latest.json` firmato.
- Firma/notarizzazione macOS e Authenticode Windows (#135).
- Bundle distribuiti su PostgreSQL/layout 2 (ADR-0004).
- Validazione su dispositivo reale con tunnel attivo (F1-17).

## Blocchi e rischi
- Nessun build Tauri, deploy, sudo o segreto usato.
- Non committare `opencode.json` (modificato in worktree, escluso dallo stage).
