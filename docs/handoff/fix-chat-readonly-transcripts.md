# Handoff — fix/chat-readonly-transcripts (s6-chat-readonly)

## Stato
Completato: gruppi 5-7 dell'audit chat allineati alle primitive `ChatShell`/`ChatBubble` (audit `docs/audit/chat-ui-coherence.md`, derive Y/Z/AA/AC/AD).

## Fatto
- `admin/LogViewer.tsx`: `LogMarkdown` eliminato, unico renderer `ChatMarkdown` (dettagli e conversazione di sessione, come in chat); velo overlay `bg-slate-900/40` → token `bg-backdrop` (esistente, `globals.css` `--backdrop`).
- `administration/PlanActivityReview.tsx`: trascritto read-only su `ChatRow`+`ChatBubble` (studente a destra, testo semplice), risposte in `ChatMarkdown`, `role="log"` con `aria-label`.
- `teacher/PracticeChats.tsx`: trascritto su `ChatRow`+`ChatBubble` (etichette ruolo dentro la bolla, come in LogViewer), risposte counselor in `ChatMarkdown` (studente testo semplice), `role="log"` con `aria-label` = nome strumento.
- `tavolo/TavoloCompose.tsx`: `textarea` → `ChatComposerInput` con `aria-label` invariato, `minRows={3}`.
- Guardia unitaria `frontend/src/lib/chat-readonly-transcripts.test.ts` (5 test statici sulle derive).
- `docs-counselorbot/funzionalita-counselorbot.md`: aggiornate le descrizioni delle quattro superfici.

## Decisione Tavolo — Invio
Invio resta **a capo**: è un form di generazione con prompt fino a 1200 caratteri e potenzialmente multilinea; un Invio che invia causerebbe invii accidentali. `ChatComposerInput` ha l'handler Invio=invia integrato (qui spento con `onKeyDown={() => undefined}` in TavoloCompose); l'invio è dal pulsante dedicato «Genera schema». Se si vuole Invio=invia basta rimuovere l'override `onKeyDown` e avvolgere campo+`Button` in un `<form>` con `onSubmit`.

## Verifiche
- `cd frontend && npm test` — 971 test pass (inclusi i 5 nuovi).
- `cd frontend && npm run build` — OK.
- `make guidance-check` — OK.

## Prossimi passi
- PR aperta verso `main`; NON mergiare (revisione utente da app).
- Le derive B/C (doppio box, feedback) toccano chat guidata/libera: di altri gruppi, non qui.

## Blocchi e rischi
- I test browser `.mjs` (log-viewer, teacher-practice-notebooks, tavolo) NON eseguiti: compito vieta browser/dev env; le fixture non controllavano il markdown né i colori del velo, i selettori `data-practice-transcript` restano validi.
- Nota: `npm ci` eseguito all'inizio (node_modules assente nel worktree prima della preparazione del coordinatore); ambiente poi quello del worktree.
