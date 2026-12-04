# Audit grafico di coerenza delle chat (s2-audit-chat)

Branch `docs/audit-chat-ui` su `origin/main` (5f119d7a, 2026-12-04). Audit read-only: nessun run, nessuno screenshot; tutte le prove sono `file:riga` sul codice. Compito successivo: #935 (primitives unificate in `ChatShell.tsx`/`ChatBubble.tsx`, `docs/design.md` §4).

## 1. Matrice superficie × dimensione

Legenda: ✅ conforme allo standard (chat guidata) · ⚠️ deriva (con prova) · ❌ assente (con prova). Le prove valgono al commit indicato.

| Superficie | Cornice/altezza | Intestazione | Bolle | Attesa | Composer | Azioni msg | Markdown | Vuoto | Errori | Scroll | Suggerim. | Token/dark | A11y | i18n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Chat guidata `qsa/GuidedChatInterface.tsx` | ✅ | ✅ | ⚠️ A | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Chat libera `qsa/FreeChatInterface.tsx` | ✅ | ✅ | ⚠️ A, B | ✅ | ✅ | ⚠️ C | ✅ | ⚠️ B | ✅ | ✅ | — (per design) | ✅ | ⚠️ D | ✅ |
| Bussola `app/bussola/page.tsx` | ⚠️ E | ⚠️ F | ⚠️ A | ✅ | ⚠️ G | ⚠️ C | ✅ | n/a | ✅ | ⚠️ H | ✅ | ✅ | ⚠️ I | ⚠️ J |
| Assistente `app/assistente/page.tsx` | ⚠️ K | ⚠️ F | ⚠️ A | ✅ | ⚠️ L | ✅ | ✅ | ⚠️ B | ✅ | ⚠️ H | ✅ | ✅ | ⚠️ M | ⚠️ J |
| Sandbox admin `admin/AdminChatSandbox.tsx` | ✅ (incapsula la chat guidata via `ChatViewport`) | ✅ (propria toolbar) | = guidata | = guidata | = guidata | = guidata | = guidata | = guidata | = guidata | = guidata | = guidata | ✅ | ✅ | ✅ |
| Riflessione profilo `profile/ProfileChangeReflection.tsx` | ⚠️ N | ❌ O | ❌ P | ⚠️ Q | ❌ R | ❌ S | ❌ T | n/a | ⚠️ U | ❌ V | ❌ S | ✅ | ❌ W | ✅ |
| Log admin `admin/LogViewer.tsx` | ⚠️ X | ✅ (dialog) | ✅ | n/a | n/a | n/a | ⚠️ Y | ✅ | ✅ | n/a | n/a | ⚠️ Z | ✅ | ✅ |
| Rassegna attività `administration/PlanActivityReview.tsx` | n/a (trascritto read-only) | ✅ | ⚠️ AA | n/a | n/a | n/a | ✅ | n/a | ✅ | n/a | n/a | ✅ | ⚠️ AB | ✅ |
| Chat pratica docente `teacher/PracticeChats.tsx` | n/a (trascritto read-only) | ✅ | ❌ AC | n/a | n/a | n/a | ❌ AC | n/a | ✅ | n/a | n/a | ✅ | ✅ | ✅ |
| Tavolo `tavolo/TavoloCompose.tsx` | n/a (form, non chat) | ✅ | n/a | n/a | ⚠️ AD | n/a | n/a | n/a | ✅ | n/a | ⚠️ AE | ✅ | ✅ | ✅ |

`components/visual/VisualTools.tsx` non è una chat: è il pannello strumenti accanto alla chat Idea, con solo un gesto «discuti» che rimanda il testo alla chat (VisualTools.tsx:653). Nessuna incoerenza da correggere. Il forum è stato escluso come da compito (ForumView è una lista di discussioni, non una conversazione).

### Prove delle derivate

- **A — padding bolla responsive solo in guided/free.** `ChatBubble` ha base `px-4 py-3 sm:px-5 sm:py-3.5` (`ui/ChatBubble.tsx:13`), ma guided e free la ridimensionano a `px-3 py-2 sm:px-3 sm:py-2 lg:px-5 lg:py-3.5` (`qsa/GuidedChatInterface.tsx:1998`, `qsa/FreeChatInterface.tsx:355`); Bussola e Assistente usano la base (`app/bussola/page.tsx:317`, `app/assistente/page.tsx:571`). Stessa bolla, tre taglie.
- **B — cornice doppia attorno al Markdown in guided/free.** Dentro la bolla assistente (già `bg-surface border border-line rounded-card`, `ui/ChatBubble.tsx:17`) guided e free incapsulano il Markdown in un secondo box `bg-surface lg:rounded-card lg:border lg:border-line` (`GuidedChatInterface.tsx:2023-2030`, `FreeChatInterface.tsx:358-361`); a schermo largo la risposta ha due bordi annidati. Bussola/Assistente non lo fanno.
- **C — azioni sotto il messaggio: feedback 👍👎 solo in guided e assistente.** Guided: diagramma+ascolto+feedback (`GuidedChatInterface.tsx:2052-2064`). Free: solo diagramma+ascolto (`FreeChatInterface.tsx:379-384`). Bussola: solo diagramma+ascolto (`bussola/page.tsx:335-340`). Assistente: diagramma+ascolto+feedback (`assistente/page.tsx:609-623`). Probabilmente intenzionale dove non c'è un `response_id`, ma da confermare (§4).
- **D — trascritto free con `aria-label` invece di `aria-labelledby`.** Guidata punta al titolo dell'intestazione (`GuidedChatInterface.tsx:1945`, id fissato in `qsa/ChatWorkspace.tsx:138`); free usa `aria-label={t('guided.mode.sandbox')}` (`FreeChatInterface.tsx:349`). Equivalenti ma non allineati.
- **E — cornice Bussola: Card in `page-wide` con `max-h-chat`, non il guscio `ChatWorkspace`.** `page-wide` (`bussola/page.tsx:274`), `Card` con `overflow-hidden p-0` (:309), trascritto `max-h-chat` (:313). Nessuna sidebar, nessuna barra di avanzamento dedicata. È la deriva strutturale più visibile delle quattro.
- **F — intestazione senza identità del bot.** Guided/free: header interno con «CounselorBot AI» + sottotitolo (`ChatWorkspace.tsx:138`). Bussola: la chat non ha intestazione interna, resta il `PageHeader` di pagina con icona bussola (`bussola/page.tsx:275-282`). Assistente: `PageHeader` con toggle sidebar e niente identità bot dentro l'area conversazione (`assistente/page.tsx:545-558`).
- **G — composer Bussola su `bg-surface-sunken`.** Form `border-t border-line bg-surface-sunken p-4` (`bussola/page.tsx:365`) contro `bg-surface` in guided/free (`GuidedChatInterface.tsx:2121`, `FreeChatInterface.tsx:393`) e card dedicata in assistente (`assistente/page.tsx:638-639`).
- **H — scroll forzato senza controllo «se sei in fondo».** Guided/free tengono `stickToBottom` via `isNearBottom` (`GuidedChatInterface.tsx:1944`, `FreeChatInterface.tsx:348`, `lib/chat-scroll.ts`). Bussola fa `scrollIntoView smooth` a ogni turno senza verificare la posizione (`bussola/page.tsx:191-193`); Assistente fa `scrollTo` incondizionato a ogni token (`assistente/page.tsx:268-272,295`). Chi risale a rilegge si vede riportato in fondo.
- **I — nessun pulsante «ferma» e attesa senza streaming.** Bussola invia un POST unico e attende la riga intera (`lib/orientation-api.ts:61-67`); `ChatSendButton` senza `onStop` (`bussola/page.tsx:392`), niente `ChatContinuation` né `response_length`. Le altre tre superfici streamano e hanno stop/riprendi.
- **J — etichette riciclate tra superfici.** Bussola invia con `t('orientation.input.send')` (`bussola/page.tsx:392`) dove le altre usano `t('chat.send')`; Assistente mostra i suggerimenti con l'etichetta della Bussola `t('orientation.suggested.label')` (`assistente/page.tsx:640`).
- **K — Assistente: layout tutto-altezza custom, non `ChatWorkspace`.** Wrapper `lg:h-[calc(var(--chat-h)+1.5rem)] lg:-mb-12` (`assistente/page.tsx:439`), colonna `min-h-chat … lg:overflow-hidden` (:541). Nessuna sidebar ridimensionabile né barra di avanzamento: coerente per funzione, ma la cornice è un guscio parallelo.
- **L — classe `assistente-composer` senza definizione CSS.** Usata a `assistente/page.tsx:639` ma assente da ogni `.css` del frontend (grep su `src/**.css`: nessun match): il composer assistente non ha lo stile dedicato che il nome promette. Il sticky mobile è ottenuto con utility inline `max-lg:sticky max-lg:bottom-0…` (:638).
- **M — Assistente senza selettore reasoning.** `ChatResponseSettings` con solo formato+lunghezza (`assistente/page.tsx:651-653`) e Bussola con solo formato (`bussola/page.tsx:377`), mentre guided/free offrono anche reasoning (`GuidedChatInterface.tsx:1812-1815`, `FreeChatInterface.tsx:291-294`). Probabile scelta di backend; da confermare, non da «correggere» a occhi chiusi.
- **N — Riflessione profilo: chat dentro una Card piatta, altezza libera.** `Card variant="flat"` (`ProfileChangeReflection.tsx:303`), trascritto `max-h-80 overflow-y-auto … bg-surface-sunken p-4` (:377): la micro-chat vive incastonata nel modulo, senza guscio.
- **O — nessuna intestazione con identità.** Solo il testo `t('profileChanges.assistantTitle')` senza avatar/ruolo (:374-376).
- **P — bolle hardcoded.** `rounded-card px-4 py-2 text-sm ${…'bg-brand text-ink-on-brand' : 'bg-surface border border-line text-ink'}` (:380): forma fedele ma scritta a mano, senza `ChatBubble` e senza l'angolo `rounded-tr-sm`/`rounded-tl-sm`.
- **Q — attesa con `TypingDots` nudo.** `{!message.content && …<TypingDots />}` (:382) invece di `ChatPendingIndicator`/`ChatPending` con etichetta.
- **R — composer custom.** `textarea rows=2` con `resize-none` (:395-401): niente `ChatComposerInput` (auto-grow, Invio=invia), niente opzioni/audio.
- **S — niente azioni né suggerimenti.** Nessun `ChatMessageActions`, nessun `ChatSuggestions` (fine file :394-409).
- **T — Markdown con `prose` globale.** `prose prose-sm max-w-none prose-p:my-1` + `ReactMarkdown` (:384-385): tabelle/codice/link diversi dalle altre chat (`ui/ChatMarkdown.tsx` è fatto proprio perché «il `.prose` globale lo usavano solo due chat su tre», ChatMarkdown.tsx:13).
- **U — errore come testo nel messaggio.** `"${t('profileChanges.errorPrefix')}: ${message}"` (:241) senza ruolo `alert` né Callout.
- **V — nessuno scroll gestito.** Nessun ref di trascritto né autoscroll: con più turni il nuovo messaggio sta fuori vista.
- **W — niente `role="log"`/`aria-live`, textarea senza nome.** Trascritto è un `div` qualsiasi (:377-391); la textarea non ha né `aria-label` né label associata (:395-401).
- **X — LogViewer: dialog a tutto schermo dedicata.** Overlay `fixed inset-0 z-[100]` (:1287-1299): forma a parte ma ragionevole per un visualizzatore; il trascritto in sé usa `ChatBubble` (:1329,1336) e quindi è conforme.
- **Y — Markdown con `prose` globale.** `LogMarkdown` è un secondo renderer `ReactMarkdown`+`prose` con componenti tavola propri (`LogViewer.tsx:236-251`): le stesse risposte si vedono diverse in admin rispetto alla chat.
- **Z — colore hardcoded nel velo.** `bg-slate-900/40` (:1290), l'unico fuori dal sistema di token tra le superfici auditate (grep palette Tailwind: solo questo hit).
- **AA — trascritto con pseudo-bolle.** `min-w-0 rounded-card p-4 ${role==='student' ? 'ml-4 bg-brand-soft' : 'border border-line bg-surface'}` (`PlanActivityReview.tsx:31-34`): linguaggio proprio, senza `ChatRow`/`ChatBubble` e senza allineamento destro dell'utente.
- **AB — nessun `role="log"`** sul contenitore dei messaggi (:31-34): accettabile per un read-only, da documentare come variante.
- **AC — trascritto in testo puro.** Etichetta ruolo + `whitespace-pre-line`, nessuna bolla, nessun Markdown (`PracticeChats.tsx:103-108`): le risposte col Markdown restano piatte (grassetto/tabelle come testo grezzo).
- **AD — Tavolo: `textarea` propria** con `rows=3`, `aria-label` corretto ma niente Invio-per-inviare né auto-grow (`TavoloCompose.tsx:70-77`). È un form di generazione, non una chat: la deriva è tollerabile, ma vale la stessa domanda «perché non `ChatComposerInput`?».
- **AE — esempi come lista di bottoni pieni** (:79-89): non sono suggerimenti di chat; nessuna azione.

## 2. Lo standard di riferimento (chat guidata) — schizzo ASCII

Struttura da `ChatWorkspace.tsx` + `GuidedChatInterface.tsx`. Da validare qui prima di toccare codice.

```
desktop (≥lg)                                              mobile
┌──────────────┬─┬──────────────────────────────────────┐  ┌────────────────────────────┐
│ PANNELLO (sidebar ▸ ridimensionabile, Richiesta/Ottieni/Buste) ││ ← │ CounselorBot AI     │
│              │▎│ ┌──────────────────────────────────┐ │  │    fase corrente           │
│ Percorso     │ │ │ header: ← │ CounselorBot AI      │ │  ├────────────────────────────┤
│  ● fase 1    │ │ │           fase corrente          │ │  │ trascritto (role="log")    │
│  ○ fase 2    │ │ └──────────────────────────────────┘ │  │  ┌────────────────────┐    │
│              │ │ trascritto (role="log", aria-labelledby, │  │ │ bolla assistente  │    │
│ Punteggi     │ │   autoscroll solo se sei in fondo)   │  │  └────────────────────┘    │
│ Consigli     │ │  ┌──────────────────────────┐        │  │  [diagramma][ascolto][👍][👎]│
│              │ │  │ bolla assistente         │        │  │      ┌────────────────┐   │
│              │ │  └──────────────────────────┘        │  │      │ bolla utente   │   │
│              │ │  [diagramma][ascolto][👍][👎]         │  │      └────────────────┘   │
│              │ │       ┌────────────────────────┐     │  │ ●●● sto pensando          │
│              │ │       │ bolla utente (brand)   │     │  ├────────────────────────────┤
│              │ │       └────────────────────────┘     │  │ ☰ | Suggerimenti ▾         │
│              │ │  ●●● sto pensando (ChatPending)      │  │ [ ☰ ][ campo…        ][🎙][➤]│
├──────────────┴─┤ barra avanzamento: passo 3/6 ▸ fase  │  └────────────────────────────┘
│ ☰ | Suggerimenti ▾ (chat, chiusi)                   │   (composer sticky in fondo)
│ [ ☰ opzioni ][ campo messaggio… ][🎙 audio ][➤/■]    │
└──────────────────────────────────────────────────────┘
```

Spec dello standard (le parti che devono restare uguali ovunque):

1. **Cornice**: `ChatWorkspace` — Card `rounded-card border border-line bg-surface shadow-card`, altezza `h-chat` desktop / `min-h-chat` mobile, header interno, sidebar panel opzionale.
2. **Intestazione**: titolo «CounselorBot AI» + sottotitolo contestuale (fase/mode/pagina). Bussola e Assistente devono avere lo stesso titolo interno all'area di conversazione (l'icona di pagina resta dove c'è).
3. **Bolle**: `ChatBubble` — utente `bg-brand text-ink-on-brand rounded-tr-sm`, assistente `bg-surface border border-line text-ink-body rounded-tl-sm`, un solo padding (il responsive attuale di guided/free diventa la base della primitiva), **senza** doppio box attorno al Markdown.
4. **Attesa**: `ChatPending`/`ChatPendingIndicator` (tre puntini + etichetta), un solo segnale per turno; invio che diventa «ferma» quando c'è streaming.
5. **Composer**: `ChatComposerInput` (auto-grow, Invio invia, Maiusc+Invio a capo, `bg-surface`) su fondo `bg-surface` con `border-t`; opzioni ☰ + audio `AudioInput` + `ChatSendButton` (44×44). Sticky sul bordo mobile.
6. **Azioni**: `ChatMessageActions` con `chatActionButtonClass` (44px): diagramma, ascolto, 👍/👎 quando c'è un `response_id`.
7. **Markdown**: solo `ChatMarkdown` (tabelle scrollabili, codice, diagrammi, errori provider in `role="alert"`).
8. **Scroll**: autoscroll solo se l'utente è già in fondo (`isNearBottom`).
9. **Suggerimenti**: `ChatSuggestions` chiusi sopra il campo; quick reply con i token `brand` per enfasi.
10. **Token**: tutto via token del tema (`bg-*, text-*, border-*`, `h-control`=44px, `rounded-card/control`); zero palette Tailwind raw. Dark mode = remap `.dark` in `globals.css`: coerente automaticamente.
11. **A11y**: trascritto `role="log"` + `aria-label`/`aria-labelledby` verso il titolo interno + regione `aria-live` a due stati (attesa/risposta).
12. **i18n**: etichette condivise `chat.*` / `chatLayoutLabel` per i gesti uguali; chiavi locali solo per ciò che cambia davvero.

## 3. Correzioni ordinate per impatto/costo

Raggruppate per file per essere lanciate in parallelo senza conflitti (nessun file in due gruppi). «Costo» stimato con giudizio, non misurato.

| # | Gruppo (file toccati) | Cosa | Impatto | Costo |
|---|---|---|---|---|
| 1 | `ui/ChatBubble.tsx`, `qsa/GuidedChatInterface.tsx`, `qsa/FreeChatInterface.tsx` | Unificare le bolle: spostare il padding responsive in `ChatBubble` base, togliere gli override ai due call-site, decidere il doppio box (rimuoverlo o estenderlo a Bussola/Assistente); allineare l'etichetta aria del trascritto free; dare a free un benvenuto degno di un stato vuoto (ora una sola riga di servizio, `FreeChatInterface.tsx:352`) | Alto (le 4 chat principali) | S |
| 2 | `app/bussola/page.tsx`, `lib/orientation-api.ts` | Bussola: composer su `bg-surface` (o `bg-surface-sunken` dichiarato standard per le pagine page-wide), autoscroll con `isNearBottom`, etichetta invio `chat.send`, valutare streaming+stop se il backend `/api/orientation/*/message` lo consente (altrimenti restare sul pending e documentarlo) | Alto (prima chat di ogni studente) | M (con streaming: L, tocca il backend) |
| 3 | `app/assistente/page.tsx` | Assistente: header interno con «CounselorBot AI» dentro l'area chat, composer col fondale standard (definire o eliminare `assistente-composer`), autoscroll condizionato, ripulire le etichette riciclate (`orientation.suggested.label`, `guided.thinking`) | Alto | M |
| 4 | `components/profile/ProfileChangeReflection.tsx` | Riflessione profilo: adottare `ChatBubble`+`ChatPendingIndicator`+`ChatComposerInput`+`ChatMarkdown`+`ChatTranscript`, autoscroll, aria-live; (opzionale) `ChatSuggestions` con le domande già previste | Medio-alto (superficie utente) | M |
| 5 | `components/admin/LogViewer.tsx` | `LogMarkdown` → `ChatMarkdown`; velo overlay da `bg-slate-900/40` a token | Medio (admin) | S |
| 6 | `components/administration/PlanActivityReview.tsx`, `components/teacher/PracticeChats.tsx` | Variante read-only documentata: allineare su `ChatRow`/`ChatBubble` (PracticeChats passando il testo in `ChatMarkdown`); oppure dichiarare in `docs/design.md` che i trascritti read-only usano il testo puro | Medio | S |
| 7 | `components/tavolo/TavoloCompose.tsx` | Tavolo: valutare `ChatComposerInput` al posto della `textarea` propria (form non-chat: priorità bassa, può restare com'è) | Basso | S |
| 8 | `docs/design.md` | Registrare nello standard la regola «trascritto read-only» e la scelta sul doppio box, per fissare le decisioni 1/6 | Basso | S |

## 4. Cosa non ho potuto verificare

- **Resa visiva reale** (nessun browser/screenshot per compito): il doppio box, il chevauchement sticky mobile e il veil di LogViewer sono letti sul codice, non visti a schermo.
- **Dark mode effettivo** sulla single-box vs remap `.dark`: staticamente tutto passa da token tranne `LogViewer.tsx:1290`; non ho potuto provare la resa.
- **Streaming per la Bussola**: dipende dal backend `/api/orientation/sessions/:id/message` (non auditato in questa passata) — il costo L della voce 2 va confermato lato server.
- **Mancanza feedback in free/Bussola**: non ho potuto confermare se `response_id` manca per design (allora ⚠️ C è corretto com'è) o è un dimenticato.
- **Rinomina `/bussola` → `/filo`**: in corso da un altro agente; questo audit descrive lo stato di `origin/main` 5f119d7a e le righe citate possono spostarsi dopo il rebrand.
- **Touch target misurati su dispositivo**: `h-control`/`min-h-control` = 44px nel CSS; il comportamento reale con tastiera mobile non è verificabile da solo codice.
- **Dimensione dei costi S/M/L**: stima di giudizio sul volume di file/logica toccata, non stimata con build o test.
