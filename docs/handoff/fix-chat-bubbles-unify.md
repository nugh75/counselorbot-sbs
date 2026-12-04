# Handoff — fix/chat-bubbles-unify (gruppo 1 audit chat)

## Stato
Completo: bolle unificate, doppio box tolto, chat libera allineata alla guidata.
PR non in bozza da aprire/verificare al termine.

## Fatto
- `ui/ChatBubble.tsx`: padding responsive unico nella base
  (`px-3 py-2 sm:px-3 sm:py-2 lg:px-5 lg:py-3.5`); rimossi gli override in
  guided e free, così guidata/libera/Bussola/Assistente hanno la stessa misura.
- Guided e free: tolto il secondo riquadro attorno a `ChatMarkdown`; resta il
  bordo della sola bolla (attributi `data-voice-source` conservati).
- Free: trascritto con `aria-labelledby="guided-chat-title"` come la guidata;
  stato vuoto con `Callout` e link alla guida (`free.intro.*`, 6 lingue);
  👍/👎 sotto le risposte valutabili, salvati con `/api/strategy-feedback`
  riusando il `response_id` già presente nello stream.
- `docs/design.md` §4: registrate le decisioni (un bordo, padding unico,
  👍/👎 ovunque, header interno = nome strumento, trascritti read-only con
  ChatRow/ChatBubble/ChatMarkdown).
- `docs-counselorbot/funzionalita-counselorbot.md`: descritta la modifica visibile.

## Verifiche
- `cd frontend && npm test`: 972 pass (incluso `src/lib/chat-bubbles.test.ts`).
- `cd frontend && npm run lint`: 0 errori (solo warning preesistenti).
- `cd frontend && npm run build`: riuscita.
- `make guidance-check`: documentazione allineata.
- Backend non toccato: nessun test backend eseguito.

## Prossimi passi
- Aprire la PR non in bozza e aggiungerla al project board.
- Gli altri gruppi dell'audit: feedback in Bussola/Assistente, header interno
  con nome strumento, trascritti read-only.

## Blocchi e rischi
- Nessun blocco. Il worktree ha `node_modules` installato con `npm ci`.
