# Handoff Timoniere — counselorbot-sbs

## Stato
Timoniere: t-timoniere-fj42 (claude opus, pane w3R:p1, workspace w3R). Sessione chiusa il 2026-11-29.
Agente di servizio: srv-deploy (opencode-go/glm-5.3-flash, tab "S: srv-deploy"), inattivo.
Nessun costruttore al lavoro; nessun worktree aperto oltre al checkout principale.

## Fatto (28–29/11)
- PR #1046–#1073 mergiate e deployate (riepilogo in HANDOFF.md).
- Fix di produzione: `.env` + `PRIVACY_LOCAL_HOSTS`; `ollama pull qwen3:0.6b`; counselor su inkling/qwen3.8.

## Verifiche
- Ogni deploy: /health 200, pagine chiave 200, controlli DB in sola lettura.
- Review indipendenti (glm-5.3) su #1060 e #1072: superate, finding non bloccanti corretti o documentati.

## Prossimi passi
Vedi HANDOFF.md, sezione Progress (voci non spuntate).

## Blocchi e rischi
- opencode.json del checkout principale modificato in locale per srv-deploy: non committarlo.
- Backup locali nello scratchpad della sessione: .env, preset modelli, Iride (temporanei).
