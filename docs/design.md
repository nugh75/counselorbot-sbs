# Identità grafica — CounselorBot

Questo file è la **fonte di verità dichiarata** dell'identità visiva. Il codice
resta la fonte di verità *eseguita*: quando i due divergono vince il codice, ma
la divergenza è un bug da chiudere, non una variante.

Dove vive davvero l'identità:

| Superficie | File |
| --- | --- |
| Token colore, tipografia, utility, dark mode | `frontend/src/app/globals.css` |
| Caricamento dei tre font | `frontend/src/app/layout.tsx` |
| Mark (bussola) | `frontend/src/components/ui/CompassMark.tsx` |
| Primitive UI | `frontend/src/components/ui/` |
| PDF dei risultati | `backend/pdf_generator.py` (costanti `APP_*`) |
| Diagrammi (SVG/PNG per web, Telegram, PDF) | `backend/diagram_render.py` (`PALETTE`) |
| Login e landing pre-accesso | repo `ai4educ-console`, `ai4auth/` (**fuori da questo repo**) |

---

## 1. La direzione: "Strumento misurato"

L'app misura: profili multi-asse, codici fattore, punteggi, zone forza/crescita.
L'identità prende da lì il suo registro — **strumento di misura**, non prodotto
consumer. Concretamente significa tre cose:

1. **Niente indigo di default.** Il viola-blu di Tailwind è la firma di
   "dashboard generata": il brand è un **petrol** (teal profondo) che sta per
   riflessione e distanza.
2. **Una sola nota calda.** L'**ocra** marca il movimento — inizio, progresso,
   conversazione in corso. Serve a distinguere *dove sei* da *dove sei stato*.
   Tutto il resto è petrol e neutro.
3. **Densità e quiete.** Base tipografica a 15px, angoli tondi ma non morbidi,
   ombre quasi assenti, nessuna animazione decorativa.

Il mark è una **bussola**, non un radar: il counseling orienta, non valuta. Ago
nord-est in ocra (la direzione *propria*, non il nord dato), coda in petrol.

---

## 2. Colore

### 2.1 Petrol — il brand

Non esiste un token `petrol-*`. La scala Tailwind `indigo-*` è **rimappata** in
`@theme` alla famiglia petrol: un solo punto di verità, zero modifiche ai
call-site, ogni `bg-indigo-600` esistente diventa petrol.

| Token | Hex | Uso |
| --- | --- | --- |
| `indigo-50` | `#e9f2f2` | fondo callout/badge tenui |
| `indigo-100` | `#c8e0e1` | fondo chip |
| `indigo-200` | `#a0cccd` | bordo hover card |
| `indigo-300` | `#69abad` | bordi, separatori accentati |
| `indigo-400` | `#3c8d90` | connettori, stati completati leggeri |
| `indigo-500` | `#1f7376` | icone |
| **`indigo-600`** | **`#155e63`** | **primario: CTA, link, step completato** |
| `indigo-700` | `#124e52` | hover del primario, testo accentato |
| `indigo-800` | `#103f42` | fondo scuro tenue (dark mode) |
| `indigo-900` | `#0e3539` | testo su fondo petrol chiaro |
| `indigo-950` | `#08262a` | — |

> **Regola.** Non si scrivono hex petrol a mano nei componenti. Se serve una
> tinta che non c'è, si aggiunge al token, non al call-site.

### 2.2 Ocra — il momento

| Token | Hex | Uso |
| --- | --- | --- |
| `ochre-300` | `#dca055` | accento nei diagrammi e nel PDF |
| `ochre-500` | `#c9711f` | pallini e segni **senza testo sopra** (ago della bussola) |
| **`ochre-600`** | **`#b15f17`** | **riempimento delle CTA d'ingresso** (`Button variant="accent"`) |
| `ochre-700` | `#8f4c14` | hover delle CTA, etichetta dello step attivo |

> **Regola.** Bianco su `ochre-500` misura 3.58:1 e non passa AA per il testo
> normale: l'ocra che porta testo è `ochre-600` (4.65:1). `ochre-500` resta la
> tinta dei segni senza testo.

> **Regola.** Ocra ≠ ambra. L'ambra è un **avviso** (`Callout variant="warning"`),
> l'ocra è **movimento**. Non si usa l'ocra per segnalare un problema, né l'ambra
> per marcare il passo corrente.

### 2.3 Neutro

`slate-*` è l'unica scala neutra. `gray-*`, `zinc-*`, `stone-*`, `neutral-*` non
si usano: oltre a essere una seconda voce, **il remap dark mode copre solo
slate**, quindi un `text-gray-300` resta illeggibile in tema scuro.

### 2.4 Ruoli semantici

Fissati dai token di stato (§2.6) e usati da `components/ui/Callout.tsx`:

| Ruolo | Famiglia | Bordo / fondo / testo (chiaro) |
| --- | --- | --- |
| info | petrol (`indigo`) | `indigo-200` / `indigo-50` / `slate-900` |
| warning | `amber` | `amber-300` / `amber-50` / `amber-950` |
| success | `emerald` | `emerald-200` / `emerald-50` / `emerald-950` |
| danger | `red` | `red-200` / `red-50` / `red-800` |

Info è petrol, non `sky`: è la scelta già in uso in `Callout`, ora scritta qui.
Tutti i bordi sono da 1px.

Le zone del profilo (`ProfileVisualization`) hanno una scala propria, perché non
sono stati dell'interfaccia ma **esiti di misura**: forza `#22c55e`, adeguato
`#eab308`, crescita `#ef4444` — e il verso si inverte sui fattori invertiti.
Quelli sono i colori del **segno** (la tacca sulla barra). Il testo delle fasce e
del badge del punteggio passa dai token `--zone-*` in `globals.css`, con
override scuro: come hex inline restavano fuori dal remap e leggevano 2.5-3.7:1.
Ogni esito porta anche un **glifo** (icone lucide: triangolo pieno forza, cerchio
pieno adeguato, triangolo rovesciato crescita) nella
barra, nel badge e nella legenda: il colore non è mai l'unico canale.

Fuori da queste liste (`teal`, `rose`, `purple`, `violet`, `blue`, `cyan`,
`orange`, `lime`, `fuchsia`, `pink`, `green`) ci sono tinte usate per
**distinguere strumenti e rami**, non per comunicare uno stato. Vanno bene dove
servono a separare oggetti pari-grado; non vanno bene come secondo vocabolario di
stato. `green` in particolare è un doppione di `emerald`: nel nuovo codice si usa
`emerald`.

Una sezione non si riconosce da una tinta propria. La Palestra di prova
(`PracticeGymSection`) è petrol come il resto dell'area docente, con la CTA
d'ingresso in `ochre-600` e etichette `slate`; che sia una simulazione lo dicono
il badge «Simulazione protetta» e l'icona scudo, non un verde. `emerald` resta
solo per il «Salvato» del repertorio, cioè per il ruolo success.

### 2.5 Le variabili `--console-*`

Palette condivisa con ai4educ-console, così la topbar e il fondo pagina sono gli
stessi fra i due prodotti. `--console-primary` è **lo stesso petrol** di
`indigo-600`. Le usano `body`, l'header, l'anello di focus e le classi
`.console-*`.

### 2.6 Token semantici

Definiti in `globals.css`: valore in `:root`, valore scuro in `.dark`, utility
via `@theme inline`. `text-ink`, `bg-surface`, `border-line` cambiano col tema
**senza** voce di remap e senza `dark:`. Il nuovo codice e ogni PR di migrazione
(audit UI 2026-10-30, §7) usano questi al posto delle classi `slate-*`/`indigo-*`;
il remap `.dark .text-slate-*` resta finché la migrazione non è finita. I nomi
evitano `primary`, `muted`, `accent`, `border`, `card`, già presi da shadcn.

| Token (utility) | Chiaro = oggi | Ruolo |
| --- | --- | --- |
| `ink` | `slate-900` | titoli, testo forte |
| `ink-body` | `slate-700` | corpo |
| `ink-muted` | `slate-500` | secondario, sottotitoli, stati vuoti |
| `ink-on-brand` | bianco | testo su petrol e ocra |
| `surface` / `surface-sunken` / `surface-raised` | bianco / `slate-50` / `slate-100` | card; fondi incassati; chip e hover |
| `line` / `line-strong` | `slate-200` / `slate-300` | bordo standard; bordo dei campi |
| `line-section` | `slate-400` / `#64748b` (scuro) | filetto sotto i titoli di sezione |
| `brand` / `brand-hover` | `indigo-600` / `indigo-700` | CTA primarie |
| `brand-soft` / `brand-line` | `indigo-50` / `indigo-200` | selezionato; bordo accentato |
| `link` | `indigo-700` | link e testo accentato |
| `move` / `move-hover` | `ochre-600` / `ochre-700` | CTA d'ingresso, passo attivo |
| `focus` | `--console-focus` | anello di focus |
| `info`, `success`, `warning`, `danger` | da §2.4 | tinta dell'icona; più `-soft` (fondo), `-line` (bordo), `-ink` (testo sul fondo) |

Forma: due soli raggi — `rounded-control` per bottoni e campi, `rounded-card`
per card e popover, `rounded-full` per avatar e puntini (#932): `rounded`,
`rounded-md`, `rounded-lg`, `rounded-xl` e `rounded-2xl` non si usano più
(`rounded-md` valeva `rounded-control` e `rounded-xl` `rounded-card`, ma
`rounded-lg` era un terzo raggio e `rounded` un quarto). Dall'audit di novembre
anche le pagine e i pannelli dell'amministrazione seguono i due raggi (#963):
restano solo `rounded-full` e le varianti direzionali `rounded-t-xl`/
`rounded-t-2xl` dei due dialoghi scritti a mano (`PromptMap`,
`CreateInstrumentDialog`). `shadow-card` /
`shadow-pop` / `shadow-modal` (= `shadow-sm` / `shadow-lg` / `shadow-2xl`), le
sole tre ombre; `h-control` / `min-h-control` = **44px in px**. `h-11` con la
radice a 15px fa 41px: non è un target touch. `cn()` conosce questi nomi, quindi
`rounded-full` o `min-h-0` passati a una primitiva li sostituiscono.

### 2.7 Principi visivi

Decisione del proprietario, dettagliata nella §9 dell'audit
`docs/audits/ui-consistency-audit-2026-10-30.md`:

1. Spaziature su griglia di 8 (passi Tailwind 2, 4, 6, 8…; 1 solo dentro i controlli).
2. Una sola palette neutra, niente gradienti né glow: colore solo per marchio, stati e ruoli (§2.8).
3. Icone solo `lucide-react`, lineari; nessuna emoji come icona.
4. Al massimo due pesi (`font-normal`, `font-semibold`), niente `uppercase`.
5. Numeri e indicatori essenziali, senza badge vistosi.
6. Grafici essenziali: linee sottili, colori tenui dalla palette.

`frontend/src/lib/ui-primitives-tokens.test.ts` fa rispettare 2 e 4 (più niente
hex, niente `h-11` e niente classi di palette grezze) alle primitive `Button`,
`Card`, `PageHeader`, `Callout` e alle primitive della chat (#961); le pagine si
allineano zona per zona. `lib/flat-chat-stack.test.ts` fa lo stesso per lo stack
delle chat e il percorso guidato (#962): token, niente pillole, `Card` boxed o
campi a mano.
Unica pillola ammessa nelle primitive chat: lo strumento citato nel testo di una
risposta (`ChatMarkdown`, opzione `toolMentions`, attiva solo in `/filo`),
`rounded-full bg-brand-soft text-link`, chiesta dall'utente il 2026-12-04.

### 2.8 Colori di ruolo (#834)

Tre ruoli, tre tinte morbide, **solo su badge, avatar e avvisi** (#861): pagina,
header ed elenchi restano neutri, senza sfondi colorati (niente più card di ruolo). Token in `globals.css` (`:root` + blocco `.dark`), utility
`bg-role-<ruolo>-soft`, `border-role-<ruolo>-line`, `text-role-<ruolo>-muted`.

| Ruolo | Chiaro soft / line | Scuro soft / line | Note |
| --- | --- | --- | --- |
| `student` | = `brand-soft` / `brand-line` | idem (remap `brand-*`) | il petrol attuale, invariato |
| `teacher` (crema) | `#f8f5d7` / `#e0d89a` | `#2b2910` / `#5a5320` | limone-avorio (tonalità ~55°): lontano da `amber-50` (avviso) e `ochre-50` (movimento); in scuro è oliva, non il bruno di amber/ocra |
| `test` (celestino) | `#e2f1fb` / `#a9cfe8` | `#0e3149` / `#2a6288` | studenti di prova creati dal docente |

Il colore non è mai l'unico canale: `RoleBadge` (`components/ui/RoleBadge.tsx`)
ha sempre icona (`GraduationCap`, `UserRound`, `FlaskConical`) + testo.

**Testo secondario sulle tinte.** `ink-muted` (`slate-500`) sulle tinte chiare
arriva a 4.3:1: sotto AA. Su una tinta di ruolo (badge, avviso) il muted è `slate-600` in chiaro e
`slate-300` in scuro (`--role-<ruolo>-muted`); su un contenitore si imposta
`[--ink-muted:var(--role-<ruolo>-muted)]` e i figli con `text-ink-muted` si
adeguano.

Contrasti (WCAG, testo su tinta; tutti ≥ 4.5:1):

| Sfondo | ink | corpo | muted di ruolo | link |
| --- | --- | --- | --- | --- |
| crema chiaro `#f8f5d7` | 16.18 | 9.39 | 6.87 | 8.51 |
| studente chiaro `#e9f2f2` | 15.68 | 9.10 | 6.66 | 8.25 |
| celestino chiaro `#e2f1fb` | 15.48 | 8.98 | 6.57 | 8.14 |
| crema scuro `#2b2910` | 14.06 | 9.91 | 9.91 | 8.42 |
| studente scuro `#103f42` | 11.08 | 7.81 | 7.81 | 6.63 |
| celestino scuro `#0e3149` | 12.91 | 9.10 | 9.10 | 7.73 |

`frontend/src/lib/role-colours.test.ts` verifica ≥ 4.5:1 sui token.

### 2.9 Scala a semaforo per i valori

**Regola, per tutti gli elementi presenti e futuri** (tabelle, mappe di calore,
caselle di punteggio, grafici che colorano un valore): **verde = meglio, giallo =
a metà, rosso = peggio**. Nessun'altra coppia di tinte (blu/arancio, una sola
tinta più o meno scura) per dire «buono/cattivo».

- Token in `globals.css`: `--scale-bad`, `--scale-mid`, `--scale-good`
  (`:root` + blocco `.dark`). Non si usano direttamente al call-site.
- Codice comune: `frontend/src/lib/value-scale.ts` (test in `value-scale.test.ts`).
  `valueColor(valore, dominio)` restituisce lo sfondo, già mescolato con
  `--surface` al 42% così il testo `ink` resta leggibile.
- Dominio:
  - `relativeDomain(valori)` quando la scala non ha un centro con significato
    (es. punteggi 0–3 che stanno tutti tra 1,7 e 2,5): rosso = il peggiore
    dei valori mostrati, verde = il migliore, per colonna. La legenda deve dire
    «rispetto ai modelli mostrati, non in assoluto».
  - `centredDomain(centro, ampiezza)` quando un valore ha un significato proprio
    (es. 50% di vittorie = parità → giallo).
  - `lowerIsBetter: true` per le grandezze in cui meno è meglio (lodi, errori,
    blocchi, secondi, costi).
- Il colore non è mai l'unico canale: il numero resta scritto nella casella e la
  legenda spiega la scala. Le caselle incerte restano tratteggiate sopra il colore.

Applicata in Ricerca → Modelli (ex Classifica): «Griglia di valutazione» (relativa per colonna)
e «Forza per strumento» (centrata sul 50%).

---

## 3. Tipografia

Tre ruoli, caricati in `layout.tsx` con `next/font`:

| Ruolo | Font | Dove |
| --- | --- | --- |
| corpo | **Inter** (`font-sans`) | tutto il testo |
| display | **Bricolage Grotesque** (`font-display`) | wordmark, titoli `h1.text-2xl`/`text-3xl`, `tracking -0.02em` |
| mono | **IBM Plex Mono** (`font-mono`) | codici fattore, punteggi, link, numeri |

`html { font-size: 15px }` — scala -1 rispetto al default. Le bolle delle
conversazioni usano `text-base` (15px), mantenuto anche nel Markdown; il campo
di scrittura guidato usa 16px per facilitare la lettura su mobile. Tutte le utility
`text-*` si rimpiccioliscono in proporzione: l'interfaccia è densa per scelta.

La display face si applica **da CSS sui selettori**, non classe per classe: un
`h1.text-2xl` la riceve senza che il call-site sappia nulla. `PageHeader` fissa
il titolo di pagina a `text-2xl font-bold`; non si inventano altre scale.

---

## 4. Forma, spazio, movimento

- **Raggio**: `--radius: 0.75rem`. Card `rounded-card`, controlli
  `rounded-control` (§2.6).
- **Card**: la primitiva `Card` ha due varianti. `boxed` (default: token `surface`,
  `line`, `shadow-card`) resta per messaggi di stato e form isolati; `flat`
  (`variant="flat"`) non ha riquadro, sfondo né ombra: solo un filetto `border-t` in
  alto e spazio verticale, ed è la forma delle sottopagine delle aree e delle pagine
  isolate (Bussola, Assistente, questionario di gradimento, Guide, scheda strumento,
  somministrazione, abbinamento; #959). Regola (#861,
  #867): **niente riquadri dentro riquadri**; il raggruppamento lo fanno titoli con
  filetto e spazio, non bordi annidati. L'utility `glass-panel` è stata ritirata
  (#926): i pannelli del percorso guidato e della chat sono `Card variant="flat"`.
- **Elenco a voci** (`components/ui/EntryList.tsx`): il pattern canonico per le
  pagine d'area e le sottopagine indice, al posto delle griglie di card.
  `EntrySection` è un titolo `text-xl font-semibold` con filetto sotto da 2 px (`border-b-2
  border-line-section`; sezioni distanziate di 48 px, `space-y-12`; con sottotitolo opzionale nel filetto) e due colonne da `md`, una su
  mobile. `EntryLink` è una riga senza riquadro (`min-h-24`, `rounded-card`,
  sfondo `surface-sunken` solo in hover) con: illustrazione a sinistra (64px su
  mobile, 72px da `md`), titolo `font-semibold`, descrizione `ink-muted`, `badge`
  opzionale accanto al titolo, riga di `status` opzionale sotto la descrizione
  (pallino petrol + testo) e freccia `ArrowRight` a destra. L'illustrazione è
  `illustration`, di norma una `ToolIllustration` (anche per le voci d'area, #934). Nessun box dentro un box: la riga non ha bordo, il badge è
  un'etichetta, non un contenitore. Navbar e pulsanti arrotondati restano invariati
  per scelta del proprietario: il look piatto riguarda solo il contenuto delle pagine.
- **Illustrazioni degli strumenti** (`components/ui/ToolIllustration.tsx`,
  `lib/tool-illustrations.ts`): sono illustrazioni, non icone. SVG inline per id di
  strumento o voce d'area (`area-*`, mappate in `personalAreaIllustrations` e
  `teacherAreaIllustrations`; viewBox 96×96, tratto `--i-out`), con colori dalle variabili `--i-*`
  di `globals.css` (`--i-out`, `--i-paper`, `--i-teal`, `--i-teal2`, `--i-orange`,
  `--i-yellow`, `--i-cream`, `--i-sky`; in `.dark` `--i-out`, `--i-paper` e `--i-cream`
  sono ridefiniti). Per strumenti dinamici o sconosciuti ricade su un SVG della
  categoria (questionario o percorso), mai su un PNG. Sono decorative
  (`aria-hidden`).
- **Larghezza**: due soli token. `page-narrow` (max-w-4xl) per lettura e form;
  `page-wide` (max-w-6xl) per chat, dashboard, admin.
- **Altezza chat**: `--chat-h` / `h-chat` / `min-h-chat`, con fallback `svh`/`dvh`
  e `safe-area-inset`. Nel percorso guidato `ChatViewport` misura lo spazio sotto
  i comandi della pagina e segue il ridimensionamento del viewport visibile.
  I messaggi scorrono dentro la chat; scrittura e avanzamento restano raggiungibili.
  Nella chat guidata, su desktop la barra di avanzamento segue il riquadro della
  conversazione e della scrittura e contiene il nome del passo; su mobile segue
  la scrittura. I comandi dei passi sono icone da 44px con etichette accessibili.
  Un solo menu a tre punti verticali (kebab), accanto alla scrittura, raccoglie
  pannello, formato, lunghezza, voce, lingua e congelamento. I gruppi sono
  separati da divisori e le scelte di formato, lunghezza e ragionamento usano
  icone con etichette accessibili, così il menu resta corto e leggibile.
  Include anche Conversazione vocale: solo il pulsante principale sostituisce
  la casella di scrittura, mentre tutta la chat resta visibile. Stato, istruzioni,
  pausa, ripresa, riascolto e ritorno alla scrittura restano nei tre puntini.
  Un clic avvia la registrazione, un altro invia; il microfono resta spento
  durante la risposta. La modalità usa la voce del counselor e permette di
  interrompere, riascoltare e tornare a scrivere, senza finestre sovrapposte.
  Su mobile Percorso, Punteggi e «Per te» aprono finestre chiudibili con X o Escape.
  Sotto ogni risposta, su desktop e mobile, Diagramma e Ascolta sono icone
  dirette; le icone di valutazione restano visibili sulle risposte valutabili.
  Non ci sono menu nei messaggi. I diagrammi restano collegati alla loro risposta.
  Bacheca delle azioni, Carte, Confronto e Linea del tempo appartengono solo
  all’Area personale. Ciascuno ha una route e una schermata autonoma; non esiste
  un selettore interno per passare da uno all’altro. Il campo vuoto parte da una
  riga e cresce con il testo. La Linea del tempo usa una sequenza verticale di tappe con periodi
  anche indicativi, frecce accessibili per l’ordine e collegamenti espliciti
  ad azioni e Portfolio. Le quattro schermate condividono salvataggio,
  annullamento ed esportazione; la copia nel Portfolio ha un’anteprima dedicata.
  Durante la conversazione, su desktop e mobile, la navbar generale resta
  visibile in alto; solo la panoramica superiore delle tappe viene nascosta.
  Le fasi del percorso usano toni slate uniformi: numero, grassetto e segno di
  completamento distinguono il passo corrente dai precedenti e dai successivi.
  I comandi di Diagramma sono icone da 44px, con etichette accessibili e tooltip
  localizzati, anche nelle barre interne alle finestre.
  Nei diagrammi i comandi principali stanno su una sola riga, scorrevole
  orizzontalmente se necessario; menu e chiusura restano sempre raggiungibili.
  Zoom, esportazione, animazioni e aiuto si aprono in un menu sovrapposto,
  senza sottrarre altezza al disegno. Il pannello inferiore appare solo per
  un concetto selezionato, la lettura passo-passo o il testo alternativo.
  Nel layout impilato, sotto 1280px, la conversazione
  precede il pannello dei punteggi, che resta disponibile scorrendo la pagina.
- **Focus**: anello `2px` petrol con `outline-offset: 2px` su tutti gli
  interattivi, via `:focus-visible`. Non si rimuove.
- **Target tattili**: menu compatto, categorie e azioni della home, BackButton
  e ForwardButton hanno almeno 44px effettivi: `h-11` con radice a 15px non basta.
- **Intestazione**: navigazione completa da `xl` (1280px); sotto questa soglia
  il menu raccoglie anche counselor, strumento e movimento. I nomi lunghi
  vengono troncati entro lo spazio disponibile.
- **Chat essenziale**: Indietro è nella testata della chat guidata. Le attività
  visive sono nel menu della conversazione, senza un pulsante nella sidebar. I pannelli della sidebar usano
  bordi uniformi e intestazioni coerenti, senza bande laterali decorative.
  La sidebar desktop ha un solo
  pulsante per chiudere/riaprire e un divisore regolabile con mouse o tastiera;
  su mobile le risorse si aprono in finestre modali, senza pannelli sotto la
  conversazione. La chiusura riporta il focus al menu e conserva le bozze. I suggerimenti di prompt
  sono rimossi; lunghezza e congelamento sono sotto i tre punti accanto al campo
  di scrittura. Le risposte funzionali all’intervista Savickas restano disponibili.
- **Chat — standard condiviso (#935)**: lo standard è la chat guidata e le
  superfici di conversazione usano le stesse primitive (`ChatWorkspace`, `ChatRow`,
  `ChatBubble`, `ChatMarkdown`, `ChatPending`). Le bolle hanno un unico padding
  responsive nella base di `ChatBubble`, senza override ai call-site: guidata,
  libera, Bussola e Assistente hanno la stessa misura. Attorno al Markdown non c'è
  un secondo riquadro: un solo bordo, quello della bolla. Sotto ogni risposta del
  modello stanno Diagramma, Ascolta e, quando esiste un `response_id`, 👍/👎 in
  tutte le chat; il feedback si salva con `/strategy-feedback`. L'intestazione
  interna dell'area conversazione porta solo il nome dello strumento (Assistente e
  «Riprendi il filo», non «CounselorBot AI»). I trascritti in sola lettura usano
  comunque `ChatRow`/`ChatBubble`/`ChatMarkdown`, senza azioni né composer.
- **Catalogo degli strumenti**: nell'Area personale (`/profilo`), dopo i piani
  operativi della classe, «Attività e percorsi» (`InstrumentCatalog`) è un elenco a
  voci in due sezioni, «Analisi questionari» e «Percorsi guidati», più «Consigliati
  per te» quando ci sono suggerimenti; la Bussola ha il proprio ingresso. Ogni voce
  ha la `ToolIllustration` dello strumento e **apre la pagina dello strumento**
  `/strumenti/[id]`, non lo avvia. Lì stanno illustrazione, descrizione e le
  azioni di avvio (il primario e «Compila sul sito», #864). Non esiste una pagina
  condivisa dell'elenco degli strumenti: `/strumenti` ha solo la pagina per id.
  «Da riprendere» segue il catalogo, prima delle sezioni personali, con sessioni
  riprendibili e azioni di recupero. «Studiare da un PDF» è in `/profilo/pqbl`,
  accanto alle Flashcard. Il vecchio `/pqbl` reindirizza alla pagina attuale e la
  ripresa usa i progressi salvati nel browser. Gli strumenti «in arrivo» restano
  per ora in un riquadro tratteggiato, ancora da allineare al look piatto.
- **Presentazione iniziale**: una frase sullo scopo dell’ambiente e l’attribuzione
  all’Università Roma Tre precedono «Da dove vuoi iniziare?». Quattro voci
  (`EntrySection`/`EntryLink`, come le home delle aree; #962), su due colonne
  desktop e una mobile: Bussola, Analisi questionari, Percorsi guidati, Area
  personale e strumenti. Le immagini decorative esistenti stanno a sinistra del
  titolo; ogni voce è essa stessa il comando: la Bussola avvia, «Analisi
  questionari» apre il taccuino (`/profilo/taccuino`), «Percorsi guidati» la
  sezione omonima del catalogo (`/profilo#tools-guided`), «Area personale e
  strumenti» il catalogo (`/profilo#profile-instrument-catalog`). Un
  collegamento secondario sotto l'elenco porta all'Area personale (`/profilo`),
  dove sta il catalogo: non c'è una pagina strumenti condivisa.
  Non c’è un ordine obbligatorio. «Per saperne di più» raccoglie tre `details`
  chiusi: uso dei questionari, Area personale, risorse e accompagnamento.
  Seguono i collegamenti alla Guida e a «Dati e riservatezza»:
  `/guide/dati-riservatezza`, che in quattro sezioni distingue elaborazione
  locale, filtro per fornitori esterni, recupero dei documenti e accessi ai
  contenuti. Il ritorno `/?view=intro` apre
  la presentazione anche per chi ha già uno storico. I testi seguono la
  presentazione PEF del 21 settembre 2026, incluse le note del relatore.
  Prompt e provenienza delle immagini sono nel README della cartella.
- **Ingresso Area personale**: una sola area per ruolo (studente `/profilo`,
  docente `/docente`), senza pagina strumenti condivisa (#848–#854). In cima a
  `/profilo` c'è il menu a tendina «Scegli la tua classe» (`ClassViewSwitcher`,
  «Senza classe», tutte le classi o una classe; assente per chi non ha classi),
  poi i piani operativi della classe, poi il catalogo «Attività e percorsi»
  (vedi sopra), poi un riepilogo «Da riprendere» di massimo tre lavori, quando
  presenti, seguito da cinque sezioni sempre aperte:
  Il mio percorso, Conoscermi e riflettere, Studiare e ragionare, I miei lavori,
  Persone e supporto. Ogni sezione è un elenco a voci (`EntrySection`/`EntryLink`, vedi sopra).
  Si riutilizzano le immagini esistenti,
  con proporzioni conservate, a sinistra del testo. Portfolio ha la propria
  sezione; Cambiamenti è una voce autonoma. Il riepilogo gestisce localmente
  caricamento ed errore, senza bloccare gli accessi.
- **Area docente**: `/docente` usa lo stesso elenco a voci (`TeacherAreaHome`),
  con sezioni per gruppo, «Taccuino» con sottotitolo e la «Palestra di prova»
  (`PracticeGymSection`): oggi una voce verso `/docente/taccuini-prova` con
  `RoleBadge` docente. Previsto (#892, non ancora su main): elenco degli studenti di
  prova e una pagina per ciascuno.
- **Testata personale (pilota Orientamento)**: solo il collegamento «Area personale»
  a sinistra, diretto a `/profilo`; nessun pannello «Vai a…» a destra.
  Titolo con immagine esistente e descrizione sotto su mobile. Le pagine con
  bozze richiedono verifica delle guardie di uscita prima dell’adozione.
- **Salvataggio automatico**: lavora in background, senza spinner, messaggi di
  attesa o conferme che cambiano l'ingombro della pagina. Gli errori restano
  visibili con i controlli di recupero; i salvataggi espliciti mantengono la
  propria conferma.
- **Movimento**: le variabili `--animate-*` vanno in `@theme`, non in `:root`
  — Tailwind v4 genera le utility `animate-*` solo da lì, e tenute in `:root`
  esistono le variabili ma non le classi. Solo `fade-in-up` all'ingresso e la barra indeterminata di
  attesa per i lavori lunghi (come il PDF). Il caricamento ha tre sole forme (#935):
  sagoma `Skeleton` (`SkeletonEntryList`, `SkeletonText`) per pagine ed elenchi,
  spinner piccolo (`Spinner`, prop `busy` di `Button`) solo dentro un pulsante
  occupato, tre puntini (`TypingDots`) mentre il counselor risponde; `animate-spin`
  compare solo in `Button.tsx`. `prefers-reduced-motion` azzera tutto — vale anche per l'ago della
  bussola, che controlla `useReducedMotion`. Per framer-motion la media query
  CSS non basta: `layout.tsx` avvolge l'albero in `MotionConfig
  reducedMotion="user"`.

---

## 5. Componenti

Le primitive in `components/ui/` sono la forma canonica. **L'adozione è
incrementale e oggi parziale**: convivono con classi inline equivalenti scritte a
mano. Regola per il nuovo codice: *si usa la primitiva*; se manca una variante, si
aggiunge alla primitiva.

| Primitiva | Cosa fissa |
| --- | --- |
| `Button` | 6 varianti (primary/**accent**/secondary/ghost/danger/success) × 3 taglie, sui token; `md` e `lg` hanno `min-h-control` (44px reali), `sm` 30px |
| `Card` | `boxed`: `bg-surface border-line rounded-card shadow-card p-6`; `flat`: solo `border-t border-line py-6`, senza riquadro (sottopagine d'area) |
| `EntrySection`, `EntryLink` | l'elenco a voci (§4): titolo con filetto, due colonne da `md`, illustrazione 64–72px, titolo, descrizione, badge e stato opzionali, freccia |
| `ToolIllustration` | illustrazione SVG dello strumento sulle variabili `--i-*` (non è un'icona) |
| `ChatBubble`, `ChatPending` | la forma condivisa delle tre chat (guidata, Bussola, assistente) |
| `SkipLink` | primo elemento focalizzabile della pagina, verso `#contenuto` |
| `Callout` | i 4 ruoli semantici dai token di stato, con icona di default |
| `buttonClasses`, `ButtonLink` | l'aspetto di `Button` come stringa di classi (`buttonClasses(variant, size)`) e come `Link` di Next: un link che sembra un pulsante non riscrive le classi a mano |
| `Field`, `Input`, `Select`, `Textarea` | etichetta + controllo + aiuto ed errore facoltativi, collegati da `id` e `aria-describedby`; controllo `rounded-control border-line-strong bg-surface min-h-control px-3 text-sm`, anello di focus globale (mai `outline-none`), stati disabilitato e non valido (`aria-invalid`) |
| `StatusBadge` | etichetta di stato `neutral/info/success/warning/danger` sui token `-soft`/`-ink`, `rounded-control`, testo piccolo, punto facoltativo; non è una pillola e non è in maiuscolo |
| `Dialog`, `DialogBody`, `DialogFooter` | modale sul `<dialog>` nativo: a tutto schermo su mobile, `sm:rounded-card` da `sm`, testata e piede con filetto, velo `backdrop:bg-backdrop` (token con valore scuro), `shadow-modal`; Esc, velo e chiudi chiamano `onClose`, il focus torna a chi l'ha aperto |
| `PageHeader` | titolo `text-2xl font-semibold text-ink` + sottotitolo `ink-muted` + back-nav |
| `BackButton` | due varianti dichiarate, entrambe link di testo senza bordo, fondo, pillola o cerchio: `icon` (sola freccia, percorso guidato) e `labelled` (freccia + testo, pagine autonome), come la prima voce del breadcrumb dell'Area docenti; 44px, token `ink-muted`/`link`, disabilitato a opacità 50% |
| `ForwardButton` | il primario del percorso: petrol pieno, etichetta visibile, 44px |
| `FlowStepper` | il passo attivo è ocra, i fatti sono petrol, i futuri slate |
| `Toast`, `Tooltip`, `Skeleton`, `StickyActions` | stati transitori |
| `CompassMark` | il mark, statico nell'header |

**Icone.** Solo SVG di `lucide-react`: niente emoji né glifi testuali (`+`, `→`,
`✓`, `▲`) nelle etichette o negli stati. Le azioni dal significato evidente
(aggiungi, modifica, elimina, chiudi, sposta, archivia, ricarica) sono pulsanti a
sola icona con `aria-label` e `title` (o `Tooltip`) presi dall'i18n; un'etichetta
breve resta solo dove l'icona da sola sarebbe ambigua: azioni principali di
pagina e conferme distruttive.

---

## 6. Dark mode

Il tema scuro **non** si scrive con `dark:` sui call-site. È un remap
centralizzato in fondo a `globals.css`: `.dark .bg-white`, `.dark .text-slate-700`,
`.dark .bg-indigo-50`… La specificità `.dark .x` (0,2,0) batte l'utility singola
(0,1,0), quindi niente `!important`.

Palette scura: base `#0f172a`, superficie `#1e293b`, riempimento `#334155`.

> **Regola d'oro.** Una utility di colore usata in un componente deve esistere
> nel blocco `.dark`. Una tinta nuova (o una famiglia fuori lista, o un hex
> letterale) non ha remap e resterà chiara su fondo scuro. È il modo più comune
> di rompere il tema scuro in questo progetto.

Le tappe dei gradienti (`from-*`, `via-*`, `to-*`) non impostano
`background-color` ma le variabili `--tw-gradient-from/via/to`: la loro voce nel
remap ridefinisce quella variabile (`.dark .via-white { --tw-gradient-via: #1e293b; }`),
con la tinta scura del pastello corrispondente e la stessa opacità. Lo stesso vale
per le varianti `hover:`/`group-hover:`, che sono classi a sé. La guardia
`frontend/src/lib/teacher-area-dark-theme.test.ts` controlla che ogni sfondo chiaro
e ogni testo di tinta scura usati nell'area docente abbiano la loro voce.

---

## 7. Superfici oltre l'app web

**PDF dei risultati** (`backend/pdf_generator.py`): costanti `APP_*` allineate ai
token web (`APP_PRIMARY = (21, 94, 99)` = `#155e63`, `APP_ACCENT` = ocra). Usa
Inter quando i font di sistema ci sono, con fallback Helvetica via alias in
`set_font`. Il mark è ridisegnato in primitive fpdf, non è l'SVG.

**Diagrammi** (`backend/diagram_render.py`, `PALETTE`): sottoinsieme derivato, con
tema chiaro e scuro. Alcuni valori sono **fuori scala di proposito** (`#17747a`
icone, `#41707a` archi forti, `#9acbcd`/`#7fb3b6` in scuro, `#f0b060` per i
difetti) perché tarati sul contrasto dentro un SVG, dove il testo è piccolo e il
fondo è pieno. `DiagramBlock.tsx` ripete gli stessi hex lato client per far
combaciare la cornice con l'immagine: sono gli **unici** hex letterali ammessi nel
frontend, e vanno cambiati insieme ai due file.

**Fogli QR stampati** (pannelli admin piani di somministrazione e contatti di
ricerca): HTML generato inline per la stampa. Non riceve i token Tailwind, quindi
i colori sono scritti a mano — vanno tenuti allineati a mano.

**Login e landing pre-accesso**: vivono in `ai4educ-console/ai4auth`. Non sono
coperti da questi token: chi tocca l'identità qui deve ricordarsi che lo studente
vede *prima* quelle pagine.

---

## 8. Audit — 2026-09-02

> Gli audit di §8 e §9 sono precedenti al look piatto (#861): i riferimenti a card,
> riquadri e colori di ruolo su card descrivono lo stato di allora.

Due passaggi nello stesso giorno: il primo sui token, il secondo sull'uso.

### 8.1 Primo passaggio — igiene dei token

- `--primary` valeva ancora l'indigo di default (`243.4 75.4% 58.6%`) mentre
  `--color-primary` era già petrol: due primari nello stesso `:root`. Ora è il
  petrol in HSL.
- `--animate-fade-in-up` era definito due volte, e la definizione in `@theme`
  puntava a un `@keyframes fade-in-up` **inesistente** (quello vero si chiama
  `fadeInUp`). Rimossa la riga morta.
- `--destructive` non era mai definito, ma `SkillsPanel` usa `text-destructive`
  e `bg-destructive/10`: il banner d'errore era senza colore. Ora è definito,
  con override scuro.
- `--color-muted`, `--color-muted-foreground`, `--color-accent` non avevano
  override in `.dark`: `bg-muted` restava quasi bianco in tema scuro.
- `text-gray-*` in cinque punti (admin, SurveyViewer): fuori scala e senza remap
  scuro. Passati a `slate`.
- Fogli QR stampati e grafici delle survey usavano l'indigo vecchio. Passati ai
  valori petrol.

### 8.2 Secondo passaggio — usabilità

Venti rilievi misurati sul codice e sul CSS compilato. Tutti chiusi tranne
quanto elencato in 8.3.

**Movimento morto.** Tolta la riga doppia, le tre `--animate-*` erano rimaste in
`:root`: le variabili esistevano, le utility no. `.animate-fade-in-up` e
`.animate-indeterminate` erano assenti dal bundle e i dieci call-site inerti — la
barra "preparazione PDF" era un blocco fermo a un terzo, che si legge come
progresso bloccato. Spostate in `@theme`. Rimosse `custom-scrollbar` (mai
definita), `text-gradient` (mai usata) e le classi `animate-in …` della chat, che
chiedevano un plugin non installato.

**Contrasto.** Ocra delle CTA 3.58 → 4.65. Badge del punteggio nel profilo
1.77-3.20 → 6.6-7.6. `text-slate-400` 2.56 → 4.76 su 312 usi (in tema scuro lo
stesso token stava già a 5.71: falliva solo il tema chiaro). `text-slate-300`
1.48 → 4.76 dove portava significato. Etichette di fascia 2.5-3.7 → 6.1-7.0 in
entrambi i temi.

**Accessibilità.** `aria-live` esisteva una volta sola in tutta l'app: chat
guidata e assistente ora hanno un `role="log"` con nome e una regione live che
porta due stati (attesa, risposta finita) invece di riannunciare a ogni token.
Etichetta sui pulsanti di invio. `role="alert"` dentro `Callout variant="danger"`.
`MotionConfig reducedMotion="user"` per framer-motion. Skip-link verso
`#contenuto`. Icone della topbar a 44px su puntatore grossolano.

**Modulo dei punteggi.** Etichette (erano venticinque campi anonimi), messaggi
d'errore con `aria-invalid`/`aria-describedby`, riepilogo `role="alert"`, fuoco
sul primo campo mancante. Il filtro da tastiera cedeva anche `Ctrl+V`: chi
copiava i punteggi dal PDF non poteva incollarli. `InputRow` estratto dal
componente, che lo ricreava a ogni render smontando tutti i campi.

**Gerarchia e coerenza.** `ForwardButton` era 36px e grigio accanto a un
`BackButton` di 48px: l'azione principale del percorso era più piccola e più
quieta di quella che torna indietro, e senza testo. Ora è il primario con
etichetta, entrambi a 44px. Back-nav ridotta a due varianti dichiarate. Tre
comandi finali stipati in `grid-cols-3` anche a 360px, con due primari
indistinguibili: ora impilano e uno solo è pieno. `FlowStepper` mostra il nome
della tappa corrente anche su mobile e porta `aria-current`. `metadata` non
parlava più solo del QSA.

### 8.3 Resta aperto

- **Adozione delle primitive**: fatto il percorso studente (home, flusso,
  Bussola) e le due primitive di navigazione. Restano ~107 `bg-indigo-600`
  scritti a mano in pannelli admin, pQBL e area personale. Da chiudere a lotti,
  per area, come questo.
- **Doppio dialetto di token**: `SkillsPanel` parla shadcn (`bg-primary`,
  `bg-muted`, `text-destructive`), il resto dell'app parla utility Tailwind
  diretto. Va scelto uno dei due; il secondo è quello di fatto.
- **`green` vs `emerald`**: due famiglie per lo stesso ruolo.
- **`ScoreInputForm`** usa `font-mono` per i codici fattore ma non per i
  punteggi; `ProfileVisualization` idem.
- **`PencilButton`** è rimasto a 36px, fuori dai 44px delle altre primitive
  circolari.
- **ai4auth** non condivide i token: allineamento da fare nell'altro repo.

---

## 9. Audit — 2026-09-02 (secondo giro, sui percorsi)

Il primo audit aveva chiuso token, contrasto e gerarchia. Questo guarda i
**percorsi**: dove si perde lavoro, dove un comando promette una cosa e ne fa
un'altra, dove l'app aspetta senza dirlo. Ventuno rilievi misurati sul codice
(non test con utenti), tutti chiusi tranne quanto elencato in 9.2.

**Lavoro perso.** La somministrazione teneva cento item in un solo `useState`,
senza bozza, senza guardia all'uscita: era l'unica superficie lunga senza rete,
mentre la chat guidata si congela da sola e pQBL tiene l'avanzamento. Il modulo
dei punteggi perdeva i suoi venticinque campi anche solo tornando indietro di un
passo, perché si smonta. Entrambe le bozze vivono ora in `lib/compilation-draft.ts`,
per strumento (e per lingua nella somministrazione: i numeri degli item non
significano nulla fra strumenti diversi), annunciate al ripristino invece che
applicate di nascosto. **Il consenso non entra mai in una bozza**: è un gesto,
non un dato, e ritrovarlo spuntato farebbe passare per acconsentito quel che
nessuno ha acconsentito in questa sessione.

**Cronologia.** I dodici passi del percorso guidato vivevano in `useState` senza
toccare `history`: Indietro del browser, e la gesture di ritorno che su Android è
la navigazione principale, uscivano dall'app. `lib/flow-history.ts` tiene il
cammino percorso con una profondità che le entrate di cronologia trasportano,
così indietro **e avanti** si muovono dentro il percorso. Ci passa anche il
BackButton sullo schermo, il che chiude di riflesso il ritorno che portava sempre
all'inserimento manuale anche a chi era arrivato da un PDF.

**Comandi che non mantengono.** "Scarica il resoconto PDF" costruiva un blob e lo
mostrava in un `iframe`: nessun file sul dispositivo, e su iOS un riquadro bianco.
Ora salva come già facevano area personale e libretto. Due invii — l'apertura
della chat e quello della somministrazione — non si bloccavano durante la
chiamata: un secondo click creava una seconda sessione e una seconda riga di
risultato, rumore nei dati di ricerca prima che nell'interfaccia.

**Attesa.** `OrientationGate` rimetteva `checking` a ogni cambio rotta e
interrogava `/orientation/status` senza cache, sostituendo la pagina con una
barretta: lo pagavano tutti a ogni click, anche chi non poteva esserne rimandato
indietro. Il cancello si risolve una volta per caricamento; un errore di rete
resta fail-open e si riprova al cambio rotta. `/auth/me` non era memoizzata e la
home ne aveva tre chiamanti insieme: ora una richiesta condivisa.

**Chat.** Tutte e tre aprivano un `AbortController` per ogni richiesta ma non lo
esponevano mai: nessun modo di fermare una risposta andata per il verso
sbagliato. Il primario diventa "ferma" mentre la richiesta è aperta, e il testo
già arrivato resta. La chat guidata disabilitava anche la casella per tutto lo
streaming, cioè proprio quando si formula la domanda dopo. La Bussola aveva
ancora `aria-live` sul contenitore — lo schema che l'audit precedente aveva
sostituito nelle altre due — l'errore in fondo alla pagina e un
`max-h-[34rem]` scritto a mano invece dei token di altezza (aggiunta
`max-h-chat` accanto a `h-chat` e `min-h-chat`).

**Tocco e nomi.** I pollici del riscontro erano bersagli da ~22px, sotto il
minimo di 24px, in tutte e tre le chat; allegato e congela stavano a 32px. La
classe `.tap-icon` applica la regola che la topbar già segue: disegno invariato,
44px al dito. Nell'assistente pollici e "?" avevano solo `title`.

**Testo e titoli.** `text-[10px]` in cinquantotto punti — valore assoluto, non
segue né il 15px di radice né il carattere scelto nel browser — diventa il
gradino `text-2xs` in rem. Solo il layout radice e `/guide` dichiaravano
`metadata`: venti rotte prendono il proprio titolo. La lingua del documento era
fissa a `it` fino all'idratazione e ora si applica nello script no-flash.

**Dialoghi nativi.** Libretto e portfolio chiedevano conferma con `window.confirm`
e il caricamento PDF segnalava l'errore con `alert()`: finestre che non seguono
il tema scuro, non traducono i propri pulsanti e bloccano. Nuova primitiva
`ConfirmInline`; l'errore del caricamento resta nella pagina.

**Colore.** L'avanzamento di Savickas era `bg-green-600` dove ogni altro
strumento usa petrol, e "ripeti il passo" era `bg-amber-600`, che il sistema
riserva agli avvisi.

### 9.1 Falso positivo, per memoria

Il primo elenco segnalava una chiave spagnola mancante
(`assistant.welcome.studente`). Non manca: è a `i18n.ts:2211`, senza
indentazione, e la regex dell'analisi l'aveva saltata. `npm run i18n:check`
esiste già e passa su tutte e sei le lingue — è il controllo di parità da
credere, non un'ispezione a mano.

### 9.2 Resta aperto

- Tutto quanto elencato in 8.3, che questo giro non ha toccato.
- **`text-[11px]`** in trentanove punti: stesso problema di `text-[10px]`, non
  convertito per non cambiare la misura visibile insieme al meccanismo.
- **Sottopagine dell'area personale**: hanno il titolo di scheda, non ancora una
  conferma di eliminazione uniforme — `profilo/page.tsx` tiene la propria,
  scritta a mano, accanto alla nuova `ConfirmInline`.
- **Doppio ingresso in cronologia**: il percorso guidato ora spinge le proprie
  entrate, ma rientrando in `/` da un'altra rotta il cammino riparte da zero e un
  Indietro più profondo non trova nulla da muovere. Degrada senza rompere.
