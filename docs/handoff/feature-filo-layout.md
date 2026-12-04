# Handoff — feature/filo-layout

## Stato
Pronto per review: PR aperta verso main (non in bozza). Solo frontend, nessun cambio backend.

## Fatto
- `/filo`: titolo dinamico + riga di saluto, chat in alto a tutta larghezza, poi «Da riprendere» (solo `started`) e «Da dove partire».
- Proposte della conversazione dentro la bolla dell'ultima risposta (`ToolPicks`: link compatti `bg-brand-soft`, illustrazione 40px, nome, motivo su una riga, «Inizia»/«Riprendi»). Tolte le schede numerate esterne e il link «Vai agli strumenti proposti».
- «Da riprendere» = `EntrySection` + `EntryLink` + `ToolIllustration` 64px come nell'Area personale; tipo voce → illustrazione in `resumeIllustration`; scadenze vere (`isResumeDeadline`) in `text-move`.
- «Da dove partire»: `startTools()` (QSA, altrimenti primo questionario del gruppo iniziale, come `_starting_tool` del backend; poi catalogo abilitato; esclusi strumenti con compilazioni o chat in pausa; max 4). Motivo = reason della conversazione se c'è, altrimenti frase fissa. Nessuna chiamata al modello.
- i18n 6 lingue: chiavi nuove `orientation.greeting.*`, `orientation.start.*`, `orientation.pick.*`, `orientation.picks.label`, `orientation.resume.subtitle`; rimosse le chiavi rimaste orfane.
- Documentazione utente aggiornata; prototipo approvato in `docs/prototypes/filo-layout.html`.

## Verifiche
- `npm test` 995/995, `npm run test:ci` 1046/1046, `npm run build` ok, eslint sui file toccati ok, `make guidance-check` ok.
- Nessun browser/screenshot (build snelle).

## Scelte dove prototipo e convenzioni divergono (vincono le convenzioni)
- Intestazione interna: solo il nome dello strumento (il prototipo aveva «· risponde CounselorBot»).
- Data/scadenza delle voci «Da riprendere»: nella riga di stato di `EntryLink` sotto la descrizione, come nell'Area personale, non in colonna a destra.
- Saluto senza nome dello studente (il prototipo diceva «Ciao Giulia»): niente dati personali in pagina.

## Prossimi passi / rischi
- Le proposte sono per sessione sul server (max 3, ultime in testa), non per messaggio: stanno sempre nella bolla dell'ultima risposta. Per legarle alla risposta che le ha proposte servirebbe salvarle nel messaggio (backend `_turn_messages`).
- Primo accesso con cancello obbligatorio: resta il bivio «Apri la conversazione / Esplora» prima della chat; il benvenuto del server propone 1 strumento (`opening.recommendations[:1]`), non 2.
- «Da dove partire» fa una chiamata in più (`/api/user/questionnaire-results`) per sapere cosa è già stato provato.
