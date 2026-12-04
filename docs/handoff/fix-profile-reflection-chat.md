# Handoff — fix/profile-reflection-chat

## Stato
Completo. PR #1120 aperta (non in bozza) verso `main`, in attesa di merge.

## Fatto
- `frontend/src/components/profile/ProfileChangeReflection.tsx` porta la micro-chat
  sulle primitive condivise: `ChatTranscript` (role=log + aria-live +
  aria-labelledby all'intestazione interna), `ChatRow`/`ChatBubble`,
  `ChatPendingIndicator`, `ChatMarkdown`, `ChatComposerInput`/`ChatSendButton`.
- Autoscroll condizionato con `isNearBottom`; errori come `Callout` danger
  (`role=alert`); 👍/👎 sotto le risposte via `/api/strategy-feedback`.
- Aggiunto `frontend/src/lib/profile-reflection-chat.test.ts`.
- Aggiornata `docs-counselorbot/funzionalita-counselorbot.md`.

## Verifiche
- `npm test`: 971 pass.
- `npm run build`: ok.
- `npm run i18n:check`: 4025 chiavi, 6 lingue.
- `npm run lint`: 0 errori (warning preesistenti).
- `make guidance-check`: allineato.

## Prossimi passi
- Merge della PR #1120 dall'app GitHub (merge commit).
- Dopo il merge: verificare la resa visiva della micro-chat su desktop e mobile.

## Blocchi e rischi
Nessun blocco. Non toccati i file di `/bussola` (rinomina `/filo` in corso).
