# Doppio canale di contesto: API grandi e AI locale — design

Data: 2026-12-04 · Stato: approvato dall utente il 2026-12-04 · Diario: compito 300a9e32

## Perché
I modelli locali (Ollama / llama.cpp, finestra 16k, input 10k) ricevono lo stesso contesto pensato per le API da 262k–1M token. Risultato: `ContextCapacityError` su qwen3.8 e ripiego su un altro modello. L'utente vuole che i locali ricevano **solo il contesto essenziale** e **prompt più corti**, mentre le API mantengono il contesto completo.

## Obiettivi
- Due canali automatici: **locale** (provider `ollama`, `llamacpp`) e **grande** (tutti gli altri). Nessuna configurazione per modello necessaria; resta possibile un'eccezione per singolo modello in `model_context_profiles`.
- Canale locale = livello di contesto `ristretto` già esistente in `backend/model_context.py` (persona ≤400 token, profilo ≤1200, conoscenza ≤1800 top 3, storico 4 turni, niente meta, `short_prompt`).
- Varianti corte dei prompt più grandi, usate solo dal canale locale.
- Vale per tutte le superfici che passano da `AIService` / `fit_context`: chat guidata, chat libera, Riprendi il filo, Assistente, Telegram.

## Non obiettivi / anti-obiettivi
- Nessun passaggio automatico all'API quando il contesto non entra (privacy: il locale è una scelta).
- Nessun riassunto precalcolato (strada B, rimandata).
- Mai sovrascrivere prompt già salvati nel DB: il DB è la fonte runtime (#775); le varianti nuove entrano come seed di fabbrica solo se mancanti.

## Approcci considerati
- **A (scelto)** canale derivato dal tipo di provider + livello `ristretto` + varianti corte dei prompt.
- B: A + riassunti precalcolati di profilo, taccuino e storico. Contesto minimo, ma cache e job in background. Rimandato.
- C: A + escalation automatica all'API. Scartato per privacy.

## Design
1. **Risoluzione del canale** in `context_profile(config, provider, model)`: se il profilo del modello non ha `level`, usa `channel_levels = {"locale": "ristretto", "grande": "totale"}` (configurabile in `configs`, validato come gli altri), con canale dedotto dal provider. `compact=true` di default per il canale locale. I profili per modello esistenti restano validi e vincono.
2. **Varianti corte**: per i prompt più grandi (soglia ~2000 caratteri, partendo da `counselorbot_chat_context` 8.500, intro Obiettivi/Idea, `prompt_counselorbot_chat_*`, analisi/fattore dei questionari, second level) una variante `ristretto` nel meccanismo esistente di `backend/prompt_variants.py`, ≤40% della lunghezza originale, che conserva vincoli di sicurezza, ruolo, formato e regole di contenuto. Seed di fabbrica idempotente; visibile e modificabile in Amministrazione › Salute dei prompt.
3. **Misura**: un report (test o comando) che per ogni superficie e strumento stima i token del canale locale e verifica di stare sotto `input_tokens` del profilo locale; il test fallisce se una combinazione tipica sfora.
4. **Trasparenza**: Salute dei prompt mostra quale canale e livello usa ciascun modello.

## Lasciato al costruttore
Forma esatta della chiave di config, elenco finale dei prompt da accorciare (in base alla misura), dove agganciare il report.

## Verifiche
Test unitari su risoluzione del canale e precedenza dei profili; test che le varianti corte esistano e siano ≤40%; misura token sotto soglia per QSA, ZTPI, Idea, Riprendi il filo, Assistente; nessuna regressione per il canale grande (prompt e contesto identici a oggi).
