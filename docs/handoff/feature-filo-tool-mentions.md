# Handoff — feature/filo-tool-mentions

## Stato
Implementato, test verdi, PR aperta verso main (non mergiata).

## Fatto
- `frontend/src/lib/tool-mentions.ts`: plugin remark che trova id tecnici e nomi
  visibili (confini di parola Unicode, il più lungo prima) e li sostituisce con il
  nome visibile; con `href` diventa `<span data-tool-mention>`; `replaceToolMentions`
  per voce/annuncio/diagrammi. Salta codice e link esistenti.
- `ChatMarkdown`: opzione `toolMentions` + `onToolOpen`, spenta di default (le altre
  chat restano identiche); con l'opzione il `span` marcato diventa pillola-link.
- `/filo`: mappa id/nome → {label, href}; link solo se abilitato
  (`isStartableQuestionnaireId` con catalogo e accessi, `pqbl` via `isToolAllowed`);
  href come le schede nella bolla (ripresa se in pausa), clic → `leaveFor`.
  `ListenButton`, diagramma e annuncio live leggono i nomi visibili.
- Eccezione documentata in `ui-primitives-tokens.test.ts` e `docs/design.md`:
  la pillola è l'unica ammessa nelle primitive chat (decisione utente).

## Verifiche
- `node --test` su `tool-mentions.test.ts` (6 test, 6 lingue) e suite `npm test`.
- `npm run build`, `make guidance-check`.

## Prossimi passi
- Merge dall'app.

## Blocchi e rischi
- Confronto esatto, maiuscole comprese: un nome che è parola comune («Idea»)
  diventa pillola se scritto così (es. a inizio frase).
- Nessuna illustrazione nella pillola (opzionale nel brief).
