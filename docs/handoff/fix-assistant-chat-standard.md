# Handoff: allineamento chat Assistente allo standard condiviso

Stato: PR aperta, in attesa di merge
Branch: fix/assistant-chat-standard

## Fatto
- Intestazione interna all'area di conversazione con il solo nome «Assistente»,
  stile header di `ChatWorkspace`; toggle sidebar spostato nell'header e trascritto
  collegato con `aria-labelledby`.
- Composer su fondale standard (`border-t`, `bg-surface`); rimossa la classe orfana
  `assistente-composer`; sticky mobile conservato. 👍/👎 invariati.
- Autoscroll condizionato con `isNearBottom`: segue solo chi è già in fondo.
- Etichette condivise `chat.thinking` e `chat.suggestions` nelle 6 lingue, al posto
  di `guided.thinking` e `orientation.suggested.label`.
- Aggiornati `flat-isolated-pages.test.ts` e i selettori Playwright; aggiornata
  `docs-counselorbot/funzionalita-counselorbot.md`.

## Verifiche
- `npm run i18n:check`, `npm run lint` (0 errori), `npm test` (968 pass),
  `npm run build`, `make guidance-check`.

## Prossimi passi
- Merge della PR da app (utente). Se richiesto, verifica visiva live.

## Blocchi e rischi
- Nessun blocco. Test Playwright non eseguiti: richiedono dev env, escluso dal
  compito.
