# Handoff — feature/tool-card-resume-chat

## Stato
PR aperta verso main, non mergiata.

## Fatto
- Scheda strumento `/strumenti/[id]`: se l'utente ha una chat guidata in pausa di quello strumento, azione primaria «Riprendi la chat» (stesso link di «Da riprendere», `resumeHref`, ricarica pagina) + riga «In pausa dal …»; avvio («Analizza i risultati» / «Avvia il percorso») diventa secondario.
- Più chat in pausa: link «Altre chat in pausa: N» → `/profilo#personal-resume-title` (nessuna nuova lista).
- Fonte: `useResumeEntries()` (stesse chat congelate di Area personale › Da riprendere); filtro lato client `pausedChatsForTool` in `lib/catalog-status.ts` (esclude prove docente `practice_notebook_id`). Nessun nuovo endpoint, backend non toccato.
- Senza login la lettura fallisce → elenco vuoto → scheda invariata.
- i18n: `detail.resume.action`, `detail.resume.others` nelle 6 lingue; riuso `selector.badge.pausedOn`/`paused`.
- Doc: `docs-counselorbot/funzionalita-counselorbot.md`.

## Verifiche
- `npm test` frontend: 1015/1015 pass (nuovi: `tool-card-resume.test.ts`, 2 casi in `catalog-status.test.ts`).
- `npm run build` ok; `npm run i18n:check` ok; eslint sui file toccati: 0 errori (1 warning preesistente `STATIC_AVAILABLE_INSTRUMENTS` inutilizzata).
- `make guidance-check` ok. Nessun dev env/browser (build snella).

## Prossimi passi
- Merge da app; nessun passo sudo, nessuna migrazione. Rebuild frontend al deploy.

## Blocchi e rischi
- Il «passo» preciso non è mostrato: `FrozenSessionSummary` espone solo `current_phase` (codice tecnico), quindi si mostra la data dell'ultima attività. Il link porta comunque al punto esatto.
- Chat locale non congelata (`?resume=1`) non considerata: l'autosalvataggio la congela a fine turno.
