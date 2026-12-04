# Handoff — fix/filo-chat-standard (s8-filo-chat-opus)

## Stato
Completo: Gruppo 2 dell'audit chat (`docs/audit/chat-ui-coherence.md` §2) applicato alla chat di `/filo`. PR verso main aperta, non mergiata.

## Fatto
- Ripreso il lavoro non committato di un agente precedente (DeepSeek): tenuto l'impianto (prepare_turn/parse_analysis, endpoint SSE, response_id, UI), corretti:
  - `router = APIRouter()` duplicato in `backend/routes/orientation.py`;
  - stream senza filtro del ragionamento inline: ora passa da `ThinkStreamSplitter` come site-chat;
  - voce: `onPartial` di `AudioInput` arrivava perso, ora legge la risposta mentre arriva;
  - stop prima del primo token lasciava una bolla vuota con le azioni;
  - titolo interno `h2` (sotto l'`h1` di pagina), non `h3`;
  - tolti `sendOrientationMessage` (non più usato) e il campo `feedback` mai letto.
- Backend: `POST /api/orientation/sessions/{id}/message/stream` (eventi `display` + `done` con `response_id`); analisi/raccomandazioni dallo stesso `parse_analysis` della rotta non-streaming, che resta (nessun altro chiamante: grep, Telegram non la usa) e ora salva anche `response_id`.
- Frontend: intestazione con solo il nome dinamico, `aria-labelledby`, composer `bg-surface` + `chat.send`/`chat.stop`, autoscroll `isNearBottom`, 👍/👎 → `/api/strategy-feedback` (`ORIENTATION`), `useChatContinuation` + `ChatContinuation`.
- Docs: voce in `docs-counselorbot/funzionalita-counselorbot.md`.

## Verifiche
- pytest (Postgres di test, schema isolato su counselorbot_test): test_orientation + 6 suite che toccano l'orientamento, 173 passati.
- `npm test`: 991 passati; `npm run build` ok; eslint sui file toccati pulito; `make guidance-check` ok.
- Non eseguiti per compito: dev env, browser, Docker.

## Prossimi passi
- Merge della PR da parte dell'utente; rebuild/deploy normale.

## Blocchi e rischi
- Un turno fermato con «Ferma» resta solo a schermo: il server non lo salva, quindi sparisce dal trascritto al turno successivo (che ricarica la sessione). Scelta deliberata, il server resta l'autorità sulla sessione.
- La ripresa automatica (`partial_response`) ripete il turno da capo invece di continuarlo: il testo visibile viene sostituito, non duplicato.
- La rotta streaming riusa la sessione DB della richiesta dopo lo stream (FastAPI tiene aperte le dipendenze con yield fino a fine risposta).
