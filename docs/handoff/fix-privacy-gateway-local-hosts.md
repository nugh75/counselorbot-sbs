# Fix privacy gateway: local hosts e diagnostica NER

Task `b17f80d7-3556-4cd8-a939-f675af6dc317` (nugh75/counselorbot-sbs).
Worktree `s21-privacy-hosts`, branch `fix/privacy-gateway-local-hosts` da `origin/main`.

## Causa verificata
- `PRIVACY_LOCAL_HOSTS` assente: Ollama su `host.docker.internal` non fidato,
  detector NER rifiutato (`policy.is_trusted_local`, `gateway._legacy`).
- Modello NER `qwen3:0.6b` non installato: 404 Ollama e blocco dei provider
  esterni (`external_pii_fallback=block`). Guasto silenzioso («failed before output»).
- Produzione già corretta a mano (`.env` + `ollama pull`); nessun accesso qui.

## Fatto
- Nuovo `backend/privacy/diagnostics.py`: check una volta (host fidato +
  `GET /api/tags` con timeout breve, mockabile), un ERROR con il fix, stato
  globale in sola lettura, CLI `python -m backend.privacy.diagnostics`.
- `backend/main.py`: task non bloccante all'avvio. `GET
  /api/admin/config/env-status` espone `privacy_gateway` (nessun segreto).
- Policy invariata: host non fidato o modello assente continuano a bloccare.
- `deploy/school-server/`: `extra_hosts` host-gateway + default
  `PRIVACY_LOCAL_HOSTS=host.docker.internal`, warning dopo l'health check;
  docs con `ollama pull` e verifica diagnostica.
- Aggiornati `.env.example` e `docs-counselorbot/funzionalita-counselorbot.md`.

## Verifiche
- `PYTHONPATH=. pytest` su `test_privacy_diagnostics.py` + `test_privacy*` +
  embedding/external/forum privacy: 607 passed, 5 skipped (Postgres effimero
  `s21-pg` su 127.0.0.1:18660, rimosso a fine sessione).
- `deploy/school-server/test.sh`: OK. `check-platform-guidance.py --base
  origin/main`: OK. `bash -n install.sh`: OK.

## Prossimi passi
- Commit `fix:` backend, `fix:` school package, `test:` diagnostica,
  `docs:` guida/handoff; push del branch; PR non in bozza (no merge).
- Segnali journal notify + auto-chiusura task a PR aperta.
