# Handoff Timoniere — counselorbot-sbs

## Stato
Timoniere: t-timoniere-fj42 (claude opus, pane w3R:p1, workspace w3R).
Agente di servizio attivo: srv-deploy (opencode-go/glm-5.3-flash, tab "S: srv-deploy").
Nessun costruttore al lavoro. Autorizzazioni del proprietario: merge e deploy
autonomi; si possono saltare le CI lunghe (vedi HANDOFF.md).

## Fatto (28–29/11)
- PR #1046–#1068 mergiate e deployate (dettaglio in HANDOFF.md).
- Milestone chiuse: #1 (prompt), #10 (profili), #52 («Pensare il futuro»), #42 (UI, #911).
- Costruttori: opencode-go/deepseek-v4.1-flash (T1/T2), revisione indipendente con
  glm-5.3 su #209. Codex con --yolo NON ammesso in questo repo.

## Verifiche
- Ogni deploy: /health 200, pagine chiave 200, controlli DB in sola lettura.
- Diff dei fix in src/ letti prima di ogni merge; PR messe in bozza durante le correzioni
  (il pilota automatico è attivo).

## Prossimi passi
1. Attendere decisioni: #83 (screen reader), #505 (login Cloudflare), #404/#405 (spesa),
   #606/#604/#157 (backlog), #135 (certificati), #9 (nome).
2. Valutazione educativa di «Pensare il futuro» con studenti reali.

## Blocchi e rischi
- opencode.json del checkout principale modificato in locale per srv-deploy: non committarlo.
- Limite API GitHub: usare attese REST ogni 60–90 s, mai cicli fitti su gh pr view.
- Notifiche verso il Timoniere spesso recipient_not_ready: leggere i pannelli herdr.
