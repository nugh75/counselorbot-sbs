# CounselorBot: funzionalità e interfaccia attuali

Aggiornato: 28 novembre 2026. Questo è il riferimento operativo dell’Assistente
CounselorBot e della Primi passi / Riprendi il filo. Descrive funzioni effettivamente disponibili; la
visibilità può dipendere dal ruolo, dalla lingua e dalla configurazione. Non è
un elenco di azioni che l’assistente può eseguire al posto della persona.

La versione `v2.1.0` (note in `docs/releases/v2.1.0.md`) porta nel bundle desktop le
correzioni della chat, il passo «Strategie e consigli», la chat libera separata, la
pagina «Salute dei prompt» e il backup PostgreSQL prima degli aggiornamenti.

La patch desktop `v2.0.2` allinea la versione del bundle, del backend e del
frontend: gli errori iniziali vengono mostrati senza crash e gli inviti locali
usano il pannello di abbinamento. Un profilo SQLite richiede ancora una
migrazione assistita oppure un profilo nuovo separato; non viene convertito
automaticamente.

È in sviluppo un'app desktop docente sperimentale: il guscio avvia e sorveglia
i processi locali, mostra lo stato ed esporta diagnostica senza database o
credenziali. Con tunnel e server attivi impedisce la sospensione del PC (macOS e Windows). Se il docente va offline, gli studenti che avevano già aperto l'app vedono «Il docente è offline» con nuovo controllo ogni 10 secondi, invece dell'errore 502. Non è ancora disponibile per lezioni o dati reali: il backend
completo viene verificato su PostgreSQL incorporato in CI; il quick tunnel serve soltanto alle prove
tecniche. L'accesso locale del docente è collegato: il guscio chiede al backend
locale un link monouso, lo apre nel browser su `/accesso-locale` e il riscatto
crea una sessione valida 30 giorni solo dal PC, mai dal tunnel; in locale
«Accedi» porta a `/login` e «Esci» a `/logout`, senza uscire dall'host. Il backend prevede anche l'abbinamento degli studenti
alle classi del docente: un codice di classe valido 7 giorni (un nuovo codice
annulla il precedente, chi è già dentro resta), uno pseudonimo scelto dallo
studente senza email né nome reale (se già usato nella classe riceve un numero,
mai un errore), un codice personale di 12 caratteri mostrato una volta per
rientrare da un altro dispositivo, l'approvazione facoltativa del docente, la
revoca immediata di un dispositivo e limiti ai tentativi. Le pagine sono
collegate: lo studente si abbina su `/unisciti` (link `…/unisciti#k=…`, codice
personale mostrato una sola volta con conferma di salvataggio, recupero con il
codice personale, stato attivo o in attesa di approvazione); il docente genera
il link dalla panoramica della classe (sezione «Accesso dal tunnel docente»,
solo con il fornitore locale) e gestisce dispositivi, approvazioni, revoche e
rigenerazione del codice personale in `/docente/dispositivi`. Se il tunnel non
ha un indirizzo pubblico, il link generato viene segnalato e va rigenerato.
Sul PC il docente è amministratore; l'amministrazione
risponde solo dal PC, mai dal tunnel (i controlli del profilo docente sono
caricati solo quando servono, così il forum resta isolato). I profili di
installazione (`COUNSELORBOT_PROFILE`) separano i ruoli: sul PC del docente il
docente è admin; sul profilo **server di scuola** (`school-server`) il docente
non è admin e l'admin d'istituto è un ruolo distinto. Il fornitore «istituto»
(#209) offre account e password per admin d'istituto, docenti e studenti; il
primo admin si crea da terminale con `python -m backend.manage create-admin`
(password chiesta in modo interattivo, mai nel `.env`), l'admin gestisce gli
utenti dal pannello e reimposta le password con una password temporanea o un
link monouso, e il login è limitato per IP e username. Sulla Console/ai4auth
l'admin resta separato da docente e studente: le rotte admin rispondono 403 a
docente e studente e la voce Amministrazione non compare. La matrice è in
[Profili di installazione e ruoli admin](../docs/operations/installation-profiles.md).
Prompt Lab, Telegram, l'assistente
ChatGPT, le voci Piper e la sincronizzazione con Console non sono disponibili
nell'app. Gli installer desktop vengono distribuiti nelle Release GitHub.
Le chiamate API generali del frontend ora scelgono il backend a ogni richiesta,
tramite un handler dinamico: lo stesso bundle raggiunge la porta assegnata dal
guscio, anche dopo un riavvio. Restano la firma dell'origine e il blocco delle
rotte interne; i percorsi specifici per lo streaming mantengono i propri handler.
Le funzioni web descritte qui continuano a riferirsi all'installazione corrente.
I bundle desktop `v2.0.x` usano PostgreSQL 15 incorporato per le nuove installazioni
(layout 2, contratto 2); `v0.1.1` resta SQLite/layout 1. L'updater esegue un backup
PostgreSQL verificato (pg_dump) prima di ogni aggiornamento; import automatico dei
profili SQLite e ripristino guidato restano da integrare:
la disponibilità del runtime non completa i gate per l'uso con dati reali.

Il guscio desktop ha un pannello **Chiavi API**: inserimento mascherato,
stato configurata/mancante, salvataggio nel portachiavi del sistema e rimozione.
Il valore salvato non viene mostrato. **Testa connessione** verifica la bozza
inserita oppure la chiave salvata senza generare risposte AI; non salva la
bozza e svuota il campo. OpenAI, Anthropic, Gemini, OpenRouter, Mistral, Groq,
Cerebras e DeepSeek hanno un test remoto; gli altri fornitori indicano quando
la verifica non è disponibile. Privacy KEK è una voce riservata e
non attiva il Privacy Layer. **Applica e riavvia servizi** rende effettive
le modifiche interrompendo le richieste locali in corso. Le chiavi passano al
backend in memoria, senza file `.env`; le prove automatiche non accedono al
portachiavi reale. Restano i limiti sperimentali dell'app descritti sopra.

La [guida desktop docente](../docs/operations/desktop-teacher-guide.md) spiega
come scaricare i bundle CI Mac Apple Silicon/Intel, Windows x64 e Linux deb,
verificare SHA-256 e installare. Il pannello offre il Quick Tunnel temporaneo
con link/QR, senza dominio o Console portable. La predisposizione al tunnel
nominativo resta inattiva. Sono presenti **Aggiornamenti applicazione**
con canale stabile/beta e backup PostgreSQL verificato prima dell'update. Gli snapshot
non includono tutti i file e le chiavi. La CI produce installer e manifest come
artifact: la pubblicazione nelle Release resta da completare prima di usare
l'updater. Il token del tunnel è conservato localmente, distinto dal portachiavi
API. L'URL pubblico del tunnel viene distribuito anche al backend e al frontend
(`COUNSELORBOT_PUBLIC_ORIGIN`, pubblicato in `/runtime-config.js`): i link e i
QR che il docente condivide fuori dal pannello — iscrizione alla classe,
consiglio, URL di raccolta — puntano all'origine pubblica del tunnel invece che
all'indirizzo locale del PC; con il tunnel spento la condivisione resta
dell'origine del browser, come in produzione e portable. Le sessioni studenti
dal tunnel restano anonime finché il docente non completa l'abbinamento con
codice personale (ADR-0002 §4) dalle pagine collegate descritte sopra. Il
modello locale richiede un server
separato; la configurazione via web è raggiungibile dopo l'accesso locale del
docente. La checklist distingue
smoke automatizzati e percorsi manuali ancora bloccati; il modello DPIA docente-PC
è una bozza **[DA VALIDARE]** dal Titolare/DPO. Le pagine `/accesso-locale` e
`/logout` esistono solo con il fornitore locale e non modificano la Guida
interfaccia nelle sei lingue né i relativi screenshot.

**Abbinamento studenti dall'interfaccia (#602).** Con il fornitore locale, la
panoramica di ogni classe («Classi → Apri classe → Panoramica») contiene la
sezione **Accesso dal tunnel docente**: il docente genera il link
`/unisciti#k=…` con approvazione del docente selezionata inizialmente
(modificabile) e numero massimo di utilizzi, e
nella stessa sezione vede i dispositivi della classe. Lo studente apre il link:
il codice è precompilato dal frammento e rimosso dalla cronologia del browser,
sceglie uno pseudonimo e riceve il codice personale di 12 caratteri mostrato
una sola volta, con la conferma «Ho salvato il codice personale» prima di
proseguire; con il codice personale recupera la sessione, anche su un altro
dispositivo o dopo un cambio di indirizzo del tunnel. Uno studente in attesa di
approvazione vede il proprio stato e resta anonimo finché il docente non
approva; uno studente con sessione attiva che riapre `/unisciti` vede la
sessione invece di un nuovo abbinamento. In `/docente/dispositivi` il docente
approva gli accessi in attesa, revoca un dispositivo (con conferma, effetto
immediato) e rigenera il codice personale (il vecchio smette di valere, le
sessioni aperte restano). I messaggi sono nelle sei lingue; un codice
inesistente, scaduto, revocato o esaurito dà sempre lo stesso messaggio, e i
limiti ai tentativi mostrano solo l'attesa. Le rotte restano solo `local`: in
produzione o portable la sezione non compare e le pagine segnalano l'errore.
Nel desktop questa sezione sostituisce «Invito studenti»: non viene proposto
il codice/link web `/gruppo?g=…`, che richiede una sessione della piattaforma e
non crea l'identità locale dello studente. Con ai4auth resta l'invito web della
classe; i due percorsi non vengono mostrati insieme.

**Inviti ai colleghi e ruoli (#2 ruoli).** Dalla panoramica della classe il
proprietario (o un admin, chi già condivide oggi) invita un collega per email
con ruolo **co-docente** (permessi completi, come la condivisione di oggi) o
**tutor** (sola lettura: classe, studenti, risultati, noticing e piani, senza
modificare impostazioni, inviti, condivisioni, assegnazioni, piani, note o
contenuti del forum). L'invito resta in attesa finché un account accede con la
stessa email (confronto senza distinzione tra maiuscole e minuscole); al primo
accesso nasce la condivisione. Se l'email è già nota come account staff, la
condivisione nasce subito. L'API risponde sempre e solo «invito creato» o
«condiviso», senza errori che rivelino il resto. Il docente può elencare gli
inviti in attesa o accettati, annullare, reinviare, segnare come inviato,
elencare i co-docenti con ruolo ed email (se disponibile) e cambiare il ruolo di
una condivisione. CounselorBot non invia email: il frontend apre il client di
posta. La condivisione tutor vale solo per le richieste di sola lettura
(GET/HEAD): per POST, PUT, PATCH e DELETE il tutor è trattato come un docente
non condiviso, in tutti i moduli presenti e futuri. Fuori da una richiesta HTTP
(job, CLI) il tutor non vale. Il ruolo dell'utente (`owner`, `co_teacher`,
`tutor`) è esposto con la classe per l'interfaccia.

**Panoramica riorganizzata: persone e impostazioni (2/2).** La scheda Panoramica
di `/docente/classi/[id]` e `/admin/classi/[id]` apre con una riga di sintesi
(studenti, docenti, strumenti abilitati, piani attivi) e la sezione **In breve**
con le scorciatoie a Studenti, Strumenti, Piani, Forum e Assegnazioni. **Persone**
affianca due elenchi piatti: a sinistra codice e link della classe con copia e
l'invito studenti per email; a destra proprietario, co-docenti e tutor con ruolo,
più l'invito di un docente o tutor per email e la scelta del ruolo. Un solo form
accetta più indirizzi separati da virgola o a capo: dopo l'invito si apre il
programma di posta del docente con oggetto e testo pronti nella lingua
dell'interfaccia (nome classe, ruolo e link per i docenti; nome classe, codice e
link per gli studenti) e ogni invito viene segnato come inviato. L'elenco «In
attesa» permette di reinviare (riapre il messaggio) o annullare. Con il fornitore
locale l'invito studenti è sostituito dall'abbinamento dal tunnel e le email ai
docenti non sono proposte. Sotto, **Impostazioni della classe** raccoglie
anagrafica, «Obiettivi scritti per questa classe» e stato; la **Zona pericolosa**
(archivia o elimina la classe) resta in fondo, chiusa di default. Per un tutor
tutte le azioni di modifica sono nascoste, con l'avviso «Sei tutor di questa
classe: sola lettura»; il backend rifiuta comunque le scritture. Titoli di
sezione `h2`, elenchi semantici, focus visibile, comandi da 44 px e nessuno
scroll orizzontale a 390 px.

**Privacy dei partecipanti (#1087).** Lo studente vede solo le proprie iscrizioni e il
proprio lavoro: nessuna pagina o API gli restituisce i nomi o l'elenco dei compagni
(iscritti, inviti in attesa, note del docente, risultati, progressi dei percorsi,
presenze o prenotazioni degli altri). I gestori della classe (titolare, co-docente,
tutor in sola lettura) e gli amministratori continuano a vedere l'elenco dei
partecipanti. L'unica eccezione voluta è il forum della classe, dove restano visibili
gli autori dei messaggi. Non esiste un'opzione per classe che mostri i partecipanti
agli studenti.

**Link della classe.** Il frontend legge `GET /admin/groups/{id}/share-link`. Il
tunnel serve solo al profilo `teacher-pc`: lì il link web esiste con
`COUNSELORBOT_PUBLIC_ORIGIN` e, se manca, compare l'avviso «tunnel non attivo».
Sui server (produzione, server di scuola) l'endpoint restituisce l'origine
pubblica se configurata; quando è vuota e il tunnel non è richiesto, il link usa
`window.location.origin`, quindi l'avviso del tunnel non compare mai fuori dal
desktop docente.

È disponibile il nucleo tecnico P1 del Privacy Layer: definisce tipi, errori
senza contenuti personali e regole conservative per finalità, consenso e invio
ai modelli. Le operazioni sono ancora segnaposto che rifiutano l'esecuzione;
il nucleo non è collegato alle chat esistenti. Il filtro PII completo, la
cifratura e il gateway AI operativo richiedono i blocchi successivi. Non sono
introdotte nuove schermate o garanzie di anonimizzazione o conformità GDPR.

Per misurare i futuri rilevatori di dati personali è disponibile un corpus
sintetico italiano di contesto scolastico (blocco P2), con nomi, codici fiscali,
contatti e riferimenti a certificazioni del tutto inventati, e uno strumento di
misura per sviluppatori. Non cambia il comportamento della piattaforma né il
filtro completo delle chat; i log beneficiano delle protezioni P13 descritte sotto.

Il blocco P4 aggiunge al Privacy Layer un motore locale di pseudonimizzazione
(regole, nomi noti della classe e dell'istituto, modello GLiNER eseguito sul
computer, senza invio di testo all'esterno) che sostituisce i dati personali con
segnaposto come `[PERSONA_1]`, coerenti per tutta la conversazione e ripristinabili
solo con autorizzazione. Il motore non è ancora collegato alle chat: il filtro in
uso resta quello attuale finché il gateway AI (P6) non lo adotta.

Il blocco P5 aggiunge la cifratura a riposo (AES-256-GCM, ogni valore legato al
proprio campo, riga e interessato) e la gestione delle chiavi: una chiave radice
fornita dall'ambiente o, sull'app desktop, dal portachiavi del sistema, chiavi
separate per finalità conservate solo cifrate, identificativi pseudonimi degli
interessati e un kit di recupero protetto da passphrase. Nessun dato esistente è
ancora cifrato: la migrazione delle colonne arriva con il blocco P11. Le
password locali usano Argon2id con parametri ora fissati esplicitamente.

Il blocco P13 protegge log e diagnostica: un errore di redazione sostituisce
il testo con `[ERRORE_REDAZIONE]`, senza registrare l'eccezione originale.
I log usano anche regole e nomi contestuali del gazetteer; l'estrattore dei
questionari registra solo eventi operativi, senza punteggi o risposte.
Gli export CSV/JSON amministrativi risanitizzano anche i record storici e
omettono identificatori e campi di punteggi/risposte, anche se la redazione
conversazionale è disabilitata. Se la sanitizzazione non è disponibile, il
download è bloccato con un errore 503, senza restituire i dati grezzi.
Lo ZIP diagnostico desktop funziona offline:
omette il testo libero dei log e conserva solo timestamp, livelli, layout e
versione verificati, senza nomi di file arbitrari o percorsi personali.
Le sole regole non garantiscono il riconoscimento di nomi sconosciuti: il
filtro ML completo e il contesto delle chat richiedono ancora P6.

Il blocco P8 rende persistenti le mappe dei segnaposto: ogni valore originale è
salvato nel database solo cifrato, legato alla propria riga e all'interessato,
che compare con un identificativo pseudonimo invece dello username. Così i
segnaposto di una conversazione restano gli stessi anche dopo un riavvio. Anche
questo non è ancora collegato alle chat (gateway AI, P6).

Il blocco P11 cifra a riposo, quando l'amministratore accende
`PRIVACY_DB_ENCRYPTION`, le note del docente, i riferimenti Idea, le riflessioni
sul profilo dello studente, il testo delle chat nei log, l'email dei log (cercabile
solo tramite indice cieco) e i file di memoria della sessione. I dati già salvati
restano leggibili e in chiaro finché non vengono riscritti: il riempimento dei
record esistenti non c'è ancora.

Le correzioni P6a-c bloccano l'invio di immagini a provider esterni: OCR e
visione richiedono un servizio su loopback o su un host dichiarato fidato
dall'operatore. Il nome Ollama e un indirizzo di rete privata non bastano.
La lettura con Edge applica il filtro deterministico ai dati riconoscibili
(per esempio contatti e codici) dopo le correzioni di pronuncia; se il filtro
fallisce, la lettura si ferma. Il filtro non garantisce la rimozione di nomi,
luoghi o informazioni sensibili in prosa. Il default dell'API lettore preferisce
Piper locale quando disponibile, altrimenti Edge filtrato; il menu mantiene
la scelta esplicita Edge/Piper salvata nel browser. Il profilo desktop docente
mantiene per ora Edge filtrato, perché Piper è ancora escluso da F1-07.

Con il blocco P6 tutto ciò che il backend invia a modelli e servizi esterni
(chat, riassunti, visione, OCR, ricerca nei documenti, lettura vocale, Telegram)
passa da un unico gateway: un servizio è considerato locale solo se l'host è
fidato, testi, istruzioni, cronologia e documenti verso l'esterno vengono
filtrati insieme e ricontrollati prima dell'invio, immagini e audio non escono
e la risposta torna in chiaro solo a chi può vederla. Il filtro esterno non si
può più disattivare dalla configurazione; anche la vecchia lettura vocale della
chat ora è filtrata. Un Ollama su un host non dichiarato fidato non riceve più
testi privati per la ricerca nei documenti. Finché finalità, consensi e
autorizzazioni non sono configurati o la base resta indefinita (blocchi P7-P9), il gateway li verifica senza
bloccare e usa il filtro attuale (regole e modello NER locale); l'operatore
potrà attivare il controllo completo con `PRIVACY_GATEWAY_MODE=strict` quando
quei blocchi saranno pronti. Non cambiano schermate né percorsi. Nessuna garanzia di anonimizzazione o conformità GDPR.

All'avvio il backend controlla una volta, senza cambiare la policy, che l'host
Ollama configurato sia locale (`PRIVACY_LOCAL_HOSTS`) e che il modello NER
(`pii_ner_model`) sia installato: se manca qualcosa logga un solo errore con il
comando per correggerlo (`ollama pull …`) e lo stato in sola lettura compare in
`GET /api/admin/config/env-status` (chiave `privacy_gateway`). L'installer del
server di scuola stampa lo stesso avviso dopo l'health check. Senza host
fidato o modello le chat verso provider esterni restano bloccate come prima.

Il backend P9 aggiunge documenti versionati, finalità e scelte privacy separate
con revoca immediata. Le finalità iniziali restano inattive con base `undefined`;
le informative e le decisioni del titolare/DPO sono **[DA VALIDARE]**. Un consenso
specifico alla condivisione del taccuino autorizza soltanto il docente e la classe
scelti; la revoca non toglie l'accesso ai risultati autorizzato per la classe. Gli
invii dai vecchi moduli di gradimento/somministrazione generano osservazioni
privacy senza cambiare il flusso né abilitarne automaticamente le finalità.
Contratto e limiti in [Privacy P9](../docs/privacy/p9-consensi.md).

La UI privacy P10 è disponibile alla pagina `/privacy`, raggiungibile dalla voce
«Privacy e consensi» del menu account (anche per gli ospiti) e dall'intestazione
delle aree personali:
- ogni informativa versionata mostra titolo, versione, data, hash e il badge
  **[DA VALIDARE]** in una finestra accessibile; nessun documento viene
  pubblicato automaticamente;
- le finalità sono interruttori separati che partono spenti: si può acconsentire,
  rifiutare o revocare ogni scelta singolarmente, con l'esito riportato subito;
- la condivisione del taccuino si concede per la classe e il docente scelti e si
  revoca dalla stessa pagina; l'API restituisce il docente solo nelle scelte del
  soggetto interessato, mentre la cronologia di audit conserva il solo target
  pseudonimo `share:{classe}:{pseudonimo}`;
- la cronologia personale elenca data, finalità, bersaglio e tipo di scelta, senza
  testo libero digitato dal client;
- testi, errori e stati sono tradotti nelle sei lingue attive
  (`frontend/src/lib/i18n-privacy.ts`); i codici di errore dell'API diventano
  messaggi comprensibili e i link dei documenti sono solo relativi o http(s).

Il lavoro è descritto in [P10 — handoff](../docs/handoff/feature-privacy-p10-consent-ui.md).

Il blocco P7 introduce il livello autorizzativo granulare tra docente, studente e
amministratore (matrice §5.2 e §5.3 del Privacy Layer):
- Il docente titolare e i co-docenti autorizzati possono consultare risultati, conversazioni
  e note esclusivamente per gli studenti iscritti alla loro classe e limitatamente al periodo
  di iscrizione (`TeacherStudentGrant`). I tentativi di accesso a dati fuori ambito, a compilazioni
  svolte in altre classi o da docenti di altri istituti restituiscono `404 Not Found` per prevenire
  l'esposizione dell'esistenza di risorse altrui (protezione IDOR).
- Risoluzione della lacuna G5: nell'elenco studenti della classe, il taccuino personale e il
  modello del discente (`learner_profile`) sono ora protetti e non vengono più mostrati al docente
  senza un titolo autorizzativo specifico per la categoria taccuino.
- All'eliminazione della condivisione con un co-docente o all'uscita dello studente dalla classe,
  tutte le relative autorizzazioni decadono con effetto immediato.
- La condivisione con ruolo **tutor** è di sola lettura: visibile solo su GET/HEAD e,
  fuori da una richiesta HTTP, non vale. Ogni scrittura (impostazioni, inviti, condivisioni,
  assegnazioni, piani, note, incontri, forum) risponde come per una classe non condivisa.
- Risoluzione della lacuna G6: sul server di produzione (L1), l'amministratore tecnico accede a
  log e risultati questionario con nomi ed email pseudonimizzati. L'accesso in chiaro richiede la
  procedura straordinaria di break-glass (`POST /privacy/break-glass`), con motivazione formale,
  scadenza oraria e registrazione obbligatoria e fail-closed di un evento di audit privacy.

## Lettura dei questionari e approfondimento

Nelle chat guidate di QSA, QSAr, ZTPI, QPCS, QPCC e QAP, la descrizione dei
fattori, delle scale e dei punteggi precede il dialogo sull’esperienza personale.
Il counselor spiega in poche frasi i fattori e i punteggi che entrano in gioco,
senza una domanda di controllo in chiusura: nessun quiz o invito sistematico a
riconoscersi, raccontare episodi, analizzare abitudini o scegliere priorità
personali. Si può proseguire dalla
lettura senza una risposta personale. Il vincolo resta nei chiarimenti ripetuti,
alla ripresa, nelle continuazioni e negli approfondimenti aperti dalla lettura.

**Nomi dei fattori, mai sigle.** Nelle risposte lo studente legge il nome del
fattore («Ansietà di base», «Gestire le emozioni», «Orientamento al futuro»),
mai la sigla (A1, S1, AD1) e mai il nome ripetuto due volte: vale per QSA,
QSAr, QPCS, QPCC e QAP, anche quando il modello scrive «nome (sigla)». Se il
modello non risponde, il messaggio di riserva nomina il passo per esteso, senza
il numero d'ordine.

**Risposte senza pezzi rotti.** Quando un modello locale ragiona tanto da non
scrivere la risposta, o la tronca a metà frase perché il ragionamento ha esaurito
lo spazio, l'app riprova subito lo stesso modello senza ragionamento, prima di
passare al modello di riserva; lo stesso se nel testo italiano compaiono caratteri
cinesi o giapponesi. Una risposta tagliata dal limite di lunghezza non arriva più
allo studente come se fosse completa. Dal fondo della risposta spariscono i dati
interni rimasti a vista (blocchi JSON di note e strategie, recinti ``` aperti,
righe «---» e marcatori come [AVANZA_STEP] scritti male).

I suggerimenti visibili nei passi descrittivi riguardano il significato dei
fattori e punteggi, nelle sei lingue. I suggerimenti salvati, anche personalizzati,
restano disponibili nell’editor amministrativo; durante la descrizione la chat
mostra una selezione comune di chiarimenti al loro posto. I passi esperienziali
successivi conservano i loro suggerimenti e il dialogo personale. ZTPI mantiene
descrittivo anche il confronto con il profilo equilibrato: il dialogo personale
è disponibile nei successivi **Domande e Approfondimenti**. Nel QSA essenziale
le tre fasi restano le stesse: lettura del profilo, focus ed esempio, azione;
la scelta personale del focus avviene nell’esperienza e può essere saltata.
Savickas, Eventi, IDEA e Obiettivi conservano le proprie domande narrative.

**Tappe a scelta nei percorsi liberi (interruttore `stage_choice_ui`).** Su QSA e
QSAr, con l’interruttore acceso, le letture del profilo restano l’apertura fissa e
la sintesi la chiusura fissa; le aree centrali (sei per il QSA, cinque per il QSAr)
si possono svolgere in qualsiasi ordine. A fine tappa il counselor restituisce ciò
che è emerso e la schermata propone le tappe ancora mancanti, con il conteggio
«fatte N di M»; «Vai alla sintesi» con tappe mancanti chiede conferma una volta
elencandole. Se lo studente scrive di voler passare a una tappa precisa
(«passiamo alla dimensione sociale», «let's move on to emotions»), alla chiusura
della tappa il percorso va direttamente lì invece che alla successiva in ordine:
vale da una tappa libera e dalle tappe di apertura quando l’apertura è tutta svolta.
Il riconoscimento è deterministico, nel codice (`frontend/src/lib/guided-stage-request.ts`):
parole chiave per tappa in tutte le lingue dell’interfaccia più l’etichetta mostrata;
le tappe saltate restano mancanti. Se la richiesta di cambiare tappa ha un nome
ambiguo o non riconosciuto, compaiono i pulsanti delle tappe rimaste; «avanti»
senza nome segue l’ordine come prima. Il pannello «Percorso» separa apertura, blocco libero («Scegli tu
l’ordine») e chiusura («Alla fine»), con spunte coerenti dopo una ricarica o la
ripresa della stessa sessione (`GET /guided/progress`, solo per il proprietario).
L’elenco delle tappe libere vive nel codice (`backend/stage_layout.py`): un passo
aggiunto a mano dall’admin resta fisso. Con l’interruttore acceso anche il bot
Telegram, dopo una tappa libera, sostituisce «Prossimo passo» con un pulsante per
ogni tappa mancante più «Sintesi» e «Concludi»; la ripresa ripropone le tappe
mancanti e i callback con un id estraneo al blocco o allo strumento sono
rifiutati. Con l’interruttore spento (default) l’interfaccia, il bot e i percorsi
restano quelli di oggi; Savickas, Evento, Futuro, Obiettivo e gli altri percorsi
lineari non cambiano.

Con la chiave `stage_choice` accesa (config `experimental_directives`, spenta per
default) cambia anche ciò che il counselor sa del percorso: in una tappa libera
riceve un blocco `[STAGES]` con le tappe coperte e quelle ancora aperte (per nome,
nella lingua della risposta, senza id) e la sintesi che viene dopo, al posto di
«Next guided step». Quando la tappa ha dato abbastanza, restituisce ciò che è
emerso, ricorda che lo studente sceglie tra le tappe rimaste senza anticiparne i
punteggi e segnala la fine con `AVANZA_STEP`; non propone né apre lui una tappa.
Nelle tappe fisse e nei percorsi lineari il contesto resta identico.

Con la chiave `stage_coverage` accesa (config `experimental_directives`, spenta per
default) la sintesi di un percorso libero riceve un blocco `[STAGE COVERAGE]` con le
tappe svolte e quelle non svolte (per nome, senza id) e l’istruzione di sintetizzare
solo ciò che è emerso nelle tappe coperte: le tappe mancanti si nominano in una frase
come ancora aperte, senza leggerne punteggi o contenuti, e nessun contenuto viene
attribuito a una tappa non svolta. Il riepilogo di sessione e il PDF aggiungono la
riga «Tappe svolte / non svolte»; l’evento di log della sintesi porta `covered` e
`missing`. Con la chiave spenta, o fuori dai percorsi liberi, sintesi, report e PDF
restano quelli di oggi.

**Interessi RIASEC (O*NET Interest Profiler Short Form).** Lo strumento
`RIASEC` usa la Short Form da 60 item dell’O*NET Interest Profiler (10 per area
Realistico, Investigativo, Artistico, Sociale, Imprenditoriale, Convenzionale),
con la scala di risposta originale a cinque punti (0–4: non mi piace per niente
… mi piace molto). Il catalogo è DB-driven e il seed idempotente; gli item
ufficiali inglesi e i crediti di licenza stanno in `backend/riasec.py`. Lo
scoring è deterministico: somma dei dieci item per area (0–40) e codice Holland
a tre lettere ordinato per punteggio decrescente, con i pari meriti risolti
nell’ordine canonico R‑I‑A‑S‑E‑C. Lo studente vede l’esagono di Holland e le
tre piste più forti come spunti da esplorare, senza codice e senza etichette
di tipo; il codice a tre lettere compare solo nella vista docente dei risultati.
La lingua tedesca riprende la traduzione pubblicata della Short Form tedesca
(CC BY 4.0, Roemer, Lewis & Rounds 2023); italiano, spagnolo, francese e svedese
sono **traduzioni CounselorBot da validare**. Dalla pagina dei risultati
«Avvia la chat» apre la chat guidata RIASEC in cinque passi: patto, lettura del
profilo (totali su 40, in parole e senza codice a tre lettere), interessi più
forti, interessi meno attraenti, percorsi da esplorare. I passi sono creati alla
prima apertura, solo se mancano. Chi ha già una compilazione RIASEC salvata,
riaprendo lo strumento, sceglie «Riprendi dai dati precedenti» oppure «Compila
il questionario»; senza compilazioni si va dritti al questionario. I punteggi
sono disponibili anche con le API standard degli strumenti per lo step «Mi
riconosco?» di «Pensare al futuro».

Crediti richiesti dalla O*NET Tools Developer License: “This page includes
information from the O*NET Career Exploration Tools by the U.S. Department of
Labor, Employment and Training Administration (USDOL/ETA). Used under the O*NET
Tools Developer License (https://www.onetcenter.org/license_tools.html). O*NET®
is a trademark of USDOL/ETA. CounselorBot has modified all or some of this
information. USDOL/ETA has not approved, endorsed, or tested these
modifications.” Fonte: O*NET Interest Profiler Short Form (v1),
https://www.onetcenter.org/IPSF.html.

**«Pensare al futuro» (FUTURO).** È il percorso guidato di orientamento
formativo. Sette passi maieutici — patto, cosa mi accende,
come guardo il futuro, mi riconosco?, il mondo che vorrei, tre possibili visioni,
un primo passo — in sei lingue, senza voti, etichette o diagnosi e con scelte
reversibili. L'età e la scuola, se la persona le indica nel patto, calibrano il
linguaggio; i risultati dei questionari restano contesto implicito e non vengono
riassunti. Al passo 3 il modello propone card private di punti di forza
(reali, affini, opposti o distrattori) e al passo 5 tre scenari narrativi.
Ogni visione appare in una scheda con un racconto breve e due passi possibili.
Le schede arrivano complete: il testo visibile resta essenziale e i blocchi
etichettati degli scenari (con fence o tag, `futuro_scenari`/`futuro_scenarios`)
vengono letti e nascosti, senza residui nella chat. La persona può scegliere e
modificare le schede. Al passo 6 la chat
**propone** di salvare il primo passo come obiettivo personale, ma la scrittura
avviene solo su azione esplicita con l'API degli obiettivi esistente. La lettura
«Come pensa il futuro» è descrittiva, con citazioni verificate, visibile allo
studente proprietario e ai docenti della classe; entrambi possono aggiungere
note append-only, senza modificare quelle altrui. Nell'interfaccia le card sono
selezionabili da tastiera (il tipo reale/affine/opposto/distrattore non compare
mai), gli scenari si scelgono o si modificano prima dell'invio, la bozza di
obiettivo si salva solo con «Salva come obiettivo». La lettura compare nella
pagina Compilazioni dello studente per le sessioni FUTURO e nella scheda
docente «Pensare al futuro» della pagina classe. Dettagli, blocchi strutturati,
API e autorizzazioni in
`docs/operations/pensare-il-futuro.md`.

**Passo «Strategie e consigli».** Nei percorsi a fattori (QSA, QSAr, ZTPI,
QPCS, QPCC, QAP) dopo la sintesi c'è il passo «Strategie e consigli» (sei
lingue), prima di **Domande e Approfondimenti**. I passi sui fattori e le
sintesi analizzano soltanto: se lo studente chiede una strategia prima, il
counselor gli dice in una frase che arriverà in «Strategie e consigli», senza
darla subito e senza parlare di un altro incontro o di un altro giorno, e
continua l'analisi. Se durante un approfondimento lo studente chiede di andare
avanti, la sua richiesta vale come scelta e il percorso avanza. Nel passo nuovo il counselor propone di sua iniziativa
strategie per i fattori da migliorare e le dà anche su richiesta, senza limite
di una per risposta: una azione concreta per ogni fattore su cui lavorare,
dal catalogo delle strategie certificate o, se per un fattore non ce n'è una,
dalle strategie approvate di supporto. Nello stesso passo propone letture:
si possono proporre e citare le opere del catalogo delle letture certificate e
i documenti trovati per il turno, mai titoli a memoria. **Domande e
Approfondimenti** resta la fase delle domande libere: lì una strategia arriva
solo se lo studente la chiede. Il riconoscimento della richiesta legge solo il
messaggio dello studente (non le istruzioni del passo che il sito e Telegram
reinviano), riconosce le richieste di strategie nelle sei lingue, compresa la
domanda suggerita dall'app, e vale per la web chat e per Telegram. Il passo
entra una volta negli impianti già popolati, dopo l'ultimo passo del percorso:
gli altri passi non cambiano id né posizione, quindi le sessioni in corso
riprendono da dove erano; l'amministratore può modificarne il prompt dal pannello
dei prompt per passo (`prompt_strategies` e il prompt del passo) o toglierlo.
Le letture di prova certificate al primo avvio sono 15 saggi e articoli del
catalogo su studio, motivazione, orientamento e competenze strategiche
(`backend/strategies_step.py`); romanzi e film restano in bozza.

**Contenuti dei percorsi allineati (#751).** Nella chat guidata QPCC i fattori
del passo li dichiara solo il codice: i prompt fissi di intervista e sintesi non
elencano più le dieci scale come «correnti». La sintesi Savickas di riserva usa
solo azioni e scadenze concordate, senza piano fisso a 7, 30 e 90 giorni. Nel
percorso Obiettivo docenza la bozza dell'obiettivo descrive le attività per la
classe, la prova e il criterio; in Obiettivo studio restano primi passi e piano
se-allora. La scheda QPCC della Primi passi / Riprendi il filo è solo descrittiva (cosa guarda, cosa si
ottiene, quando serve, cosa non fa) e la riga dei fattori elenca le dieci scale
senza il contratto dell'intervista. Al primo avvio le schede salvate rimaste alla
struttura vecchia (QPCC a «cinque aree», Obiettivo studio e docenza a «sette
passi») prendono il testo attuale; una scheda riscritta poi dall'admin resta com'è.
Nell'Assistente (collezione competenze) strumenti, lingue e requisiti
dell'analisi combinata (almeno 2 tra QSA, QSAr e ZTPI) sono generati dal codice;
il contesto salvato tiene solo le attribuzioni. La domanda suggerita sugli ambiti
di competenza strategica non ne indica più il numero, nelle sei lingue. I prompt
cambiati (`prompt_qpcc_interview`, `prompt_qpcc_summary`,
`site_chat_platform_context`) si riallineano con «Allinea prompt di fabbrica»,
anche dove erano stati personalizzati.

Le pagine di questa zona (`/questionario`, `/somministrazione`, `/strumenti/[id]`,
pQBL, selettore del counselor e somministrazione in app) usano i token semantici
e le primitive `Button`, `Card` e `Callout` (audit UI 2026-10-30, zona 1):
spaziature su griglia di 8, due soli pesi, niente maiuscolo né sfocature, campi e
comandi alti almeno 44px. Testi, passi e comportamento non cambiano.

Il questionario di `/somministrazione` è piatto: ogni domanda è un gruppo con filetto
in alto e testo visibile come legenda, la scala è una riga di opzioni dove solo la
selezionata ha lo sfondo, l'avanzamento è una barra con filetto sotto, e campi,
etichette di stato e link usano `Field`, `StatusBadge` e `ButtonLink`. Risposte,
bozza e comportamento non cambiano.

## Presentazione, attività e navigazione

Dopo l'accesso la radice `/` porta all'area del proprio ruolo: docenti, ricercatori
e amministratori all'**Area docente** (`/docente`), tutti gli altri all'**Area
studente** (`/profilo`). Al **primo accesso** (onboarding non ancora concluso,
`account_preferences.setup_completed` falso) lo studente arriva invece alla
**Presentazione** `/?view=intro`; chi entra da un link o invito di classe
(`/gruppo?g=...`, `/unisciti`, invito e-mail) arriva alla vista di **quella
classe** in `/profilo`, impostata dal selettore di classe. Docenti, ricercatori e
amministratori restano all'Area docente. Gli accessi successivi non cambiano e un
`next` esplicito e validato ha sempre la precedenza. Lo stesso vale per i vecchi indirizzi `/?view=home`,
`/?view=questionnaires` e `/strumenti`: conservano gli altri parametri della query
e l'eventuale ancora e scelgono l'area in base al ruolo. `/strumenti` non è più un
reindirizzamento permanente, così il ruolo viene risolto a ogni visita. La
**Presentazione** resta raggiungibile da «Presentazione» nel menu Area o da
`/?view=intro`; i suoi collegamenti portano all'Area studente.

La presentazione offre quattro ingressi illustrati: **Primi passi / Riprendi il filo**, **Analisi
questionari**, **Percorsi guidati**, **Area studente e strumenti**. La Primi passi / Riprendi il filo
consiglia da quale strumento partire e non somministra questionari né produce
punteggi; le schede di ripresa includono il forum non letto dello studente, ma i dati
del forum (titoli, post, letture) restano nell'interfaccia e non entrano mai nel prompt
della chat né in altri contesti IA, RAG, PDF o export;
«Analisi questionari» apre il **taccuino** (`/profilo/taccuino`),
«Percorsi guidati» la sezione omonima del catalogo (`/profilo#tools-guided`) e
«Area studente e strumenti» il catalogo (`/profilo#profile-instrument-catalog`);
il collegamento secondario «Vedi tutte le attività e i percorsi» apre l'Area
studente (`/profilo`). Non c'è una pagina `/strumenti` condivisa: resta un
reindirizzamento temporaneo all'area del ruolo. Nella home dell'Area studente l'intestazione viene prima del selettore di classe, e le sezioni sono separate da un filetto di 2 px ben visibile e da più spazio. Nell'Area studente la Primi passi / Riprendi il filo è una riga piatta come le altre voci del
catalogo (senza riquadro), come il collegamento «Cambiamenti» in Il mio profilo.
Le righe d'ingresso mostrano al passaggio una linea sotto la riga; l'albero degli
obiettivi è un elenco di righe con rientro, senza riquadri; la scheda «Panoramica»
della classe offre i quattro accessi rapidi come righe piatte. Un indirizzo
inesistente mostra una pagina «Pagina non trovata» e un errore imprevisto una
pagina con «Riprova», entrambe con il ritorno alla propria area.
Subito sotto,
un riquadro illustrato in evidenza, **Dicci com’è andata**, apre il **Questionario di
gradimento** (`/questionario`), tradotto nelle sei lingue; chi non ha ancora
effettuato l’accesso lo trova sotto il pulsante «Accedi a CounselorBot». Il
questionario non è più nella barra di navigazione né nel pannello Menu.
L’illustrazione del riquadro è decorativa: il titolo e la descrizione accanto ne
portano il significato, anche per gli screen reader.

**Sottopagine delle aree senza schede annidate (#867).** `Card` ha una variante
piatta (`variant="flat"`): niente riquadro, ombra o sfondo, solo un filetto in alto e
spazio verticale. La usano le sottopagine di impostazioni della classe, compilazioni,
incontri, dispositivi e piani della classe dello studente, così non annidano più schede
riquadrate; finestre di dialogo, campi dei moduli e avvisi mantengono il loro riquadro.
Hanno ora l'intestazione illustrata dell'area: Dispositivi (nuova voce `dispositivi`
dell'Area docenti, con le sue briciole di pane), Orientamento del docente, Cambiamenti
e il forum di classe dello studente.

**Sottopagine dello studente piatte (#956).** Compilazioni, taccuino, portfolio,
orientamento, analisi combinata, classi, Telegram, tavolo, cambiamenti e API personali
dell'Area studente (e «Da riprendere» nella home) seguono l'aspetto piatto: `Card`
piatta, righe con filetto al posto dei riquadri annidati, etichette di stato come
`StatusBadge`, campi con i componenti condivisi, avvisi con `Callout`. Il riquadro
tratteggiato «in arrivo» del catalogo è una sezione con voci disabilitate; l'ingrandimento
delle immagini del portfolio è una finestra di dialogo standard. Nessun cambio di
comportamento.

**Elenchi docente piatti (#868).** `/docente/classi` (e le classi di un istituto) elenca
ogni classe come voce dell'elenco condiviso (nome, stato, codice, partecipanti, scuola,
proprietario) invece di un riquadro con ombra; la copia del codice e le scorciatoie alle
schede restano nella pagina della classe. Gli istituti e le assegnazioni usano la `Card`
piatta per ogni riga; moduli e finestre di dialogo non cambiano.

**Somministrazioni piatte (#873).** `/docente/somministrazioni` (e la stessa scheda
in `/admin`) segue l'aspetto piatto: intestazione e contatori senza riquadri, ogni
somministrazione e il modulo di creazione/modifica separati da un filetto (`Card`
piatta), le sezioni del modulo divise da filetti invece che da riquadri annidati,
codice, note e link/QR senza box colorati. Campi, badge di stato e avvisi restano
invariati; nessun cambio di comportamento.

**Forum e Cambiamenti piatti (#876).** Il forum di classe (elenco argomenti, discussione,
registro, coda di moderazione) e `/profilo/cambiamenti` usano la `Card` piatta: sezioni
separate da filetti, nessun riquadro dentro un riquadro (modifiche, riflessioni e assistente
senza box). Compositore, campi, finestre e avvisi restano invariati; nessun cambio di comportamento.

**Forum in un punto unico (#1089, dicembre 2026).** Nella home dell’Area studente e
dell’Area docenti compare la voce «Forum delle classi», che apre `/profilo/forum` o
`/docente/forum`: un solo elenco dei forum delle classi a cui si appartiene (per lo
studente le classi in cui è iscritto; per il docente quelle di cui è titolare o
co-docente), ognuno con il collegamento al forum della classe e, se il dato esiste già,
il badge dei non letti. I tab Forum dentro la classe e le scorciatoie esistenti restano.

**Flashcard e strumenti visivi piatti (#875).** `/profilo/flashcard` mostra mazzi ed
editor delle carte come `Card` piatte separate da filetti, senza riquadri con ombra;
«Aggiungi carta», il riepilogo di fine sessione e l'elenco vuoto non sono più box.
Negli strumenti visivi (azioni, carte, confronto) la guida «Come si usa», i moduli di
creazione, le colonne e i mazzi sono divisi da filetti invece che da riquadri annidati.
La carta in studio, le carte del tavolo, campi e finestre di dialogo mantengono la loro
forma; nessun cambio di comportamento.

**Strumenti visivi e flashcard senza riquadri (#958).** `/profilo/azioni`, `/carte`,
`/confronto`, `/timeline` e `/profilo/flashcard` non hanno più il pannello con ombra né
gli articoli riquadrati: azioni, opzioni di confronto e tappe della linea del tempo sono
righe divise da filetti. Campi di testo, elenchi e aree di testo usano i componenti
standard (`Input`, `Select`, `Textarea`), lo stato delle carte è un'etichetta
`StatusBadge`, e la scelta dell'immagine e il nuovo mazzo sono finestre `Dialog`. Le
carte restano oggetti con bordo; nessun cambio di comportamento.

**Piani operativi del docente piatti (#950).** La pagina `/docente/piani-operativi`
(elenco dei piani, editor, modelli e avanzamento) non ha più riquadri né card dentro
card: sezioni piatte con filetto, righe dell'elenco separate da filetti, campi con i
componenti condivisi (`Field`, `Input`, `Select`, `Textarea`), stato del piano con
`StatusBadge` e riquadro di modifica dello stato di uno studente come `Callout`.
Comportamento, API e testi non cambiano.

**Primitive condivise nelle pagine minori del docente (#960).** Le pagine
`/docente/dispositivi`, `/docente/istituti`, `/docente/assegnazioni`,
`/docente/materiali`, `/docente/strategie`, `/docente/somministrazioni` e
`/docente/orientamento`, più il forum di classe e il tavolo, usano i componenti
condivisi al posto delle classi scritte a mano: i campi sono `Input`, `Select` e
`Textarea` con l'etichetta di `Field`, le pillole di stato sono `StatusBadge`, gli
avvisi sono `Callout` e la finestra «Nuova assegnazione» è il `Dialog` condiviso
(stessa apertura e chiusura, il focus torna al comando che l'ha aperta). I comandi
primari del tavolo passano a `Button`; le tinte dei pezzi del tavolo restano perché
distinguono oggetti pari-grado. Nel forum di classe i colori grezzi (`slate`,
`indigo`) diventano i token semantici dell'app. Nei pannelli di amministrazione
riusati dalle pagine del docente (letture certificate, strategie, somministrazioni,
studenti dei piani) cambiano solo campi, pillole, ombre e `outline-none`: raggi e
forma dell'admin restano invariati. Nella pagina dei piani operativi i bottoni
secondari passano alla taglia normale e le pagine privacy e consiglio di classe
usano un solo peso di testo. Comportamento, API, testi e `data-testid` non cambiano.

**Pagine isolate piatte: Primi passi / Riprendi il filo, Assistente, gradimento, Guide, strumenti e somministrazione (#959).**
Le pagine fuori dalle aree seguono l'aspetto piatto delle aree. In `/filo` le
sezioni (intestazione, bivio iniziale, ripresa, conclusione, suggerimenti) sono `Card`
piatte e resta un solo riquadro, il pannello della conversazione. In `/assistente` il
trascritto è l'unico riquadro: scrittura e anteprima del documento non hanno più ombra
né bordo, e «Accedi» usa il pulsante-link condiviso. `/questionario` (gradimento) elenca
passi e domande come `Card` piatte con titoli `text-lg`, i campi sono `Field` con
`Input`, `Select` e `Textarea`, e la conferma finale è un `Callout` di successo. In
`/guide` i gruppi di argomenti diventano sezioni con filetto e righe, la scheda e
«Argomenti correlati» non sono più riquadri con ombra, la ricerca è il campo condiviso e
«Apri» è il pulsante-link.

**Conversazione in streaming in Primi passi / Riprendi il filo.** Le risposte
arrivano progressivamente e lo stesso pulsante d'invio diventa «Ferma la
risposta»; il trascritto segue il fondo solo se il lettore è già lì, così chi
risale a rileggere non viene riportato giù. Il composer usa il fondale standard
delle altre chat e l'intestazione interna mostra solo il nome dello strumento.
Sotto ogni risposta del modello ci sono 👍/👎, registrati con lo stesso
meccanismo delle altre chat; l'endpoint non in streaming resta disponibile per
gli altri usi.

Nella scheda di uno strumento (`/strumenti/[id]`) i due avvisi colorati diventano
`Callout` con la loro azione, codice e password del sito esterno sono valori in
`font-mono` senza riquadri e la nota finale è una sezione con filetto. In
`/somministrazione` la griglia di riquadri diventa un elenco a voci con l'illustrazione
dello strumento e il numero di item; lo strumento non disponibile resta visibile come
riga con `StatusBadge` e le lingue certificabili, invece di sparire. Nel questionario
di somministrazione le tre teste (esito, introduzione, dati della somministrazione)
sono `Card` piatte, mentre domande e barra di avanzamento restano invariate.

Nei passi dei piani operativi le cinque sezioni di `/profilo/piani-operativi/[pathId]/[stepId]`
sono `Card` piatte, con i campi di codice e password `Field`/`Input`, le credenziali
dell'istituto come valori in chiaro senza riquadri e il link al sito esterno come
pulsante-link; nel colloquio sui risultati lo storico dei tentativi è un elenco a
filetti e la scelta dei risultati un `Select` con etichetta. In `/counselor` i filtri per
approccio sono bottoni con il raggio dei controlli invece delle pillole e il riquadro
della ricerca è piatto.

In `/unisciti` e `/telegram-link` i campi usano `Field`/`Input` e il titolo è
l'intestazione di pagina condivisa; il link profondo al bot è un pulsante-link e il
codice manuale è testo in `font-mono` senza riquadro. I moduli isolati di `/unisciti`
(abbinamento, recupero, codice personale) restano riquadri, come i messaggi di stato
delle schede strumento. Comportamento, API, testi, chiavi di traduzione e `data-testid`
non cambiano.

**Attività assegnate: chiare per lo studente (#989).** Per lo studente i piani
operativi si chiamano **Attività assegnate** (voce dell’Area studente, intestazioni,
Guida); l’indirizzo resta `/profilo/piani-operativi` e il docente continua a vedere
«Piani operativi». La home `/profilo` mostra per ogni piano solo il blocco **Da fare
adesso** (attività consigliata, stato e l’unico pulsante pieno) con il link «Vedi
tutte le attività assegnate»; se il caricamento fallisce compare un avviso con
«Ricarica» invece di nascondere il piano. In `/profilo/piani-operativi` ogni card
dice «Attività assegnate · classe …» (senza maiuscolo), una frase per lo studente
(ordine consigliato ma libero), «1 su 4 attività completate» (senza percentuale), il
blocco Da fare adesso e poi righe compatte: numero o spunta, titolo, uno di quattro
stati sempre a parole (**Da fare**, **Da finire**, **Completata**, **Non ancora
disponibile**) e una sola azione testuale. Toccando il titolo si aprono i dettagli:
nota del docente, regole, incontro, date in formato leggibile (mai ISO grezzo),
«Segnata dal docente» / «Segnata da te» (il rilevamento automatico non si mostra),
ripetizione come link e le volte precedenti. L’analisi appare come «Conversazione
guidata sui tuoi risultati (strumento)» invece dell’etichetta dell’editor. Un piano
completato è chiuso con «Hai completato tutte le attività di questo piano» e resta
apribile. Senza piani la pagina invita a usare gli strumenti dell’Area studente.
Nell’attività di chat e analisi il titolo del passo è l’`h1`; nell’analisi il pulsante
dice «Inizia la conversazione» o «Continua la conversazione»; il riepilogo finale
della chat del piano è piatto. Date doppie e conferma prima di ripetere sono fuori
da questo cambio.

**Piani operativi dello studente piatti (#918).** I piani in cima a `/profilo` e in
`/profilo/piani-operativi` sono `Card` piatte separate da filetti: classe come
etichetta di testo, titolo, avanzamento, poi le tappe come righe divise da filetti invece
che da riquadri colorati. Lo stato della tappa usa i colori del binario di percorso
(ocra per quella attuale, indaco per le completate, grigio per le successive) e una
piccola riga di stato («Prossimo passo», «In corso», «Completato», «Non disponibile»); lo
storico dei tentativi è un elenco a filetti. Nella pagina dell'attività di una tappa
(`/profilo/piani-operativi/[pathId]/[stepId]`) la barra con «Indietro» e «Salva ed esci»
non è più un riquadro. Pulsanti, campi e avvisi restano invariati; nessun cambio di comportamento.

**Campi, pulsanti e finestre condivisi (#923).** La palestra di prova del docente
(`/docente/taccuini-prova`: taccuini, chat in prova, repertorio di profili) e gli obiettivi
personali (finestra dell'obiettivo e catalogo) usano campi, pulsanti e finestre di dialogo
comuni: etichetta sopra il campo con il suggerimento collegato, stessa altezza e bordo
per tutti i campi, pulsanti «Riprova», «Salva», «Annulla», «Genera» e «Aggiungi» con
l'aspetto standard, finestre a tutto schermo sul telefono con un velo che si adatta al
tema scuro. Esc e il tasto chiudi funzionano come prima; nessun cambio di comportamento.

**Pulizia dei token visivi piatti (#922).** Le ombre fuori dai tre token (bordi di
finestre, popover, menu e messaggi) usano `shadow-card`, `shadow-pop` o `shadow-modal`;
le bolle di chat non hanno più ombra. Le altezze tattili di 44 px si scrivono con i token
`h-control`, `min-h-control` e `min-w-control` invece che con `[44px]` al call-site. I
testi sotto `text-xs` (`text-[11px]`, `text-[10px]`, `text-[9px]`) diventano `text-xs`;
`text-2xs` resta per codici e contatori. I simboli testuali usati come icone (frecce e
triangoli) sono sostituiti da `ArrowLeft`, `ArrowRight` e `ChevronDown` di `lucide-react`.
Nessun cambio di comportamento.

**Riquadri IDEA e introduzione della chat sui colori del brand (#927).** Sul telefono la mappa e i rami di IDEA si aprono da **Opzioni della conversazione → Mappa e rami**, nello stesso pannello a dialogo del desktop.  Il percorso IDEA
(barra dei rami, albero dei rami, mappa, fonti e pannello laterale) e il riquadro
introduttivo della chat guidata non usano più la seconda tinta teal: sfondi, bordi, testi,
barre di avanzamento e caselle passano ai token del brand (petrol), le parti di
eliminazione al rosso di stato `danger`, così restano leggibili anche in tema scuro (il
teal non aveva valori per il tema scuro). Il riquadro introduttivo è il `Callout`
condiviso, con la stessa icona, gli stessi testi e gli stessi pulsanti («Apri la guida»,
«Ho capito»); i comandi principali di ricerca e salvataggio usano `Button`. Nessun cambio
di comportamento.

**Avvisi, titoli e campi nelle aree (#931).** Gli avvisi scritti a mano (errori di
caricamento con «Riprova», conferme, suggerimenti del Noticing, la zona di cancellazione
della classe, il link e la password del Consiglio) passano al `Callout` condiviso in
Profilo, Portfolio, Flashcard, strumenti visivi, Percorso pQBL, Catalogo, Orientamento del
docente, schede della classe e pannelli admin; restano fuori solo gli avvisi che portano
azioni o campi (conferma di revoca dispositivo, schede di accesso agli strumenti, banner di
anteprima del ruolo). I campi admin e la ricerca del Profilo non tolgono più il contorno di
focus (resta l'anello globale). I titoli del forum sono `text-lg font-semibold`, quello
dei profili studenti di prova `text-lg`; descrizioni e aiuti di taccuini, chat e repertorio di
prova sono `text-sm`. Nessun cambio di comportamento.

**Orientamento del docente e Catalogo obiettivi piatti (#870).** `/docente/orientamento`
e `/docente/catalogo-obiettivi` seguono l'aspetto piatto: categorie, contenuti e proposte
del catalogo sono righe separate da filetti (non più riquadri), i moduli di modifica e
di assegnazione non hanno bordo né sfondo, e il catalogo usa la `Card` piatta. Menu di
azione, campi e avvisi (come quello di errore) mantengono i loro riquadri; nessun cambio
di comportamento.

**Gerarchia del Catalogo obiettivi, lato server (#906).** Le proposte del catalogo possono
avere genitori e figli come gli obiettivi personali: tabella `goal_catalog_edges` (creata
all'avvio), `parent_id` alla creazione (`POST /teacher/goal-catalog`), aggiunta e rimozione
di un genitore con `POST /teacher/goal-catalog/{id}/parents` e
`DELETE /teacher/goal-catalog/{id}/parents/{parent_id}?version=N` (controllo della versione,
cicli rifiutati con 422). Solo l'autore (o un amministratore) collega proposte dello stesso
autore. Ogni proposta tiene la propria visibilità: un figlio pubblicato resta visibile anche
sotto un genitore in bozza. `GET /teacher/goal-catalog` restituisce `parent_ids` limitati alle
proposte che il docente vede; il catalogo per gli studenti non cambia. Albero e mappa nella
pagina arrivano con #907.

**Albero e mappa del Catalogo obiettivi (#907).** `/docente/catalogo-obiettivi` offre tre
viste: Elenco (come prima), Albero e, su computer, Mappa; la scelta resta nel browser
(`cb_catalog_view`). Albero e mappa riusano `GoalTree` e `GoalMap` degli obiettivi personali
tramite l'adattatore `catalogGoals` (`frontend/src/lib/goal-network.ts`), senza conteggio
dei sottobiettivi raggiunti e senza visibilità ereditata. Toccare una proposta apre il modulo:
in modifica se è propria (o per l'amministratore), altrimenti come duplicato. Il «+» di una
propria proposta crea una sottoproposta collegata. Nel modulo di modifica la sezione «Serve a»
elenca i genitori con il pulsante per staccarli e un menu per aggiungerne uno tra le proposte
dello stesso autore (escluse sé stessa, le discendenti e i genitori già presenti); se il server
rifiuta un ciclo, compare il messaggio dedicato.

**Destinatari nel Catalogo obiettivi (#904).** `POST /teacher/goal-catalog` accetta il
`session_id` di una chat `OBIETTIVO_DOCENZA` del docente (404 se non è sua) e copia nella tabella
`goal_catalog_targets` (creata all'avvio) le classi, gli studenti e i profili studenti di prova dello
snapshot, riverificati in quel momento. Le risposte per l'autore o un amministratore portano
`targets` e una nota leggibile `target_note`; le altre risposte e `/user/goal-catalog` no.

**Obiettivi destinati in classe, studente e profilo studente di prova (#905).** Un blocco di sola lettura
«Obiettivi scritti per …» mostra le proposte del catalogo (non archiviate) destinate a quella
classe (scheda Panoramica della classe), a quello studente (scheda dello studente aperta in
«Partecipanti e risultati») o a quel profilo studente di prova (`/docente/taccuini-prova/[id]`), con
titolo, stato e descrizione e il link al catalogo. Legge `GET /teacher/goal-catalog/targeted`
(`group_id`, `group_id`+`username` o `practice_notebook_id`): solo le proposte dell'autore (un
amministratore vede tutte), classe visibile al docente, profilo studente di prova suo. Gli altri docenti
della classe vedono un elenco vuoto, gli studenti nulla. Le chat di prova di un profilo studente di prova
ricevono nel blocco `[PROFILE]` un riquadro `[TARGETED GOALS]` (in inglese, al massimo cinque
obiettivi: titolo, descrizione, criteri) così il docente può simulare l'obiettivo. Corretto anche
un difetto: nelle chat di prova il taccuino dello studente simulato non entrava nel prompt, perché
l'avviso `[SIMULATION]` cita `[PROFILE]` e il controllo anti-duplicati lo scambiava per il blocco.

**Studiare da un PDF senza schede annidate (#874).** `/profilo/pqbl` usa solo la
`Card` piatta: impostazione, generazione, introduzione, domande, riepilogo, test finale
e risultati sono sezioni separate da un filetto. Nel riepilogo i tre numeri sono cifre
semplici e i punteggi per competenza un elenco separato da filetti; le icone dei titoli
non hanno più il riquadro colorato. Restano riquadrati l'area di caricamento del PDF, i
pulsanti di risposta, i riscontri delle risposte e gli avvisi. Il progresso salvato nel
browser e il flusso non cambiano.

**Illustrazioni degli strumenti (#863).** Ogni strumento ha un’illustrazione piatta
in SVG (QSA, QSAr, QPCS, QPCC, ZTPI, QAP, Savickas, eventi e obiettivi di studio e
professionali, obiettivo di docenza, idea), con colori chiari e scuri tramite le
variabili `--i-*`. Gli strumenti dinamici o sconosciuti ricadono su un’illustrazione SVG
della categoria (questionario o percorso). Dal #934 anche ogni voce dell’Area personale
e dell’Area docenti (elenco e intestazione della pagina) ha un’illustrazione SVG nello
stesso stile: classi, obiettivi, piani, taccuino, libreria, profili studenti di prova, ecc.
Nessuna voce d’area usa più immagini PNG. Sono decorative (`aria-hidden`) e non cambiano ancora alcuna pagina: le
usano le schede successive della mappa #861. Nell'Area studente
viene prima la Primi passi / Riprendi il filo, poi le analisi dei questionari, i percorsi guidati e l'Area
personale e strumenti. QSA, QSAr, ZTPI, QPCS, QPCC e QAP restano nelle analisi
anche con categorie storiche errate; i percorsi standard restano tra i percorsi
guidati e gli strumenti personalizzati seguono la categoria configurata.
Nella vista di classe, se lo studente appartiene a una classe con almeno un piano
operativo pubblicato, l'Area studente mostra i piani sotto il titolo,
chiusi inizialmente e apribili singolarmente. Il catalogo degli strumenti rimane
visibile sotto i piani. **Riprendi un’attività** è in fondo, con l’immagine del puzzle;
le attività interrotte sono raggiungibili anche dalla navigazione.
I vecchi link `/?view=questionnaires` e `/?view=home` portano all'area del ruolo,
come la radice; `view=home` prevale su un vecchio parametro `view`. Non esiste più
una pagina comune degli strumenti separata dall'Area studente: il catalogo
«Attività e percorsi» è solo quello dell'Area studente. Le schede
`/strumenti/<codice>` restano ai loro indirizzi e avviano lo strumento con
l'esperienza studente; il collegamento «Vai agli strumenti» dopo un invito
`/gruppo?g=...` apre il catalogo dell'Area studente. Al primo accesso l'invito
porta direttamente alla vista di quella classe in `/profilo`, senza passare dal
catalogo. Chi non ha effettuato
l'accesso vede la scheda di accesso e, dopo l'accesso, torna alla pagina richiesta. La pagina `/login` con ai4auth
torna alla radice (dove il ruolo sceglie l'area) o al percorso interno `next`,
mai a una pagina riservata come `/admin`.
Le pagine raggiungibili da un invito o da un consenso (`/gruppo`, `/consiglio/<codice>`, `/privacy`) hanno lo stesso aspetto piatto delle aree: sezioni separate da un filetto, colori dai token, bottoni da 44 px, finestra dei documenti privacy con la finestra condivisa.
Sotto la Primi passi / Riprendi il filo, **Consigliati per te** propone fino a tre strumenti:
prima quelli con una chat in pausa, poi quelli indicati dall'ultima Primi passi / Riprendi il filo, esclusi
gli strumenti già compilati; senza questi segnali la sezione non compare.
**Elenco piatto degli strumenti (#864).** Consigli, «Analisi questionari» e
«Percorsi guidati» usano lo stesso elenco delle pagine personali: illustrazione
dello strumento, nome, descrizione e freccia, senza schede e senza filtri a pillola.
Sotto la descrizione una riga piccola dice «Compilato il…» o «In pausa dal…».
Ogni voce apre la pagina dello strumento `/strumenti/<codice>`, che ora ha
l’illustrazione, il pulsante di avvio («Analizza i risultati» o «Avvia il
percorso», con l’esperienza studente come prima) e, in italiano, **Compila sul
sito** con le credenziali e la compilazione in app quando è disponibile. Un consiglio
con una chat in pausa riprende direttamente la chat. Anche la pagina dello strumento,
se lo studente ha una chat guidata in pausa di quello strumento, mette come azione
principale **Riprendi la chat** (la più recente, al punto dove si era fermato, con
«In pausa dal…») e lascia l’avvio come azione secondaria per un nuovo percorso; con
più chat in pausa un link «Altre chat in pausa» porta a Area personale › Da
riprendere. Senza login o senza chat in pausa la pagina resta com’era. In fondo restano gli strumenti
**In preparazione** e, nelle lingue senza questionari, l’avviso con il passaggio
all’inglese; l’avviso della chat in pausa resta un avviso.

La presentazione, l'Area studente, le pagine pubbliche (`/guide`,
`/guide/dati-riservatezza`, `/privacy`, `/unisciti`, `/login`, `/accesso-locale`,
`/telegram-link`) e la barra di navigazione con i suoi menu usano i token
semantici e le primitive `Card`, `Button` e `PageHeader` (audit UI 2026-10-30,
zona 3): spaziature su griglia di 8, due soli pesi, niente maiuscolo, controlli
alti almeno 44px. L’eliminazione di un’attività da riprendere chiede conferma
nella riga stessa invece che con la finestra del browser; il banner
dell’anteprima di ruolo usa i colori di avviso. Testi, passi e comportamento non
cambiano.

L’interfaccia non usa emoji né segni testuali come «+», «→» o «✓» nelle etichette:
ogni simbolo è un’icona SVG (lucide-react). Le azioni dal significato evidente
(aggiungere una strategia, modificare, eliminare, archiviare o ripristinare,
ricaricare, spostare, chiudere) sono pulsanti a sola icona, con nome accessibile
e suggerimento (tooltip) tradotti nelle 6 lingue; le azioni principali di pagina
e le conferme distruttive mantengono un’etichetta breve.

Non esiste più una categoria “Allenamento”. **Studiare da un PDF** è nell’Area
personale, accanto alle Flashcard. Il catalogo non contiene più il riquadro
“Counselor · Come procediamo” né “Rivedi la presentazione iniziale”. Il comando
indietro e la navigazione permettono di tornare alle pagine precedenti.

Da 1024 px la testata mostra per primo il selettore **Area**: per chi ha fatto
accesso include **Presentazione** e **Area studente**, e aggiunge **Area docente**
e **Area amministrazione** secondo il ruolo. Presentazione apre la pagina iniziale
anche quando si è già nell'Area studente.
Il selettore mostra il nome dell’area in cui ci si trova (per esempio «Area
docente» dentro `/docente`). Seguono le icone di **Primi passi / Riprendi il filo**,
**Assistente** e **Guida**: il nome appare come suggerimento al
passaggio del puntatore o al focus ed è disponibile agli screen reader.
A destra, separato, il gruppo della conversazione (strumento scelto, counselor,
Un errore transitorio durante l’aggiornamento dell’elenco non cancella le sessioni già mostrate: restano visibili accanto a **Riprova**. **Riprendi un’attività** quando ci sono attività da riprendere) e il menu
dell’account sotto il nome: il nome e l’email non sono un link (l’unico ingresso a
`/profilo` è «Area studente»), poi **Servizi piattaforma ai4educ** per
ricercatori e admin, le **Preferenze** (tema, movimento, lettore audio, lingua con
il nome scritto accanto alla bandiera) ed **Esci** in fondo. Tema, movimento e
lingua cambiano sul posto senza chiudere il pannello. Chi non ha fatto l’accesso
trova lo stesso pannello come **Preferenze** e il pulsante **Accedi**, che dopo il
login riporta alla pagina da cui è partito (da `/admin` torna a `/admin`; `/login`
resta l’accesso amministrativo esplicito). Se lo spazio non basta (1024 px, nomi
lunghi, tedesco o francese) si accorciano vista classe, nome del counselor e nome
dell’account.
Sotto 1024 px (telefono e tablet in verticale) la barra mostra il marchio e il
pulsante **Menu** con l’icona a tre righe. Il pannello si apre sotto la barra, a
tutta larghezza sul telefono, e raccoglie le stesse funzioni del desktop in
gruppi con un titolo: **Area** (Presentazione, Area studente, Area docente e Area amministrazione secondo il ruolo),
**Supporto** (Primi passi / Riprendi il filo, Assistente, Guida), **Conversazione** (strumento scelto,
counselor e **Riprendi un’attività**, che apre il proprio elenco con il numero
delle attività, Riprova in caso di errore e la cancellazione di ogni riga) e
infine **Account** con nome, servizi, preferenze, lingue con il loro nome ed
**Esci** in fondo; chi non ha fatto l’accesso trova **Preferenze** e **Accedi**,
che riporta alla pagina corrente. Le riprese restano chiuse finché non si apre
il loro elenco, così lingua ed Esci non arrivano mai dopo tutte le sessioni. Il
pannello scorre se lo schermo è basso, non sposta la pagina di lato e si chiude
con Esc, scegliendo una voce o tornando indietro; il focus torna al pulsante
Menu.
Chi ha classi sceglie dal menu **Scegli la tua classe**, in cima all’Area studente
(non più nella barra). Con **Senza classe** la vista studente mostra l'esperienza personale:
piani, assegnazioni, messaggi e incontri delle classi sono nascosti, e la chat
non eredita le impostazioni di classe. I contenuti e l'iscrizione restano
conservati e ricompaiono quando si seleziona una vista di classe. La scelta
aggiorna anche le opzioni di risposta della chat; i lavori e le conversazioni
personali restano disponibili.
Gli ingressi stanno in un’area di navigazione con nome («Navigazione
principale» nella barra, «Navigazione del menu» nel pannello Menu). La voce
dell’area in cui ci si trova, anche in una sua sottopagina (per esempio
`/profilo/pqbl` per l’Area studente), è segnata come pagina corrente con un fondo
leggero e viene annunciata dagli screen reader; una chat aperta dalla home non
segna nessuna voce.
Il selettore Area, il menu dell’account, il pannello Menu e l’elenco
**Riprendi un’attività** si aprono da tastiera con Invio o Spazio, si percorrono
con Tab e si chiudono con Esc, che riporta il focus al pulsante, oppure uscendo
con Tab. Nel menu dell’account e nel pannello Menu tema, movimento e lingua
cambiano sul posto: la lingua scelta resta selezionata e annunciata come
premuta. Nel tema scuro l’anello di focus usa un petrolio chiaro ben
leggibile; con lo schermo touch i comandi della barra e le lingue hanno bersagli
da 44 px.

L’accesso personale usa l’account della Console ai4educ collegata all’installazione.
Nell'app desktop con fornitore locale non si passa da ai4educ: il guscio apre
`/accesso-locale` con un link monouso, il riscatto imposta la sessione del docente
e «Esci» da `/logout` la revoca tornando alla home. In produzione web login,
uscita e collegamenti a Portale, Console e Segreti seguono i domini
configurati per quella installazione, letti all’avvio del server e non fissati
nella build (la stessa build serve installazioni web e app desktop); dopo il login si torna alla pagina richiesta
di CounselorBot. Nell’installazione `counselorbot.labform.net` l’account è quello
gestito da `auth.labform.net` e `manager.labform.net`. Il collegamento **Segreti**
dell’amministrazione seleziona il progetto Docker di questa installazione.
Le funzioni AI richiedono
un provider configurato dall’amministratore; la sola disponibilità del sito e
dell’account non garantisce che chat, ricerca con embeddings o OCR siano attivi.
Quando mancano le impostazioni iniziali,
si scelgono counselor e Taccuino. La scelta del counselor resta nell’account e può
essere modificata dalla pagina dei counselor. Prima della prima conferma del
counselor una nota indica come ritrovarlo: premere il nome del counselor nella
barra in alto oppure aprire «Menu» sugli schermi compatti. Al primo invito a
compilare il Taccuino, prima del modulo, un’altra nota indica «Area studente» →
«Taccuino», dove riaprirlo e modificarlo; sotto 1024 px sia «Area studente» sia
il counselor sono nel «Menu».
Le note usano le etichette effettive nelle sei lingue e gli stati
di primo uso esistenti, anche per gli altri ruoli che condividono questo ingresso
al Taccuino personale. I nomi dell’area, del Taccuino e del Menu sono ripresi
dalle stesse traduzioni degli accessi; in svedese l’area si chiama «Elevområde».
Non aggiungono finestre né cambiano compilazione,
salvataggi, conferma o compatibilità del counselor.
Le scelte del metodo di inserimento dei risultati sono righe piatte con filetto, come
le voci delle aree (#926); la scelta ha un fondo tenue e la spunta, i menu dei
salvataggi compaiono dentro la riga. Le impostazioni della conversazione e i pannelli
laterali della chat guidata (percorso, punteggi, raccomandazioni) sono sezioni piatte
con un filetto in alto, senza riquadro. Metodo di inserimento dei risultati
e modalità di conversazione si ricordano solo selezionando l’apposita casella nella
rispettiva schermata; le preferenze già memorizzate restano valide. Idea chiede la
modalità ogni volta e non cambia la preferenza degli altri strumenti.

### Identità, categorie di approccio e interfaccia selettore counselor

Ogni counselor dispone di un’identità visiva e pedagogica riconoscibile:
- **Frase distintiva (tagline)**: breve sintesi multilingua dello stile di accompagnamento (es. chiarire sfumature con domande, spazio empatico di ascolto, azioni pratiche dirette, metodo strutturato).
- **Categorie di approccio**: appartenenza multipla a categorie base (`filosofo`, `psicologo`, `docente`, `orientatore`, `tutor`) e tratti specifici (`maieutico`, `empatico`, `pragmatico`, `analitico`, `motivazionale`, `metodico`).
- **Copertina e illustrazione YouTube-style (16:9)**: riferimento visivo dedicato alla persona virtuale (`avatar_url`), con illustrazioni vettoriali SVG panoramiche in formato 16:9 (`viewBox="0 0 320 180"`) per ciascuno dei 26 counselor della piattaforma (Marco, Sara, Luca, Elena, Davide, Giulia, Nadia, Nora, Giulio, Iride, Clio, Bruno, Minerva, Bianca, Erik, Carmen, Otto, Teo, Sonia, Rocco, Aidan, Camille, Luz, Vera, Omar, Gemini) che illustrano il mondo, la metafora o il mestiere di ciascun counselor, a sinistra di ogni riga dell'elenco.
- **Ricerca e raccomandazione per approccio**: ricerca libera in linguaggio naturale (es. «Vorrei qualcuno che mi faccia riflettere con domande...») che consiglia il counselor più adatto spiegando la motivazione, con filtri per lingua, audience e strumento.

Nell'interfaccia utente del selettore counselor (`CounselorSelector`):
- I counselor sono un elenco a righe con filetto, senza card (#926): a sinistra la copertina `CounselorCover` 16:9 (sopra il testo su mobile), con la spunta di selezione in overlay; la riga scelta ha un fondo petrol tenue. In caso di asset mancante o errore di caricamento, il componente disegna un fallback SVG piatto e deterministico con la grammatica delle illustrazioni degli strumenti (tratto e campiture dalle variabili `--i-*`, che hanno il valore scuro; niente gradienti né hex): un motivo per categoria (`filosofo`, `psicologo`, `tutor`, `docente`, `ricercatore`, `orientatore`), il monogramma e il nome della categoria. Se è presente un video di presentazione, la copertina mostra un badge discreto con icona Play.
- Accanto alla copertina compaiono: il nome del counselor; una sola riga di metadati in testo piccolo, separati da «·» (eventuale stato di disponibilità, origine locale/cloud, categorie di approccio, strumenti supportati, modello AI); la frase distintiva localizzata (tagline) e il paragrafo descrittivo.
- Sopra l'elenco è presente una barra di ricerca per approccio («Che tipo di counselor vorresti?») con pulsante di ricerca e, sotto un filetto, la proposta del counselor consigliato con la sua copertina 16:9 compatta, la motivazione, le categorie corrispondenti in una riga di testo e un pulsante per selezionarlo direttamente con un click. «Nessuna corrispondenza» e l'avviso sul counselor non adatto allo strumento sono avvisi `Callout`.
- Sopra le schede è disponibile un filtro rapido a chip per categorie di approccio («Tutti», chip con selezione multipla e pulsante «Azzera filtri»); il selettore mostra solo i counselor che contengono tutti i tag selezionati (logica AND), preservando la priorità dell'eventuale counselor raccomandato se rispetta tutti i filtri attivi.
- Nella barra delle raccomandazioni (letture e film, strategie, consigli e domande, diagrammi) la scheda selezionata mostra il proprio titolo sotto l'icona; le altre restano compatte con icona e conteggio e il nome accessibile non cambia. Sotto la riga delle schede, l'elenco delle carte si apre con un sottotitolo che nomina la sezione scelta (es. «Strategie»).
- La scheda **Diagrammi** della barra laterale della chat guidata elenca, in ordine di disegno, i diagrammi chiesti nella conversazione (titolo del diagramma; il conteggio sta sulla linguetta). Cliccandone uno la chat scorre al messaggio che lo contiene, lo evidenzia e lo apre ingrandito nel visualizzatore della card; l'elenco viene dai diagrammi già salvati con la sessione, quindi resta dopo una ricarica e non richiama il modello.
- La scheda **Da riprendere** della barra laterale dei percorsi guidati raccoglie ogni domanda o richiesta dello studente. Il server mette subito in lista ogni frase del suo messaggio che finisce con il punto interrogativo; poi il controllo del filo del discorso, dopo la risposta, aggiunge le richieste scritte senza punto interrogativo («vorrei una strategia…»), copiate parola per parola, le classifica (strategia, consiglio o lettura, oppure domanda) e segna «discussa nella conversazione» quella a cui il counselor ha risposto davvero. Lo studente può aggiungere una domanda a mano (fino a 300 caratteri), segnarla come discussa, riaprirla o rimuoverla. Nella sintesi e in «Strategie e consigli» sopra la casella di testo compare **Domande da riprendere**: ogni pulsante **Riprendi** avvia un turno dedicato a quella richiesta, e alla fine del turno la richiesta risulta discussa. Nei percorsi con «Strategie e consigli» la sintesi propone solo le domande; le richieste di strategie, consigli o letture, e quelle non classificate, si riprendono in «Strategie e consigli». Le voci restano nella sessione dello studente, non sono visibili ad altri studenti.

Nel pannello di gestione e costruzione dei counselor (`CounselorsPanel`, Issue #288), l'amministratore può generare, caricare o personalizzare direttamente l'avatar e la copertina 16:9 di ciascuna persona virtuale:
- **Anteprima 16:9 live nel form**: accanto al campo avatar compare una preview compatta in formato 16:9 gestita dal componente `CounselorCover`, che visualizza l'illustrazione o la copertina corrente oppure il fallback vettoriale procedurale tematico della categoria.
- **Generatore di prompt IA per copertine counselor**: il pulsante «✨ Crea con IA / Gestisci copertina» apre il modale `CounselorCoverModal`. Nella scheda «Crea con IA», l'amministratore può scegliere tra oltre 10 metafore visive consigliate (`COUNSELOR_METAPHOR_PRESETS`: Esploratore & Cannocchiale, Faro & Orizzonte, Officina & Precisione, Giornalismo & Domande maieutiche, Guida alpina & Sentiero, Architettura & Moduli, Liuteria & Armonia, Ceramica & Kintsugi, Orologeria & Ritmo interiore, Prisma & Sintesi, Rosa dei venti, Alchimia) oppure inserire un tema personalizzato. Il generatore (`composeCounselorCoverAIPrompt`) compone un prompt altamente ottimizzato in proporzione 16:9 con palette CounselorBot (verde petrolio `#042f2e` / `#0f766e`, indaco/blu notte `#1e1b4b` / `#312e81`, ardesia, ambra `#f59e0b`, ottone e ciano, assenza totale di scritte o figure umane realistiche), pronto da copiare con un click e testare immediatamente tramite i link diretti a ChatGPT e Google Gemini.
- **Caricamento da computer e persistenza**: la scheda «Carica da computer» consente il drag-and-drop o la selezione di immagini PNG, JPG, WebP o SVG (fino a 5 MB) con anteprima immediata; per i counselor già censiti, il salvataggio carica l'immagine sull'endpoint protetto `POST /api/admin/counselors/{counselor_id}/avatar`, persistendola su disco in `data/uploads/counselors/` e impostando `avatar` e `avatar_url` a `/api/counselors/{id}/avatar`, servito pubblicamente con header di cache tramite `GET /api/counselors/{counselor_id}/avatar`.
- **URL o preset manuale**: la terza scheda permette di digitare o incollare direttamente un URL esterno o un path SVG statico esistente (es. `/images/counselors/marco.svg`).

## Primi passi / Riprendi il filo, Assistente e Guida

**Nome dinamico, una sola rotta.** Lo strumento un tempo chiamato «Bussola» si chiama **Primi passi** finché lo studente non ha usato alcuno strumento, poi **Riprendi il filo**: il cambio avviene una sola volta e non torna indietro. La rotta è `/filo`; `/bussola` reindirizza in modo permanente conservando la query. L’icona è fissa (un percorso, non più la bussola) e la voce resta nella stessa posizione del menu. Le viste docente, amministrazione e guida mostrano entrambi i nomi, così chi spiega riconosce lo stesso strumento. I nomi interni (`orientation`, le chiavi `orientation.*` e `bussola`) restano invariati.

**Impaginazione: chat in alto, strumenti dentro la risposta (dicembre 2026).** Sotto il titolo con il nome dinamico c’è una riga di saluto, poi la chat a tutta larghezza. Gli strumenti proposti dalla conversazione non sono più schede numerate sotto la chat: compaiono dentro la bolla dell’ultima risposta come piccoli link su fondo tenue (illustrazione, nome, una riga di motivo, «Inizia», oppure «Riprendi» se di quello strumento c’è una chat in pausa); aprirne uno conclude l’orientamento come prima. Seguono **Da riprendere** (solo in «Riprendi il filo») e **Da dove partire**: fino a quattro schede strumento con illustrazione, descrizione, una riga sul perché e «Inizia», la prima marcata «Consigliato». In «Primi passi» sono lo strumento di partenza (QSA, altrimenti il primo questionario abilitato) e i successivi del catalogo abilitato per la classe; in «Riprendi il filo» gli strumenti abilitati non ancora provati (nessuna compilazione né chat in pausa). La riga sul perché riprende il motivo dato dalla conversazione se lo strumento è tra le sue proposte, altrimenti una frase fissa: la sezione non chiama il modello.

**Strumenti citati nel testo come pillole (dicembre 2026).** Quando una risposta della chat nomina uno strumento, con il codice tecnico (`QSA`, `EVENTO_STUDIO`, `OBIETTIVO_STUDIO`…) o con il nome visibile nella lingua corrente, la citazione diventa una pillola verde dentro il testo con il nome visibile: il codice tecnico non compare più. La pillola porta allo stesso indirizzo delle proposte nella bolla (avvio, oppure ripresa se c’è una chat in pausa di quello strumento) e, come quelle, conclude l’orientamento prima di uscire. Solo gli strumenti abilitati per lo studente diventano link; uno non abilitato resta testo con il suo nome. Codice e link già presenti non vengono toccati. La lettura vocale e l’annuncio allo screen reader leggono il nome visibile. Le altre chat non cambiano.

**Catalogo completo, RIASEC compreso.** La chat conosce tutti gli strumenti del catalogo abilitati per lo studente, `RIASEC` compreso: lo propone, lo riconosce se già compilato (conta per «Riprendi il filo» ed esce da «Da dove partire»), lo mostra come scheda o pillola e dice che si compila in CounselorBot in tutte le lingue, italiano incluso, senza chat guidata; il profilo salvato si legge nell’Area studente. Alla domanda su `OBIETTIVO_STUDIO` o `OBIETTIVO_DOCENZA` risponde anche quando il modello non è disponibile. Un test di parità fallisce se il catalogo della chat e quello degli strumenti divergono.

**Voci «Da riprendere» calcolate dal codice.** Sotto la chat, l’endpoint deterministico di sola lettura `GET /api/orientation/resume` restituisce `started` e un elenco di voci con cosa, stato, eventuale scadenza e collegamento al punto giusto. Le voci usano lo stesso elenco illustrato della sezione «Da riprendere» dell’Area personale, su due colonne (una su mobile); le scadenze vere (compiti, passi dei piani, somministrazioni, revisioni degli obiettivi) sono in evidenza. Al primo accesso la sezione non c’è: la chat apre con un benvenuto che propone lo strumento da cui partire. Le fonti sono i dati dello studente corrente e delle sue classi: sessioni sospese, mappe Idea, Tavoli, compiti del docente con scadenza e stato, passi aperti dei piani operativi (comprese le somministrazioni in-app non concluse), incontri prenotati o da prenotare, attività future della Linea del tempo, revisioni degli obiettivi in scadenza e risposte non lette nel forum degli argomenti dello studente. La chat interrotta salvata solo nel browser compare come voce lato pagina. Sono sempre esclusi `TeacherNote` (note private del docente) e qualsiasi dato di un’altra classe o di un altro studente. Lo stesso calcolo alimenta il nome dinamico e una versione compatta iniettata nel contesto della chat, che può parlare delle schede ma non modificarle. Il pulsante «Riprendi» dell’header e la lista del menu mobile sono stati rimossi; restano le voci di questa pagina e la sezione «Da riprendere» dell’Area personale.

Class availability applies to «Primi passi / Riprendi il filo» (`bussola`) and Assistant (`assistant`).
Teachers configure them under **Orientation and help** in the class tools section.
For students, a feature is available if any active class enables it; staff and users
without active classes retain their existing access. Disabled entries disappear
from the header/menu and its home cards. Disabling it also removes the
new-student orientation requirement, without marking orientation completed.
The server rejects new sessions, messages and completion writes, and
Assistant chat requests, with HTTP 403 when the respective class feature is disabled.
Existing sessions remain readable with their saved conversation and history.
Assistant role eligibility still applies; role denial and class unavailability
keep their respective explanations.

Recommendation cards always use the student's resolved enabled tools,
including model JSON, free text, offline ranking, opening messages and existing
cards carried into a new turn. Disabled cards cannot be started. The starting
questionnaire is QSA when enabled, or enabled QSAr when the shorter version is
requested; if the preferred questionnaire is disabled, the first enabled one in
catalog order is used. When no questionnaire is enabled, no starting-tool card is
shown. The Guide remains available independently of these class toggles.


**Forma comune della conversazione (#653).** Primi passi / Riprendi il filo, Assistente e chat guidata
usano lo stesso guscio: la conversazione è un registro navigabile con lettore di
schermo e un annuncio separato dice solo «sto elaborando» e poi la risposta
finita; le bolle hanno la stessa larghezza massima (piena su telefono, 90% su
schermo largo); l’attesa è un unico segnale nella conversazione. Il campo di
scrittura parte da una riga e cresce con il testo: Invio invia, Maiusc+Invio va
a capo. Il pulsante Invia è uguale ovunque, largo e alto almeno 44 px, e, mentre la risposta arriva in
Assistente e chat guidata, diventa «Ferma la risposta». Le tre chat hanno lo
stesso audio (#655): microfono accanto a Invia, conversazione vocale e opzioni
audio nel menu «Opzioni della conversazione», «Ascolta» sotto ogni risposta
finita; le altre opzioni e azioni di ciascuna chat non cambiano.
Le impostazioni della risposta stanno sempre nello stesso posto (#657): nel menu
«Opzioni della conversazione», con le righe della chat guidata nello stesso
ordine e con le stesse etichette — **Formato** (discorsivo, per punti),
**Lunghezza** (breve, media, lunga) e **Analisi** (livello di ragionamento) —
prima delle opzioni audio. Ogni chat mostra solo quelle che può applicare: la
chat guidata tutte e tre, l’Assistente formato e lunghezza, la Primi passi / Riprendi il filo il
formato. Nella riga di scrittura restano solo opzioni, campo, microfono e Invia.
Il menu «⋮» è diviso in sezioni con titolo (#682): **Azioni** (conversazione
vocale, «Apri un’esplorazione» nella chat guidata, opzioni della dettatura),
**Mostra** (solo chat guidata: su telefono Percorso, Punteggi e «Per te» con il
numero di consigli; da desktop la sola voce «Pannello», perché il pannello ha
già le sue schede), **Risposte** (Formato, Lunghezza, Analisi e, per il docente,
Taccuino nel contesto) e in fondo il link alla guida (chat guidata e Primi passi / Riprendi il filo).
Una sezione senza voci non compare. Ogni impostazione mostra il valore
corrente; il tocco apre un sottolivello con le scelte in elenco: «‹» o Esc
tornano al menu principale con il fuoco sulla voce appena usata, un secondo
Esc lo chiude. Le condizioni di
abilitazione delle voci non cambiano.

**Primitive della chat sui token (#961).** Bolle, guscio della conversazione,
testo delle risposte, opzioni della conversazione, dettatura, selettori di
formato, lunghezza e analisi, rinomina in linea, matita di modifica, conferma in
linea, stepper del percorso e opzioni audio leggono i token semantici (`ink`,
`ink-body`, `ink-muted`, `surface`, `surface-sunken`, `surface-raised`, `line`,
`line-strong`, `brand`, `brand-soft`, `link`, `move`) invece della palette
`slate`/`indigo`/`ochre`/`amber`: stessa forma nei due temi senza `dark:`,
etichette senza maiuscolo, due soli pesi e comandi alti almeno 44 px. I campi
della chat e dell'audio usano le primitive `Select`/`Textarea`, i pulsanti
della rinomina e della conferma usano `Button`.
Anche il testo delle risposte è reso allo stesso modo nelle tre chat (#654):
stesso aspetto per titoli, elenchi, grassetto, collegamenti, codice e citazioni;
le tabelle scorrono di lato dentro la loro cornice (raggiungibile anche da
tastiera), senza spostare la pagina; i grafici proposti dal modello compaiono
come grafici e un errore temporaneo del fornitore come avviso, non come testo
tecnico. L’HTML scritto nel messaggio non viene eseguito. I messaggi della
persona restano testo semplice.
Anche il composer ha la stessa forma nelle tre chat (#656): a sinistra il
pulsante «Opzioni della conversazione», al centro il campo, a destra
microfono e Invia, tutti quadrati da 44 px con gli stessi angoli;
nella chat delle idee la graffetta degli allegati ha la stessa misura. Formato
e lunghezza della risposta dell’Assistente stanno nelle opzioni, come nella
chat guidata. I suggerimenti rapidi sono un elenco richiudibile sopra il campo
(«Domande suggerite» in Primi passi / Riprendi il filo e Assistente, le domande della fase nella chat
guidata): un suggerimento si aggiunge a ciò che si sta scrivendo, senza
cancellarlo. Nell’Assistente l’elenco mostra le domande dell’argomento scelto
e prende il posto del vecchio pulsante «?», che ne proponeva una alla volta.
La Primi passi / Riprendi il filo non ha «Ferma la risposta» perché riceve la risposta intera, non
in streaming.
Attesa e azioni sono uguali nelle tre chat (#658): «sto pensando» sono gli stessi
tre puntini con testo, sia in coda alla conversazione sia dentro la risposta che
deve ancora arrivare. Sotto ogni risposta finita, fuori dalla bolla, c’è la riga
«Azioni del messaggio» con pulsanti da 44 px che vanno a capo su telefono:
**Diagramma** (in Primi passi / Riprendi il filo e Assistente il disegno resta finché la pagina è
aperta; solo nella chat guidata viene salvato con la sessione), **Ascolta** e,
quando la risposta lo consente (chat guidata e Assistente), **pollice su/giù**
con lo stato premuto indicato; nell’Assistente il voto è unico e mostra
«Grazie!». Le fonti dell’Assistente restano in fondo alla risposta e aprono
l’anteprima del documento.
In `/assistente` l’area della conversazione ha un’intestazione interna con il solo
nome dello strumento («Assistente»), sullo stile di quella della chat guidata, e il
trascritto è collegato a quel titolo per i lettori di schermo; il toggle della sidebar
resta in quell’intestazione. La scrittura usa il fondale standard della chat (filetto
superiore su `surface`) e resta ancorata al fondo su telefono. Durante lo streaming il
trascritto segue il fondo solo se chi legge è già in fondo: risalendo a rileggere non
viene riportato giù. Le etichette condivise «sto pensando» e «Domande suggerite»
arrivano dalle chiavi `chat.*`, non più da Primi passi / Riprendi il filo o chat guidata.
Lo standard completo per chi crea o modifica una chat (componenti condivisi, layout,
Markdown, composer, impostazioni, audio, checklist) è in
`docs/operations/chat-ux-standard.md` (#660).

**Audit delle altre chat (#659).** Sandbox admin, chat dei piani operativi e
chat dei profili studenti di prova sono la chat guidata e seguono già lo standard. Le
differenze rimaste sono nelle trascrizioni di sola lettura (profili studenti di prova,
revisione delle attività dei piani); il workspace OpenCode è stato eliminato
invece di essere allineato. Il dettaglio
e l’ordine degli interventi sono in `docs/audits/2026-10-29-chat-ux-remaining-surfaces.md`.

**Chat libera senza OpenCode (#676).** Dopo il profilo si sceglie ancora tra
«Chat Guidata» e «Chat libera con AI» (con «Ricorda questa modalità»). La chat
libera è una conversazione aperta sul profilo, senza passi né fasi: usa lo stesso
percorso `/chat/stream` della chat guidata, con i modelli e i fornitori
configurati dall’amministrazione (anche con l’abbonamento ChatGPT personale), gli
stessi elementi di chat (bolle, menu Opzioni con formato, lunghezza e ragionamento,
voce, diagrammi, salvataggio automatico e «Riprendi») e il profilo con i punteggi
nel contesto di ogni turno. Non esistono più il workspace OpenCode, il terminale
di ripiego, la visualizzazione affiancata del PDF e i file di lavoro
(`documento.md`, `memoria.md`, `appunti.md`); il PDF caricato serve solo a
estrarre i punteggi e non ne viene conservata una copia. Le sessioni salvate con
OpenCode si riaprono come chat libera. Tra le domande suggerite dell’Assistente quella
sull’esperienza OpenCode è sostituita da una sul formato delle risposte della chat.

**Bolle e azioni delle chat (dicembre 2026).** Le chat guidata, libera, Primi passi / Riprendi il filo e
Assistente usano la stessa bolla: un unico padding responsive e un solo bordo,
senza il secondo riquadro attorno al testo Markdown. La chat libera ha un
benvenuto al primo ingresso, il trascritto annunciato con il titolo della
conversazione e, sotto ogni risposta valutabile, 👍/👎 accanto a diagramma e
ascolto; il feedback si salva con lo stesso meccanismo della chat guidata.

**Chat libera: barra laterale e prompt propri (#754).** La barra laterale della
chat libera è quella della chat guidata senza il percorso a passi: le barre
colorate dei punteggi, raggruppate per area con i nomi dei fattori, e il
riquadro Consigli con le linguette letture, strategie, consigli e diagrammi.
Su telefono si aprono dal menu Opzioni («Punteggi», «Consigli»). I grafici dei
fattori usano una scala petrolio-slate di cinque passi (con l’ocra per il valore
evidenziato) al posto dei colori per questionario, chiara e scura; i titoli dei
gruppi sono testo semplice, senza maiuscolo né colore (#933). Le risposte
seguono un prompt di sistema e un contratto di turno propri della chat libera,
modificabili in Amministrazione come gli altri prompt («Prompt Chat libera»,
«Contratto di turno Chat libera»): il counselor risponde prima alla domanda
dello studente, fa al massimo una domanda per risposta (anche nessuna), non
parla di passi o fasi, usa profilo e punteggi come contesto e propone strategie
o letture solo quando lo studente le chiede o servono alla domanda. Il formato
scelto in chat resta valido.

Le pagine `/filo` e `/assistente`, con il selettore del taccuino nel contesto,
il profilo studente di prova, il richiamo all’abbonamento ChatGPT e il campo del
diagramma, usano i token semantici e le primitive `Card`, `PageHeader` e
`Callout` (audit UI 2026-10-30, zona 2): spaziature su griglia di 8, due soli
pesi, niente maiuscolo né cerchi decorativi, controlli alti almeno 44px. Testi,
passi e comportamento non cambiano.

- **Primi passi / Riprendi il filo** (`/filo`, già «Bussola»): conversazione per orientarsi fra gli strumenti.
  Ascolta ciò che lo studente vuole affrontare e consiglia da quale strumento
  partire, aiutando a valutare tempi e impegno. Non somministra questionari, non
  produce punteggi e non fa diagnosi, non svolge al proprio interno le altre
  interviste. Le raccomandazioni aprono gli strumenti nelle loro pagine. La
  stessa descrizione, nelle sei lingue, compare nella pagina, nella scheda del
  catalogo, nella Guida e nelle impostazioni della classe.
  Usa il modello del preset del counselor scelto; senza preset usa il provider e
  il modello attivi configurati dall’amministratore.
- **Assistente** (`/assistente`): risponde sui materiali della base selezionata,
  con modalità studente o docente. Per l’interfaccia e le funzionalità scegliere
  **CounselorBot**. Le altre basi restano distinte; non attribuire alla piattaforma
  le funzioni di competenzestrategiche.it. Il presente documento viene letto a ogni
  richiesta CounselorBot; i documenti di approfondimento sono recuperati dall’indice.
  Il backend supporta embedding locali Ollama (predefinito), Mistral diretto,
  OpenRouter oppure nessun embedding, con modello, dimensioni e prezzi per modello
  salvati nelle impostazioni AI (OpenRouter usa per default google/gemini-embedding-2
  a 768 dimensioni; Mistral usa mistral-embed). I costi API di sistema entrano nei log e nel budget
  mensile; i tentativi hanno un timeout limitato e gli errori mantengono disponibile
  la ricerca per parole chiave. Con un provider esterno escono solo i corpus
  editoriali predefiniti e le domande dopo lo stesso filtro dei dati personali
  della chat (con `block`, se il filtro non risponde, la domanda usa solo le parole
  chiave), senza punteggi dei questionari. Le memorie e gli episodi delle conversazioni
  usano solo il modello locale o le parole chiave, mai un’API. Le basi caricate
  dall’amministratore restano solo a parole chiave finché non vengono marcate
  «Pubblicabile a un provider di embedding esterno» nel pannello Documenti RAG.
  Con OpenRouter la piattaforma chiede solo provider senza raccolta né conservazione
  dei dati. La pagina «Dati e riservatezza» descrive questo trattamento.
  In Configurazione → Generale la sezione «Recupero documenti» (solo
  amministratori) permette di passare da embedding locale (Ollama) a esterno
  (Mistral diretto o OpenRouter) o a nessun embedding (solo parole chiave), di
  scegliere modello, dimensioni e modalità di ricerca (ibrida, solo parole chiave,
  solo significato) e mostra se la chiave di sistema (`API_KEY_MISTRAL`,
  `API_KEY_OPENROUTER`, impostata nel file .env del server) è presente, mai il
  suo valore. Il pulsante «Prova» invia una frase fittizia e, se non riesce, ne
  dice il motivo (chiave rifiutata, credito esaurito, modello non disponibile,
  nessun endpoint del provider che rispetti la politica privacy, richiesta rifiutata, limite di frequenza, errore del provider, rete, tempo
  scaduto, dimensione dei vettori diversa da quella richiesta). Una dimensione
  insolita per google/gemini-embedding-2 (diversa da 768, 1536 o 3072) viene
  segnalata. Per ogni collezione il pannello mostra lo stato dell'indice; un
  solo pulsante «Reindicizza tutto» chiede conferma mostrando la stima
  complessiva dei costi, poi indicizza tutte le collezioni una dopo l'altra.
  Durante il lavoro mostra la percentuale e, per ogni collezione, «in attesa»,
  «in corso: x/y passaggi», «completata» o «errore: motivo». Il pulsante resta
  disattivato e l'avanzamento ricompare anche ricaricando la pagina. Si
  indicizza una sola collezione alla volta: se è già in corso
  un'indicizzazione, il pannello lo dice e non ne avvia un'altra; una
  collezione eliminata nel frattempo risulta «saltata», senza che al suo posto
  venga indicizzata un'altra collezione. I lotti
  verso il provider esterno vengono ritentati in automatico su limiti di
  frequenza, errori temporanei e tempi scaduti. I passaggi vuoti non vengono
  inviati al provider e restano cercabili per parole chiave; un passaggio troppo
  lungo viene accorciato invece di far fallire la collezione. Con Gemini via
  OpenRouter, gli endpoint senza conservazione dei dati non accettano lotti:
  l'indicizzazione invia una richiesta per passaggio, più lenta ma allo stesso
  costo; per collezioni grandi è consigliato Mistral. Un errore su una collezione non
  ferma le altre né sospende la loro ricerca per significato, e quella
  collezione continua a usare l'indice precedente. Se la ricerca per significato
  è sospesa dopo un errore del provider, il pannello lo dice.
  Se il rilevatore locale dei dati personali non risponde, il pannello spiega
  che le domande verso il modello esterno sono disattivate e propone, senza
  applicarlo da solo, il filtro di base senza Ollama; il rilevatore non viene
  ritentato per un minuto dopo un errore.
  Su un’installazione senza Ollama, come quella portabile, la ricerca per parole
  chiave funziona senza alcuna chiave. Per aggiungere la ricerca per significato
  l’amministratore: imposta la chiave di sistema `API_KEY_OPENROUTER` oppure
  `API_KEY_MISTRAL` nel file .env del server e fa ricreare il backend; in
  «Recupero documenti» sceglie il provider esterno, lascia vuoti modello e
  dimensioni (predefiniti), salva e preme «Prova»; se il pannello segnala il
  rilevatore locale non raggiungibile, sceglie il filtro di base, altrimenti le
  domande degli studenti restano solo a parole chiave; infine preme
  «Reindicizza tutto», controlla la stima e conferma. «Nessuno (solo parole chiave)» annulla
  la scelta senza perdere gli indici.
  Gli indici sono separati per provider, modello e dimensione. La reindicizzazione
  lavora in background: nel frattempo la ricerca usa le parole chiave sui materiali
  già indicizzati; il nuovo indice entra in servizio solo quando è completo. Un
  errore mantiene disponibile il precedente. I file degli indici già presenti
  sono riconosciuti; le generazioni non più usate vengono pulite dopo almeno 24 ore.
  Un solo lavoro di indicizzazione alla volta anche con più processi del backend:
  il blocco su file è portabile (Linux, macOS e Windows, per le future app desktop)
  e non cambia il comportamento dell'installazione attuale.
  La ricerca verifica la dimensione dei vettori e usa le parole chiave in caso
  di incompatibilità. Il backend calcola una stima di token e costo prima del
  build, visibile nella sezione «Recupero documenti». Le collezioni vuote non richiedono embedding;
  una cache di vettori non valida viene ignorata e ricostruita.
  La ricerca combina parole chiave (BM25, inclusi titoli e nomi dei file) e
  similarità semantica quando gli embedding sono disponibili. Senza embedding
  continua sulle parole chiave, anche per le basi dinamiche: per circa cinque
  minuti non ritenta il servizio semantico. La normalizzazione degli accenti
  permette, ad esempio, di cercare «capacita» o «självreglerat» nei materiali
  corrispondenti. I risultati limitano i passaggi dello stesso documento per
  dare spazio a fonti diverse. La ricerca lessicale non traduce tra lingue. La base
  CounselorBot usa anche questo documento letto dal vivo. Se il recupero fallisce
  per altri motivi compare un messaggio localizzato privo di dettagli tecnici.
- **Guida pratica** (`/guide`): istruzioni brevi per azione, con ricerca locale
  e sei argomenti per uso personale/studente e docente. Ogni scheda presenta
  uno scopo, tre passaggi, un collegamento all'app e una schermata ingrandibile;
  sul computer immagine e istruzioni sono affiancate, sul telefono si susseguono.
  Le schermate conservano la nitidezza del testo; i richiami numerati indicano
  i comandi del piano descritti nei passaggi.
  i dettagli aggiuntivi sono separati e le informazioni sugli accessi restano
  visibili nelle schede pertinenti. È pubblica anche senza login
  nelle installazioni che consentono accesso pubblico; su `counselorbot.labform.net`
  l'intero sito, inclusa la Guida e le sue immagini, richiede l'accesso Console.
  Senza parametro `audience` il percorso segue il ruolo: docenti, ricercatori e
  amministratori aprono la versione docente, studenti e visitatori quella
  studente, e solo chi può usare l’assistente docente vede il selettore delle
  viste. Gli amministratori possono scegliere anche le istruzioni di
  amministrazione; le connessioni API e ChatGPT compaiono quando abilitate.
  La guida apre una sola procedura alla volta; ricerca e schede hanno collegamenti
  salvabili, con ritorno tramite Indietro. I vecchi segnalibri numerati restano
  compatibili. Testi e nuove schermate mirate sono disponibili nelle sei lingue.
  Piani, chat e inserimento dei punteggi offrono un aiuto contestuale.
- Interfaccia e conversazioni: italiano, inglese, spagnolo, francese, tedesco e
  svedese. Sono disponibili tema chiaro/scuro, navigazione responsive e lettura vocale dal menu dell’account (da 1024 px) o dal pannello Menu.

## Analisi dei questionari

**QSA, QSAr, ZTPI, QPCS, QPCC e QAP** sono i sei questionari con punteggi. In italiano
si compilano su competenzestrategiche.it, poi si portano i risultati in CounselorBot.
Nelle altre cinque lingue sono disponibili versioni sperimentali interne, non ancora
validate, dove la somministrazione è abilitata. Il QPCC fa eccezione: si portano
le dieci stanine già calcolate; la somministrazione interna è sospesa perché
i 25 item sostitutivi non sono i 63 item canonici e manca la chiave autorizzata.

I risultati si inseriscono manualmente oppure si estraggono da PDF/immagine, con
controllo della persona prima di proseguire. L'estrazione prova prima l'OCR locale;
il ripiego di visione configurato dall'amministratore può usare solo Ollama su
un host locale fidato. Le immagini non vengono inviate a provider esterni,
anche quando il filtro testuale della chat è spento. Se non c'è alcun servizio locale di visione
utilizzabile compare un messaggio localizzato che invita a inserire i dati a mano.
La visualizzazione e la chat aiutano
la riflessione sui fattori; un punteggio alto non è sempre un punto di forza, perché
alcuni fattori sono invertiti. Non si fanno diagnosi. La scheda di ciascuno strumento
(`/strumenti/<codice>`) ne spiega finalità, svolgimento e dati necessari.

In tutte le chat guidate, comprese le conversazioni narrative, gli Obiettivi,
IDEA, gli strumenti personalizzati e le varianti essenziali, il counselor
orienta la persona quando apre un passo o quando il dialogo cambia direzione.
Prima di aprire un approfondimento, anche richiesto dalla persona,
il counselor inquadra un tema e offre la scelta di soffermarsi o proseguire.
L'assenso a una proposta precisa è già una scelta; una domanda puntuale riceve
un chiarimento senza una conferma aggiuntiva. L'approfondimento esplora un aspetto
significativo alla volta, collegato allo scopo del passo. Dopo alcuni scambi il
counselor fa il punto e offre di continuare o riprendere il percorso. Una risposta
breve non vale come consenso. Chi prosegue lascia il tema senza giustificarsi e
senza vederselo riproporre subito. La scelta occupa l'unica domanda principale
del turno; patti iniziali e sintesi senza domande mantengono i loro vincoli.

Con una richiesta esplicita come «mi fermo qui», la chat conferma la pausa
e lascia aperto il passo. Con «fammi solo un riassunto», il counselor
riassume e il passo resta aperto. Anche una risposta interrotta lascia
disponibile il passo corrente. La persona può riprendere dallo stesso
punto o scegliere di passare al successivo. Se chiede esplicitamente il passo
successivo, la richiesta è rispettata senza altre domande. La frase di
orientamento arriva all'apertura di un passo o quando cambia direzione, non in
ogni risposta. Se la preparazione o la generazione falliscono con un 502, la
risposta porta l'header diagnostico `X-Counselorbot-Chat-Stage` con la fase
(`preparation`, `synthesis_context` o `generation`).

La soglia configurata degli scambi ora richiama periodicamente questa scelta
nel prompt, lasciando spazio all’approfondimento tra un richiamo e il successivo:
non aggiunge un avanzamento forzato alla risposta. Negli Obiettivi si distingue
la scelta di approfondire dalla conferma tecnica del cambio di passo. Quando il
passaggio esplicitamente richiesto usa un turno con il solo segnale interno,
l’apertura del passo successivo fornisce la cornice visibile. Il contratto comune si applica
anche ai prompt personalizzati senza riscriverli nel database e resta presente
nei livelli Totale/Ristretto/Minimo. In IDEA l'orientamento riguarda il ramo della
mappa e il seguito concordato, senza inventare una sequenza fissa.

**Cambio di step in QPCS e IDEA (#60).** All'ingresso di un nuovo passo il
mandato personalizzato resta una sola volta nel system prompt; il turno utente
porta un segnale di transizione breve con l'indicazione di aprire il passo nuovo,
senza ripetere il mandato e senza riprendere la domanda precedente. Le prove con
modello locale mostrano la stessa transizione di prima su QPCS e un esito
migliore su IDEA, con meno token di ingresso. L'impostazione può tornare al
comportamento precedente con `step_transition_signal=full`. Dettagli:
`docs/prompting/step-transition-60.md`. Audit, piano,
attivazione e limiti delle verifiche: `docs/operations/guided-chat-choice.md`.

**Introduzione della chat guidata (#409).** Al primo ingresso in una chat guidata, IDEA compresa (non anteprima, non sessione congelata), in cima alla conversazione compare una breve scheda uguale per tutti gli strumenti: cosa fa la chat (un tema alla volta, nessuna risposta giusta o sbagliata), quanto dura (circa 20–40 minuti per una prima conversazione, salvataggio automatico dopo ogni risposta), cosa fare (rispondere con parole proprie e inviare con Invio, continuare a scrivere per approfondire), dove stanno i pulsanti avanti/indietro (nella barra sotto la finestra della chat, sulla destra, su desktop, in una barra sotto la casella di scrittura su mobile; non in IDEA) e come chiudere (concludere all’ultimo passaggio o «Congela sessione» dai tre punti). Si chiude con «Ho capito» e non ricompare (preferenza nel browser). Testi in sei lingue.

Nel primo turno dei percorsi a punteggio (QSA, QSAr, ZTPI, QPCS, QPCC, QAP) il counselor può nominare i fattori e le aree che il percorso esplorerà, ma non menziona né interpreta alcun risultato: nessun punteggio, livello o tabella (novembre 2026, «Allinea prompt di fabbrica» per i testi di fabbrica).

**Guida in popup dalla chat guidata.** «Apri la guida» mostra scopo, tre passaggi e nota della stessa scheda breve di `/guide`: eventi significativi per i due percorsi evento, obiettivi per OBIETTIVO_STUDIO e conversazione per gli altri strumenti. Si chiude con Esc, X o clic sullo sfondo; il focus torna al pulsante. «Apri la guida completa» apre la procedura pertinente in una nuova scheda, conservando conversazione e bozza.

Nelle chat guidate dei questionari, anche con Iride, dopo la lettura del profilo
una domanda contestualizzata aiuta la persona a scegliere cosa comprendere meglio.
Durante gli approfondimenti il counselor accompagna gradualmente dall’esperienza
e dalla sua interpretazione a ciò che resta da capire, con una domanda principale
per turno. A fine area può invitare a formulare una propria domanda, con parole
legate alla conversazione e senza una formula fissa. L’invito è facoltativo: una
domanda spontanea viene accolta, chi fatica riceve prima un sostegno leggero per
individuare cosa vorrebbe capire, e si può saltare o proseguire senza giustificarsi.
La sintesi privilegia le domande personali espresse e le eventuali correzioni,
rispetta quelle ritirate e le distingue dalle proposte del counselor; quando il
passo consente una domanda conclusiva, invita a scegliere quali continuare a
esplorare. Non richiede un piano o una decisione. Le domande restano
nella trascrizione della sessione già prevista; non viene creato un nuovo registro.
La strategia riguarda QSA, QSAr, ZTPI, QPCS, QPCC, QAP e l’intervista narrativa
Savickas; viene applicata dal contratto del turno anche ai prompt già configurati,
senza riscriverli nel database. Cambia il modo di porre le domande: numero e ordine
dei passi, domande previste, consenso e avanzamento restano quelli di ciascun
L'opzione di configurazione `facilitation_contract_enabled` (abilitata di default a `true`,
con possibilità di disattivazione a `false` per retrocompatibilità con l'envelope storico)
attiva il contratto di facilitazione metacognitiva (`[FACILITATION]`). Il facilitatore metacognitivo
sostituisce l'aneddotica situazionale/temporale («qual è il momento in cui...») con l'indagine
sull'agire (scelte, comportamenti e conseguenze nello studio), rimuove formule cerimoniose
(«Grazie per aver condiviso», «Capisco»), ancora la profondità alla comprensione dell'esperienza
(esperienza concreta, comprensione dell'agire, elementi per la sintesi) e propone letture solo come
ipotesi aperte che lo studente è libero di confermare, correggere o rifiutare.
Nel blocco privato `recommendations` il modello può dichiarare note di tipo `hypothesis`
(con campo facoltativo `lens` vincolato ai fattori dello step corrente). Il blocco resta
privato anche quando il modello lo scrive come fence `json` con l'elenco delle note
direttamente sotto `recommendations`: non compare nella risposta e le note vengono registrate.
Se il modello avvolge la risposta in un oggetto JSON nudo `{"answer": ..., "recommendations": ...}`,
con le due chiavi in qualunque ordine (anche dopo lo stesso testo in prosa, in streaming o in un turno di continuazione), lo studente
vede solo il testo di `answer`, senza duplicati, e le raccomandazioni dichiarate lì passano
dallo stesso filtro sul catalogo del turno. Lo stesso vale per il blocco scritto come JSON
nudo o in un recinto senza lingua, anche in testa alla risposta (per esempio all'apertura di un
passo guidato, anche in modalità voce): `{"recommendations": []}` e le sue varianti con una nota
o un elenco di note non compaiono mai, né in streaming né nel testo salvato, e le note valide
vengono registrate. Un JSON ordinario resta visibile. Al turno successivo,
la risposta dello studente viene accoppiata deterministicamente all'ipotesi aperta (`status`
passa ad `answered` con salvataggio di `payload.reply`, limitato a 240 caratteri). Lo stato
del filo (`thread_state`: `introduced`, `exploring`, `hypothesis_open`, `hypothesis_answered`)
guida il contratto del turno; sui turni interni allo step con un'ipotesi aperta o risposta
viene iniettato il blocco compatto `[REFLECTION THREAD]` (entro 500 caratteri). All'ingresso
degli step successivi, il Session Ledger include la cronologia delle letture proposte con le
relative risposte dello studente e la direttiva di considerare la versione dello studente
come riferimento primario senza mai riproporre letture rifiutate o corrette.

Ogni risposta segue un solo ordine: prima il testo visibile, poi gli eventuali blocchi privati
(`recommendations`, bozza del libretto `booklet`, bozza dell'obiettivo `goal`, patch `idea`) e, quando
lo step si chiude, il marcatore `[[AVANZA_STEP]]` da solo sull'ultima riga, dopo i blocchi. Nella
mappa IDEA le frecce usano sempre `source` e `target`. Quando una risposta interrotta viene ripresa,
il modello riceve un contratto apposito: le parole ancora disponibili rispetto alla lunghezza scelta e
l'elenco dei blocchi privati ancora dovuti, invece della richiesta di una nuova risposta completa.
Nell'Assistente il ragionamento che il modello scrive nel testo (`<think>…`) viene tolto mentre la
risposta arriva, prima del display e della lettura a voce, come nella chat guidata. Il formato JSON
di trasporto (Ollama, DeepSeek) lo chiede solo il codice che si aspetta un JSON (pQBL, osservazioni
della classe, Tavolo, diagrammi, traduzioni): la frase «return only JSON» dentro un documento citato o
nel messaggio dello studente non cambia più il formato della risposta.

Nella sintesi di fine percorso (`journey_context`), la riduzione bounded dell'evidenza include
la regola esplicita di preservazione delle ipotesi (`preserve_hypotheses=True` per tutti i dialoghi
di questionario ed eventi significativi), garantendo che le letture del counselor e le risposte
dello studente (confermate, corrette con le sue parole, o rifiutate) vengano conservate senza mai
presentare una lettura rifiutata come concordata. Se la riduzione di una parte raggiunge il limite di
output, il server ritenta una volta con un budget doppio; se anche il secondo tentativo si interrompe,
conserva quella parte originale senza troncamenti e registra `journey_coverage=raw_fallback`, permettendo
alla sintesi di proseguire senza dichiarare una riduzione completa. Il ripiego scatta anche quando tutti i
modelli della catena sono esauriti e l'errore arriva avvolto in un `AIError` generico: la classificazione
segue la causa, così un `output_limit` nascosto non interrompe più la sintesi. Gli altri errori restano bloccanti.

Il guardiano del filo (`thread_guard`) è stato esteso con l'asse `interpretation_open` (severità
subito successiva ad `advice_grounded`), che rileva se il counselor afferma interpretazioni come
fatti oggettivi, attribuisce emozioni non espresse o ripropone letture rifiutate. Inoltre, il guardiano
rileva gli esiti delle ipotesi aperte (`hypotheses`: `confirmed`, `corrected`, `rejected`) aggiornando
lo stato nel registro con chiusura da conversazione (`closed_by="conversation"`), garantendo che
una presa di posizione esplicita e diretta dello studente (`closed_by="student"`) non venga mai sovrascritta.

La configurazione e attivazione del guardiano del filo è gestita dall'amministratore in
**Area amministrazione → Guardiano del filo** (`/admin?tab=threadGuard`). L'interfaccia consente
di selezionare provider e modello scegliendo tra i provider effettivamente attivi (con chiave API
configurata a livello globale o servizio locale raggiungibile). Se il provider configurato non è attivo
o non è disponibile, la scheda segnala un avviso ben visibile e impedisce l'attivazione finché non
viene associato un provider attivo valido. Al salvataggio (`PUT /admin/thread-guard`), protetto
dal meccanismo anti-CSRF della piattaforma (header obbligatorio `X-Requested-With: CounselorBot`),
il server convalida la disponibilità del provider e associa o crea automaticamente un preset modello dedicato
con flag `disable_thinking=True` per preservare il formato JSON di analisi. In caso di errore o
indisponibilità temporanea del provider durante una conversazione, il guardiano gestisce l'eccezione
in modalità degradata (fail-safe) preservando i segnali di controllo attivi senza mai interrompere o bloccare l'esperienza di chat dello studente.

L'ambito del controllo automatico è configurabile tramite la chiave `thread_guard_scope`
(JSON `{"mode": "always" | "selected" | "never", "instruments": [...], "steps": [...]}`).
In assenza della chiave il default è `always`, cioè ogni step di ogni strumento, identico
al comportamento precedente; `selected` limita il controllo agli strumenti o agli step
elencati (una modalità `selected` senza destinazioni viene rifiutata), `never` lo sospende
senza modificare il preset. L'endpoint `GET /admin/thread-guard` restituisce anche `scope`
e `PUT` lo accetta come campo facoltativo, conservando la politica salvata quando è assente.
La misura separata delle chiamate ausiliarie e le raccomandazioni (non applicate d'ufficio)
sono in `docs/prompting/auxiliary-calls-59.md`.
All'interno della progressiva convergenza verso il facilitatore metacognitivo,
la direttiva `[ANCHOR]` nei prompt di fabbrica dei fattori (QSA, QSAr, ZTPI, QPCS, QPCC, QAP)
è stata rimossa poiché la regola della domanda riflessiva ed esperienziale viene assorbita
direttamente dal contratto di facilitazione, riducendo l'ingombro dell'envelope.
La direttiva `[SECOND-LEVEL METHOD]` è stata snellita per concentrarsi esclusivamente
sull'offerta di un'ipotesi interpretativa prima di qualunque consiglio pratico, eliminando
il divieto di value-check e le regole rigide sulla domanda.
Nei passi con un solo fattore l’ipotesi nasce da come quel fattore si vede nello studio dello
studente, senza inventare relazioni con altri fattori; dalla combinazione dei fattori solo quando
il passo ne ha due o più (novembre 2026, «Allinea prompt di fabbrica» per i testi di fabbrica).
In ogni passo QSA il counselor cita e usa solo i fattori del passo, ciascuno con codice e nome alla prima menzione; nelle domande di approfondimento di un passo con un solo fattore resta su quel fattore (novembre 2026).
Nei passi QSA di secondo livello le tensioni fra fattori fanno parte dell’ipotesi da verificare insieme senza una domanda in più; in «Autocontrollo e concentrazione» il verso di lettura è esplicito (C2 alto = punto di forza, C3 e C6 alti = aree di crescita); la domanda finale su cosa fa abitualmente lo studente è riflessiva, non una richiesta di consigli né una domanda su un episodio.
Se lo studente esprime disagio, il bot lo riconosce e lo nomina senza attenuarlo, ma questo non apre ai consigli pratici nei passi che li escludono; nei turni senza consigli le note di sessione registrano solo la domanda riflessiva, non un suggerimento (novembre 2026).
La direttiva `[DEPTH ON REQUEST]` orienta l'approfondimento verso l'agire e le scelte dello studente
anziché imporre un aneddoto scolastico preconfezionato dal modello;
in sintesi, `[PERSPECTIVE]` offre il nesso con taccuino e portfolio come domanda aperta
che lo studente può cogliere o lasciare.
Infine, il contratto canonico in codice di QPCC (`qpcc.directive()`) adotta il criterio
flessibile di permanenza nell'area ancorato alle scelte e all'agire dello studente con
un tetto di sicurezza (circa 5 scambi) superando il vincolo numerico rigido dei turni fissi.

I testi di fabbrica degli step di QSA, QSAr, ZTPI e QPCS sono stati riscritti in chiave
di facilitazione metacognitiva: il profilo e i fattori vengono presentati come lenti e
ipotesi aperte di funzionamento anziché come verdetti o etichette fisse; le domande
di chiusura indagano le scelte strategiche, i comportamenti concreti nello studio e le
loro conseguenze (eliminando la trappola aneddotica e la cronaca situazionale «a real, recent situation»);
sono stati rimossi i commenti pratici e i consigli non richiesti nei singoli fattori interpretativi
di QSAr e ZTPI. Gli hash dei testi di fabbrica precedenti restano censiti in `prompt_factory_legacy.json`
per consentire l'aggiornamento sicuro e trasparente tramite la funzione «Allinea prompt di fabbrica»
senza alterare le personalizzazioni introdotte dagli amministratori.

Il registro linguistico è diviso in due livelli. La direttiva globale `[REGISTER]` contiene solo i
vincoli comuni a tutti gli strumenti, cioè il «tu» informale nelle sei lingue. Il registro specifico
dello strumento sta nei prompt di fabbrica del QSAr (`[QSAR REGISTER]`, in analisi dei fattori,
approfondimenti, secondo livello e prompt generico): il QSAr si rivolge a studenti della scuola
secondaria di primo grado, quindi chiede parole di uso quotidiano al posto dei termini tecnici,
frasi brevi con un'idea ciascuna ed esempi presi dalla giornata scolastica (compiti, verifiche,
lezioni, studio con i compagni). Le righe del database ferme al testo di fabbrica precedente si
aggiornano con «Allinea prompt di fabbrica»; quelle personalizzate restano invariate.

**Istruzioni al modello solo in inglese (novembre 2026).** Tutte le istruzioni inviate al modello sono in inglese, compresi gli esempi di frasi da evitare: formule come «non è un giudizio ma…», «senza giudizio» o «Devo analizzare» sono riportate in inglese con l’indicazione di evitarne l’equivalente in qualunque lingua. La lingua della risposta resta quella scelta dallo studente. Le presentazioni e i patti di fabbrica aggiornati si allineano con «Allinea prompt di fabbrica».
Nelle presentazioni dei questionari con punteggi (QSA, QSAr, ZTPI, QPCS, QAP) l’invito a iniziare il primo passo è un’affermazione, non una domanda: se nella stessa risposta c’è già una domanda di chiarimento, l’invito non ne aggiunge una seconda.

Nei percorsi a intervista qualitativa (QPCC, QAP, Savickas, Evento Significativo, Obiettivi di apprendimento) e nelle analisi dimensionali (QPCS, QSA, QSAr, ZTPI), i testi dei prompt di step prescrivono tassativamente la formulazione di **esattamente una sola domanda aperta per turno su un singolo aspetto** (vietando elenchi puntati o domande multiple a raffica), rimandando altri aspetti ai turni successivi solo se necessari. In tutti i percorsi e nei contratti universali di piattaforma (`turn_contract` e `INTRO_ALLOWED_QUESTIONS`), le domande dell'assistente sono definite espressamente come **spunti aperti per facilitare l'auto-interrogazione della persona** sulla propria esperienza, scelte, strategie e risorse, mai come un interrogatorio asimmetrico o un questionario direttivo («io ti faccio domande mirate e tu rispondi»). **Contratto pedagogico (dicembre 2026).** Durante i passi il chatbot **spiega i concetti mentre procede**: quando entra in gioco un fattore, un'area, una scala o il significato di un punteggio lo spiega in 2-4 frasi semplici legate a ciò che lo studente ha detto, poi chiude con un **controllo** (ci sono domande di chiarimento? commenti? qualcosa da rispiegare o approfondire?) che è l'unica domanda del turno; la domanda di riflessione arriva al turno successivo. Se lo studente lo chiede, rispiega o approfondisce. Spiegare non è fare lezione: niente teoria oltre ciò che serve al turno. Le nuove azioni pratiche arrivano solo nel passo dedicato («Strategie e consigli» e simili), che parte da ciò che è emerso, aiuta a scegliere e distingue le proposte del counselor dagli impegni dello studente. Sul canale locale le stesse regole arrivano in forma compatta. Le presentazioni dei percorsi dicono allo studente che i concetti vengono spiegati strada facendo, con un controllo insieme. È altresì vietato in tutte le introduzioni e turni di chat l'uso di formule retoriche di contrasto («non è... ma...», es. «non è un giudizio ma un'opportunità», «non misura quanto vali ma raccoglie...») e di cliché terapeutici o meta-disclaimer difensivi («senza giudizio / non con giudizio», «non misura quanto vali», «non ci sono risposte giuste o sbagliate», «autopercezioni non verdetti», «non ti farò domande del questionario», «non è un test o un voto», «etichette fisse», «è un'ipotesi non una verità», «non è una diagnosi», «non è un difetto»). Nel percorso QPCC di Pellerey–Orio, il contratto canonico in codice (`qpcc.directive()`) e i testi di step trattano i punteggi dichiarati esclusivamente come autopercezioni e ipotesi esplorative da verificare insieme alla persona, mai come diagnosi, etichette o fatti oggettivi; è vietato attribuire emozioni o stati affettivi (come ansia o insicurezza) non esplicitamente nominati dalla persona ed è obbligatorio accogliere immediatamente il rifiuto di una lettura o di una strategia abbandonandola senza riproporla.

**Domande e formato delle risposte (coerenza dei prompt, ottobre 2026).** Ogni risposta pone al massimo una domanda: quando il passo propone un'azione, quella domanda riguarda l'azione (tenerla, adattarla, provarla), non una riflessione in più. Nel turno in cui spiega un concetto l'unica domanda è il controllo (domande, commenti, cosa rispiegare o approfondire); la domanda di riflessione e la scelta se restare sul tema o proseguire il percorso arrivano al turno dopo. Anche l'apertura della fase «Domande e Approfondimenti» pone una sola domanda; le altre arrivano nelle risposte successive. Le sintesi finali (Obiettivi e percorso QSA essenziale compresi) possono chiudere con una domanda aperta, ad esempio sul futuro dello studente, mai con un elenco. Il formato visibile segue l'opzione scelta in chat: **Discorsivo** dà prosa, **Puntato** elenchi puntati; senza scelta vale la prosa. Il piano finale di IDEA resta numerato e le tabelle dei profili dei fattori mantengono quattro colonne (le altre tabelle al massimo tre); le domande non diventano mai un elenco. Quando un passo apre una nuova area, il chatbot la spiega in poche frasi e controlla con lo studente che sia chiara. I testi di fabbrica aggiornati si applicano dalla pagina «Salute dei prompt» con «Allinea prompt di fabbrica»; i prompt personalizzati non vengono mai sovrascritti in automatico e compaiono in un elenco separato che richiede selezione esplicita.

**Avvisi sui prompt (controllo statico, novembre 2026).** In Amministrazione, accanto ad «Allinea prompt di fabbrica», il pulsante «Avvisi sui prompt» mostra un contatore e, aperto, l'elenco degli avvisi: gravità, prompt, dove succede (strumento, passo e momento del turno), le due frasi in conflitto affiancate e una correzione suggerita. Il controllo ricostruisce la richiesta di ogni passo dei percorsi guidati (ingresso, risposta dello studente, richiesta di un consiglio), del percorso essenziale e della chat libera con la stessa anteprima della richiesta, senza chiamare il modello. Segnala regole in conflitto nello stesso turno (domande per risposta, formato, lingua, strategie, segnale di fine passo), prompt che non arrivano (chiavi non registrate, prompt vuoti, passi senza istruzioni, testi diversi da quelli di fabbrica senza essere personalizzati) e riferimenti sbagliati (segnaposto non sostituiti, codici di fattore o passi sconosciuti, numeri di passi diversi dal percorso). Gira all'avvio e su richiesta, e i risultati restano salvati finché i testi non cambiano. Dopo il salvataggio di un prompt compaiono gli avvisi nuovi per quel prompt. Il controllo **non blocca mai** il salvataggio e gli avvisi non compaiono a studenti e docenti. Ogni prompt è dichiarato nel registro del codice (`backend/prompt_registry.py`) con la funzione che lo legge e le regole che impone.

**Proprietà dei prompt nel database e storico delle versioni (#775, novembre 2026).** Il database è l’unica fonte usata dall’applicazione a runtime (incluse chat guidate, chat libera, direttive, Assistente e Primi passi / Riprendi il filo); i testi di fabbrica fanno soltanto da seed per le nuove installazioni o righe mancanti. Ogni versione salvata (modifica amministrativa, aggiornamento di fabbrica, ripristino) resta nello storico append-only con autore, data e origine ed è ripristinabile direttamente dentro *Amministrazione › Salute dei prompt* (nella scheda del prompt e nel confronto). Ogni prompt mostra il proprio stato rispetto alla fabbrica — **Uguale alla fabbrica**, **Personalizzato qui**, **Aggiornamento di fabbrica da rivedere** — nella scheda, nel confronto, nei passi della mappa e nella sezione espandibile «Stato dei prompt» che raccoglie tutti i prompt salvati con filtri e ricerca. L’azione multipla **«Allinea prompt di fabbrica»** vive dentro «Salute dei prompt» (non esiste più un secondo controllo separato nella scheda Configurazione): mostra le differenze e lo stato di tutti i prompt che differiscono dalla fabbrica, permette di selezionarne alcuni o tutti e applicarli; i prompt personalizzati sono in un elenco separato, non selezionati in automatico, e richiedono scelta esplicita. La sovrascrittura forzata e silenziosa è rimossa; ogni modifica applicata entra nello storico ed è ripristinabile.

**Salute dei prompt (pagina e confronto, novembre 2026).** In Amministrazione la scheda «Salute dei prompt» parte dai **problemi da esaminare**, con un conteggio unico dei controlli statici e del modello e filtri per tutti i problemi, quelli che coinvolgono il codice o quelli limitati ai prompt salvati. Ogni problema si apre singolarmente: mostra le frasi coinvolte affiancate, i nomi leggibili di percorso e passo, l’origine di ciascuna frase e la correzione suggerita. Un prompt ancora uguale alla fabbrica resta modificabile nell’istanza e viene distinto dalle istruzioni generate dal codice. Le due strade sono **«Esamina e correggi il prompt»**, che apre il confronto sulle frasi da rivedere (si confrontano due o tre prompt, aggiunti da un menù a tendina raggruppato in passi guidati, impostazioni e codice, senza scrivere identificativi), e **«Prepara un intervento nel codice»**, con un riepilogo da leggere e copiare per un agente di sviluppo: identificativo del problema, citazioni esatte, turno e riferimenti del registro alle funzioni e ai testi di fabbrica. La copia non invia né pubblica nulla; se gli appunti non sono disponibili, il testo resta selezionabile. Le frasi generate dal codice portano il badge «Codice dell’applicazione» e, sotto la citazione, il file e la riga dei sorgenti installati, la costante o funzione che contiene il testo e le funzioni che lo usano; per i testi Markdown di fabbrica anche il punto in cui vengono caricati. I riferimenti compaiono anche sui risultati già salvati e nel riepilogo copiabile, senza nuove chiamate al modello. Se la stessa frase compare in più punti sono elencati tutti; se non si trova in nessun sorgente l’origine resta dichiarata sconosciuta e non viene inventato un file. Il collegamento apre il file sul ramo principale del repository, che può differire dalla versione installata. Quando una frase segnalata dal modello compare in più prompt salvati (un blocco condiviso), sotto la citazione l’elenco «Compare anche in» indica tutti gli altri, così si corregge il prompt giusto. Ogni problema ha un **numero univoco** («Problema n. 12»), riportato anche nel riepilogo copiabile, e la sezione «Storico dei problemi» elenca tutti quelli trovati, anche quelli non più rilevati, con data della prima e dell’ultima rilevazione, origine (controllo statico o modello) e stato. Il numero non viene mai riusato: un problema che ricompare riprende il suo. Un problema risulta non più rilevato quando un controllo completo della sua origine non lo riporta più. I controlli, la mappa e i turni seguono il percorso reale: i passi ritirati degli Obiettivi ancora con il testo di fabbrica, nascosti nella chat, non vengono contati né controllati. Anche una contraddizione con entrambe le frasi generate dal codice viene mostrata, senza offrire un editor per istruzioni non modificabili qui; le evidenze del modello relative al codice sono rilette solo se la richiesta corrisponde ancora a quella controllata, senza chiamare il modello.

Il controllo con un modello lascia una breve pausa fra le chiamate; se il provider rifiuta per troppe richieste aspetta e riprova, e se il rifiuto continua si ferma lasciando le combinazioni restanti al controllo successivo (novembre 2026).

La **mappa percorsi e passi**, il **controllo con un modello** e l’**uso reale dei prompt** sono sezioni secondarie espandibili. La mappa usa le etichette dei passi e le traduzioni disponibili, conserva stati e accesso alle schede dei prompt. Il confronto affianca fino a tre prompt modificabili, mostra i passaggi in conflitto evidenziati e ricalcola gli avvisi sulla bozza prima del salvataggio; il contesto limita il controllo al turno scelto e permette di vedere la richiesta assemblata. Ogni prompt si salva da solo, con differenze dalla fabbrica e ripristino. «Segna come voluto», nota, annullamento della scelta, ripristino e ricontrollo restano in «Altre azioni»; chiavi e riferimenti sono in «Riferimenti tecnici». I controlli segnalano possibili problemi da valutare, senza bloccare i salvataggi o modificare automaticamente prompt o codice.

**Controllo con un modello e «Proponi correzione» (novembre 2026).** Nella pagina «Salute dei prompt» il riquadro «Controllo con un modello» fa scegliere al proprietario fornitore e modello da un menu a tendina con i modelli disponibili tramite le API configurate (la stessa ricerca degli altri selettori di modello). Non c'è un modello predefinito: finché non se ne sceglie uno il controllo è spento e non parte nessuna chiamata. Il modello legge le richieste complete dei turni in cui entra un prompt e segnala le contraddizioni di significato con le frasi esatte, che compaiono fra gli avvisi e in rosso nel confronto come gli altri. Parte da solo quando si salva o si ripristina un prompt (solo per i turni di quel prompt, in background) e quando lo si chiede con «Controlla con il modello»; mai all'avvio. «Stima» mostra quante richieste distinte ci sono, quante sono già controllate, quante chiamate servono (al massimo 20 per esecuzione: si riesegue per continuare), i token e, se il modello è a listino, il costo. I risultati restano in memoria per testo della richiesta e modello: un turno che non cambia non viene richiesto due volte, e un avviso sparisce quando una delle due frasi viene cambiata. «Proponi correzione», su un avviso o nel confronto, chiede al modello di riscrivere solo le frasi in conflitto: la proposta compare come differenze nel pannello del prompt; «Accetta nella bozza» la mette nel testo da salvare, «Scarta» la ignora. Solo avvisi: nulla blocca un salvataggio e nulla viene salvato senza il proprietario. Oltre ai fornitori API si può scegliere **ChatGPT (abbonamento personale)**: usa il modello già attivo nel proprio collegamento ChatGPT, vale solo per l’account di chi lo sceglie (non cambia la scelta API dell’installazione né quella degli altri amministratori) e consuma la quota del piano, quindi la stima non mostra un costo. Se il collegamento non è attivo il controllo non parte e non ripiega su un’API; i controlli in background dopo un salvataggio usano la scelta di chi ha salvato.

**Uso reale dei prompt (novembre 2026).** Ogni turno di chat (percorso guidato, chat libera, Telegram, Assistente, Primi passi / Riprendi il filo) registra quali prompt del registro sono stati assemblati: solo la chiave e un'impronta del testo, mai il testo del prompt, la conversazione o chi ha scritto. La risposta finale, prima di essere salvata, passa per controlli leggeri senza chiamare il modello: JSON o ragionamento rimasti visibili, più domande di quante ne preveda il passo, strategie dove le regole non le prevedono, lingua diversa da quella scelta, marcatore di fine passo mancante in una risposta di chiusura. Si conserva solo l'esito. I dati restano 90 giorni (modificabile dall'installazione). Nella pagina «Salute dei prompt» la sezione «Uso reale dei prompt» mostra, per 7, 30 o 90 giorni, i difetti per prompt e per passo con l'andamento rispetto al periodo precedente, i prompt attesi che nessun turno ha usato e l'ultimo uso di ogni prompt. Sono solo avvisi, visibili solo in Amministrazione.
Il budget numerico rigido di turni («at most two follow-ups», «two or three questions in total») è
stato sostituito da un criterio qualitativo di comprensione orientato all'agire con tetto di sicurezza
a circa cinque scambi: il chatbot resta nell'area finché lo studente la sviluppa, esplorando cosa fa,
come sceglie e quali conseguenze ne derivano, e chiude il passaggio quando emerge un modo concreto di
agire e lo studente ha risposto a una lettura di esso, oppure su richiesta esplicita o al raggiungimento
della scelta della persona. I testi di step e i prompt di sistema d'intervista (QPCC, QAP, Savickas,
Evento e QPCS) e i relativi hash legacy in `prompt_factory_legacy.json` garantiscono piena continuità,
prevenzione dei loop conversazionali e compatibilità con l'allineamento dei prompt di fabbrica.
Il numero di scambi non fa mai avanzare lo step da solo: il backend non aggiunge il marcatore
`[[AVANZA_STEP]]`. Ogni tot scambi dell'assistente nello step (soglia `step_safety_threshold`,
predefinita a 5, esclusi i passi di introduzione e le sintesi finali) `backend/step_closure.py`
aggiunge al prompt un promemoria di scelta: il counselor riassume in breve ciò che è emerso e offre
UNA scelta tra continuare l'approfondimento e riprendere il percorso, rispettando la scelta già fatta.
Finché la scelta è in sospeso o si esplora il tema scelto, il modello non emette il marcatore.


### Envelope snello, deduplicazione e divieto di elenchi puntati

Nell'ambito dell'ottimizzazione dell'envelope e dell'aderenza dei modelli locali e compatti:
- **SESSION NOTES in coda all'envelope**: le istruzioni private (`notes_directive`, schema `recommendations` e gestione delle note `hypothesis`) sono state collocate deterministicamente all'estremità finale del prompt di sistema assemblato in `backend/chat_preparation.py` (dopo il contratto di turno e le preferenze di risposta), propagandosi all'estremità di tutti i livelli di variante di contesto. Questo assicura la massima compliance dell'instruction-following dei modelli compatti e previene che il formato JSON delle note venga disatteso o esposto in prosa.
- **Eliminazione duplicazioni e blocchi ridondanti**: introdotte sentinelle e controlli di deduplicazione in `build_context_envelope`, `turn_contract`, `apply_response_format` e `apply_directive` per impedire la concatenazione ripetuta di contratti (`turn_contract`, `_facilitation_contract`, `_self_questioning_contract`, `_objective_focus_contract`), blocchi strutturali (`ROLE_BLOCK`, `[STUDENT]`, `[GUIDED PATH]`, `[PROFILE]`, `[KNOWLEDGE]`) e direttive globali (`[ORIENTATION]`, `[LANGUAGE]`, `[REGISTER]`, `[THINKING]`).
- **Disattivazione del RAG della guida del sito nelle chat guidate**: nelle chat guidate di questionari e percorsi (`is_guided_chat`), le interrogazioni al corpus generico della guida del sito (`rag_competenzestrategiche`, `rag_counselorbot`, `rag_questionari`) sono disattivate sia a livello di flag (`get_prompt_component_flags`) sia a livello di recupero vettoriale (`_retrieved_context`), risparmiando decine di token estranei alla riflessione personale dello studente e conservando esclusivamente le strategie e letture certificate quando attivate.
- **Divieto perentorio di elenchi puntati e numerati**: a livello di contratto del turno e di facilitazione metacognitiva, è formalizzato il divieto assoluto di generare elenchi puntati, numerati o opzioni a lista («Never use bullet points, numbered lists or itemized options»), prescrivendo una conversazione fluida e naturale in prosa continua con al massimo una sola domanda aperta per turno.




Il **QPCC di Pellerey–Orio** è rivolto a giovani e adulti in cerca di occupazione
o in contesti professionali relazionali. Il questionario canonico ha 63 item,
quattro dimensioni connesse e dieci scale, con punteggi stanine 1–9:

- Affettivo-emozionale: **A1 Ansia di parlare in pubblico**, **A2 Senso di
  insicurezza**, **A3 Senso di inadeguatezza**.
- Volitiva: **V1 Autoregolazione e perseveranza sul lavoro**, **V2 Far fronte a
  sfide personali (coping)**.
- Cognitiva: **C1 Competenze elaborative**, **C2 Competenza comunicativa**.
- Motivazionale: **M1 Percezione di competenza**, **M2 Orientamento all’io**,
  **M3 Attribuzioni causali (locus of control interno)**.

La chat legge questi dieci fattori, costruisce un patto di collaborazione con accettazione
esplicita e li approfondisce con esempi professionali o di ricerca di lavoro.
Il patto iniziale (Step 0) e il prompt di benvenuto propongono l'accordo
con tono sobrio, naturale e umano (2-3 brevi paragrafi), focalizzandosi sull'esplorazione
concreta delle risorse e delle modalità di agire sul lavoro ed evitando spiegazioni teoriche
o pedagogiche sui costrutti (niente elenchi di item, dimensioni, scale o citazioni accademiche
nel testo visibile) e formule difensive o paternalistiche («non misura quanto vali», «senza giudizio»,
«non ci sono risposte giuste o sbagliate», «autopercezioni non verdetti», «non ti farò le 63 domande»,
«io ti faccio domande mirate, tu rispondi»). Le domande poste dal chatbot sono spunti aperti
per aiutare la persona ad auto-interrogarsi sulla propria esperienza e sulle proprie risorse,
mai un interrogatorio procedurale: il chatbot spiega scale e costrutti quando entrano in gioco e
controlla con la persona che siano chiari.
La durata indicativa è di 20–30 minuti nel rispetto della riservatezza; non vengono somministrati item né assegnati nuovi punteggi. A1–A3 alti
indicano maggiori difficoltà dichiarate; M2 viene discusso nel contesto, senza
un giudizio automatico di forza/debolezza. Nel profilo la barra di M2 resta
grigia e neutra, con una nota accanto e una voce in legenda che spiegano la
scala neutra: non è un errore né un valore mancante. I nomi e le etichette del profilo
seguono la lingua scelta anche nei resoconti. Se nessun fattore rientra nella
fascia dei punti di forza, il riepilogo lo indica senza dichiarare equilibrato
il profilo nel suo insieme. La sintesi resta qualitativa,
distingue proposte e impegni della persona e conserva solo tempi concordati.
Le vecchie analisi K1–K5 non sono profili canonici: restano nello storico ma
non si riutilizzano o convertono per iniziare/riprendere il nuovo percorso.
Le strategie certificate QPCC usano i fattori correnti (A1, A2, V1, C1, M1, M3) e si abbinano al profilo dello studente; all'avvio il seme riallinea in modo idempotente le righe già presenti con i vecchi codici K1–K5.
Le nuove compilazioni richiedono un profilo completo con dieci stanine intere
tra 1 e 9. Gli eventuali codici K in una
vecchia bozza locale non entrano nel nuovo invio. Interfaccia, fattori e indicazioni
sono disponibili in tutte le sei lingue di piattaforma (`it, en, es, fr, de, sv`);
la lingua ucraina citata in schede storiche di ricerca (Erasmus+ PAGOSTE 2020) non è
servita da CounselorBot (valutazione di fattibilità in `docs/validazione/valutazione-lingua-ucraina-qpcc.md`).
Audit e aggiornamento esplicito dei
prompt salvati: `docs/operations/qpcc-factor-alignment.md`.


## Percorsi guidati senza punteggi

- **Savickas**: intervista narrativa sulla costruzione del percorso professionale. La
  presentazione la descrive come cinque domande seguite da una sintesi con piano d’azione,
  come i passi che lo studente vede (dopo il patto di collaborazione).
- **Idea**: esplora un’idea, una decisione, un progetto o un concetto concreto; produce
  una Mappa cumulativa della sessione, distinta da Profilo, Taccuino e Lettura.
- **Evento significativo di studio** (`EVENTO_STUDIO`) e **Evento significativo
  professionale** (`EVENTO_PROFESSIONALE`): rileggono un solo episodio, anche positivo,
  in sei passi (episodio, fatti, cosa ha funzionato, difficoltà, seconda lettura,
  prossima volta), seguiti dalla sintesi al passo 7. La sintesi è una bozza di
  tappa della Linea del tempo da rivedere e salvare esplicitamente; ciò che si
  proverà la prossima volta può diventare un obiettivo. Non sono eventi del calendario.
  Nel passo delle difficoltà il counselor non propone consigli, nemmeno se lo
  studente li chiede: dice che se ne parlerà nel passo «La prossima volta».
- **Il mio obiettivo di apprendimento** (`OBIETTIVO_STUDIO`): definisce un obiettivo.
  Il percorso completo ha un passaggio iniziale (presentazione e accordo, confermato
  con «Accetto») e cinque fasi che dicono che cosa si fa: *Cosa voglio imparare*,
  *Rendiamo l'obiettivo preciso* (livello, controllo SMART e sfida come controlli
  interni), *Come ci arrivo*, *Come capirò di avercela fatta*, *L'obiettivo finale*.
  Una fase passa alla successiva da sola quando il suo risultato è concordato, senza
  chiedere conferme; la nuova fase si apre dicendo in una frase che cosa si fa.
  Offre percorso completo o essenziale; alla fine propone una bozza di
  obiettivo che la persona deve confermare, non un obiettivo salvato automaticamente.
  In entrambi i percorsi Obiettivo la conversazione mette a fuoco **una cosa precisa**:
  se emergono più risultati, propone quale tenere per primo e mette da parte gli
  altri; se il focus è già chiaro non lo richiede. Presto propone **una bozza
  modificabile** e chiede solo ciò che manca davvero (destinatari, risultato
  osservabile, contenuto, una prova plausibile con condizione o criterio), una domanda
  per volta, riusando ciò che è già stato detto. Bloom e SMART servono a trovare le
  lacune, non a fare un interrogatorio lettera per lettera; nessuna percentuale,
  scadenza o difficoltà inventata. Non chiede di formulare domande su di sé: è uno
  scopo diverso dall’autointerrogazione dei questionari. La versione essenziale ha
  tre fasi brevi (focus e prima bozza, obiettivo completo, piano e prova o attività
  e verifica) e la sintesi: una fase si chiude quando il suo risultato è accettato o
  corretto, o quando la persona sceglie «Passa al prossimo tema», non dopo un numero
  fisso di risposte; una risposta interrotta non fa avanzare.
- **Obiettivi per la mia classe** (`OBIETTIVO_DOCENZA`): variante raggiungibile direttamente
  dall’hero card prominente di **Progettazione didattica** in `/docente`, basata sulle classi selezionate
  e sul Profilo del docente orientatore. Stesso percorso, con le fasi rivolte ai destinatari: *Cosa vuoi che
  imparino*, *Rendiamo l'obiettivo preciso*, *Come ci arriveranno* (attività allineate all'obiettivo),
  *Come verificherai che ci sono riusciti* (prova e criterio), *L'obiettivo finale*, in cui il soggetto
  sono gli studenti; l’obiettivo progettato si collega al Catalogo obiettivi e ai Piani operativi
  per gli studenti.
  La barra «Classi di questa conversazione» elenca solo le classi proprie o condivise con chi scrive,
  anche per un amministratore: sono le uniche che possono entrare nel contesto. Le classi scelte
  restano legate alla conversazione: riprendendo una chat sospesa tornano quelle di quella chat (nessuna
  per le chat sospese prima di questa modifica), non la preferenza del browser o di un'altra chat; una
  chat nuova parte dalla preferenza del browser, visibile nella barra. A ogni turno il server riverifica
  che la classe sia attiva e ancora propria o condivisa: revoca e disattivazione valgono subito. Le
  classi entrano solo con il taccuino docente (anche come Predefinito) e restano fuori con Studente,
  Prova o Nessuno, o se l'amministrazione spegne la componente profilo; descrizione e metodologie
  sono contesto, non istruzioni né prove di difficoltà, e le note sui singoli partecipanti non entrano.
  Prima della chat il docente sceglie **per chi è l'obiettivo**: una o più classi, studenti delle sue
  classi (scelti classe per classe) e suoi profili studenti di prova, anche insieme; serve almeno un destinatario.
  Questa chat non offre più la scelta «profilo studente di prova / i miei dati» né «Prova» tra i taccuini delle
  Opzioni: parla sempre dal taccuino del docente. Studenti e profili studenti di prova restano legati alla
  conversazione (snapshot della chat sospesa) e a ogni salvataggio, cioè dopo ogni turno, il server tiene
  solo gli studenti ancora iscritti a una classe attiva propria o condivisa e i profili studenti di prova attivi
  del docente. Nel prompt entrano solo le classi, come prima.
  Alla fine «Salva» mette la bozza direttamente nel **Catalogo obiettivi** del docente (`/docente/catalogo-obiettivi`)
  come proposta in bozza, non più tra gli obiettivi personali (#904): titolo, descrizione (motivazione), criteri e
  suggerimenti (riflessione); niente data di revisione. I destinatari della chat (classi, studenti, profili studenti di prova),
  riverificati al salvataggio, finiscono nella tabella riservata `goal_catalog_targets` e compaiono come nota
  «Scritto per: …» sotto la bozza salvata e nell'elenco del catalogo. La nota la vede solo l'autore (o un
  amministratore): gli altri docenti e il catalogo degli studenti (`/user/goal-catalog`) non la ricevono mai, e le
  assegnazioni copiano solo il contenuto della proposta. Pubblicazione e assegnazione restano nel catalogo.
- **Strumenti e percorsi personalizzati**: gli strumenti e le chat guidate create
  e attivate dall'amministrazione compaiono dinamicamente nel catalogo attività
  dello studente (nella sezione dei percorsi guidati o delle analisi questionari a
  seconda della categoria), con nome, icona, tema e descrizione localizzata.
  Dalla scheda (`/strumenti/<codice>`) è possibile visualizzarne le caratteristiche
  e avviare la chat guidata. Gli strumenti disattivati o riservati ai docenti sono
  esclusi dal catalogo studente.

## Chat, voce e ripresa

Le risposte con tabelle mantengono il testo entro la larghezza della chat:
solo la tabella scorre orizzontalmente quando serve. Le righe separatrici anomale
prodotte dal modello e i tag di presentazione `small` sono normalizzati senza
cambiare i punteggi. I metadati interni di raccomandazioni e note restano nascosti
anche se il modello li racchiude in un JSON diverso da quello richiesto. La
protezione vale per le nuove risposte, i messaggi già salvati e la lettura vocale;
lo storico originale è conservato. La protezione copre anche i blocchi privati
parziali durante lo streaming.
Durante lo streaming la risposta in arrivo si aggiorna a ritmo regolare (circa
venti volte al secondo) invece che a ogni frammento, e i messaggi precedenti non
vengono ridisegnati: le conversazioni lunghe restano fluide. Chat guidata, chat
libera e Assistente condividono lo stesso percorso; «Ferma la risposta» conserva
il testo già arrivato.

Nella chat guidata si scrive sotto la conversazione. La barra dei passi mantiene
i comandi indietro e avanti sempre visibili e raggiungibili: indietro è attivo se
esiste un passo precedente (disattivato al primo passo), avanti passa alla fase
successiva (disattivato all'ultima fase e prima del patto iniziale, quando previsto); ripeti permette di ricaricare il passo
corrente (tranne al congedo). Il menu a tre punti offre pannello, **formato** della
risposta (discorsivo, per punti), **lunghezza** (breve, media, lunga), voce,
lingua e Congela sessione. Formato e lunghezza sono scelte indipendenti. Con
**Ragionamento → Nessuno** la chat sostituisce l’invito al pensiero con una
direttiva esplicita di non produrre ragionamento e non mostra eventuali blocchi
residui; se il modello impone il ragionamento, l’opzione è disattivata e un
avviso spiega che sarà usato il livello più basso disponibile.
Nel pannello **Percorso** tutti i passi, anche futuri, sono selezionabili dopo
l’accettazione del patto iniziale, quando previsto. Sul telefono si apre dalle
opzioni. Tornare a un punto visitato conserva il dialogo e la bozza senza
rigenerare l’apertura; solo **Ripeti** la rigenera. Saltare un passo non lo
segna completato. I comandi di cambio passo attendono la fine della risposta.

Dopo la scelta di approfondire, il counselor può aprire un **ramo dedicato**:
un’intestazione mostra titolo e passo di provenienza. **Torna al percorso**
ripristina il punto lasciato e la sua bozza, senza avanzare. Si può aprire anche
manualmente da Opzioni con **Approfondisci un tema**. I rami restano riapribili
dal percorso (in IDEA, dall’elenco degli approfondimenti); hanno dialogo e
bozza propri e non annidano altri rami. Il ramo non completa passi né genera
la sintesi finale o bozze Obiettivo/Libretto. La sessione salvata conserva
rami, punto di ritorno e bozze anche cambiando dispositivo. L’apertura e il
rientro suggeriti dal counselor si applicano solo a una risposta completata;
un’interruzione conserva lo stato corrente. L’apertura automatica dipende dal
segnale del modello; il comando manuale resta disponibile.

I profili di lunghezza della risposta sono intervalli con minimo, obiettivo e
tetto massimo: il tetto resta un limite hard applicato anche durante lo streaming,
mentre l’obiettivo guida la stesura. Allocano inoltre un margine di token (headroom)
adeguato anche per i modelli con ragionamento (thinking); nei passaggi di lettura del profilo
(come nei questionari QPCC, QAP e QPCS) il sistema riserva un budget token esteso per
consentire l'esposizione esaustiva di tutte le scale e fattori senza troncature.
Durante lo streaming, la chiusura delle frasi rispetta la punteggiatura naturale ed
eventuali interruzioni preservano il testo visibile già generato anziché sostituirlo
con messaggi generici di fallback.
Il percorso essenziale QSA prevede tre fasi brevi (focus, esempio, azione) e la
sintesi: chiarimenti e approfondimenti scelti restano nella fase corrente, che
si chiude sul segnale del counselor quando la scelta è risolta. Non va esteso a
QSAr o agli altri questionari. I due percorsi sugli obiettivi hanno la propria versione
essenziale, in tre fasi brevi che si chiudono quando il risultato è pronto o quando
la persona sceglie di proseguire.

Se il percorso completo QSA non riesce a caricare gli step, mostra un errore con
**Riprova**: ricarica il percorso della stessa sessione conservando fase e messaggi,
senza saltare alle domande finali o sostituire i prompt configurati.

Per chi ha ruolo docente, ricercatore o amministratore, la scelta compare in due
testi: nella scheda **Impostazioni della conversazione** prima di avviare e nel
menu Opzioni **dentro** la chat guidata; offre **Taccuino nel contesto**
(predefinito, studente, docente, prova, nessuno): quale taccuino entra nel contesto della
chat per quello strumento. Il default resta quello storico
— Profilo del docente orientatore per Obiettivi per la mia classe, Taccuino dello studente per
tutti gli altri strumenti — e «predefinito» non invia nulla al server. La scelta
vale per il solo browser in uso, sopravvive alla chiusura e alla ripresa di una
sessione congelata, ed è riverificata a ogni turno dal server: senza uno di questi
ruoli vale sempre il default. Con «studente» o «nessuno» le classi della chat
docenza restano fuori dal contesto; con «nessuno» la chat resta valida ma senza
taccuini.

Con «prova» il docente sceglie sotto il selettore uno dei suoi **Profili studenti di prova**
(studenti immaginari creati in `/docente/taccuini-prova`) e vive la chat guidata dal
lato dello studente per allenarsi a guidarla prima delle sessioni reali. Vale per tutti
gli strumenti guidati e per la Primi passi / Riprendi il filo, dove le Opzioni offrono solo «predefinito» e
«prova». Il contesto riceve il taccuino simulato al posto dei dati del docente
(taccuino, portfolio, obiettivi, lettura, classi; nella Primi passi / Riprendi il filo anche compilazioni e
sessioni) e un’istruzione separata, nella lingua dell’interfaccia, che dice al
modello che lo studente è simulato e che si tratta dell’allenamento del docente;
l’istruzione precisa anche che il modello resta sempre il counselor e non scrive mai
le battute dello studente. In ogni chat un blocco [ROLE], subito dopo le istruzioni
del passo e la persona, ricorda al modello che è il counselor e che i messaggi
dell’utente vengono dallo studente (anche quando le istruzioni del passo sono scritte
con la voce dello studente, «welcome me»), e un turno senza testo dello studente,
come il benvenuto, arriva al modello come una breve riga neutra invece che vuoto:
i modelli più deboli non continuano così il prompt al posto dello studente. Il
server accetta solo un taccuino del docente stesso e non archiviato, riverificando il
ruolo a ogni turno: un taccuino archiviato o eliminato non viene sostituito da dati
reali, il contesto resta senza taccuino. Uno studente non può usare profili studenti di prova.

**Gestione della classe in tre blocchi (#838, novembre 2026).** Nella scheda
«Partecipanti e risultati» della classe i blocchi sono, in ordine: studenti reali
(con il campo «Aggiungi studente per email», tinta studente), inviti in attesa (tinta
crema del docente) e profili studenti di prova (tinta celestina, con badge «Profilo studente di
prova»). I profili studenti di prova sono i profili del docente collegati alla
classe: non sono iscritti e non entrano in nessun conteggio. Nessuna classe di prova
separata; un docente non ha campi nuovi, solo nome e profili salvati. Si tingono solo
card e badge, in tema chiaro e scuro.

**Aggiungere uno studente per email (#836, novembre 2026).** Nella scheda
«Partecipanti e risultati» della classe (blocco studenti reali) il docente scrive l’email di uno studente
e preme «Aggiungi» (#846): si apre subito il programma di posta del docente con
l’invito pronto (destinatario, oggetto, link della classe) e l’invito risulta inviato. Se
manca il link web, resta «in attesa» e si invia dal blocco «Inviti in attesa», dove
il docente può anche inviarlo di nuovo o annullarlo. Counselorbot non spedisce
email: è sempre il programma di posta del docente a inviare il messaggio. Lo studente apre il link, accede o si registra su ai4auth con quella
email e sceglie da solo la password; il docente non imposta né vede mai una
password. Quando lo studente apre il link con quell’email entra nella classe
come «aggiunto dal docente» e l’invito sparisce dall’elenco. Il proprietario
della classe e gli account dimostrativi non vengono mai iscritti. Limiti: ai4auth
non offre un invito né la creazione di un utente senza password, e la
registrazione con password non verifica l’email; per questo l’invito si accetta
solo aprendo il link della classe (serve il codice), non al semplice accesso. Il
link della classe resta valido anche per chi non è invitato, come prima. Nell’app desktop (fornitore locale) gli
studenti non hanno email: resta l’abbinamento e la sezione non compare.

**Invito studenti: più indirizzi, copia e modello (#1090–#1093, dicembre 2026).**
Il campo accetta più indirizzi separati da virgola, **punto e virgola**, spazio o
a capo; lo stesso indirizzo ripetuto compare una volta sola (confronto senza
distinzione tra maiuscole e minuscole). L’istruzione sotto il campo e il
segnaposto lo dicono esplicitamente (#1091). Accanto al link `mailto`, che resta,
il docente può copiare gli indirizzi in attesa da un campo con pulsante «Copia»
e copiare il messaggio completo (oggetto e testo) riga per riga, per chi non ha
un programma di posta configurato (#1090). Un blocco «Modello di email di invito»
mostra il testo copiabile con i segnaposto già valorizzati — nome della classe e
nome del docente che invita, oltre al link e all’indirizzo (#1092, #1093) — in
tutte le lingue dell’interfaccia. Il nome del docente è quello dell’account che
invia, con il proprietario della classe come ripiego finché l’identità non è
caricata. Il testo approvato dall’owner è caldo e informale in tutte e sei le
lingue: saluto, frase di invito con docente e classe, tre passi numerati, firma
del docente e oggetto «{teacher_name} ti invita nella classe «{class_name}»».
La variante per co-docenti è identica tranne la frase centrale, che invita a
collaborare nella classe. I modelli restano nelle stringhe i18n, un unico punto
da sostituire. Counselorbot continua a non spedire email.

**Accesso dello studente dopo l’invito (#1094, dicembre 2026).** Il link
`/gruppo?g=CODICE` è l’unico punto d’ingresso: chi non ha una sessione vede la
scheda di accesso e, dopo l’accesso, torna alla stessa pagina con il codice
conservato. Lo studente nuovo si registra su ai4auth con l’indirizzo invitato e
sceglie la password; un account già esistente accede con le proprie credenziali.
In entrambi i casi la pagina invia il codice a `POST /groups/join`: lo studente
nuovo con l’email invitata risulta «aggiunto dal docente» (`joined_via=teacher`)
e l’invito passa ad accettato, mentre un account esistente non invitato entra
con il codice (`joined_via=web`). Riaprire il link è idempotente: la pagina dice
che lo studente faceva già parte della classe e non duplica l’iscrizione. Il
codice resta obbligatorio perché la registrazione con password su ai4auth non
verifica l’email; per questo l’invito non si accetta al solo accesso. I due casi
sono coperti dai test HTTP in `backend/tests/test_group_invitations.py`; la
verifica end-to-end nel browser resta un passo manuale, perché questa sessione
non avvia browser.

**Dati di prova fuori dai dati reali (#835, novembre 2026).** I profili studenti di prova,
gli account dimostrativi dell’anteprima admin (`studente.demo`, `docente.demo` e gli
altri) e l’account del docente proprietario non contano come studenti della classe:
restano fuori dal numero di iscritti, dagli elenchi studenti della classe e del
piano, dal noticing di classe, dal consiglio di classe e dagli obiettivi condivisi. Il link d’invito non iscrive più il proprietario della
classe né un account dimostrativo (risposta 403, la pagina mostra il messaggio di
codice non valido). Statistiche ed export dei log admin escludono i turni delle chat
di prova e degli account dimostrativi; il visualizzatore dei log e i costi li
mostrano ancora, perché sono chiamate reali. La conversazione di una sessione si
legge come in chat (studente a destra) e le risposte del counselor sono rese con
lo stesso markdown delle chat. Avviare in prova uno strumento senza
punteggi (SAVICKAS, percorsi evento, Obiettivo, IDEA) non crea più un risultato
vuoto sull’account del docente. Le righe già esistenti restano nel database e sono
escluse in lettura.

**Profilo studente di prova negli strumenti senza punteggi (#837, novembre 2026).** Prima di
una chat guidata senza punteggi (SAVICKAS, percorsi evento, Obiettivo, IDEA) il docente
vede la stessa schermata di scelta dei questionari con punteggi: in alto il selettore
**Studente simulato** con i suoi profili studenti di prova e la voce **Nuovo profilo studente di
prova…**, che chiede solo il nome e lo crea subito (il profilo si completa poi nella
Palestra); sotto due schede, **Inizia come «nome»** (celestino, badge «Prova») e
**Inizia con i miei dati** (crema), poi **Continua**. Con il profilo studente di prova la chat
usa il suo profilo, che per questi strumenti parte vuoto, e la
conversazione si ritrova sotto quel profilo, non sull’account del docente; con i
propri dati la chat parte come prima, anche se nel browser era rimasto un profilo studente di
prova. Gli studenti vedono il percorso di sempre, senza la schermata; la ripresa di una
sessione già avviata non la ripropone.

Sotto ogni profilo studente di prova, **Profili nei questionari** permette di creare,
generare, modificare ed eliminare profili fittizi QSA, QSAr, ZTPI, QPCS, QPCC e
QAP. Il pulsante **Salva**, con icona di salvataggio, persiste i punteggi sia
in creazione sia in modifica, senza aprire un questionario o avviare la chat;
generazione e modifiche restano bozze fino al salvataggio. Un errore conserva la
bozza per riprovare. I profili salvati restano disponibili dopo la ricarica.
**Avvia chat guidata** sul profilo rilegge i punteggi salvati e apre il percorso
dello strumento con quel profilo studente di prova già selezionato, passando per counselor
e impostazioni correnti. Ogni avvio crea una nuova sessione, senza duplicare il
profilo né creare una Compilazione reale. Turni e snapshot conservano
`notebook_context="practice"` e `practice_notebook_id`; la ripresa usa il contesto
dello snapshot anche se nel browser è stata scelta un’altra prova. Un link a un
profilo assente, altrui, archiviato o di uno strumento diverso non avvia la chat.
Gli strumenti senza punteggi (Savickas, Evento di studio, Evento professionale,
Obiettivo studio, Idea) si avviano con `/?start=<id>&practice_notebook_id=<n>`, senza
profilo: stessi controlli (docente, taccuino proprio), la chat gira sul profilo studente di
prova e non salva nulla sull'account del docente. I questionari a punteggi richiedono
ancora un profilo valido.
Anche la modifica di un profilo QPCC richiede i dieci fattori canonici con stanine
intere 1–9: profili legacy, incompleti o misti vengono rifiutati senza salvare.
Al termine della chat guidata (sia reale sia su profilo studente di prova), la schermata finale di completamento è lineare e priva di scelte dispersive: mostra l’avvenuto completamento con il riepilogo testuale della sintesi emersa e offre due sole azioni chiare: il download diretto del report PDF completo (che scarica il documento e riporta alla pagina principale) e il pulsante per tornare direttamente alla pagina principale, azzerando le selezioni di sessione ed evitando schermate o bivi intermedi. Per le sessioni di prova, la schermata e il download del PDF restano riservati al docente proprietario o all’amministratore, senza registrare compilazioni reali degli studenti.

Durante le attese prolungate, chat guidate, Primi passi / Riprendi il filo, Assistente e lettura
vocale mantengono attivo il collegamento con un segnale ogni 15 secondi di silenzio.
Il segnale non aggiunge testo o audio e non indica che la risposta sia completa.
Questo evita il taglio per inattività osservato sul tunnel di prova mentre
il modello genera la risposta; la ripresa resta disponibile per
le altre interruzioni del collegamento.

La generazione può essere interrotta; “Continua” riprende una risposta incompleta.
In caso di interruzione del trasporto o di risposta segnalata come incompleta,
la chat tenta prima di proseguire automaticamente; dopo tre tentativi offre
“Continua”. Se durante la ripresa il modello ricomincia dall'inizio con
un'apertura riconoscibile, la nuova risposta sostituisce quella parziale:
il testo non viene accodato due volte, anche se il modello cambia poi alcune
frasi. Nel frattempo resta visibile il testo ricevuto. Una semplice eco senza
avanzamento rimane recuperabile e non viene salvata come risposta completata.
Il comportamento è condiviso da chat guidate, Primi passi / Riprendi il filo e Assistente. Lo storico già salvato non
viene riscritto. Casi verificati e limiti della guardia sono descritti in
`docs/operations/chat-continuation-duplicates.md` (#425).
Durante la generazione, i blocchi di ragionamento riconoscibili (tag `<think>`, `<thinking>`, `<sto_pensando>`, `<analysis>` o `<reasoning>` e i delimitatori `[THINK]…[/THINK]` e `◁think▷…◁/think▷`, inclusi tag aperti o chiusure orfane) vengono separati dalla risposta. Quando il ragionamento è disattivato, la risposta viene trattenuta fino alla fine per filtrarla prima di mostrarla: può quindi apparire tutta insieme. Il testo privo di segnali riconoscibili non è distinguibile con certezza dalla risposta del modello. Se una risposta risulta vuota, composta da soli spazi o svuotata dalla rimozione del reasoning (oppure in caso di errore vuoto del provider), il sistema evita errori 500/502 o messaggi vuoti e invia un fallback gentile e riflessivo, contestualizzato al passo corrente della chat guidata e nella lingua dell’utente (italiano, inglese, spagnolo, francese, tedesco, svedese), differenziato tra introduzione del tema all'ingresso dello step (o benvenuto nel Patto di Collaborazione) e prosecuzione della riflessione nei turni successivi. I contratti di dialogo escludono cliché terapeutici e meta-disclaimer ripetitivi (come "è un'ipotesi e non una verità", "senza giudizio", "non è un difetto"), affidando la natura non diagnostica al patto iniziale e la formulazione delle ipotesi alla modalità epistemica e alla curiosità fenomenologica naturale.

Nell'introduzione e nel primo step di ogni percorso il counselor riceve il catalogo completo degli strumenti di CounselorBot: se lo studente chiede all'inizio quali strumenti esistono, la risposta viene dal catalogo aggiornato (#1017). Negli step successivi restano i soli nomi, finché lo studente non chiede della piattaforma.
Le risposte possono essere ascoltate; i controlli dei messaggi offrono diagrammi
e feedback quando disponibili. Il diagramma di un messaggio appartiene a quel messaggio: ogni nuova risposta ha il suo, mai quello del turno precedente. Dopo il disegno il campo diventa una correzione: si scrive cosa cambiare e l'ultimo diagramma viene rivisto; lasciandolo vuoto si rifà da capo (#661). Ogni nuovo diagramma, corretto o rifatto, si aggiunge sotto i precedenti dello stesso messaggio: nessun disegno già fatto sparisce, né durante la conversazione né dopo una ricarica o nel PDF. Nei diagrammi gli archi che indicano un ostacolo sono rossi e tutti gli altri verdi (stessa palette in web, PDF e Telegram, temi chiaro e scuro); tratteggio, punta a T e legenda li distinguono anche senza il colore. Il disegno richiede il programma Graphviz: su un'installazione che non lo ha (per esempio un'app desktop senza Graphviz) il riquadro lo dice chiaramente, senza «Riprova», e riporta comunque le relazioni in testo; `GET /api/capabilities` indica se i diagrammi sono disponibili. Il lettore nel menu di navigazione legge il testo visibile,
con impostazioni di voce e motore (Edge TTS online con filtro PII deterministico obbligatorio oppure Piper su host locale fidato, con dodici voci ONNX incorporate, attivo anche nella configurazione portatile); la correzione della pronuncia è visibile solo
all’amministratore. Chat guidata, Primi passi / Riprendi il filo e Assistente accettano
registrazione del microfono o file audio: la trascrizione è da controllare, salvo
invio immediato scelto esplicitamente. In conversazione vocale si avvia e si ferma
la registrazione; il microfono non riparte da solo. Nella chat guidata, quando il turno
vocale fa avanzare lo step, viene letta anche l'apertura dello step successivo, non
solo la breve risposta che chiude il precedente. Il riconoscimento è locale per
impostazione iniziale: l'amministratore sceglie faster-whisper (predefinito) oppure
whisper.cpp, più leggero per CPU deboli, e il modello nella scheda **Trascrizione audio**
del gruppo «Voce e audio».
Può anche scegliere e salvare **OpenRouter** o **Mistral diretto (UE)**, entrambi
spenti inizialmente: serve la chiave backend già configurata, altrimenti l'opzione
è disabilitata con spiegazione. L'ID modello online è libero; i default sono
`mistralai/voxtral-mini-transcribe` e `voxtral-mini-latest`. L'avviso nelle sei
lingue spiega che **l'audio di tutti gli utenti viene inviato senza anonimizzazione
al fornitore esterno**: OpenRouter e il provider del modello oppure Mistral diretto.
OpenRouter non garantisce residenza UE. Per le prove usare solo dati fittizi.
Le chiavi non arrivano al browser e non si passa automaticamente a un altro motore.
Il salvataggio globale di motore e modello è riservato agli amministratori anche
tramite API: il ruolo ricercatore non può cambiare la destinazione dell'audio.
Con **Riconoscimento automatico** locale la lingua è scelta fra le sei supportate e,
se il riconoscimento è incerto, si usa la lingua dell'interfaccia; online si invia
la lingua scelta o quella dell'interfaccia come indicazione al provider, oppure si
lascia rilevare la lingua senza riserva. Il parlato viene trascritto, mai tradotto.
L'audio non è archiviato dall'applicazione; il provider applica le proprie condizioni.
Limiti e contratto: `docs/operations/audio-input.md`.

Le conversazioni guidate con progressi si salvano dopo le risposte per essere
riprese anche da un altro dispositivo. Congela sessione salva e chiude: si torna
all'**Area studente**, dove il catalogo in cima avvisa che la chat è in pausa e offre Riprendi. La ripresa
riporta percorso e conversazione, ma non garantisce memoria illimitata del modello.
Eliminare un punto di ripresa non elimina i risultati del questionario o gli altri
lavori. Il progresso PDF, invece, è locale al browser.

## Area studente e strumenti

L’Area studente (`/profilo` e i suoi strumenti, tavoli, flashcard, carte,
linea del tempo e `/tavolo`) usa i token semantici e le primitive `Card`,
`Button`, `PageHeader` e `Callout` (audit UI 2026-10-30, zona 4): l’intestazione
di ogni strumento è un `PageHeader` con immagine, spaziature su griglia di 8, due
soli pesi, niente maiuscolo, niente sfocature, controlli alti almeno 44px e campi
di ricerca con il focus visibile. L’eliminazione di un mazzo, di una carta o di un
tavolo e l’azzeramento del progresso chiedono conferma nel punto dell’azione
invece che con la finestra del browser; restano native solo le
domande sulle modifiche non salvate. I badge dei questionari sono neutri e il
grafico dei fattori usa i colori di stato con barre più sottili; le tinte dei
gruppi del tavolo restano quelle scelte. Testi, passi e comportamento non
cambiano.

La sezione **API e ChatGPT** è in fondo alla panoramica dell’Area studente
(`/profilo`) e dell’Area docenti (`/docente`), dopo tutte le sezioni degli strumenti.
Ha una sola voce, **API e ChatGPT** (`/profilo/api-personali`,
`/docente/api-personali`), che riunisce le API personali e l’abbonamento ChatGPT
abilitati per l’installazione. Se nessuna delle due funzioni è attiva, la sezione
non compare.

La pagina e l’hub Risorse del docente (Strategie e Materiali) hanno un aspetto piatto: connessioni,
impostazioni e controfigure sono righe separate da un filetto, senza riquadri annidati; nessun cambio di funzione.

### Abbonamento personale ChatGPT (opzionale)

L’amministratore apre **Area amministrazione → Configurazione & Prompt → Generale → API personali e ChatGPT** e preme
**Abilita collegamento ChatGPT**. Il server
prepara automaticamente la protezione delle credenziali e salva la scelta:
non servono comandi, modifica di file o riavvio. L’interfaccia indica lo stato
e conferma subito il salvataggio. Il controllo è riservato agli amministratori;
non è disponibile ai ricercatori o alle anteprime di ruolo.

**Disabilita collegamento ChatGPT** nasconde la funzione agli utenti e conserva
gli account collegati. Le nuove richieste usano il modello dell’installazione. La riattivazione mantiene i collegamenti. Se la chiave di
protezione manca per account esistenti, occorre ripristinarla dal backup del
server; il pannello non la sostituisce automaticamente. Chi gestisce il server
deve includere l’archivio protetto delle credenziali nei backup.

Nella pagina **API e ChatGPT** dell’Area studente e dell’Area docenti, la sezione
**Il tuo abbonamento ChatGPT** consente il collegamento quando la funzione è
attiva. Se disabilitata, la voce, i badge e la sezione della Guida non compaiono;
i vecchi indirizzi `/profilo/chatgpt` e `/docente/chatgpt` portano a questa
sezione; un accesso diretto senza funzioni attive rimanda alla rispettiva area. **Apri il tuo collegamento ChatGPT** nel pannello
amministrativo porta direttamente a questa scheda. L’accesso a
CounselorBot e quello a ChatGPT sono distinti. La funzione usa il flusso ufficiale
Sign in with ChatGPT per inferenza diretta, attualmente in anteprima: piani e
installazioni ammessi vanno verificati prima dell’attivazione; un piano di
scuola/università non è automaticamente ammesso.

**Collega ChatGPT** genera un codice di associazione CounselorBot, valido dieci
minuti: non è un token o una chiave API OpenAI. Il pannello è una procedura guidata
in tre passi numerati (scarica e apri l’assistente, copia il codice, accedi a
ChatGPT) e riconosce il sistema del computer: propone per primo l’assistente per
Windows o macOS, oppure lo script Python su Linux, mentre gli altri restano in
**Assistenti per altri sistemi**. Accanto al codice un conto alla rovescia indica
la scadenza; se il codice scade, **Riprova il collegamento** riparte senza
ricaricare la pagina e **Se non funziona** elenca le verifiche principali.
Su telefoni, tablet e Chromebook il pannello spiega che serve un computer e non
offre pulsanti di collegamento. Se disponibile, **Scarica
l’assistente grafico per macOS** scarica un’app per Mac Intel e Apple Silicon,
senza Python né terminale. La persona copia il codice, estrae lo ZIP e apre
l’assistente sullo stesso Mac del browser; incolla il codice e preme **Collega**.
Si apre l’accesso ufficiale a ChatGPT e il trasferimento delle credenziali avviene
automaticamente. L’app non è notarizzata da Apple: l’eventuale autorizzazione
all’apertura si gestisce dalle impostazioni macOS, come indicato nel pannello.
Su Windows, se disponibile, **Scarica l’assistente per Windows** scarica uno ZIP con
`CounselorBot-ChatGPT.exe`, che si apre con un doppio clic senza Python né terminale:
chiede l’indirizzo di CounselorBot (Invio accetta quello proposto, il pannello indica
quello da scrivere) e poi il codice di associazione. L’eseguibile non è firmato: se
compare «PC protetto da Windows» si sceglie «Ulteriori informazioni» → «Esegui
comunque», come spiegato nel pannello.

La sezione **Collegamento da terminale (anche SSH)** conserva lo strumento
Python 3.10+. Il codice incollato è visibile: premere Invio per confermare;
`--hide-code` permette l'inserimento nascosto. L'assistente grafico va aperto
sul computer del browser. La CLI può funzionare sullo host SSH usando
`--no-browser --callback-port 1455`: inoltrare dal computer del browser
`127.0.0.1:1455` alla stessa porta dello host e aprire nel browser l'URL mostrato.
Il callback resta locale; il loopback del container code-server è separato
da quello dello host e richiede un inoltro verso il container stesso.
Il backend verifica e conserva cifrate le
credenziali; non vanno incollate nell’interfaccia o nella chat. L’ingress
portabile consente solo i tre endpoint con codice di associazione temporaneo;
le pagine personali e le altre API continuano a richiedere il login Console.

Dopo il collegamento i modelli disponibili per il proprio account compaiono in
**Chi risponde**, nella stessa pagina: si sceglie per quali counselor usare
ChatGPT e con quale modello, oppure lo si imposta come scelta predefinita, e si
preme **Salva associazioni e utilizzo**. Collegare l’account da solo non cambia
il modello. La scelta personale precede il preset del counselor, mantenendo chat e memoria in CounselorBot. La scheda e le impostazioni
chat mostrano la scelta; la quota si consulta nelle impostazioni di ChatGPT
e non viene convertita in costi API stimati.

Ogni persona usa il proprio collegamento: quello di un docente non viene
usato dagli studenti. Consultare un risultato altrui non seleziona l’abbonamento
del proprietario del risultato. I profili di prova non usano abbonamenti.
Credenziali scadute/revocate richiedono un nuovo accesso; indisponibilità
temporanee conservano il collegamento. Quota esaurita e risposte interrotte
producono un avviso, senza passaggio automatico alle API a pagamento.

Riportare i counselor a **Modelli dell’istituto** (o **Usa la scelta
predefinita**) disattiva ChatGPT per quei counselor. **Scollega** toglie ChatGPT
da tutte le scelte, lasciando attive quelle con le API personali, ed elimina le credenziali locali e tenta la revoca presso OpenAI:
se non confermata, controllare anche le connessioni nelle impostazioni ChatGPT.
La registrazione resta disponibile per ricollegare lo stesso account. Dopo
averlo scollegato, **Collega un altro account ChatGPT** azzera la registrazione.

La modalità copre chat native, Primi passi / Riprendi il filo, sintesi e strumenti testuali che usano
il servizio AI autenticato. RAG ed
OCR continuano a usare i servizi dell’installazione. OpenAI elabora i messaggi:
`store: false` non garantisce assenza di conservazione presso il fornitore;
il filtro locale dei dati personali segue la configurazione esistente.

Nell’anteprima amministrativa, **Richiesta Responses per ChatGPT** mostra
endpoint, istruzioni e messaggi quando l’amministratore ha selezionato il
proprio abbonamento. La struttura precede il filtro dei dati personali;
la simulazione non chiama modelli e non espone credenziali. I prompt restano
in inglese e l’interfaccia è disponibile nelle sei lingue.

Configurazione e limiti: `docs/operations/chatgpt-subscription.md`.

**Testata comune (26 settembre 2026):** tutte le pagine dell’Area studente
(Taccuino, Risultati, Assegnazioni, Classi, Telegram, Portfolio, Tavolo,
Orientamento, Azioni, Carte, Confronto, Linea del tempo, Flashcard e pQBL) hanno
la stessa testata: a sinistra il collegamento **Area studente**, sempre diretto
all’ingresso; sotto l’immagine, il titolo e la descrizione. Il pannello «Vai a…»
è stato rimosso su richiesta dell’utente.

**Categorie dell’istituto — disponibili in produzione:** ogni istituto definisce le
proprie categorie di Orientamento tramite i suoi docenti. L’amministratore
associa e può revocare i docenti dell’istituto; dichiarare una scuola nel
Taccuino o in una classe non concede questo permesso. Sono
disponibili le API e la scheda amministrativa delle associazioni, in **Referenti ed eventi → Istituti → Docenti dell’istituto**:
account docente, «Associa», elenco e «Revoca». Occorre indicare lo username
esatto di un account che abbia già il ruolo docente. Nell’Area docente, **Orientamento dell’istituto**
apre l’elenco condiviso: i docenti abilitati possono creare, descrivere, modificare,
riordinare, archiviare e ripristinare le categorie. Nessun nome è imposto. Con più
istituti si sceglie quello su cui lavorare; senza associazioni si vede una spiegazione.
Il salvataggio è esplicito; errori e conflitti conservano il testo inserito, mentre
l’uscita con modifiche non salvate richiede conferma. Nella sezione **Contatti e
appuntamenti**, il menu a tre punti offre **Assegna categorie**: si possono
selezionare più categorie per un contenuto pubblicato del proprio istituto.
Recapiti, date e certificazione mantengono la gestione attuale. La pagina studente
usa le categorie dell’istituto come filtri comuni a contatti e appuntamenti;
**Tutti** include quelli senza categoria. Con più istituti, ciascuno ha i propri
filtri: categorie con lo stesso nome restano distinte tra istituti. Ogni contenuto
è presentato nel contesto del proprio istituto. Le risorse nazionali compaiono separatamente. Archiviare una categoria
nasconde il filtro senza cancellare i contenuti o i collegamenti; ripristinarla
rende nuovamente disponibili le associazioni. Queste funzioni sono state distribuite in produzione il 23 settembre 2026.

L’Area studente (`/profilo`) è l’unico posto del catalogo: mostra **Attività e
percorsi** dopo gli eventuali piani di classe. Qui trovi Primi passi / Riprendi il filo, consigli,
gli strumenti in due sezioni («Analisi questionari», «Percorsi guidati») come
elenco piatto, e gli strumenti in preparazione. Il catalogo segue la vista di
classe; ogni voce apre la pagina dello strumento, dove stanno l’avvio con
l’esperienza studente e «Compila sul sito». Dopo il congelamento di una chat guidata
l’avviso della chat in pausa compare qui, una volta sola.

Segue **Da riprendere**, anch’esso come elenco piatto, con chat guidate, analisi sospese e il progresso di
**Studiare da un PDF** del browser corrente. L’eliminazione di un punto di
ripresa chiede conferma nella stessa riga. I tentativi dei piani restano gestiti
dal piano. La sezione mostra anche fino a tre attività collegate a obiettivi
attivi, obiettivi senza attività aperte o assegnazioni. Il riepilogo porta al
lavoro preciso, conserva i dati precedenti in caso di errore e offre Riprova.

Seguono cinque gruppi sempre aperti: **Conoscermi e riflettere**, **Il mio percorso**,
**Studiare e ragionare**, **I miei lavori**, **Persone e supporto**. Le 17 destinazioni
hanno un’illustrazione SVG (#934), nome e descrizione, su due colonne desktop e una mobile.
Analisi combinata dei profili è uno strumento autonomo in Conoscermi e riflettere,
accanto a Taccuino, Cambiamenti e Risultati e conversazioni; Portfolio resta nel gruppo
I miei lavori. Anche senza questionari o obiettivi si può aprire ciascuno strumento.
I dati account restano nel menu della testata, senza un riquadro nell’ingresso.

| Funzione | Dove | Che cosa permette |
| --- | --- | --- |
| Obiettivi | `/profilo/obiettivi` | Organizzare gli obiettivi in una rete, dal perché al come: sopraobiettivi e sottobiettivi, anche con più genitori; toccare un obiettivo per modificarlo in una finestra popup, dove si scrive un nuovo obiettivo o si adotta e personalizza una proposta del catalogo (in creazione restano visibili titolo, motivazione e data di revisione; criteri, priorità, stato e condivisione sono sotto «Più dettagli»); scegliere un metodo (strategie certificate o proprie), pianificare azioni e controlli, collegare prove e lavori; chiudere con un bilancio, che diventa una tappa della Linea del tempo; scaricare il PDF «Percorso dell’obiettivo»; condividere un ramo con i docenti di un gruppo (mai i sopraobiettivi). Su computer anche vista mappa. Completare un’attività non conclude automaticamente un obiettivo: lo stato resta sempre manuale, è la persona a rivederlo. |
| Linea del tempo | `/profilo/timeline` | Vedere tutto nel tempo: tappe passate, azioni datate, revisioni degli obiettivi e appuntamenti dell’istituto, con vista calendario e filtri per tipo. Qui si aggiungono solo tappe passate, con data o periodo, simbolo, diario, collegamenti al Portfolio e la rilettura dell’esperienza (cosa ha funzionato, cosa proverò), che può diventare un obiettivo o un’azione; per le tappe future o senza data compare anche «Cosa programmo»; una legenda spiega i simboli; azioni e obiettivi si aprono sulle loro pagine. Gli incontri della classe o del gruppo che il docente mostra nella linea del tempo (opzione «Mostra nella linea del tempo degli studenti», attiva di default) compaiono sull’asse e nel calendario come «Incontro della classe o del gruppo», con data, ora e luogo oppure «Online», segnati se annullati, e hanno un proprio filtro; quelli individuali compaiono solo alla fascia prenotata dallo studente; non vengono copiati nei dati personali. Sopra la linea, chi è in una classe o in un gruppo trova «Incontri delle tue classi o gruppi»: data, luogo o link, con chi è l’incontro, incontri annullati, la prenotazione delle fasce degli incontri individuali e il pulsante «Ho partecipato» dall’inizio dell’incontro o della propria fascia, quando il docente lascia allo studente la conferma della presenza; a pagina aperta il pulsante compare da solo all’ora d’inizio, perché la pagina ricontrolla l’ora ogni mezzo minuto (lo stesso vale per il conteggio delle presenze nell’elenco incontri del docente). |
| Studiare da un PDF (pQBL) | `/profilo/pqbl` | Richiede l’accesso; documenti, domande e riepiloghi sono visibili solo al proprietario (e a un admin autorizzato dal livello privacy). Caricare un PDF con testo selezionabile (massimo 25 MB, un caricamento alla volta per utente; un PDF scansionato richiede OCR/visione su host locale fidato, senza invio di immagini a provider esterni; senza OCR utilizzabile compare un errore nella lingua scelta), generare domande e ricevere feedback; modalità apprendimento e verifica finale. `/pqbl` reindirizza qui. Il codice del servizio pQBL è incluso nel controllo automatico di lint della piattaforma. |
| Flashcard | `/profilo/flashcard` | Preparare mazzi di domande e risposte, modificarli (il nome del mazzo si cambia direttamente nella pagina: Invio salva, Esc annulla) e ripassare in una sessione di studio, mostrando la risposta e registrando il proprio esito. |
| Tavolo | `/profilo/tavolo` | Lavorare con materiali, idee e counselor; riaprire Tavoli salvati quando la funzione è abilitata. In cima c’è «I tuoi tavoli salvati» (aprire, rinominare nella riga, eliminare); sotto, in «Crea un nuovo tavolo», la creazione manuale, la composizione con AI (il campo cresce con il testo e Invio va a capo: l’invio resta sul pulsante dedicato) e la scelta di counselor e modello, che contano solo per la creazione con AI. |
| Carte da ordinare | `/profilo/carte` | Raccogliere e ordinare pensieri in più mazzi, usando colonne, modelli e trascinamento; mazzi e colonne si rinominano direttamente nella pagina. Non sono le Flashcard per il ripasso. |
| Confrontare alternative | `/profilo/confronto` | Confrontare alternative con criteri personali, in quattro passi visibili: Alternative → Criteri → Confronto → Scelta. Criteri, schede e scelta compaiono dopo aver inserito almeno un’alternativa. |
| Azioni | `/profilo/azioni` | Organizzare le azioni del proprio piano personale; ogni azione può avere una data facoltativa (giorno o periodo) e il collegamento «Vedi sulla linea del tempo». Le carte si leggono come testo (titolo, fase, tipo, data) e si modificano una alla volta con «Modifica» (titolo, spostamento, dettagli, date), chiudendo con «Chiudi»; il salvataggio resta quello della pagina. Anche il testo scritto in un modulo di creazione e non ancora aggiunto (azione, carta, criterio, alternativa) conta come modifica non salvata e fa chiedere conferma prima di uscire. |
| Taccuino | `/profilo/taccuino` | Scrivere contesto, difficoltà, risorse personali e ciò che conta per sé; conservare revisioni esplicite; trasformare la difficoltà principale in un obiettivo. |
| Cambiamenti | `/profilo/cambiamenti` | Riflettere sulle differenze fra revisioni del Taccuino. |
| Portfolio | `/profilo/portfolio` | Documentare lavori con titolo, descrizione, categoria, data, collegamenti e immagini; collegare un lavoro a un obiettivo attivo con «Collega a un obiettivo». Chiudere con la X un modulo con modifiche non salvate chiede conferma prima di scartarle. |
| Risultati e conversazioni | `/profilo/compilazioni` | Consultare i risultati e le conversazioni disponibili nel proprio account; scrivere «La mia lettura» di ogni risultato (punti di forza, aree da far crescere, cosa mi dice di me) e renderne un’area un obiettivo. Nel quadro dei risultati con più aree, i pulsanti «Tutte le aree» e il nome di ciascuna area permettono di leggere un’area alla volta con gli stessi dati; «Tutte le aree» riporta alla visione completa. Le fasce usano colore, simbolo ed etichetta, spiegati dalla legenda. |
| Analisi combinata dei profili | `/profilo/analisi-combinata` | Generare una lettura integrata di almeno due strumenti tra QSA, QSAr e ZTPI. Si apre dal gruppo Conoscermi e riflettere e non compare più sotto i singoli risultati. |
| Assegnazioni | `/profilo/assegnazioni` | Lavorare sulle proposte del docente, condividere una restituzione e leggere il riscontro. Lista breve con filtri (gruppo, tipo, finalità richiesta/proposta, stato) e un solo dettaglio aperto alla volta; pianificazione con spiegazione del lavoro personale; anteprima di restituzione con destinatario esplicito e copia fissa. Se l’attività indica degli strumenti, nel dettaglio ognuno si apre con «Apri qui» in una finestra dentro l’attività (Esc o «Chiudi e torna all’attività» riportano al punto di partenza) oppure con «Apri a pagina intera»; uno strumento disattivato dopo l’invio per la classe o il gruppo resta elencato come non disponibile. La revoca conferma in linea sulla scheda. |
| Piani operativi | `/profilo/piani-operativi` | Seguire i piani operativi (fino a ottobre 2026 «Percorsi di classe»: sequenze ordinate di attività) pubblicati dai docenti per la propria classe; il vecchio indirizzo /profilo/percorsi (anche con i sottopercorsi) reindirizza qui in modo permanente; chat, questionari e analisi si aprono direttamente in `/profilo/piani-operativi/{pathId}/{stepId}`; gli indirizzi precedenti `/profilo/piani-operativi/{pathId}/{stepId}/approfondimento` restano validi; la compilazione termina salvando i risultati e l’analisi ha il proprio passo. Al termine della chat si possono rivedere riepilogo, conversazione e PDF; «Torna al piano» riapre il passo di origine; la chat conclusa non resta in «Riprendi»; la sintesi del percorso essenziale (QSA e Obiettivi) completa il passo come la sintesi del percorso completo; barra di avanzamento, card e passo corrente in petrolio come il resto del sito (l’ocra resta solo sul segno ▶ del passo corrente e sul pulsante «Inizia»), completamento manuale per gli strumenti personali e passi autonomi, senza blocchi sequenziali anche nei piani storici vincolanti. La card mostra **una sola data** per passo: la **scadenza** con un cenno relativo («Scade tra N giorni», «Scade oggi», «In ritardo», quest’ultimo in rosso con icona), oppure, se manca, il **giorno previsto** (con «Luogo: …»); un passo completato non mostra date. Il giorno previsto è solo informativo e non limita l’accesso. Un passo incontro mostra data, ora, luogo o link; il passo risulta fatto quando la presenza è confermata, come ha scelto il docente: dall’inizio dell’incontro lo studente preme «Ho partecipato» (e può annullarlo); se conferma il docente, lo studente legge «La presenza la conferma il docente» e poi «Presenza confermata dal docente», che solo il docente può togliere dal registro. La Guida (sezione dei piani operativi) spiega allo studente entrambe le possibilità. Nella vista di classe, in cima alla panoramica dell'Area studente (`/profilo`) compaiono tutti i piani operativi pubblicati per lo studente, uno per card: il prioritario (prima i piani non completati, poi la scadenza più vicina) è aperto, gli altri sono chiusi e mostrano titolo, classe e avanzamento; con più piani il titolo apre o chiude la card e sotto resta «Vedi tutti i piani operativi (N)». La pagina `/profilo/piani-operativi` usa le stesse card (un link del forum a un passo apre il piano che lo contiene). In ogni card un passo incontro mostra dettagli e «Ho partecipato», un passo forum o compito la sua regola e i link alla discussione; per chat e questionari «Inizia», «Riprendi», «Rivedi» e il nuovo tentativo seguono lo stato restituito dal server, mentre gli incontri mantengono i dettagli; per il forum lo studente spunta «Intervento concluso» e può togliere la spunta. Le risposte esistenti non segnano più automaticamente il passo. Le chat guidate avviate dal piano mantengono un collegamento al piano e allo specifico passo durante l’attività e nella lettura finale. Il catalogo strumenti sotto resta sempre visibile. |
| Gruppi e classi | `/profilo/classi` | Consultare le proprie iscrizioni e aderire con un codice di invito (dopo l’adesione, o aprendo un link `/gruppo?g=...`, compare un riquadro verde «Sei nel gruppo» con il nome del gruppo, anche su telefono; se si faceva già parte del gruppo lo dice, e un codice non valido o un errore di rete hanno messaggi distinti dal caricamento); collegamenti contestuali alle assegnazioni del gruppo; messaggi generali del docente leggibili direttamente nella pagina; uscire da un gruppo richiede una conferma che nomina il gruppo e le conseguenze. |
| Forum delle classi | `/profilo/forum` | Punto unico con i forum di tutte le classi a cui lo studente è iscritto: ogni voce apre il forum della classe e mostra i non letti già calcolati dal forum. |
| Orientamento | `/profilo/orientamento` | Consultare riferimenti e opportunità resi disponibili dall’istituzione. |
| Telegram | `/profilo/telegram` | Collegare l’account per le funzioni disponibili nel bot, con guida a tre passi (Apri il bot, Conferma, Verifica collegamento), scadenza del codice visibile e verifica automatica al ritorno nella scheda. |

Nei piani operativi ogni passo espone lo stato del proprio tentativo dal server.
**Inizia** apre l’attività, **Continua** recupera la stessa conversazione o bozza,
**Vedi i risultati** (questionario) o **Rileggi la conversazione** (chat e analisi)
mostrano in sola lettura ciò che è stato svolto; la conversazione riletta usa le
bolle della chat (chi ha compilato a destra, le risposte rese come nelle chat,
senza campi di scrittura né azioni); **Ricomincia da capo** chiede
prima conferma in una finestra («Iniziare un nuovo tentativo?»: il tentativo
precedente resta salvato e lo studente sceglierà quale conta) e solo con
**Inizia il nuovo tentativo** crea una nuova attività; **Annulla** torna al
piano senza creare nulla. Aprire un indirizzo `?attempt=new` mostra la stessa
conferma. Le volte precedenti sono elencate nei dettagli del passo («Le volte
precedenti (n)», senza contare quella corrente). Nei questionari il comando si
chiama **Compila di nuovo**. Un completamento precedente resta valido: il passo
resta «Completata» e i dettagli dicono che lo studente ha ricominciato.
Con due o più tentativi completati i dettagli elencano «Tutti i tentativi (n)»:
quello che conta per il piano porta l’etichetta «Conta per il piano», gli altri
completati il pulsante **Conta questo**. Finché lo studente non sceglie conta
l’ultimo completato. Il tentativo che conta determina data e risultato del
completamento visti dal docente. Nell’avanzamento del piano il docente,
selezionando la casella di uno studente, vede tutti i suoi tentativi del passo
(data, stato) con quello che conta segnato; mai risposte o conversazioni. La barra dell’attività identifica piano e passo; **Salva ed esci** attende
il salvataggio e riporta allo stesso passo nella pagina da cui si era partiti.
Un errore nel recupero offre Riprova senza aprire una conversazione vuota.
Anche il menu **Da riprendere** usa lo stato dei tentativi del piano: include le
bozze sul server, esclude i completati e conta una sola volta la stessa sessione.
Nella vista **Senza classe** le attività di classe restano nascoste.

Le card dei piani operativi, la pagina degli obiettivi con i suoi popup, le
assegnazioni dello studente e le schede di obiettivo ed evento proposte nella
chat del passo usano i token semantici e le primitive `Card`, `Button` e
`Callout` (audit UI 2026-10-30, zona 5): spaziature su griglia di 8, due soli
pesi, niente maiuscolo, niente ombre o varianti scure scritte a mano (il tema
scuro arriva dai token), controlli alti almeno 44px, barra di avanzamento più
sottile e icona di lucide al posto del simbolo «ℹ». Il ritiro di un lavoro
condiviso chiede conferma nel punto dell’azione invece che con la finestra del
browser; restano native le domande sulle modifiche non salvate, sulla visibilità
e sull’eliminazione di un obiettivo. Testi, passi e comportamento non cambiano.

La somministrazione termina con **Salva risultati**. Quando il piano prevede
un approfondimento separato, **Vai all’approfondimento** apre quel passo senza
richiedere di riscrivere i punteggi. L’analisi usa l’ultima compilazione valida
del passo collegato; un altro tentativo di analisi riutilizza i risultati.
Una nuova analisi mostra prima il prospetto del profilo (punti di forza, aree di
crescita e punteggi per fattore) e apre la chat con **Continua**, come nel
percorso normale; la ripresa di una conversazione in pausa va dritta alla chat.
Le bozze non inviate si salvano sul server e si riprendono anche da un altro
browser. La verifica delle credenziali dell’istituto rimane necessaria per
confermare i risultati; password e autorizzazioni non fanno parte della bozza.
Se bisogna scegliere fra più risultati personali, il selettore è nella scheda
del piano. Le chat storiche senza riferimento al passo restano nell’elenco generale.
I vecchi profili QPCC K1–K5 richiedono dieci stanine canoniche e conservano i dati
storici. Il collegamento per reinserirli compare nel recupero dei dati mancanti
o obsoleti. Le consegne e i riscontri precedenti restano nello storico personale;
il docente vede la consegna condivisa attuale. Gli strumenti personali riaprono
gli stessi contenuti. Il forum usa **Apri discussione** e la spunta reversibile
**Intervento concluso**; gli incontri mantengono dettagli, prenotazioni e presenza.

Nei passi dei piani operativi titolo e data vengono dall’oggetto collegato:
il piano di somministrazione usa il proprio titolo e la data programmata,
l’assegnazione la propria scadenza e l’incontro il giorno nel fuso locale.
«Personalizza il titolo» e «Data diversa» creano override espliciti e cancellabili;
per gli incontri non si propone una nuova data manuale. Ogni data compare una volta: quella dell’incontro nei suoi dettagli, quella del piano di somministrazione come «Previsto il …» con il luogo; scadenze e filtro «In ritardo» la usano comunque. Le note per la classe
sono aggiuntive e facoltative, con testo multilinea; la presentazione del piano
compare una volta nell’intestazione. Vista studente, hero, progressi e filtro
«In ritardo» condividono gli stessi valori effettivi. Un passo forum richiede un
titolo prima della pubblicazione; il titolo della discussione resta nel forum e
i vecchi piani pubblicati restano leggibili. I modelli mostrano anche le note:
«Aggiorna da modello» confronta il testo della classe con quello proposto e
conserva i passi con titolo o nota personalizzati, comprese cancellazioni esplicite.

In Risultati e conversazioni compare anche «Attività in corso»: fino a cinque
attività personali nello stato «In corso», con titolo, stato e data se presente.
La scadenza (o la data iniziale, se manca la scadenza) determina l’ordine; le
attività senza data vengono dopo. Ogni collegamento apre e porta il focus sulla
scheda corretta in Azioni; «Vedi tutte le attività» apre la bacheca completa.
L’elenco vuoto resta nascosto e un errore offre «Riprova», senza nascondere i
risultati o i dialoghi. La descrizione all’ingresso resta «Ritrova i risultati dei
questionari e i dialoghi collegati.». La scorciatoia alle attività non compare
quando lo strumento Azioni risulta disattivato dalla classe.

Il cestino delle attività, personali o di sessione, apre una finestra con la
domanda «Sei sicuro di voler eliminare questa attività?» e il titolo selezionato.
Il focus parte da «Annulla»; Tab e Maiusc+Tab scorrono solo i due comandi della
finestra. Esc annulla e riporta il focus al cestino. «Rimuovi» toglie soltanto
l’attività selezionata dalla bozza;
il salvataggio della pagina resta esplicito. Se il salvataggio fallisce, la bozza
rimane disponibile con «Riprova» e il dato persistente resta quello precedente.

In Risultati e conversazioni, «Risultato della compilazione» è aperto inizialmente e si può richiudere o riaprire premendo il titolo, anche da tastiera con Invio o Spazio. La chiusura nasconde sintesi, grafici, dettagli e conversazione con il counselor; i contenuti non vengono cancellati e «La mia lettura» resta accessibile subito sotto.

«La mia lettura» si salva esplicitamente per la compilazione selezionata. Se il
cambio di compilazione o la ricerca eliminerebbe una bozza modificata, viene
chiesta conferma prima di scartarla. Annullare conserva testo, compilazione e
ricerca precedenti. Durante il salvataggio campi, ricerca e selezione attendono
la risposta: un errore conserva la bozza e la protezione. Un salvataggio riuscito
o il ripristino dei valori salvati consente il passaggio senza avvisi. Richiudere
il risultato conserva la lettura. Non vi è autosalvataggio.

Il vecchio indirizzo del libretto, `/profilo/libretto`, porta a Risultati e conversazioni.

Un **Profilo** è l’insieme dei punteggi di un questionario. Il **Taccuino** è
l’autodescrizione scritta dalla persona. La **Lettura** è ciò che la
persona legge in un risultato. Il libretto non c’è più: le sue domande vivono in
Lettura, Obiettivi (metodo, controlli, bilancio), Taccuino e Linea del tempo. Il **Portfolio** raccoglie lavori. La **Mappa** appartiene a una sessione
Idea. Questi nomi non sono intercambiabili.

## Salvataggi, obiettivi e condivisione

Il salvataggio automatico lavora in background, senza messaggi di successo che
spostano la pagina. Eventuali errori restano visibili per permettere il recupero.
Se il caricamento di Taccuino, Risultati, Portfolio, Classi o Telegram non riesce,
la scheda mostra un errore con **Riprova** invece di dire che non ci sono dati: i
dati già visibili restano e un errore non fa risultare Telegram scollegato.
Nel Taccuino l’autosalvataggio protegge una bozza recuperabile; solo il salvataggio
manuale crea una revisione significativa nella cronologia. Non attribuire
all’assistente la scrittura automatica del Taccuino. PDF e alcuni strumenti locali
conservano il progresso nel browser: non promettere una ripresa universale fra
dispositivi. Nei moduli con Salva o Condividi occorre confermare esplicitamente.

Nel popup di un obiettivo, salva le modifiche all’obiettivo e al metodo prima di
usare **Metti in pratica**: finché ci sono modifiche, il pulsante è disabilitato
con un’istruzione associata. Dopo il salvataggio, apre il modulo **Aggiungi
un’azione** già precompilato con il titolo della strategia. Puoi modificare titolo,
dettagli e data facoltativa; solo la conferma nel modulo crea l’azione personale
collegata all’obiettivo. Anche un obiettivo nuovo va prima salvato, poi si sceglie
e salva il metodo. Durante una bozza di azione o controllo, o un salvataggio in
corso, **Metti in pratica** resta disabilitato e non sostituisce il lavoro.
Un errore lascia le modifiche disponibili per riprovare; Annulla o la chiusura
chiedono conferma prima di abbandonare una bozza, e rifiutare conserva i campi.
Non si tratta di un’attività assegnata dal docente e non vi è autosalvataggio.

Completare un’attività non conclude automaticamente un obiettivo. I collegamenti
fra obiettivo e risorse non ne sincronizzano o condividono il contenuto. Le assegnazioni possono essere proposte da esplorare oppure attività con restituzione
attesa e scadenza facoltativa, con filtri per gruppo, tipo, finalità (richiesta o proposta)
e stato (da esplorare, pianificata, inviata, con riscontro). Nella lista dello studente si
apre una sola scheda per volta con date localizzate; nella vista docente le schede restano
sempre espanse. “Lavora su questa assegnazione” apre l’editor nella stessa pagina: la pianificazione
chiarisce che attività e tappa restano personali e non inviano nulla al docente. Si prepara
una restituzione separata: l’anteprima mostra il destinatario, il contenuto esatto e avvisa
che la copia inviata non cambia se si modifica il lavoro originale. Si può ritirare la
restituzione con il relativo riscontro conservando il lavoro personale.

Con modifiche non salvate al lavoro personale o alla restituzione, chiudere il
dettaglio, aprire un’altra assegnazione (anche tramite collegamento interno) o
cambiare un filtro richiede conferma prima di applicare il passaggio. Annullare
conserva testo, assegnazione aperta e filtri precedenti. Durante un salvataggio
questi controlli attendono la risposta e gli invii duplicati sono impediti. Un
errore conserva la bozza; anche «Ricarica» chiede conferma prima di sostituirla.
Ogni salvataggio aggiorna soltanto la propria parte: salvare la riflessione non
salva né condivide una restituzione ancora in bozza. Il ritorno ai valori salvati
rimuove l’avviso. Cambiare assegnazione dopo lo scarto non trasferisce testo
all’altra. Non vi sono salvataggi o condivisioni automatici.
Il caricamento iniziale senza bozza non richiede conferme di scarto.

Condividere il riepilogo di un obiettivo è volontario e revocabile. I gestori di un
gruppo possono già vedere Taccuino, risultati e relative conversazioni secondo i
permessi del gruppo. Non affermare che tutto nell’Area studente sia invisibile ai
docenti. Le bozze delle restituzioni e gli obiettivi collegati non sono divulgati
dal flusso delle assegnazioni. L’AI non salva, adotta, condivide o consegna al posto
della persona.

## API personali

Quando l’amministratore abilita **API personali** in
**Area amministrazione → Configurazione & Prompt → Generale → API personali e ChatGPT**,
studenti e docenti trovano il collegamento nella propria pagina personale:
`/profilo/api-personali` per l’Area studente e `/docente/api-personali` per
l’Area docenti. Le due pagine condividono le impostazioni dello stesso account.
La funzione è disabilitata per default e il ricercatore non può abilitarla.
L’attivazione prepara automaticamente la protezione delle chiavi: non occorre
configurare variabili, modificare file o eseguire comandi sul server. Le chiavi
sono conservate dopo riavvii e aggiornamenti; l’archivio protetto va incluso
nei backup insieme al database.

**Quale chiave è in uso (#1020).** Nella barra in alto, accanto al counselor,
un piccolo gruppo di icone mostra con quale chiave AI si sta parlando: una
chiave con il distintivo del proprietario (amministratore per la **chiave di
sistema**, studente o docente per **la tua chiave** o **il tuo abbonamento
ChatGPT**, docente per la **chiave del docente** condivisa con la classe) e il
logo del provider (OpenAI, Anthropic, Google Gemini, Ollama; per gli altri
un’icona neutra). Al passaggio del mouse, con il tasto Tab o al tocco si apre il
dettaglio, in due righe: «Gestito da» (la piattaforma, te, o il tuo docente con
il suo nome) e «Provider API · modello» (o «ChatGPT (abbonamento) · modello»),
più il collegamento **Gestisci le tue API**. In una chat vale il
counselor di quella chat; altrove la scelta predefinita. Se la scelta personale
non è utilizzabile (funzione spenta, classe che non la consente, ChatGPT non
collegato) compare un segnale di attenzione e il dettaglio avvisa che si sta
usando la chiave di sistema. La chiave non viene mai mostrata.

La persona può salvare **più connessioni AI**, ciascuna con nome riconoscibile,
provider, chiave API e modello, anche dello stesso provider o di account esterni
diversi. Il modello si sceglie solo dall’elenco che il provider restituisce per
quella chiave (i soli modelli usabili in chat: per esempio Mistral esclude
embedding, OCR e moderazione); l’elenco si carica appena inserita la chiave, o
subito quando si modifica una connessione salvata, e il server rifiuta al
salvataggio un modello che il provider non elenca. Le chiavi sono cifrate e non vengono restituite né mostrate dopo il
salvataggio. In modifica, il campo vuoto conserva la chiave per quel provider;
cambiarlo richiede una chiave nuova. L’eliminazione di una connessione chiede
conferma, rimuove la chiave e le associazioni e conserva i counselor.

In **Chi risponde**, nella stessa pagina, ogni counselor usa **una connessione
API oppure un modello del proprio ChatGPT** (#200): per esempio un counselor con
una chiave OpenRouter e un altro con ChatGPT. I counselor mantengono la propria
personalità e i prompt del percorso. La **Scelta predefinita** (una connessione,
un modello ChatGPT o i modelli dell’istituto) si applica ai counselor senza
scelta specifica e alle funzioni senza counselor. Accanto a ogni fonte personale
il menu **Ragionamento** (#202) sceglie quanto il modello riflette prima di
rispondere: **Predefinito del modello**, Nessuno, Basso, Medio o Alto per le API;
per ChatGPT i livelli che il modello dichiara (Basso, Medio e Alto se il catalogo
non li indica). Il livello prevale su quello del preset del counselor e vale solo
per le fonti personali; se ChatGPT rifiuta il livello, risponde con il proprio
predefinito invece di fallire. Se il modello impone il ragionamento, la scheda
lo segnala, «Nessuno» non è selezionabile e la chat usa il livello più basso
disponibile. Con «Nessuno» il modello non apre un blocco di ragionamento privato e
non scrive appunti di lavoro rivolti a sé stesso, ma può spiegare allo studente,
in parole semplici, i passaggi e le evidenze che lo portano a una conclusione;
la frase di orientamento dei percorsi guidati fa parte della risposta. La lista counselor mostra il modello
assegnato nell’account. Le scelte non cambiano i counselor dell’istituzione.
**Usa le mie API o il mio ChatGPT** e **Salva associazioni e utilizzo** attivano
le scelte; la disattivazione torna ai modelli dell’istituto, conservando tutte
le credenziali. Se l’amministratore abilita solo ChatGPT, la pagina mostra solo
il collegamento ChatGPT e la scelta per counselor; se una fonte viene disabilitata,
i counselor che la usavano tornano ai modelli dell’istituto.

Studenti e docenti possono **creare counselor personali**, con nome, descrizione
e istruzioni **nella propria lingua**, senza traduzione obbligatoria. Le
istruzioni si aggiungono alle regole del percorso. I prompt di fabbrica restano
in inglese. I counselor sono privati nell’account: non compaiono agli altri utenti,
nel catalogo amministrativo o nei flussi di allineamento dei prompt. Si possono
modificare o eliminare con conferma e selezionare nelle nuove conversazioni.

**Prova connessione e modello** invia su richiesta un breve messaggio neutro al
modello salvato, senza contenuti personali. Consuma quota e può avere un costo;
la pagina lo indica prima della prova. Quota esaurita, modello indisponibile,
chiave rifiutata, limite di richieste e servizio di protezione dei dati assente
hanno messaggi distinti nelle sei lingue, anche negli step guidati. Una prova
breve riuscita non garantisce quote future o capacità sull’intero percorso.
La chat distingue anche un servizio non raggiungibile, una sessione di accesso
non valida e un passaggio incompatibile con la configurazione corrente. Questi
messaggi rimangono leggibili nelle sei lingue anche quando il problema precede
l’inizio della risposta; i dettagli grezzi del provider restano nascosti.
**Ripeti passaggio** ritenta lo stesso step con il counselor scelto, conservando
la conversazione precedente. La presentazione QSA/QSAr non attiva il ragionamento
del modello, anche con configurazioni precedenti dello step.
Il modulo protegge le bozze; errori di salvataggio conservano chiave e campi.
Le configurazioni precedenti vengono conservate come connessioni predefinite.
I costi personali restano a carico dell’account provider di ciascuna chiave.

In **Area amministrazione → Configurazione & Prompt → Generale → API personali e ChatGPT →
Protezione dei dati per i modelli esterni**, il vero amministratore sceglie **Filtro di base + modello
locale** oppure **Solo filtro di base (senza Ollama)** e salva. La prima modalità
rimane quella predefinita e blocca le richieste esterne se il servizio locale
non risponde. La seconda permette di provare l’app in cloud senza modelli locali,
mantenendo il filtro automatico di email, telefoni e identificativi riconosciuti.
Non garantisce la rimozione di nomi, indirizzi o tutte le informazioni sanitarie
dal testo libero: i limiti sono mostrati prima del salvataggio. Per le prove si
usano dati fittizi. La scelta vale anche per API personali e ChatGPT; si applica
alle nuove richieste su tutti i processi senza riavvio. Nessun cambio automatico
quando si apre la pagina. Il ricercatore non può modificare questa protezione.

La scelta vale per chat, Primi passi / Riprendi il filo, Assistente, studio da PDF, analisi combinata,
sintesi PDF dei risultati, Tavolo e diagrammi, secondo le associazioni salvate. Il filtro dei dati per provider esterni resta applicato. I servizi
locali, la voce, i benchmark e il terminale tecnico mantengono la configurazione
di sistema. Sono ammessi i provider esterni supportati, senza URL arbitrari.
Se la chiave personale dà errore non si passa automaticamente alle chiavi di
sistema. Nei preset di modello, nei counselor e nei benchmark con provider OpenRouter,
i modelli con ragionamento obbligatorio (come Gemini Flash o DeepSeek R1) gestiscono
automaticamente il parametro di reasoning: se il preset o il passo richiede la
disattivazione del pensiero ma l'endpoint lo impone, la piattaforma evita l'errore 400
ed esegue la risposta garantendo la continuità della conversazione e del thread guard.
Il livello richiesto viene normalizzato sulle capacità del catalogo: se l’endpoint
impone il ragionamento, la piattaforma usa il livello minimo disponibile e registra
`effort_honored=false`; sugli altri modelli la disattivazione resta reale.
Quando il passo o la scelta chiede di spegnere il ragionamento, lo studente non lo
vede comunque: il modello ragiona al livello minimo, ma la chat non mostra né il
ragionamento nativo né i blocchi inline. Come per gli altri modelli con «Nessuno»,
la risposta viene trattenuta per filtrarla e compare tutta insieme.
Il vincolo è esposto anche nell’interfaccia: la scheda del preset e l’elenco dei
counselor mostrano un’etichetta «Reasoning obbligatorio» e la chat disabilita
«Nessuno» con un avviso, così la scelta non sembra ignorata.

Spegnendo la funzione, l’amministratore fa usare le API di sistema alle nuove
richieste e nasconde i collegamenti dall’Area studente e dall’Area docenti. Le richieste già
avviate terminano con la configurazione iniziale. Le chiavi salvate restano
cifrate. Anche il modulo e la sezione della Guida scompaiono: un link diretto
rimanda alla rispettiva area studente. Alla riattivazione riprende la scelta
salvata. I dettagli di attivazione automatica e ripristino sono in
`docs/operations/personal-api-settings.md`.

## Docenti, ricercatori e amministrazione

**Prova gli strumenti nell’Area docenti (#852, novembre 2026).** Nella home `/docente`,
dopo la Palestra, un blocco crema elenca gli strumenti del catalogo (questionari, percorsi
guidati e **Obiettivi per la classe**). Ogni voce apre lo strumento con il collegamento
`/?start=<codice>`, quindi il docente trova la schermata di scelta già descritta sopra:
profilo studente di prova (celestino) oppure i propri dati (crema). Il blocco è visibile a docenti,
ricercatori e amministratori.

**Elenco comune delle pagine di area (#862, novembre 2026).** Le voci illustrate dell’Area
studente (`/profilo`) e dei gruppi dell’Area docenti (`/docente`) usano lo stesso componente
(`EntrySection` e `EntryLink`): titolo con filetto, due colonne, illustrazione, nome,
descrizione, freccia. Nessuna modifica visibile per l’utente. Su schermi stretti (320 px)
l’elenco resta in una colonna larga quanto lo schermo e il nome va a capo insieme al badge,
senza scorrimento orizzontale (#911).

**Area docenti come elenco piatto (#865, novembre 2026).** In `/docente` Progettazione
didattica, Le mie classi, Palestra, Prova gli strumenti e Risorse sono voci dello stesso
elenco, senza riquadri colorati né schede: Progettazione didattica è una voce
(Obiettivi per la classe), «Le mie classi» una sola voce verso `/docente/classi`,
«Prova gli strumenti» una voce per strumento con la sua illustrazione. Ogni strumento
si avvia sempre da `/?start=<id>` (scelta tra profilo studente di prova e dati propri). I colori
di ruolo restano solo sui badge. L’elenco delle classi attive non è più nella home:
si trova in «Le mie classi».

**Richiesta di accesso a una classe (#1086, dicembre 2026).** In Area docenti →
Le mie classi il docente incolla il codice o il link della classe e invia una
richiesta di accesso; non serve cercare la classe in un elenco. Il titolare o un
amministratore vede le richieste in attesa nella sezione Persone della classe e
può approvarle o rifiutarle. L’approvazione crea la stessa condivisione
co-docente con scrittura completa degli inviti via email; il rifiuto non cambia
nulla. L’esito (in attesa, approvata, rifiutata) resta visibile al docente
richiedente in Area docenti → Le mie classi, senza invio di email.

**Schede della pagina di classe piatte (#957, novembre 2026).** In `/docente/classi/[id]`
(e `/admin/classi/[id]`) le schede Panoramica, Orientamento, Osservazioni, Consiglio, Studenti
e Registro seguono la scheda Piani: sezioni con filetto al posto dei riquadri, stati come
etichette `StatusBadge`, campi `Field`/`Input`/`Select`/`Textarea`. In Studenti gli iscritti e
gli inviti in attesa sono sezioni con filetto e badge di ruolo (studente, docente), senza
sfondo tinto; il registro modifiche è un elenco a righe separate da filetti. Il modale della
copertina e la conferma di eliminazione della classe usano il `Dialog` condiviso (Esc, sfondo
e pulsante di chiusura, mai durante un salvataggio). Funzioni, testi e dati invariati; la
fascia di copertina (#953) resta.

**Copertina di classe validata (#984).** `image_url` accetta solo vuoto, un'immagine predefinita
(`/images/classes/*.svg`) o l'URL del caricamento della classe stessa; altri valori (URL esterni
compresi) ricevono 422. Il caricamento ignora il Content-Type del client e riconosce PNG, JPEG,
WebP o GIF dai byte iniziali (massimo 5 MB); la risposta porta `X-Content-Type-Options: nosniff`.

**Pagina di classe: bozze salve alla ricarica, scheda nell'URL (#983, novembre 2026).** In
`/docente/classi/[id]` (e `/admin/classi/[id]`) il caricamento a pagina intera appare solo la
prima volta: cambiare la copertina, ricaricare la Panoramica o un blocco admin aggiornano i dati
in background (`useTeacherResource` espone `refreshing`) senza smontare le schede, quindi le
bozze non salvate di Strumenti, Piani e Forum restano. L'editor Strumenti si riallinea solo
quando cambia davvero la revisione delle impostazioni; un errore di aggiornamento compare sopra
le schede senza toglierle. La scheda aperta si scrive nell'URL (`?tab=`, assente per la
Panoramica), così ricaricando il browser o copiando il link si torna alla stessa scheda;
valori sconosciuti ricadono sulla Panoramica.

**Assegnazioni della classe dalla Panoramica (F31, bug 4186bb6f).** La scheda Panoramica di
`/docente/classi/[id]` ha una voce «Assegnazioni di questa classe» accanto alle altre
scorciatoie: apre `/docente/assegnazioni?group=<nome classe>` con il filtro gruppo già
impostato. La vecchia lista inline (`GroupAssignments`), rimossa con b49d1548, non torna. La
voce compare solo nell'area docente: l'Hub amministrativo `/admin/classi/[id]` resta invariato,
per non mandare l'amministratore fuori contesto. Testi nelle sei lingue.

**Filetti di sezione più netti e ritorni come testo (#952, novembre 2026).** Il filetto
sotto i titoli di sezione delle pagine usa il token della linea forte (`border-line-strong`):
in tema chiaro passa dal grigio più tenue a quello leggibile, in tema scuro al valore
scuro già previsto dai token, senza cambiare spaziature né testi. Restano invariati i
filetti delle righe degli elenchi, delle tabelle e dei form. I ritorni in cima alle pagine
non sono più un pulsante: sono un link di testo con la sola freccia nel percorso guidato
e freccia più etichetta nelle pagine autonome, con la stessa lettura della prima voce del
breadcrumb dell’Area docenti; lo stato disabilitato è solo attenuato (opacità 50%), senza
bordo, fondo, pillola o cerchio. Destinazioni, etichette e comportamento non cambiano;
navbar e pulsanti arrotondati restano come sono.

**Colori di ruolo (#834).** Tre tinte morbide distinguono le aree, solo su card e
badge (pagina e header restano neutri, sia in tema chiaro sia scuro): petrol per lo
studente (invariato), crema per l’Area docenti, celestino per i profili studenti di prova.
La card «Palestra» dell’Area docenti ha la tinta crema e il badge «Area docenti»; i
profili studenti di prova (pagina `/docente/taccuini-prova` ed elenco nella classe) hanno
la tinta celestino e il badge «Profilo studente di prova». I badge hanno sempre icona e
testo, e il testo secondario sulle tinte è scurito per restare sopra 4,5:1 (WCAG AA).

Le pagine dell’Area docenti (classi, percorsi, incontri, palestra, taccuini,
risorse, istituti, dispositivi, orientamento) e la barra delle classi della chat
degli obiettivi didattici usano i token semantici e le primitive `PageHeader`,
`Button`, `Card`, `Callout` e `ConfirmInline` (audit UI 2026-10-30, zona 6):
l’intestazione di ogni sottopagina passa da `PageHeader`, le card iniziali di
progettazione, palestra e risorse sono a tinta piena senza gradienti né sfocature,
spaziature su griglia di 8, due soli pesi, niente maiuscolo, niente varianti
scure scritte a mano (il tema scuro arriva dai token) e controlli alti almeno
44px. La rimozione di un modello di percorso, di un profilo studente di prova o di un
profilo del repertorio e la revoca di un link per il consiglio di classe
chiedono conferma nel punto dell’azione invece che con la finestra del browser; restano native le domande
sulle modifiche non salvate e sull’eliminazione di un percorso. Testi, passi e
comportamento non cambiano.

L’Area amministrazione (`/admin`) e i suoi pannelli dei contenuti (assistente,
preset, counselor e copertine, strategie e letture certificate, skill, domande
suggerite, mappa e cronologia dei prompt, esperimenti sui prompt, esportazione,
questionari e risultati, documenti RAG, immagini del Tavolo, guardia del filo,
pQBL, sandbox di collaudo) usano i token semantici e le primitive `PageHeader`,
`Button`, `Card`, `Callout` e `ConfirmInline` (audit UI 2026-10-30, zona 7a):
spaziature su griglia di 8, due soli pesi, niente maiuscolo, niente gradienti né
sfocature dietro le finestre, testo minimo `text-2xs` e comandi alti almeno 44px
anche con il mouse. L’eliminazione di un preset, counselor, strategia, lettura,
skill, domanda, fattore, item, documento o collezione RAG, immagine del Tavolo e
il ripristino di una versione di prompt chiedono conferma nel punto dell’azione
invece che con la finestra del browser. I colori scelti per counselor e
strumenti restano quelli della loro palette. Testi, passi e comportamento non
cambiano.

Gli strumenti di sistema dell’Area amministrazione (configurazione e provider,
costi, log, benchmark, gruppi e classi, piani di somministrazione e loro
studenti, contatti di ricerca, segnalazioni di orientamento, dataset di
addestramento ed esportazione di validazione, questionari di gradimento,
riepilogo utenti, anteprima per ruolo, modelli audio, impostazioni di privacy,
recupero documenti e contesto dei modelli) e le pagine `/admin/classi` e
`/admin/preview-chat` usano gli stessi token semantici e le primitive `Button`,
`Card` e `ConfirmInline` (audit UI 2026-10-30, zona 7b): spaziature su griglia
di 8, due soli pesi, niente maiuscolo, ombre e raggi dai token, e comandi e
campi alti almeno 44px. L’eliminazione di un piano, di un contatto di ricerca,
di un questionario di gradimento, di un esempio del dataset e di una sessione
di log, e la pulizia di conservazione dei log, chiedono conferma nel punto
dell’azione; restano native le domande di archiviazione e sostituzione di un
piano dentro il salvataggio. I grafici dei questionari usano un solo tratto
sottile nel petrol del marchio. I fogli stampabili dei codici restano con i
loro colori. Testi, passi e comportamento non cambiano.

Dopo la migrazione per zone, le impostazioni di formato, lunghezza e analisi
delle risposte della classe e l’avviso di tunnel non attivo nella panoramica
della classe prendono i testi dalle traduzioni nelle sei lingue (prima erano
fissi in italiano), e le regole del tema scuro rimaste senza più classi che le
usino sono state tolte dal foglio di stile. Testi italiani, passi e
comportamento non cambiano.

Nel gruppo **La mia classe** dell'Area docenti, la voce illustrata
**Compilazioni degli studenti** (`/docente/compilazioni`, con immagine `compilazioni.png`)
apre la pagina dedicata dove il docente può scegliere una classe o un gruppo gestito,
proprio o condiviso. Mostra soltanto i risultati salvati dei partecipanti restituiti dalla
vista classe esistente, dal più recente: username dello studente, strumento/questionario,
data e punteggi quando disponibili. Quando una classe è selezionata, il collegamento
«Vista d'insieme della classe» permette di passare direttamente alla scheda dei risultati
e dei partecipanti della classe (`/docente/classi/{id}?tab=students`).
**Apri compilazione** mostra, per quel risultato e quello studente, il profilo
dei fattori con le stesse visualizzazioni disponibili allo studente, la sintesi
del counselor, **La mia lettura — riflessione dello studente** e la conversazione.
La lettura è in sola consultazione e distingue punti di forza, aree da far
crescere, «Cosa mi dice di me» e data dell'ultimo salvataggio. Se manca o è vuota,
la scheda lo indica esplicitamente; non viene ricavata dal testo del chatbot.
Il pulsante **Scarica il resoconto PDF** usa lo stesso generatore e la stessa
sintesi canonica del documento dello studente, con il transcript completo.
La sintesi conserva la cache e il comportamento di generazione già previsto
nella vista studente. Il PDF non modifica la riflessione salvata.
**Quadro di noticing (#247).** Tra la riflessione e la conversazione, il riquadro
**Quadro di noticing** propone al docente fino a sei elementi da riprendere con lo
studente, ciascuno con un tipo: *Da riprendere*, *Risorsa*, *Difficoltà*, *Da
attenzionare*. Il quadro si genera solo quando il docente preme **Genera il quadro**:
aprire la compilazione non chiama il modello. Ogni elemento riporta, in un blocco
citato distinto dal testo dell'IA, le parole dello studente che lo sostengono, e il
collegamento **Vai al messaggio N** evidenzia quel messaggio nella conversazione
(numerata). Il server scarta le citazioni che non si ritrovano alla lettera nel
messaggio dello studente indicato e gli elementi rimasti senza citazioni; il controllo
si ripete a ogni lettura. Il quadro è salvato per compilazione e lingua: se la
conversazione cambia dopo la generazione il riquadro lo segnala e propone **Aggiorna
il quadro**; sono indicati anche i casi senza messaggi dello studente e di modello
non raggiungibile. Se il modello risponde in modo vuoto, tagliato o non leggibile
il server riprova una volta e registra nel log un'anteprima della risposta (#466);
lo stesso vale per il noticing della classe. Gli accessi sono gli stessi del dettaglio (classe visibile o piano
di somministrazione); il quadro non entra nel PDF né nel link del consiglio di classe.

**Noticing della classe e dell'intero percorso (#464, #890).** La scheda **Noticing** di
`/docente/classi/{id}` (`?tab=noticing`) considera tutto il percorso disponibile di ogni
studente della classe, anche senza questionari: conversazioni (messaggi dello studente, mai
le parole dell'IA come citazioni), questionari e punteggi della classe, taccuino, letture dei
risultati, portfolio (metadati dei file, mai il contenuto delle immagini), obiettivi e bilanci,
metodo, azioni, schede, flashcard, confronti, linea del tempo, mappe Idea, Tavoli, attività
consegnate con riscontro, incontri, osservazioni del docente, pQBL e i soli contributi
pubblicati dello studente nel forum della classe (mai messaggi dei compagni, in attesa,
nascosti o eliminati). I risultati collegati a un'altra classe restano fuori con le loro chat.
Filtri per strumento e periodo (sempre, ultimi 30 o 90 giorni) restringono la sintesi della
classe. **Analizza la classe** analizza a blocchi limitati il testo completo di ogni studente
(«Blocchi analizzati: N di M»), poi raggruppa in temi soltanto gli elementi verificati: ogni
citazione è ricontrollata sulla fonte attuale a ogni lettura. La scheda mostra suggerimenti
per il docente, il grafico degli **studenti per tipo di elemento** sul totale degli studenti
con fonti, i **temi della classe** con elemento, citazione, tipo e autore della fonte (parole
dello studente, osservazione del docente, lavoro salvato, dato registrato) e **Apri la fonte**.
Sotto, un riquadro per studente mostra le fonti per tipo, l'analisi individuale e
**Analizza il percorso** per i blocchi mancanti. Aprire la scheda non chiama il modello; se le
fonti cambiano la scheda segnala l'analisi da aggiornare. Le analisi sono conservate nella
tabella `teacher_noticing_artifacts`, fuori dai log e dalle loro esportazioni. Il Consiglio
orientativo resta nella sua scheda (#664) e non usa questo Noticing. Gli accessi sono quelli
della classe visibile al docente, con lo studente iscritto. Contratto e regole di privacy:
`docs/operations/whole-journey-noticing.md`.
La stessa scheda è usata da Compilazioni, Classi (matrice ed elenco) e Piani di
somministrazione. Le etichette accessibili includono la data per distinguere
compilazioni ripetute; nei riquadri stretti i nomi dei fattori si adattano allo
spazio disponibile, mantenendo codice e punteggio leggibili.
Gli endpoint di dettaglio e PDF sono sotto
`/admin/groups/{id}/students/{username}/results/{result_id}` e
`/admin/administration-plans/{id}/students/{username}/results/{result_id}`
(download con suffisso `/pdf`, lingua con `?lang=`). La sessione è ricavata dal
risultato autorizzato, senza consentire accesso ad altre compilazioni del piano.
Il cambio classe, studente, compilazione o lingua smonta il dettaglio precedente
e interrompe le sue letture e download. Nessuna
classe, nessuna compilazione visibile, caricamento ed errore hanno messaggi distinti;
gli errori recuperabili offrono **Riprova**. L’assenza di risultati non viene
interpretata come questionari incompleti. Sono conservati i controlli backend sul
ruolo, sulla proprietà/condivisione della classe, sull’appartenenza dello studente
e sul risultato: la riflessione e il PDF seguono lo stesso perimetro del transcript.
Le scritture della lettura e gli altri strumenti personali restano dello studente.

Nella header la voce verso l'area è «Area docente» con l'icona a berretto da
laurea, uguale per docenti, ricercatori e amministrazione: nel selettore «Area» da
1024 px, nel gruppo «Area» del pannello Menu sotto.

La Guida pratica (`/guide`) distingue avvio/ripresa, nuovi tentativi e incontri
per lo studente; per il docente separa creazione del piano, raccolta di risultati
e programmazione degli incontri. Le schede sono nelle sei lingue. I richiami
Continua e Ricomincia da capo si rigenerano con `capture-quick-guide.mjs`;
l'editor del piano resta in `GUIDE_SCREENS=class-paths` di `capture-guide.mjs`.

Per **analizzare un questionario nel piano operativo**, il docente sceglie il tipo
di questionario QSA, QSAr, ZTPI, QPCS, QPCC o QAP. L’analisi è autonoma e usa una
**compilazione personale** scelta dallo studente all’avvio. Le analisi storiche
conservano la propria fonte anche quando il passo questionario viene rimosso
o spostato; questa relazione di dati non impone un ordine tra i passi. Il
piano e il modello si preparano prima delle compilazioni e il piano si pubblica
senza risultati; la sola analisi personale non richiede una somministrazione né
un istituto. Ogni studente sceglie esplicitamente una propria compilazione valida
all’avvio dell’analisi personale; non vengono scelti automaticamente il risultato
più recente né risultati di altre persone. Se il risultato manca, lo studente vede
un’azione per aprire il questionario collegato o aggiungere una compilazione.
La sessione resta legata allo stesso risultato alla ripresa, con il suo snapshot
quando disponibile; un’altra chat già conclusa non completa questo passo.
Il completamento richiede l’ultimo turno della sessione collegata. Le analisi
esistenti conservano il riferimento alla somministrazione e i progressi; nessuna
nuova importazione di file esterni è introdotta. Procedura e validazione in
`docs/operations/operational-plan-questionnaire-chats.md`.

`/docente` è una panoramica illustrata organizzata per ambito (#902, novembre 2026), senza riquadri: 1. **La mia classe**: Gruppi e classi, Piani operativi, Assegnazioni, Incontri, Compilazioni, Orientamento (solo docenti) e Istituti (solo con la funzione attiva). 2. **Libreria e risorse didattiche**: Obiettivi per la classe (strumento `OBIETTIVO_DOCENZA`, prima voce), Catalogo obiettivi, Strategie, Letture, film e materiali. 3. **Provare**: i profili studenti di prova (`/docente/taccuini-prova`, badge Area docenti) seguiti da una voce per ogni strumento del catalogo studente; `OBIETTIVO_DOCENZA` non è ripetuto qui. 4. **Ricerca**: Piani di somministrazione. 5. **Il mio profilo**: Profilo del docente orientatore (`/docente/taccuino`, senza form nella home) e API e ChatGPT (`PersonalAIConnections`). Le rotte `/docente/risorse` (hub con schede, ora ridondante con Strategie e Materiali; reindirizza a `/docente/strategie`) e `/docente/palestra` (reindirizza a `/docente/taccuini-prova`) restano come reindirizzamenti.
**Archiviazione e sostituzione delle somministrazioni**: nelle schede di Somministrazioni, condivise da docente e amministratore, **Archivia** resta disponibile anche dopo la raccolta dei risultati e nel modulo di modifica. Chiede conferma, sospende la raccolta e conserva i dati consultabili; lo stato Archiviato si distingue dagli altri. **Ripristina** la riporta a Pianificato con gli stessi risultati. **Sostituisci** apre il nuovo piano: dopo la scelta, **Archivia e avvia la nuova** crea una somministrazione con nuovo codice e zero risposte, archiviando automaticamente la precedente. Errori o conflitti non archiviano parzialmente; aggiornare l’elenco dopo un conflitto mantiene la bozza e rilegge la revisione. Nei Piani operativi, sostituire un passo questionario con una somministrazione nuova e mai usata archivia la precedente al salvataggio e crea un passo senza completamenti ereditati. Lo storico mantiene risultati e attestazioni sul passo originale. Il docente è avvisato che anche gli altri percorsi che usano la vecchia raccolta la vedranno archiviata. Un piano con risultati non può cambiare direttamente strumento, lingua, classe o istituto: occorre sostituirlo. Per le somministrazioni italiane, la chiusura della raccolta sul sito esterno è un’operazione separata. Contratto e limiti: `docs/operations/administration-lifecycle.md`.

Ogni voce apre una pagina dedicata con il ritorno all’Area docenti: `/docente/istituti` (ultima voce del gruppo **La mia classe**: creare un istituto, unirsi a uno esistente, impostarne codice e
assegnazioni**: creare un istituto, unirsi a uno esistente, impostarne codice e
password per le somministrazioni e vederne le classi; visibile a docenti e
amministratori, ciascuno limitato agli istituti di cui è membro, e chi crea un
istituto ne diventa membro), `/docente/compilazioni` (Compilazioni degli studenti con
immagine `compilazioni.png`: selezione della classe, elenco cronologico dei risultati,
lettura della conversazione e link rapido alla matrice dei partecipanti), `/docente/piani-operativi` (Piani operativi, fino a ottobre 2026 «Percorsi di classe»: il vecchio
indirizzo /docente/percorsi reindirizza qui in modo permanente: si sceglie la classe e si preparano, pubblicano e seguono i suoi piani operativi
con lo stesso editor della scheda Piani operativi della classe; nell’editor (della classe e dei
modelli) un solo **+ Aggiungi passo** chiede «Cosa fa lo studente in questo passo?» e
mostra solo il modulo del tipo scelto. Un piano già salvato si apre come **riepilogo**:
titolo, descrizione e ordine con «Modifica piano», e per ogni passo «Modifica» (titolo,
istruzioni, date, spostamento e rimozione) e **«Sostituisci»**, che riapre lo stesso
pannello di aggiunta e mette il passo scelto al posto di quello attuale (in un piano
pubblicato il passo sostituito viene tolto e i progressi su di esso non contano più; i riferimenti storici delle analisi restano consultabili anche sostituendo il questionario);
dopo ogni salvataggio il piano torna al riepilogo. Ogni passo può avere una **scadenza facoltativa**;
questionario e chat guidata mostrano anche un **giorno previsto** (per il questionario è
la data del piano di somministrazione, per la chat si imposta nel passo). Lo studente vede una sola data, la scadenza; se la scadenza di un questionario cade prima del giorno previsto della somministrazione, il docente vede un avviso non bloccante. Giorno previsto
e scadenza sono solo informativi: non limitano l’accesso né il
completamento. Il passo può consistere nel compilare un questionario (sempre tramite
somministrazione), fare una chat guidata (su una compilazione personale scelta dallo studente all’avvio, oppure un
percorso guidato per riflettere su un’esperienza o una scelta: Savickas, Evento di
studio, Evento professionale, Obiettivo di studio, Idea; quelli integrati senza voce nel
catalogo sono sempre disponibili, anche per gli studenti delle classi, e il passo si
completa da solo alla fine della chat; chat e incontri sono passi separati e autonomi, senza abbinamento o prerequisiti; salvare come modello un piano operativo con incontri non è ancora possibile), svolgere un’attività (assegnazione), usare uno strumento (solo
strumenti personali: Tavolo, obiettivi, azioni, linea del tempo, Portfolio, flashcard,
carte, confronto, Primi passi / Riprendi il filo, assistente), partecipare a un incontro (incontri della classe o
del gruppo: argomento, data e ora, durata, in presenza con luogo oppure online con link;
il docente li crea, li sposta e li annulla da qui, vede quante presenze sono state segnate
(dall’inizio dell’incontro); un incontro può anche essere **individuale, a fasce
prenotabili**, con il docente, con un referente dell’istituto scelto dall’elenco di
«Referenti ed eventi» oppure con un esperto esterno indicato con nome e ruolo (l’invito
a referente o esperto lo manda il docente, fuori dalla piattaforma): il docente aggiunge
le fasce, vede chi ha prenotato, sposta una prenotazione su una fascia libera, annulla
prenotazioni o fasce; ogni studente prenota una sola fascia, la cambia o la annulla, non
vede chi ha preso le altre e, se il docente annulla la sua, vede l’avviso e ne sceglie
un’altra; due prenotazioni contemporanee della stessa fascia non possono riuscire entrambe;
un incontro può valere **anche per altre classi o gruppi** gestiti dal docente («Anche per
altre classi o gruppi» nel modulo): gli studenti di tutte quelle classi lo vedono, con il
nome della propria classe, lo possono avere come passo del proprio piano operativo e
condividono le stesse fasce; il docente vede le classi coinvolte e le presenze per
classe; lo modifica chi gestisce la classe in cui è stato creato
e un incontro annullato rende il passo non disponibile; nei modelli l’incontro è ancora
«in arrivo») o partecipa a una discussione; su telefono il modulo si apre sotto l’elenco dei passi;
le regole di completamento di questionario, attività e discussione stanno in «Come si completa
il passo», da aprire quando servono, e «Pubblica» è un pulsante petrolio come gli altri; i
questionari inseriti in passato come strumento continuano a funzionare e sono segnalati
come «Inserito come strumento: non raccoglie dati di somministrazione»; `?class={id}` la preseleziona
e i link dalle Somministrazioni portano qui; sopra, **I miei modelli** e **Preset
condivisi**: un modello è un piano operativo generale con passi astratti — strumento,
questionario con strumento e lingua, chat sui risultati di un questionario precedente,
attività con un obiettivo del catalogo comune, discussione con titolo e testo — che
si crea, modifica, elimina, condivide come preset per tutti i docenti senza revisione
o si copia nei propri; «Applica a…» crea in ogni classe o gruppo scelto una bozza
indipendente in cui strumenti copiati e passi «Da preparare» (somministrazione,
assegnazione, discussione, chat sui risultati) vengono creati solo alla pubblicazione,
in un’unica operazione: se manca qualcosa, per esempio l’istituto della classe per un
questionario, non si crea nulla e il blocco elenca i passi da sistemare; gli studenti
non vedono nulla prima della pubblicazione e le modifiche successive al modello non
toccano le copie già applicate finché il docente non sceglie «Aggiorna da modello»
nell’editor del piano operativo: prima elenca le differenze (passi nuovi, modificati o tolti
dal modello), poi aggiorna solo i passi che nessuno studente ha iniziato e che non hanno
ancora creato un oggetto nella classe, mantiene l’ordine dei passi esistenti e, in un
piano operativo pubblicato, crea subito i nuovi passi, senza cambiare nulla se uno è bloccato;
«Salva come modello» nell’editor di un piano operativo ne fa
un nuovo modello privato, rifiutando obiettivi di una sola classe e discussioni non
nate da un modello, perché il testo del forum non esce mai dal forum), `/docente/classi` (gruppi e classi gestiti, contesto classe, blocco «Assegnazioni
della classe» con l’elenco in sola lettura delle assegnazioni del gruppo e il
link alla pagina dedicata con filtro già impostato),
`/docente/incontri` (Incontri, nel gruppo **Classe e
assegnazioni** dopo Piani operativi: si sceglie la classe o il gruppo e si creano,
spostano e annullano gli incontri di classe o di gruppo e i colloqui individuali a fasce,
con prenotazioni, presenze e altre classi coinvolte, senza aprire un piano operativo;
per ogni incontro il docente sceglie **chi conferma la presenza** — lo studente (predefinito),
il docente dal **registro presenze** (una casella per studente delle classi coinvolte, che
segnala anche le presenze segnate dagli studenti) oppure entrambi; cambiare la scelta non
cancella le presenze già segnate;
`?class={id}` la preseleziona; aggiungere un incontro a un piano operativo resta nell’editor del
piano operativo), `/docente/assegnazioni` (pagina di sola assegnazione: da «Nuova assegnazione» si
sceglie un obiettivo pubblicato del catalogo — obbligatorio — per il gruppo o la
classe, si possono allegare facoltativamente strategie e materiali e si indicano
istruzioni, finalità, scadenza e richiesta di restituzione, oltre agli **strumenti da
usare nell’attività** — uno o più strumenti personali abilitati per la classe o il
gruppo, che lo studente apre in una finestra dentro l’attività o a pagina intera; lo
stesso campo c’è nell’attività di un modello di piano operativo, e alla pubblicazione uno
strumento nel frattempo disattivato blocca il passo; l’elenco mostra invii,
destinatari e restituzioni, con revoca a conferma in linea sulla scheda, «Elimina»
finché nessuno studente l’ha iniziata (nessuna pianificazione né consegna) e nessun passo
di piano operativo la usa — altrimenti la scheda dice perché e resta la revoca — e gli
allegati visibili nel dettaglio), `/docente/catalogo-obiettivi` (solo creazione e
gestione del catalogo: le voci pubblicate non si assegnano da qui), `/docente/strategie`,
`/docente/materiali`, `/docente/orientamento` (solo docenti) e
`/docente/somministrazioni`. Le pagine applicano lo stesso controllo di accesso
della panoramica. Nella home dell’Area docenti (`/docente`), una sezione prominente di
**Progettazione didattica** mette in primo piano la didattica attiva con l’AI (hero card con link
diretto ad `OBIETTIVO_DOCENZA`, badge AI, evidenza dei pilastri metodologici Bloom, SMART e
allineamento costruttivo) e guida il flusso verso la pubblicazione nel Catalogo obiettivi e
l'integrazione nei Piani operativi per gli studenti. Subito sotto, il cruscotto operativo
**Le mie classi** (`MyClassesSection`, Issue #265) mostra le classi attive del docente sotto forma
di card intuitive con metadati essenziali (nome classe, numero partecipanti, istituto o codice invito
`GR-XXXXXX`), link diretto rapido all'Hub della specifica classe (`/docente/classi/{id}`), collegamento
di gestione complessiva a `/docente/classi` e stato vuoto incoraggiante con CTA «Crea la tua prima classe».
Il Profilo del docente orientatore descrive il ruolo
professionale ed entra nel percorso OBIETTIVO_DOCENZA, distinto dal Taccuino personale. I docenti pubblicano
strategie e materiali direttamente; pubblicano obiettivi nei propri gruppi, mentre
il catalogo comune richiede revisione amministrativa. Ogni assegnazione è ancorata
a un obiettivo pubblicato del catalogo, obbligatorio per il gruppo o la classe
scelti; strategie e materiali si aggiungono solo come allegati facoltativi. Si
assegna a una persona o a tutto un gruppo, anche vuoto: i nuovi iscritti ricevono
le assegnazioni attive.
La gestione dei gruppi è distinta dall’iscrizione personale a un gruppo.

**Navigazione secondaria, breadcrumbs e switcher di classe (Issue #268, #278, #282).**
**Navigazione Area studente (#973).** La home `/profilo` non ha link di ritorno, come `/docente`. Nelle sottopagine `/profilo/<sezione>` la testata mostra la stessa riga di percorso dell'Area docente, «← Area studente › <sezione>», sopra il titolo (componente condiviso `AreaBreadcrumbs`, di cui `TeacherBreadcrumbs` è un wrapper); il collegamento alla privacy resta a destra della riga. Le pagine che usano `PageHeader` con un link di ritorno lo mostrano su una riga propria sopra il titolo.
In tutte le sottopagine dell'Area Docente (`/docente/<slug>` e nell'Hub di classe `/docente/classi/{id}`) e nella rotta amministrativa della classe (`/admin/classi/{id}`, Issue #278), la navigazione secondaria e di orientamento è standardizzata tramite il componente accessibile `TeacherBreadcrumbs` (`<nav aria-label="...">` con lista semantica `<ol>` / `<li>`, `aria-current="page"` sull'elemento attivo finale, palette istituzionale petrol `indigo-*` e target touch >= 44px). Lo schema gerarchico comune collega la radice «Area docenti» (`/docente`) o «Dashboard Admin» (`/admin` con ritorno alle classi `/admin?tab=groupsClasses` in modalità amministratore), le eventuali sezioni genitore e la sezione o tab corrente. Nelle viste contestuali di classe (`/docente/classi/{id}` e `/admin/classi/{id}`), il selettore rapido `ClassQuickSwitcher` (`<select>` accessibile con etichette tradotte nelle 6 lingue ufficiali) consente di passare istantaneamente tra le classi attive preservando il tab secondario attivo (partecipanti/risultati, strumenti, piani operativi, forum) e la rotta contestuale (docente o admin) senza rimbalzi indesiderati. Sono inoltre fornite le route e i redirect dedicati `/docente/palestra` (verso `/docente/taccuini-prova`), `/docente/obiettivi` (verso `/docente/catalogo-obiettivi`) e `/docente/proposte` (verso `/docente/assegnazioni`).

**Class settings and results overview (#88–#95, #109, #246, #277).** From Teacher area →
Classes (`/docente/classi`), each class card provides a streamlined directory view with direct links: **Open class** opens `/docente/classi/{id}`; next to it, **Participants & results**, **Tools &
counselors** and **Operational plans** open those tabs directly (`?tab=students`, `?tab=tools`, `?tab=paths`;
`forum` and `audit` work too).
The **Participants & results** tab (`?tab=students`) provides an at-a-glance overview
of student submissions and notes: an **Overview matrix** (table of students × completed
instruments showing completion dates, compact scores, attempt count and an inspection card
with full score factors and conversation transcript reader) and a **Participants list**
offering participant notebooks (learner model), notes and teacher-to-student messaging.
The **Overview** tab (`ClassOverviewTab`, Issue #276) serves as the central operational hub of the class:
1. **Quick Links & Indicators**: responsive metric cards for enrolled students (`group.members_count`), enabled tools count, operational plans, and class forum, enabling instant 1-click tab switching.
2. **Student Invitation**: prominent class code display with one-click clipboard copy, direct web enrollment link (`/gruppo?g={code}`), Telegram bot deep-link (`https://t.me/{bot}?start=g_{code}`), and student visibility guidance.
3. **Colleague & Tutor Sharing**: view authorized co-teachers (`/api/admin/groups/{id}/shares`), select and add colleagues from `/api/admin/users-summary` (excluding class owner), and revoke shares with instant feedback.
4. **Class Details & Anagrafica**: direct inline editing of class name, school/campus, educational level (upper secondary, university, adult education), partner institution, description, methodologies, and student area visibility toggle, protected by draft guards and explicit save/discard actions.
5. **Class Status & Actions**: active/archived toggle (`PUT /api/admin/groups/{id}` with `is_active`) and secure class deletion (`DELETE /api/admin/groups/{id}`) with modal confirmation dialog and prevention of deletion if linked to administration plans.
**Tools & counselors** lets owners, co-teachers and administrators
choose student questionnaires, guided chats (including dynamic instruments),
personal tools, First steps / Pick up the thread, Assistant and the class forum. Tra le chat guidate ci sono
anche i percorsi guidati integrati (Intervista Savickas, Idea, Evento significativo
di studio e professionale, Il mio obiettivo di apprendimento) anche senza una riga
strumento: attivi di default, se il docente li spegne spariscono dall’elenco dello
studente, il server ne rifiuta l’avvio e i piani della classe non li accettano come
passo. Nella barra dei tab di classe
(`ClassSettingsPage`, Issue #284), il tab «Strumenti e counselor» è posizionato
in fondo all'elenco dopo «Registro modifiche», secondo la sequenza ordinata:
`overview` (Panoramica) → `students` (Studenti e risultati) → `paths` (Piani operativi) →
`forum` (Forum) → `audit` (Registro modifiche) → `toolsTab` (Strumenti e counselor), con
perfetto allineamento sequenziale dei rispettivi pannelli `role="tabpanel"` nel DOM.
Nella sezione Counselor (`ClassCounselorsSection`, Issue #284), analogamente alle categorie
di strumenti, sono disponibili i pulsanti di azione rapida «Abilita tutti» e «Disabilita tutti»
(`enableAll` / `disableAll` localizzati nelle 6 lingue), che agiscono sui counselor visibili
o filtrati, disabilitandosi quando l'operazione è in corso (`busy`) o se nessun counselor
visibile è modificabile (non bloccato dall'amministratore e attivo a livello di piattaforma).
La disabilitazione massiva azzera automaticamente il counselor predefinito di classe se
incluso tra quelli disabilitati, aggiornando lo stato dirty della bozza.
Saves are explicit; category actions change only editable items. Errors retain drafts;
a concurrent save requires Reload with discard confirmation. New classes and tools default
enabled. Notebook, completed questionnaires, Classes and Assignments remain
available. Effective student access is the union of active classes, with global
disables taking precedence; no active class means the platform catalog applies.
Staff start without class filtering and may explicitly choose a class view when
enrolled. Previously saved work stays readable;
new work and frozen-session resume are blocked for disabled tools.

**Student view switcher (#146).** Class settings are a recommended view, not a
hard block. A student with at least one active class gets an **Active view**
selector in the top bar (inline from `lg`, where long class names are truncated
and the open list shows them in full; at the top of the «Menu» panel on smaller screens): **All tools** shows every tool and counselor the platform offers to
students (global disables and teacher-only tools still apply); the class view is
the default — with one class it is that class, with several **My classes** keeps
the union above and each class can be chosen alone (only its settings count).
The choice is stored server side in `account_preferences.class_view` (`NULL` =
class view for students, `classes` for participating staff, `all`, or a class id), so it
follows the account across devices and Telegram, and every server guard
(`/user/access`, tool and counselor checks) applies it. A class left or
deactivated falls back to the class view for students and full view for staff. `PUT /api/user/access/view` with
`{"view": "all" | "classes" | <class id>}` saves it. Students without a class and
staff without an active enrollment see no selector. An enrolled administrator or teacher
starts in the full view and can choose a class view without losing their role; published
plans are shown according to their own enrollments. Operational plans and the class forum follow their own
class settings, whichever view is active.

**Class tools in the student view (#1088).** When a class view is active (one
class or **My classes**), the Student area shows a **Tools** section with
shortcuts to every tool the class leaves enabled: the catalog (questionnaires
and guided chats) plus personal and support tools, filtered by the same access
rules. A shortcut starts questionnaires and guided chats in the active class
view and opens the dedicated page for the other tools. The class overview in
`/docente/classi/[id]` shows the same section as a preview. Without a class,
with **All tools** or for staff the section does not appear.

Institutional counselors can be enabled individually with a class default.
Private counselors are exempt from class filters. If the saved account counselor
is no longer allowed, the next start uses an allowed class default suitable for
the tool, when available, or requests a choice among allowed counselors. With
none available, the student contacts the teacher.

Administrators use Administration → Groups and classes (`/admin?tab=groupsClasses`;
the old `/admin/classi` address redirects there) to search by name,
code or school and filter by owner, institution and active state. **Settings &
locks** opens `/admin/classi/{id}`. Individual tools, counselors and forum
options can be locked ON/OFF or unlocked; locks apply immediately and require a
clean draft. Global disables prevent forcing an item ON. The teacher sees
administrator-change and lock badges and cannot edit locked items. **Change
history** is a read-only, append-only audit of teacher/admin changes and admin
lock/unlock events, with actor, timestamp, old/new values and optional reason,
visible to owner, co-teachers and administrators. Forum moderation has its own
separate log. Settings locks do not apply to operational-plan steps or forum messages.

The six-language public guide retains its existing eight teacher and sixteen
student sections, including the class forum guide (#107). Teacher section 2
covers the class page, Tools & counselors, access, defaults, locks and history;
its administrator-only subsection covers all classes and lock/unlock controls.
Student sections 4 and 5 explain missing counselors and tools, and section 1
retains First steps / Pick up the thread/Assistant guidance. Genuine UI screenshots use synthetic,
read-only API fixtures in Italian, English, Spanish, French, German and Swedish
(`frontend/public/guide/{it,en,es,fr,de,sv}/`). Regenerate the eight affected
screens per language with `GUIDE_SCREENS=class-settings` and
`frontend/scripts/capture-guide.mjs`. Operational plans are distinct from the guided
path inside one instrument. Plan steps are independent; their display order does not restrict catalog access.

**Class council link (#422).** The **Class council** tab on `/docente/classi/{id}` lets the
class owner (or an administrator) create a read-only link to `/consiglio/{token}` with a
validity of 7, 14, 30, 60 or 90 days. The server generates a 10-character password, stores only
its hash and shows it once next to the link, with copy buttons; the teacher sends it separately.
The tab lists the links with state (active, expired, revoked), expiry and last view, and an
active link can be revoked. Whoever opens the link signs in with their own account and enters
the password; after ten wrong attempts the link is locked for 15 minutes, and unknown, expired
and revoked links answer alike. The page shows the class and one collapsible sheet per student,
with search and print: operational plans with steps done and deadlines, questionnaire results
with scores and the report summary of the chat when one exists, assignments with the response
the student shared and the teacher's feedback, and the goals shared with the class. Each view
is logged (`class_council_view`) and the page is excluded from search engines.

**Conversations shared with the class council (#1027).** In the class result detail, the
teacher who follows the student (owner or co-teacher, with the same class/student checks as
the noticing) can share the **whole chat** or an **extract** made only of selected student
messages. Nothing is shared by default, counselor replies never enter an extract, and no
system prompt is ever read. Every share has its own validity of 7–90 days and its own
revocation, independent of the council link. The council sees only active shares (not expired,
not revoked) in a read-only «Shared conversations» section; each view remains logged with the
rest of the council. The student sees in the personal area what is shared, for which class and
until when, without prior consent. Private workspaces and unshared goals stay out.

**«Pensare al futuro» (FUTURO).** The **Thinking about the future** tab on
`/docente/classi/{id}` opens the FUTURO conversation's descriptive reading
«Come pensa il futuro»: sections with quotes verified against the student's own
words, 3–4 prompts for the conversation, and append-only notes with author, role
and date. Teachers of the class read the notice and add notes; the student finds
the same reading in **Completed questionnaires** when a FUTURO session is
selected. The reading is descriptive, never an assessment: no grades, labels or
diagnoses. Contract, structured blocks and authorisations:
`docs/operations/pensare-il-futuro.md`.

**Operational plans builder (P1, #96).** The **Operational plans** tab on `/docente/classi/{id}`
provides the teacher-side builder for independent operational-plan steps (`class_paths`
and `class_path_steps`). The class owner, co-teachers and administrators can create
draft plans, define title and description, and assemble independent steps. The
order is for display only; historical `strict` plans also have no sequential locks. Each
step references an instrument key enabled for the class (excluding always-on tools
and administrator-disabled instruments; invalid tools are rejected with HTTP 422),
with optional step title overrides, student instructions and due dates. A step whose
tool the class later disables shows a «Not available» badge in the builder, as students
see it in their plan.
The step builder supports position numbering, reordering via up/down buttons (and
keyboard), removal (X icon), and displays a self-marking flag icon for tools
without automated completion detection (such as personal-area tools). Steps are
renumbered sequentially by array order and omitted step IDs are soft-removed
(`removed_at`). Concurrent edits are guarded by a revision counter: an HTTP 409
conflict preserves the local draft and prompts the teacher to reload. Paths can be
archived, restored, or deleted. Plan authorization fails closed with HTTP 403
(access denied) for unknown plan IDs and unauthorized teachers alike, preventing
existence oracles. All interfaces and messages are translated across
the 6 platform languages.

**Operational plans publishing and student view (P2, #97).** Teachers can publish plans via a sticky `[Publish]` button on `/docente/classi/{id}` (calling `POST /teacher/paths/{path_id}/publish`), which sets status to `published` and marks `published_at` on first publication. Teachers can also archive and restore plans. Students enrolled in active classes view published plans at `/profilo/piani-operativi` (accessible from the first group «Conoscermi e riflettere» in the student area, `/profilo`). The layout strictly follows identity guidelines: ochre is used only for the current step's play icon and `Button variant="accent"` for `[Inizia]` (the current step container and badge are petrol), with petrol for primary structure and slate for neutrals. Each published plan card displays class name, title, description, and overall progress count and progress bar (`done of total done`). Each available step can be opened independently, including in historical strict plans. Steps whose tool is disabled for the student's class are displayed as unavailable and excluded from both total and done counts. For tools without automatic detection, students can mark and unmark steps as completed (`POST / DELETE /user/paths/{path_id}/steps/{step_id}/done`). Attempts to self-mark unavailable or auto-detect tools are rejected with HTTP 422. Progress resolution guarantees teacher precedence over student self-marks. Non-members receive HTTP 403 without existence oracles. All interfaces and notices are fully translated into the 6 platform languages.

**Automatic step completion (P3, #98).** Step completion is computed on read (`GET /user/paths`), never stored, from evidence the student created at or after the plan's `published_at`: a questionnaire result of that type for scored instruments (`tool_category=assessment`); a completed Primi passi / Riprendi il filo session (`completed_at`); a saved Tavolo (`saved_at`); a new personal goal; a completed pQBL learning session (`pqbl_session_completed` log); an Idea map revision with a branch to work on (the `idea_map` focus rule); and, for guided chats (Savickas, Evento, Obiettivo di studio, dynamic guided instruments), a new server-side `guided_chat_completed` log written when a `/chat` or `/chat/stream` turn on the instrument's last guided step completes, or when the chat reaches its conclusion (`/memory/event` with phase `conclusion`, also after jumping there from the phase index) once the student has had at least one turn in that session. The marker is written once per session, instrument and student: further turns or a resumed session add nothing, and admin preview turns write none. Evidence created before `published_at` is ignored. The state of each step follows teacher mark > student mark > automatic evidence > not done; automatic completions show «rilevato automaticamente» (6 languages). Each available step counts independently of earlier steps. Unavailable steps stay excluded from completion ratios.

**Teacher progress view and overrides (P4, #99).** Once an operational plan is published, the plan editor in the **Operational plans** tab shows a **Progressi** section: a students × steps matrix (`GET /teacher/paths/{path_id}/progress`, owner, co-teachers and admins; drafts get 422). Only current members of the class are listed: students who left keep their marks but disappear from the matrix. Each cell shows a check icon (done) or `·` (not done) followed by the source — `a` automatic, `s` student, `t` teacher — or `—` (tool no longer available, excluded from the counts). Each row ends with the student's done count and a footer row gives the done count per step. Filters: all, late (an available step past its due date and not done) and not started (nothing done yet). Cells are buttons, so the matrix works with the keyboard; on phones it becomes a per-student list with an expandable row. Selecting a cell opens a panel where the teacher can **mark done**, **mark not done** (optional reason, up to 500 characters) or **clear the teacher mark** (`PUT /teacher/paths/{path_id}/steps/{step_id}/progress/{username}` with `state` `done`, `not_done` or `clear`). The mark is stored with author and time and wins over the student's mark and the automatic evidence, in the teacher matrix and in the student's own view (which shows «fonte: docente»); clearing it falls back to the student mark, then to automatic evidence. Teacher marks apply independently of the step’s display position. Steps whose tool is unavailable accept only `clear` (422 otherwise); unknown students or steps outside the plan get 404. All labels exist in the 6 platform languages.

**Operational plans and catalog placement (P5, #100, #848).** The Student area (`/profilo`) lists published operational plans before the instrument catalog. The priority plan starts open and the other plans show their title, class and progress until expanded. Class plans use petrol for the active step and ochre for the play icon and Start. A link opens all operational plans at `/profilo/piani-operativi`. The instrument catalog stays visible below the plans and is available to students without plans or classes.

**Class forum (F1, #102).** Teachers open the Forum tab on
`/docente/classi/{id}`; students open the forum link in their Classes list,
leading to `/profilo/classi/{id}/forum`. Class owners, co-teachers and
administrators can open discussions and reply. Current members can read and
reply; non-members, former members and unrelated teachers cannot access the
forum. Leaving a class removes access while preserving earlier messages with
the display name captured from the authenticated identity at posting time.
Inactive classes retain a read-only archive with no composer.

Discussions have a title of up to 160 characters and messages of up to 4000
characters. Content is text only: reduced Markdown permits emphasis, lists,
quotations, code and HTTP(S) links; raw HTML, images and attachments are not
rendered. Links use `nofollow noopener noreferrer`. Publishing is explicit;
failed sends and rate limits preserve the draft. The persistent limit is 10
publications (discussions plus replies) per user per class in five minutes.
Lists and replies are paginated; the topic list shows the reply count with a
singular label for one reply. Forum content is excluded from all AI providers,
including local models, research exports, administrator result/log/training
exports, PDFs, session ledgers and RAG indexes. Architectural privacy tests
protect that boundary. Student-created discussions, muting, pre-approval,
and path/assignment links are separate later slices. Six-language
interface controls are included; the guide sections and screenshots arrived with F6 (#107).
Titles, messages and reasons reject invisible control characters (for example
NUL); tabs and line breaks are kept. Character lengths for titles and messages are validated on publication.

**Discussion title and description edit.** Inside an open discussion,
«Modifica discussione» opens one form with the title and the opening text
(description) and lets the author fix either or both (`PATCH /forum/topics/{id}`
with `title`, `body` or both; same limits as creation: 160 characters for the
title, 4000 for the text, no control characters) while the class is active and
the discussion is neither closed nor hidden; with pre-approval on, a student's
edited discussion waits for approval again. Class owners, co-teachers and
administrators can edit any discussion, closed or hidden ones included. Nobody
else can; the discussion shows «modificato» after the change. Replies keep
their own «Modifica» button.

**Forum resource links (F5, #106).** When opening a class discussion, a class
teacher or administrator may select an optional link to a step of a published
operational plan or an active assignment addressed to the whole class. Targets must
belong to that class; drafts, removed steps, archived plans, revoked assignments
and individual assignments cannot be selected. The discussion shows the resource
name and opens the student plan step or assignment details; teachers open their
operational plans tab or sent assignments. A removed, archived, revoked or deleted
resource becomes plain unavailable text without an active link. Hidden topics do
not expose resource metadata to students. The path step and assignment details
show “Discuss in the class forum” for each linked discussion. These links open
the exact topic and are returned only to current class members, class teachers
and administrators. Leaving the class immediately removes access. No forum
content enters AI contexts, research exports or PDFs. Composer controls and the
forum sections of the public guide describe this behavior in all six languages.

**Forum moderation (F2, #103).** Class owners, co-teachers and administrators
moderate from the open discussion: Pin/Unpin (pinned discussions stay on top),
Close discussion/Reopen discussion (closed discussions accept no replies), and
Hide…/Restore for the discussion and for each reply. Hiding requires a reason of
up to 500 characters. Students see "Message hidden by the teacher" in place of
the text; moderators keep seeing the text with "Hidden: “reason”". A hidden
discussion accepts no replies and tells students it was hidden by the teacher.
Authors can edit their own replies (marked "edited") and delete them after a
confirmation: "Message deleted" stays in place for everyone, moderators
included. Hidden replies can be deleted but not edited; replies in a closed
discussion cannot be edited. Archived classes allow no moderation, edits or
deletions. Every moderation action is appended to the Moderation log (who,
action, discussion or message number, reason, time), visible only to owners,
co-teachers and administrators, also in archived classes. The log never stores
message text and has no edit or delete operation. Repeating an action that is
already in effect is refused and not logged.

**Forum options, mute and pre-approval (F3, #104).** The Tools & counselors tab
of `/docente/classi/{id}` has a Forum switch (category Forum) and a Forum
options block: "Students can open discussions" and "Approve messages before
they are visible", both off by default and saved with the other settings. An
option locked by the administrator shows "Locked by administrator" and cannot be
changed. With the Forum switched off, students of that class keep reading
earlier discussions but cannot open discussions, reply or edit ("The forum is
disabled for this class"); only that class's own setting counts. With
pre-approval on, new student discussions, replies and edits stay pending:
the author sees them with "Your message will be visible after approval", other
students do not see them. Moderators open "Pending (n)" from the forum list and
Approve, or Reject with a reason. Moderators can "Mute author…" on a student's
message, with a reason and an optional end date; a muted student cannot post or
edit in that class ("You cannot post until…") but can still read and delete own
messages. "Muted students" lists active mutes with Unmute. Moderators' own
messages are never held. Approve, reject, mute, unmute and every change to the
forum options or switch are added to the Moderation log, without message text.

**Class access guard (S2, #89).** The server now decides which tools a user may
start, with one resolver for every entry point. First the platform layer: an
instrument the administrator has disabled, or one reserved for teachers, cannot
be started by students (`tool_unavailable`). Then the class layer, for students
only: if they belong to one or more active classes, a tool is available when at
least one of those classes enables it; otherwise the start is refused with
`tool_disabled_for_class`. Teachers, researchers and administrators are never
filtered by classes. A platform-disabled instrument is closed for administrators
too, except in the sandbox preview, where they test drafts. Students with no
active class keep the platform catalog. The guard covers new chat turns (judged
on the prompt the server actually selects, not only on the instrument the page
declares, including stored short and context-level variants of an instrument
prompt; a raw prompt selection whose instrument cannot be determined is refused
to students), questionnaire submission, scoring and PDF upload, completion and
progress records of guided chats, resuming a suspended session, Idea map
changes and source searches. Uploading a questionnaire
PDF and recording guided-chat progress now require signing in; the first
progress record of a new session binds it to its user, so another account cannot
write to it. Results,
conversations, PDFs, the list of suspended sessions and existing Idea maps of a
disabled tool stay readable, exportable and deletable. `GET /user/access` returns the
resolved tool list; the student catalog uses it from #90, and the counselor
fields from #93.

**Class-filtered student catalog (S3, #90).** The student interface now gates all tool entry points using the resolved access from `GET /user/access`. The resolved access is asked again on every page (concurrent requests are shared; the copy kept in sessionStorage only seeds the first render), so a tool or counselor the teacher disables for the class disappears from the student's catalog, menu and start flows on the next page, without closing the browser (bug 838e6852). It filters tools on top of `resolveActiveStudentTools`. Students in restricted classes see only tools enabled for their classes in the Student area catalog; disabled tools produce no cards and are omitted from upcoming sections. Navigating directly to `/strumenti/[id]` for a disabled tool presents a dedicated 'not enabled for your class' panel with a button back to the catalog. Deep links via `?start=` or `?q=` targeting a disabled tool notify the student with a single toast warning and fall back to the catalog (#911: the same link is no longer handled twice). Frozen sessions for disabled tools are hidden from the header Resume menu and the Student area resume list, and so are the local chat and the pQBL «Resume · Study from a PDF» entry when their tool is disabled (N7): the local progress is kept and `/profilo/pqbl` stays readable from the Student area; attempting a direct resume link triggers an informative error toast and safely returns to the catalog. Unrestricted students and staff continue to see the complete catalog without filtering.

**Telegram bot and class access (S7, #94).** The Telegram bot uses the same
resolved access as the web. `/strumenti` and `/nuovo` list only the instruments
the linked student may start; `/counselor` lists only the counselors their
classes allow. When no instrument is left, the menu says so («No instruments are
enabled for your class at the moment»). Choosing a disabled instrument, confirming scores, typing scores
or messages, `/pqbl`, pQBL answers and uploads, «Resume», «Next» and `/stato`
are refused when the class (or the platform) disables the tool: the bot answers
«This instrument is not enabled for your class» (or «currently unavailable» for
a platform-disabled instrument) in the student's language and closes the flow,
so a disabled session cannot be resumed; `/start` no longer offers «Resume» for
it. The check runs before anything is written: confirmed scores of a disabled
instrument are not saved. A group link proposes its instrument only when it is
enabled. Students without a class keep the platform catalog; administrators are
not filtered by classes, and an instrument disabled on the platform is closed in
the bot for everyone (the bot has no admin preview).

**Personal-area tools per class (S4, #91).** In the **Student area** section of
the Tools & counselors tab, teachers can turn off Tavolo, Goals, Actions,
Timeline, Portfolio, pQBL, Flashcards, Cards and Comparison for a class.
Notebook, completed questionnaires, Classes and Assignments are always on and
cannot be disabled (HTTP 422). Students whose classes all turn a tool off no
longer see its link in the student area (`/profilo`); a group with no remaining
tool disappears, and the "Continue your work" overview leaves out goals or
activities when Goals or Actions are off. Opening a disabled tool by its address
keeps the page readable and shows the notice "Tool turned off by your class".
The server refuses new work with `tool_disabled_for_class`: creating, editing,
renaming and saving a Tavolo and its AI help; creating or editing goals, their
links, reviews and activities (activities also need Actions); creating or
editing Portfolio works and their images, copying a timeline or an Idea map
into the Portfolio; pQBL upload, new sessions, answers and final tests;
saving Flashcards; timeline milestones saved from a chat. Actions, Cards,
Comparison and Timeline share one saved workspace: a save is refused only when
it changes the part of a disabled tool, so the others keep working. Reading,
exporting (PDF) and deleting existing work stay available. Assignment goals
created from a teacher assignment stay available, because Assignments are always on.

**Counselors per class and class default (S6, #93).** The **Counselors**
section of the Tools & counselors tab lists the institutional counselors with a
toggle each, a category filter and a name search, and one optional **Class
default** (or **No class default**). A counselor turned off for the class
cannot be the default; turning off the current default clears it, and a
platform-disabled counselor is shown locked. **Details** on each row (#205)
opens a dialog with the counselor's description (in the interface language when
translated), its institution model (preset name, provider and model, or the
installation default) and what answers for the teacher. When personal APIs or
ChatGPT are enabled, the teacher can change their own source and reasoning level
for that counselor right there; the choice is personal (students keep the
institution's model) and is the same one shown in **APIs and ChatGPT**. The
settings payload adds `description`, `description_i18n` and `model` to each
counselor. **Students' own APIs and ChatGPT** (#217), in the same tab, lets the
teacher decide whether the students of the class may use their own personal API
keys and ChatGPT subscription (default: allowed; the administrator switches stay
the global gate). When any active class of a student forbids it, that student's
chats use the institution's models: their keys and choices stay saved but
unused, and **APIs and ChatGPT** explains why. No teacher key is ever shared.
The server accepts a default only

counselor. **Teachers' counselors with their APIs**: on their **APIs and
ChatGPT** page a teacher can tick **Offer your counselors with your APIs to the
students of your classes**. Students of all their active classes then use every
counselor the teacher bound to one of their API connections (including the
teacher's own counselors, which become visible to them) through the teacher's
key, without ever seeing it; other teachers never can. Order for a student: own
choice, a teacher's offered counselor, institution; a counselor offered by two
teachers with different keys falls back to the institution. The teacher sees
this month's requests and recorded cost and the last failure (students see a
neutral message). It needs the personal APIs switch and its own checkbox in
**Administration area → Configuration & Prompts → General → Personal APIs and
ChatGPT** (**Teachers — may offer their counselors with their own APIs…**); a
ChatGPT subscription is never offered, and the class permission for students' own
keys does not affect it. The server accepts a default only
if it is institutional and enabled (otherwise HTTP 422). For a student in at
least one active class, a counselor is available when at least one of the
student's classes enables it; counselors disabled by the administrator never
are, and the student's own private counselors (personal API) always are.
`GET /user/access` now returns `counselor_ids` (null when the student is not
filtered) and `default_counselor_id`, taken from the most recently joined class
whose default is available. `GET /counselors` and the counselor search list
only available counselors for these students; `/chat` and `/chat/stream`
refuse any other counselor with HTTP 403 `counselor_disabled_for_class`, and
saving it as the account counselor is refused with 422. When the student's
account counselor is no longer available, the class default takes its place
(the stored choice is kept and comes back if the class changes); without a
default, the next start opens the counselor selector with only the available
counselors. A suspended session whose counselor is no longer available resumes
with the class default, or with the account counselor if that one is
available, and a notice says so; otherwise the student chooses a counselor and
then returns to the session. Teachers, researchers and administrators are never
filtered. First steps / Pick up the thread and Assistant follow the selected counselor; their own class
toggles arrive with #92.

**Class forum guide (F6, #107).** The public guide (`/guide`) now offers the
short student task `forum` and teacher task `moderate`, in six languages, with
one synthetic screenshot each. Old student section 16 and teacher section 8
bookmarks still resolve. Students read, post and mark their plan intervention
complete; teachers configure discussion permissions, approval and moderation.
Both explain that only the student's own published messages can enter the teacher-requested whole-journey Noticing (#890). The full rules
for rate limits, unread badges, moderation and data exclusion remain documented
in the forum sections of this reference.

**Class forum unread badge (F4, #105).** An in-app badge indicates unread forum
activity across active classes. The backend (`GET /user/forum/unread`,
`POST /forum/topics/{id}/read`) computes unread counts using the `forum_reads`
table, counting published posts created after the user's last read timestamp
(or since topic creation if never read). The user's own posts are excluded from
their unread count. Hidden and pending-moderation posts are excluded for
students and visible only to teachers and administrators. In the student area
overview (`/profilo`), an ochre badge displays the total unread count on the
Classes link (`/profilo/classi`); in the classes list, each class card with unread
messages displays an unread badge on its forum link. Within the forum view,
topics with unread messages show an ochre indicator (`● n new`). Opening a topic
marks it as read. Badge counts are scoped to active classes where the user is
owner, co-teacher, or member (admins included, who do not receive counts for
unowned or unshared classes). Inactive or archived classes are excluded from
badge totals. In line with decision 17, notifications are strictly in-app:
no push notifications, email, or Telegram alerts are sent. All badges include
accessible text alternatives (`sr-only` and `aria-label`).

La pagina `/docente/taccuino` si apre dall’ingresso nella home o direttamente,
anche dopo un refresh. La freccia nell’intestazione torna a `/docente`; la bozza
non salvata richiede conferma prima di uscire (Annulla conserva testo, focus e
selezione), e il salvataggio in corso blocca l’uscita. Docenti, ricercatori e
amministratori conservano lo stesso accesso, comprese le anteprime di ruolo.
Il Taccuino studente rimane distinto in `/profilo/taccuino`: un account con
entrambi i ruoli sceglie quale pagina aprire, senza trasferimenti automatici.

La pagina `/docente/taccuini-prova` raccoglie gli studenti immaginari del docente,
senza limite di numero: ognuno ha un nome e gli stessi campi del taccuino studente
(età, genere, classe/professione, anno o percorso, contesto, obiettivo, difficoltà,
punti di forza e di debolezza, note), su una sola colonna. Ogni profilo studente di prova
può essere associato a una o più classi gestite o condivise con il docente: nella
chat simulata entra il contesto di quelle classi solo dove il docente ha attivato la
condivisione con gli studenti, esattamente come per uno studente iscritto (mai in Idea
e nella Primi passi / Riprendi il filo); la pagina segnala le classi non condivise. Le classi sono
riverificate a ogni turno: una classe disattivata o una condivisione revocata esce
dal contesto.

Ogni profilo studente di prova ha un **repertorio di prove**: profili di questionario
(QSA, QSAr, ZTPI, QPCS, QPCC, QAP, scala 1–9) dello studente simulato, più d’uno per
strumento. Si aggiungono a mano con lo stesso modulo della chat, generandone uno
plausibile da ritoccare (valori casuali più frequenti al centro della scala) oppure
arrivano dalla chat: con «Prova» attivo, i punteggi inseriti o caricati all’avvio vanno
nel repertorio del taccuino e non tra le Compilazioni del docente. Nella schermata del
metodo di inserimento il docente sceglie lo studente simulato (stessa scelta delle
Opzioni) e trova i profili del suo repertorio accanto ai propri risultati salvati. I
profili del repertorio non entrano mai nelle Compilazioni, nei confronti tra i profili
del docente né nei dati di ricerca; in prova il confronto tra compilazioni usa il
repertorio dello studente simulato e la Primi passi / Riprendi il filo conosce gli strumenti che ha già
«compilato» (tipo e data, senza punteggi). I profili si creano e modificano con
salvataggio esplicito: i comandi Salva e Annulla sono presenti in testa e in coda
all'editor nelle sei lingue ufficiali, con conferma prima di scartare modifiche non
salvate sia per Annulla sia per l'uscita dalla pagina; gli elementi si archiviano,
ripristinano ed eliminano (con conferma). Gli archiviati non compaiono nelle
Opzioni della chat. Il docente che li ha creati gestisce taccuino, chat e
risultati di prova. La pagina invita a usare solo dati inventati.

Aspetto della Palestra (Issue #892): `/docente/taccuini-prova` è un elenco piatto,
come le altre pagine delle aree. Ogni profilo studente di prova è una voce con avatar, nome,
badge «prova», una riga breve dai primi campi del taccuino e una riga di stato
(«2 profili · 1 chat aperta»); il pulsante **Nuovo profilo studente di prova** apre il modulo
in testa e gli archiviati stanno in una sezione sotto. Ogni voce apre la pagina dello
studente `/docente/taccuini-prova/{id}`, a sezioni con titolo e linea e senza riquadri:
**Avvia una chat** elenca tutti gli strumenti (quelli senza punteggi partono subito
con lo studente; un questionario con un profilo parte da quello, con più profili porta
all’elenco dei profili, senza profili apre il modulo di un nuovo profilo), poi **Chat
guidate di prova**, **Profili nei questionari** (azioni come link: Avvia chat guidata
· Modifica · Elimina), **Chi è** (riepilogo e Modifica), **Classi per la simulazione**
e in fondo **Archivia questo profilo studente di prova**. Uno studente archiviato mostra
Ripristina ed Elimina. Il celeste di ruolo resta solo sul badge e sull’avatar. I vecchi
link `/docente/taccuini-prova#practice-notebook-{id}` aprono la pagina dello studente.

I risultati di una chat guidata in prova si ritrovano nella scheda dello studente
simulato (Issue #244): dalla home dell’Area docenti, «Entra nella Palestra di prova»
o il collegamento «Chat e risultati dei profili studenti di prova» aprono
`/docente/taccuini-prova`; nella scheda, **Chat guidate di prova** elenca le chat
con quel taccuino, in corso e concluse (Issue #364): **Leggi la trascrizione** la
mostra in qualsiasi momento, anche dopo «Concludi», come bolle di chat in sola
lettura (studente simulato a destra, risposte rese come nelle chat), e per quelle
in corso **Riapri la conversazione** permette di proseguire. I punteggi inseriti in chat restano nei
**Profili nei questionari** con l’indicazione «da una chat in prova».

Dalla scheda della classe, **Partecipanti e risultati** contiene il riquadro
**Profili studenti di prova**. I docenti della classe possono aprire e leggere lì i
profili simulati attivi collegati. Nella Palestra la spunta **Classi per la
simulazione** è visibile su ogni taccuino attivo e si salva subito per i profili
già creati. Per un nuovo profilo si salva insieme al taccuino. Il conteggio
dei partecipanti riguarda gli iscritti.

Il Profilo del docente orientatore è un’autodescrizione del ruolo e della pratica abituale,
con sei campi **facoltativi** su una sola colonna, come il taccuino dello studente (la nota in testa alla pagina ricorda le scelte Predefinito, Studente, Docente, Prova e Nessuno), nell’ordine: discipline abituali, esperienza di
insegnamento sintetica, come insegno di solito, panoramica dei miei incarichi e
contesti, interessi per la mia crescita, altre informazioni sul mio ruolo.
I campi sono raccolti in tre gruppi sempre aperti:

- **Il mio ruolo**: discipline ed esperienza;
- **La mia pratica e i miei contesti**: pratica abituale e incarichi;
- **La mia crescita e altre informazioni**: interessi e note.

Tutti i campi restano visibili e facoltativi, senza un percorso obbligatorio.
Su schermi stretti i comandi e il messaggio di vuoto possono andare a capo.
Gli hint visibili associati ai campi distinguono pratica generale e **Contesto
classe**, interesse personale e obiettivo didattico per la classe, nota breve e
singolo episodio o lavoro. Gli hint restano visibili anche nei campi compilati e
sono associati alla rispettiva textarea. Il messaggio di vuoto usa frasi brevi
anche in tedesco e svedese, mantenendo i comandi nella disposizione attuale.
Le note non creano né gestiscono classi, non concedono
permessi istituzionali, non pubblicano cataloghi e non archiviano artefatti.
Per episodi e lavori restano disponibili Evento professionale, Linea del tempo e
Portfolio; evita dati identificativi dei partecipanti nelle note sul tuo ruolo.

Il default è il taccuino **docente** per OBIETTIVO_DOCENZA e quello **studente** per
gli altri strumenti. Nelle Opzioni della chat il docente può scegliere Predefinito,
Studente, Docente o Nessuno (Prova solo fuori da OBIETTIVO_DOCENZA). La scelta riguarda il contesto del taccuino, non
ogni dato dell’intera conversazione: la **Lettura** è regolata separatamente
(disabilitata per DOCENZA); **Nessuno non significa anonimato**.
Puoi procedere con il taccuino vuoto: nelle conversazioni didattiche possono
contribuire anche le classi selezionate, secondo il contesto scelto.
Scrivi in modo sintetico ed esplicita nel turno i dettagli rilevanti: restano
600 caratteri per campo e 1.200 complessivi nel blocco del taccuino, nell’ordine
attuale, quindi le note possono non entrare tutte per intero. Salvataggio esplicito,
revisioni, API e autorizzazioni restano invariati. Restano i chiarimenti e i quattro
rimandi contestuali; il raggruppamento riguarda solo il form e non cambia il prompt.

Sotto gli hint del Profilo del docente orientatore trovi rimandi volontari a Gruppi e classi,
Obiettivi personali, Linea del tempo e Portfolio. **Gruppi e classi** apre il popup
«Modifica classe o gruppo» senza uscire dal taccuino. Il selettore parte con
l’invito a scegliere esplicitamente tra gruppi gestiti o condivisi autorizzati;
non deduce una classe dalle note. Nome, scuola/ente, proprietario e iscritti sono
in sola lettura. Lo stesso editor della pagina Classi gestisce fascia e istituto
con PUT immediato dopo selezione; descrizione, metodologie e condivisione del
contesto richiedono **Salva**. **Annulla** scarta solo la bozza del contesto:
non annulla fascia o istituto già salvati. Cambio classe e chiusura (X, Esc,
sfondo, Annulla) chiedono «Continua a modificare» o «Scarta modifiche e prosegui»
quando il contesto è modificato. Ogni PUT in corso blocca cambio e uscita;
un errore conserva il testo e offre un nuovo tentativo. Le modifiche successive
all’invio sopravvivono al salvataggio e rimangono da salvare. Il popup distingue
caricamento, errori recuperabili, lista vuota e accesso negato. Il dialogo mantiene
il focus al proprio interno e lo restituisce alla chiusura.

La bozza privata del taccuino resta montata e conservata aprendo/chiudendo il
popup. Scegliere una classe non salva dati, non modifica sessione, taccuino,
notebook_context o contesto chat e non trasferisce testo in URL o prefill.
La pagina Classi resta raggiungibile dalla normale navigazione; creazione,
membri, inviti, assegnazioni e gestione restano lì. Nessun nuovo autosave,
endpoint, grant, campo o migrazione. I sei campi del taccuino, limiti 600/1.200,
ordine, consenso, default e protezioni rimangono invariati.

Gli altri tre rimandi continuano a navigare verso Obiettivi personali, Linea
del tempo e Portfolio senza parametri o prefill. Gli obiettivi personali
riguardano la tua crescita; il percorso per la classe è separato in alto.
Aprire questi rimandi non copia note né crea, salva, pubblica o condivide
contenuti. Con una bozza privata modificata, conferma lo scarto per uscire o
annulla per conservare testo, focus e selezione. Attendi il salvataggio in corso;
un errore conserva bozza e protezione. Ripristinare i valori salvati rimuove la
protezione; una nuova scheda conserva la bozza nel tab originale. Nessuna cache
persistente delle bozze del docente o dei dati del popup tra account.

La pagina **Gruppi e classi** (`GroupsPanel`, Issue #277, #278, #282) presenta una directory di classi pulita, compatta e moderna utilizzata sia nell'Area Docente (`/docente/classi`) sia nel pannello Amministrazione (`/admin?tab=groupsClasses`). Il comando di creazione («+ Nuovo gruppo o classe») precede l'elenco e consente una compilazione rapida a quattro campi con reindirizzamento immediato all'Hub della classe creata (`{basePath}/{id}`). Ciascuna scheda classe della directory espone il nome cliccabile con link all'Hub, il codice classe (`GR-XXXXXX`) con copia rapida negli appunti in un click e feedback visivo, il numero di iscritti, l'ente/istituto, il docente proprietario, il badge di stato («Attiva» / «Inattiva») e il badge «Condivisa» (visibile se la classe è condivisa con colleghi o se l'utente corrente non ne è il proprietario). Un pulsante d'azione primario evidente («Apri classe →», con styling istituzionale petrolio `indigo-*` del brand) e le scorciatoie dirette alle tab secondarie più usate (Partecipanti e risultati, Strumenti e counselor, Percorsi) offrono navigazione istantanea senza duplicare form o fisarmoniche pesanti nella directory. In Amministrazione (`AdminClassesPanel` e `GroupsPanel`), i link agli studenti puntano direttamente all'Hub amministrativo dedicato (`/admin/classi/{id}?tab=students`), garantendo coerenza di contesto senza rimbalzi verso l'area docente. Le impostazioni complete della classe, gli inviti studenti e la gestione delle condivisioni risiedono ordinatamente nella tab Panoramica dell'Hub di classe (`ClassOverviewTab`, Issue #276). Tutti i componenti di classe adottano rigorosamente i token della scala `indigo-*` (rimappata su petrolio `#155e63`), riservando `emerald` unicamente agli stati semantici di successo (Issue #282). Le tre sezioni del Profilo del docente orientatore restano sempre aperte. Nell’anagrafica della classe un salvataggio fallito mostra solo il messaggio localizzato, senza il dettaglio tecnico del server; i dettagli di un counselor restano leggibili anche quando le fonti personali (API personali e ChatGPT) non sono disponibili.

La creazione della classe (#1084) è più leggibile e diagnostica. Il form mostra un solo campo «Istituto»: il selettore degli istituti registrati con in fondo «Altro (non in elenco)», che apre il testo libero «Scuola/ente»; se non ci sono istituti registrati compare solo il testo libero e, quando l'elenco non si carica, spiega come aderire e rimanda alla pagina Istituti. In modifica una classe con solo testo libero apre il campo su «Altro» con il testo già compilato. Un errore del `POST /admin/groups` diventa un messaggio localizzato per 400, 403, 409, 422, 5xx e rete, annunciato con `role="alert"`, con il focus sul campo coinvolto e il form conservato. Se il docente ha già una classe con lo stesso nome compare un avviso non bloccante. «Nuovo» e «Crea» restano utilizzabili anche quando l'elenco classi non si carica. Dopo la creazione l'Hub mostra il banner «Classe creata» con codice, link d'invito e le azioni «Invita studenti» e «Invita docenti»; docenti e tutor si invitano anche dalla tab «Partecipanti e risultati», con invito co-docente via e-mail e inviti in sospeso. Il link d'invito ha stati di caricamento ed errore con riprova e, se `/share-link` non risponde, usa `origin + /gruppo?g=CODICE`; il corpo dell'invito e-mail non contiene mai un link vuoto. La fascia include «Primaria»: è la più protettiva e le letture o i referenti che non la dichiarano vengono filtrati.

La personalizzazione visiva delle classi (Issue #286) introduce copertine rettangolari in proporzione 16:9 (`viewBox="0 0 320 180"`) realizzate nello stesso stile visivo istituzionale ed elegante delle copertine dei counselor (gradienti teal/petrolio/indaco `#042f2e` / `#0f766e`, elementi vettoriali simbolici raffinati, accenti ambra e ciano, totale assenza di testo o volti umani). Le copertine arricchiscono sia le card del cruscotto operativo «Le mie classi» (`MyClassesSection` in `/docente`, con testata 16:9 e pulsante a matita in hover) sia la testata della pagina di classe del docente (`ClassSettingsPage`: fascia 16:9 a tutta larghezza sopra le schede, con sotto nome, scuola e iscritti e il link «Modifica copertina»; #953), l'elenco «Gruppi e classi che gestisco» (miniatura 16:9 al posto dell'icona generica) e l'area studente (fascia sottile con il nome sotto il selettore «Scegli la tua classe»; il payload di accesso `classes` ora include `image_url`, sola lettura). Il modale `ClassImageModal` offre tre modalità complete per la gestione dell'immagine:
- **Preset grafici**: 10 illustrazioni vettoriali tematiche SVG standalone in stile CounselorBot (`class-science`, `class-space`, `class-humanities`, `class-arts`, `class-tech`, `class-nature`, `class-math`, `class-music`, `class-sports`, `class-geography`). In assenza di immagine personalizzata (`image_url`), ogni classe adotta deterministicamente uno dei 10 preset tramite hash stabile del proprio ID o nome, garantendo sempre una testata coerente e professionale.
- **Carica dal computer**: upload drag-and-drop o tramite selezione file per immagini PNG, JPG, WebP o GIF (fino a 5 MB), con anteprima 16:9 istantanea, invio all'endpoint amministrativo `POST /api/admin/groups/{group_id}/image` e memorizzazione persistente su disco, servita con header cache tramite `GET /api/groups/{group_id}/image`.
- **Crea con IA**: guida operativa per generare copertine personalizzate su ChatGPT (DALL-E) o Google Gemini (Imagen), con prompt ottimizzato in inglese pre-compilato sulle linee guida del brand (formato 16:9, assenza di caratteri/testo, palette petrolio/teal e accenti caldi), pulsante di copia rapida negli appunti e collegamenti esterni diretti a ChatGPT e Gemini.
Il modale include inoltre la funzione «Ripristina predefinita» per azzerare `image_url` e ripristinare il preset automatico.

Un errore nel caricamento delle classi gestite, del Profilo del docente orientatore o delle
classi selezionabili nella chat viene segnalato con **Riprova**: non significa
che i dati siano vuoti o persi. Il messaggio di vuoto compare solo dopo una
lettura riuscita. Se una rilettura fallisce, i dati già visibili, le bozze e le
classi selezionate restano disponibili. Una rilettura riuscita non sostituisce
le modifiche non salvate del taccuino o del contesto classe.
Il taccuino e il selettore della chat offrono **Aggiorna** per una rilettura
esplicita. Finché la prima lettura non riesce, il taccuino non si può compilare
o salvare e non si possono creare nuovi gruppi. Un salvataggio fallito conserva
la bozza. Non ci sono salvataggi automatici né condivisioni aggiuntive.
Un errore recuperabile del selettore non blocca la chat e non azzera la scelta;
il server continua a verificare ruolo e accesso alle classi a ogni turno.
Gli errori di accesso mantengono il controllo dei permessi, senza mostrare
contenuti riservati o dettagli tecnici del server.

I ricercatori dispongono anche di contatti e somministrazioni tramite codici anonimi
secondo le autorizzazioni. L’amministrazione tecnica (`/admin`) configura counselor,
prompt, passi guidati, strumenti, lingue, cataloghi, modelli AI, trascrizione, basi
documentali, registri, costi e strumenti di audit. Il ruolo docente non concede
questi permessi. Le credenziali di sistema dei provider sono gestite centralmente in ai4educ
Console; CounselorBot mostra stato e controlli senza consentire di modificarle.

### Ricerca: Valutazioni (#1140, dicembre 2026)

Il menu ha una sezione **Ricerca**, visibile solo dove l’istanza la accende
(`RESEARCH_PAGES=true`, oggi l’istanza di test; spenta di default e in produzione) e solo a
docenti, ricercatori e amministratori. Studenti e ospiti non la vedono e le sue pagine
rispondono come inesistenti. Sul desktop compare accanto al selettore «Area»; sotto i
1024 px è un gruppo «Ricerca» del pannello «Menu».

La prima voce è **Valutazioni** (`/ricerca/valutazioni`): docenti e ricercatori danno il
loro giudizio su casi presi dalle chat simulate, per tarare i modelli di decisione (prima
prova: quali domande suggerite togliere dalla barra laterale e quale mettere in alto).
L’elenco mostra le prove con l’avanzamento personale («3 segnati su 10») e il pulsante
Apri o Riprendi, che riparte dal primo caso non segnato.

Si lavora un caso alla volta. A sinistra i dati del caso (strumento, turno e simili), il taccuino dello studente noto al counselor, il profilo dei punteggi con i fattori invertiti, il cassetto apribile con la conversazione precedente dall’inizio (cieca rispetto al modello e priva di turni futuri), il turno precedente completo del counselor (non più troncato) e lo scambio da valutare in evidenza; a destra le
voci da giudicare: con due azioni (es. «Togli» e «Metti in alto»: una voce non può averle
entrambe) ogni voce ha i suoi due pulsanti; con una sola azione la domanda (es. «Quale risposta
gestisce meglio la richiesta?») compare una volta come intestazione e le voci («Risposta A»,
«Equivalenti e adeguate»…) sono le scelte, a selezione singola o multipla secondo l’azione; oppure i voti sulla scala (con l’opzione **Non rispondo**, `0`,
se non si riesce a giudicare la singola domanda), una nota facoltativa, **Segnato · avanti** e
**Non rispondo sul caso · avanti** (`skipped: true`, per chiudere l’intero caso quando non si
riesce a rispondere, senza influenzare le metriche di accordo inter-valutatore e col giudice).
Ogni scelta si salva da sola; i pallini in alto mostrano i casi segnati, «non rispondo»,
iniziati o da fare e portano a un caso, le frecce ← → (anche da tastiera) scorrono i casi.
Pagina in italiano e in inglese; le altre lingue leggono l’inglese.

Ognuno vede solo le proprie risposte. Le prove sono file `valutazione.json` del diario
degli esperimenti, non dati della piattaforma; le risposte finiscono su GitHub solo in forma
anonima, con un identificativo del valutatore che non contiene nomi né email. Solo dopo che
il valutatore ha completato tutti i casi di un task si sblocca il riepilogo di calibrazione
anonimo (`GET /research/evaluations/{task_id}/calibration`): mostra il numero di valutatori
anonimi, l’accordo tra valutatori umani e l’accordo Umano ↔ Giudice con i casi di disaccordo
cliccabili (nessun dato personale esposto, e il confronto resta nascosto finché la prova non
è finita per preservare la cecità del giudizio).

### Ricerca: Classifica e Documentazione (#1141, dicembre 2026)

Stesso accesso delle Valutazioni: il menu **Ricerca** comprende ora **Ricerca** (`/ricerca`, dashboard operativa con stato del runner/coda in corso, giro corrente, miglior configurazione, stato delle modifiche rispetto alla baseline e avanzamento delle prove umane), **Classifica** (`/ricerca/classifica`), Nella home di Ricerca il selettore **Origine delle chat** passa da **Chat simulate** a
**Chat utenti anonimizzate**. Anche in **Valutazioni** le due origini occupano sezioni
distinte. Gli estratti degli utenti hanno solo testo anonimizzato e contesto selezionato,
con i giudizi umani di ascolto, fedeltà, riflessione, percorso, consigli e forma.
La **Classifica delle chat utenti** (`/ricerca/classifica/utenti`)
mostra una media per criterio su scala 0–100 e il numero di estratti valutati.
Entrano solo i giudizi completati, con pari peso per estratto e senza le astensioni.
L’archivio privato e gli aggregati sono disponibili nell’istanza dedicata alla ricerca.
Per preparazione, controllo delle informazioni identificative e pubblicazione degli estratti
si veda [Valutare le chat degli utenti](../docs/operations/research-user-chats.md).

**Modifiche** (`/ricerca/modifiche`), **Chat** (`/ricerca/chat`), **Valutazioni** (`/ricerca/valutazioni`), **Documentazione** (`/ricerca/documentazione`) e **Prova chat** (`/ricerca/prova`).

**Home «Oggi» e voce «Modelli» (#1220).** Il menu Ricerca segue ora l'ordine **Oggi ·
Modifiche · Modelli · Chat · Valutazioni · Documentazione**. La home `/ricerca` si chiama
**Oggi** e risponde a tre domande: che cosa gira adesso (le modifiche in misura con i blocchi
fatti sul totale e la stessa stima di fine di Modifiche; «Niente in misura adesso» se la coda
è vuota), che cosa aspetta una decisione (**Da decidere**: le modifiche misurate e non ancora
decise, con il verdetto e la marca «ricalcolato» accanto al verdetto originale) e che cosa è
già deciso (**Ultime decisioni**, con la produzione quando c'è). Seguono il modello di
riferimento del giro base più recente e le valutazioni aperte. Ogni modifica apre la sua scheda
in Modifiche (`/ricerca/modifiche?modifica=<id>`). La voce «Classifica» si chiama **Modelli**
in tutte le lingue; l'indirizzo `/ricerca/classifica` non cambia.

**Modifiche a schede per fase (#1222).** La pagina **Modifiche** raggruppa le modifiche per
fase, in quest'ordine: **in misura**, **da decidere**, **decise**, **in produzione**, **in coda**;
un gruppo vuoto non compare. In alto una sola riga con l'ora: dati delle…, prossimo
aggiornamento previsto, blocchi in coda e blocco in corso («dati delle 09:15, prossimo
aggiornamento verso le 09:24 · 0 blocchi in coda, uno ogni ~10 min»), e sotto la fine prevista
della coda se c'è. Una fila di pulsanti mostra un solo gruppo o **Tutte**.

**Scheda leggibile (#1228).** Ogni scheda dice: titolo e, a destra, fase e decisione
(«misurata · da decidere», «decisa · archiviata», «in produzione»; in misura il risultato
provvisorio con i blocchi fatti), mai un verdetto. Sotto, **un solo esito a parole**, ricavato
dagli esiti per modello e criterio e colorato con il semaforo comune: per esempio «Esito:
funziona su 2 modelli su 3, peggiora autonomia su qwen3.8 27B». Un modello «funziona» se un
effetto cercato migliora (senza effetti cercati, un criterio qualsiasi) e niente peggiora; i
modelli fermati o con pochi dati restano fuori dal conto e sono contati a parte. Finché la misura
non è finita l'esito è «provvisorio» e neutro. Poi la tabella: una riga per modello (il nome senza
«senza ragionamento» quando resta distinto), una colonna per criterio con il nome in parole
semplici (domande finali, domanda dopo sintesi o pausa, risposte rotte…) e il **confronto diretto
con le tre dimensioni** (ascolto · chiarezza · autonomia). In ogni cella «prima→dopo» senza
conteggi (69→72) e il segno dell'esito: ↓✓ o ↑✓ migliora, «=» non si distingue, ↓✗ o ↑✗
peggiora, con la cella verde o rossa del semaforo solo a verdetto dato; al passaggio del mouse
l'intervallo e il numero di casi. Sotto: il **punteggio del giudice** prima→dopo per modello
(76→78 · 76→73 · 79→75), la legenda dei segni, la **decisione** («da prendere», «dopo la
misura» o la decisione presa con il motivo) e **Confronta chat** con un link alle chat gemelle
per ogni modello. Il «Prossimo passo» compare solo con la riprova scritta nella decisione (o il
testo della scheda finché la modifica è in coda): a blocchi finiti il testo scritto prima non si
mostra più. Tre pulsanti aprono sotto la scheda **Dettagli per modello** (l'esito di ogni
modello, il verdetto della regola con «ricalcolato» e il verdetto originale, i criteri per esteso
con l'intervallo, l'avanzamento, la regola, il metro e i grafici), **Cosa è stato cambiato** e
**Un esempio dalle chat**. Nel metodo a tre esiti i criteri non mostrano più la soglia assoluta
della regola vecchia. Le schede degli esperimenti v4 e precedenti si leggono allo stesso modo;
senza esito per criterio vale la regola vecchia e la tabella mostra solo i numeri. Il link della
home (`?modifica=<id>`) apre i dettagli di quella scheda e ci porta lì. Base attuale resta sotto i
gruppi; storia dei giri e «Come si aggiunge una modifica» sono in fondo, chiuse. I file vecchi
senza fase si leggono con la fase ricavata da esito e verdetto.

**Classifica** (`/ricerca/classifica`) mostra come vanno i modelli provati nelle chat
simulate, per **giro**: un giro è una versione del codice e dei prompt provata da ogni
variante del modello (con o senza ragionamento, con o senza lettura del messaggio) sulle
stesse situazioni. La pagina apre sul giro più recente; un selettore passa al giro precedente
(segnalando con un avviso se un giro come v1 non è direttamente confrontabile) o a «Tutti i giri»,
escludendo le chat delle prove gemelle A/B (girate solo su singoli questionari per isolare una
modifica al prompt), la cui esclusione è spiegata nella pagina e nella sezione «Come si legge e limiti»
e che restano consultabili col filtro dedicato **Prove A/B**. I giri si riconoscono dal nome della
cartella (`…-x-v4-…`): un giro nuovo compare senza modifiche al codice, e titolo, data e
descrizione stanno in un file dati (`scripts/leaderboard_giri.json`; un giro non elencato si chiama
«Giro vN»). Le gemelle di un esperimento, anche quelle che portano il nome di un giro (nel v4:
niente rilancio, sintesi senza domanda, tappe a scelta…), escono dalla matrice del giro, che tiene
solo le varianti base (nel v4 una riga per modello); sotto la matrice una riga rimanda a
**Modifiche**, dove le prove si leggono. In alto: cosa cambia nel giro e quante chat sono fatte; la migliore variante per
punteggio assoluto (0-100) tra quelle affidabili, cioè con almeno 5 chat e al massimo il 20% di
risposte rotte, con rilevazione di parità statistiche sugli intervalli di confidenza (`tiedLeaders`),
avviso di classifica provvisoria sotto le 5 chat ed elenco delle varianti scartate dal gate;
una tabella modello × impostazione (adattata a schede su schermi stretti) con il punteggio e
l’avanzamento di ogni variante; il pannello delta tra giri (`v2 − v1` sulle chat comuni con IC);
il riquadro qualità v3 a 6 aree. Durante la taratura presenta, per i filtri corrispondenti,
la lettura provvisoria di Codex con fonte, scenario, risposte lette e conteggi per area.
La griglia tarata usa i punteggi ufficiali del giudice; le risposte rotte divise per gravità (grave, media, lieve) e per singola causa,
con collegamenti cliccabili che aprono direttamente `/ricerca/chat` filtrato su quel difetto e
variante; un grafico qualità contro velocità. Il resto (forza nei confronti a coppie, mappa per
strumento, griglia, costi, tabella con tutti i numeri) è nella sezione chiusa «Dettagli».
Restano i filtri Tutti / Locali / API e per strumento. La nota «Come si legge e limiti» spiega
i numeri e mostra da quale file e con quale script sono calcolati. Se la classifica non è ancora
stata generata, la pagina lo dice.

**Pagina Modelli snella (#1225).** La pagina (titolo **Modelli**, indirizzo sempre
`/ricerca/classifica`) mette in alto, sotto i selettori di giro, canale e strumento e la testa del
giro, tre risposte in ordine: **1. Quale modello usare** (la frase sul modello di riferimento, con
la stessa regola della home: parità statistica o classifica provvisoria quando serve); **2. Quanto è
buono** (la matrice modello × impostazione del giro, solo varianti base, con sotto la riga «Le prove
delle modifiche si leggono in Modifiche»), seguita dal grafico qualità contro velocità (punteggio
assoluto con il suo intervallo al 95% per ogni variante); **3. Si distinguono davvero?** (sì, no o in parte, in
parole, dagli intervalli al 95% del punteggio assoluto già calcolati, sulle stesse varianti della
risposta 1; se gli intervalli mancano, per esempio in un file dati vecchio, la frase non compare).
Tutto il resto è in due sezioni chiuse: **Dettagli** (per strumento, aree v3, dimensioni e
griglia, forza nei confronti a coppie, gravità delle risposte rotte, velocità contro forza, costi, tutti i
numeri e il metodo «Come si legge e limiti») e, in fondo, **Giri precedenti e modelli scartati**
(confronto con il giro precedente, varianti fermate dallo scarto precoce e il rimando alle prove
gemelle A/B, che si aprono da lì). Nessun dato è stato tolto: i riquadri sono solo riordinati.

**Modifiche** (`/ricerca/modifiche`) affianca alle schede per coppia di test gemelle il grafico a
gradini della storia dei giri: un gradino per ogni giro rilevato dalle cartelle (`…-x-vN`, non solo
v1 e v2), misurato sulle sole chat comuni con il giro precedente (punteggio assoluto `0–100` e
`rotte_grave`); un giro senza chat comuni col precedente resta visibile con zero chat e valori
vuoti. Sotto ogni gradino compaiono le modifiche provate in quel giro, ciascuna con verdetto
(funziona, funziona in parte, non funziona, in misura) colorato col semaforo condiviso ed esito
(promossa, archiviata, in prova). Inoltre i link «Confronta le chat gemelle →» aprono le due
trascrizioni affiancate in `/ricerca/chat`.
I verdetti usano il margine statistico (Wilson al 95%) e il controllo sulle rotture gravi per
`bloccanti_non_peggio`, e lo stato **funziona in parte** (`parziale`) quando almeno una coppia
prevista si ferma prima di completare i dati mentre le altre superano i criteri. I criteri
`quota_max` del giro v4 (es. chiusura con domanda) sono mostrati con la verifica del simulatore
e la soglia; la chiusura con domanda conta solo i turni non d'apertura delle tappe di esplorazione
(`step_kind`), dove agisce `no_follow_up`. Un tipo di criterio senza etichetta non deve più far
cadere l'intera pagina.
Il verdetto di una modifica compare solo quando tutti i suoi blocchi in coda sono finiti
(#1207): prima la pagina mostra **Risultato provvisorio (N blocchi su M)** in colore neutro, con il
valore di passaggio scritto sotto, e i criteri delle coppie restano senza il rosso di bocciatura.
Accanto al verdetto c'è la **fase** calcolata (in coda, in misura, da decidere, decisa, in
produzione), al posto dello stato scritto a mano: «da decidere» quando i blocchi sono finiti e
manca la decisione; per una modifica decisa la pagina mostra la decisione (promossa, archiviata,
da ripetere) e il suo motivo. Le modifiche da ripetere restano fuori dalla base attuale.
**Criteri a tre esiti** (#1216): ogni criterio dice se il «dopo» **migliora**, **peggiora** o
**non si distingue** dal «prima», guardando l'intervallo e non il solo valore, con una frase
semplice («cala di 30 punti, fra 18 e 41»), e se è l'effetto cercato o un criterio che non deve
peggiorare. Il verdetto **da ripetere** (giallo, non rosso) vuol dire che niente peggiora ma
l'effetto non si vede ancora: servono più chat. La pagina dice su quante coppie si regge il
verdetto; le modifiche registrate prima di queste regole portano l'etichetta «ricalcolato» e,
sempre visibile, il verdetto originale.

**Chat** (`/ricerca/chat`) è il lettore interattivo delle chat simulate (`GET /research/chats` e
`GET /research/chats/detail`): permette di filtrare per modello, giro, strumento, gravità o singola
causa di difetto, il filtro **Giro** elenca i giri presenti nell'indice (v4 compreso, senza voci
cablate), salta direttamente al turno rotto, ispeziona il profilo sintetico con i fattori
invertiti e apre il confronto affiancato tra chat gemelle tramite parametro `compare`.

**Documentazione** (`/ricerca/documentazione`) raccoglie i resoconti dei test: indice a
sinistra (Diario esperimenti, Resoconti, Griglia di valutazione, Decisioni per modello,
Chat simulate; le cartelle per modello si aprono a richiesta), documento a destra con
tabelle e blocchi apribili. I link tra documenti aprono il documento nella stessa pagina e
l’indirizzo cambia, così un documento si può condividere e il tasto indietro funziona. Si
vedono solo i file Markdown e JSON della cartella dei test dell’istanza: niente al di fuori.
Pagine in italiano e in inglese.

**Prova chat** (`/ricerca/prova`, #1232) apre la chat dell'app dall'istanza di test, dove
`RESEARCH_ONLY` rimanda ogni altra pagina alla ricerca. In cima un avviso ricorda che è
un'istanza di test con dati di prova. Si sceglie lo strumento (tutti quelli attivi tranne RIASEC,
che si compila solo nel questionario) e il counselor; il counselor diventa la preferenza
dell'account e si entra nel flusso normale della chat come uno studente: inserimento dei
punteggi a mano o da PDF, impostazioni, chat guidata o libera, con le stesse API e gli stessi
interruttori della produzione. Finché si resta in questo giro restano aperte solo la chat (`/`),
la scelta del counselor (`/counselor`) e la preparazione del taccuino (`/inizia`); ogni altra
uscita della chat (area studente, area docente, filo) riporta a Prova chat, e aprire un'altra
pagina della ricerca chiude il giro. In produzione la voce non esiste.

La **configurazione di prova** (#1234) fa provare le stesse combinazioni degli esperimenti.
**Modello**: «quello del counselor» oppure una delle combinazioni provate nei blocchi di
simulazione (provider, modello, ragionamento acceso o spento), le più recenti prima.
**Istruzioni di prova**: le chiavi delle istruzioni sperimentali (per esempio `distress_first`,
`hold_no_question`, `stage_choice`), ognuna con il titolo e l'esito degli esperimenti che la
usano; sostituiscono quelle accese nel database e `stage_choice` accende anche il selettore
delle tappe. **Da un esperimento** precompila modello e lato: «prima» con la chiave spenta,
«dopo» con la chiave accesa; per un esperimento senza chiave (prompt riscritti, già nel database)
la pagina avverte che non si riproduce come interruttore. La scelta vale solo per la sessione del
browser e non scrive nulla nel database: il server la accetta solo sull'istanza di test, per
docenti, ricercatori e admin, e solo se il modello è tra quelli provati; altrimenti la chat resta
quella del counselor. A chat aperta una barra sottile in cima riporta counselor, modello e
istruzioni accese, con **Cambia** per tornare a Prova chat con le scelte precompilate.

**Aggiornamento automatico** (#1193). Le pagine **Classifica**, **Modifiche** e **Chat**
rileggono i dati da sole ogni 60 secondi mentre la scheda è visibile, e subito quando ci si
torna sopra: filtri, posizione di scorrimento e pannelli aperti restano, l’aggiornamento avviene
senza spinner a pagina intera e un errore di rete in sottofondo tiene i dati già mostrati. In alto
una riga discreta riporta «aggiornato alle HH:MM»; in **Modifiche** la riga è una sola, con l’ora
dei dati, la coda e, se l’API lo fornisce, il blocco in corso.

**Fine prevista** (#1212). La home di Ricerca e la pagina **Modifiche** mostrano la stessa frase,
per esempio «Fine prevista fra le 13:30 e le 14:30 · dati delle 12:56, prossimo aggiornamento
verso le 13:10»: un intervallo calcolato sui tempi reali degli ultimi blocchi, con l’ora dei dati
mostrati e quella attesa del prossimo aggiornamento. Una modifica ancora in misura indica la fine
dei suoi blocchi al posto del testo scritto a mano nella scheda. Se i blocchi misurati sono troppo
pochi o la coda è vuota, la frase non compare.

## Esportazioni e limiti

Sono disponibili report di sessione e Libretti in PDF, risultati salvati e sintesi
incrociate quando ci sono i dati richiesti. L’analisi combinata richiede QSA o QSAr,
ZTPI e Savickas. Le proposte AI aiutano a riflettere, non sono diagnosi o decisioni
vincolanti. Le funzioni disabilitate o non autorizzate non vanno presentate come
accessibili a ogni account. L’assistente deve indicare la pagina e il prossimo
passo utile, senza inventare pulsanti o promettere azioni eseguite automaticamente.
Gli aggiornamenti tecnici delle dipendenze del server non cambiano funzioni, dati salvati o esportazioni descritti in questa guida. Lo stesso vale per gli aggiornamenti di sicurezza del frontend (Next.js 16.4.3, Zod 4.6.7 e correzioni di dipendenze transitive): nessuna pagina o funzione cambia. Per la compilazione containerizzata di produzione del frontend in Docker, il comando di build adotta esplicitamente Webpack (`next build --webpack`) e disabilita la telemetria Next.js (`NEXT_TELEMETRY_DISABLED=1`) per prevenire timeout e deadlock IPC sotto emulazione o vincoli di memoria.

Per l'istanza di prova è disponibile una modalità hot reload: `scripts/dev-test-instance.sh` avvia il frontend con `next dev` e il backend con `uvicorn --reload`, montando il codice nel container. Le modifiche a pagine, componenti e codice Python si vedono senza ricostruire l'immagine; restano le stesse porte e lo stesso URL pubblico. Non è una modalità di produzione: espone informazioni di debug e va usata solo senza dati reali. Dettagli e comandi in `docs/operations/test-instance-hot-reload.md`.

La piattaforma ha una sola versione, scritta nel file `VERSION` alla radice del repository e propagata a tutto ciò che la porta: `frontend/package.json` e `frontend/package-lock.json`, `backend/version.py` (esposto da `GET /version` e nei metadati OpenAPI) e, per l'app desktop docente, `desktop/teacher/package.json` e `desktop/teacher/package-lock.json`, `desktop/teacher/src-tauri/tauri.conf.json`, la versione del pacchetto in `desktop/teacher/src-tauri/Cargo.toml` e la voce del crate `counselorbot-teacher` in `Cargo.lock`. `scripts/sync-version.py` aggiorna solo righe di versione, mai le versioni delle dipendenze, e `make version-check` più il workflow `version.yml` includono anche i metadati desktop nell'allineamento: l'installer e i manifest updater riportano la stessa versione. Non cambia funzioni, dati salvati o permessi. Procedura di rilascio in `docs/operations/release.md`.

I bundle desktop correnti, inclusa `v0.1.1`, usano un database SQLite su file (ADR-0003, layout 1). Il successivo ADR-0004 decide PostgreSQL 15 unico come architettura target, con SQLite limitato all'import legacy, ma tale migrazione non è ancora consegnata. Su SQLite il backend attiva il giornale WAL, l'attesa fino a 5 secondi quando il file è occupato, le chiavi esterne (stesse cancellazioni a cascata di Postgres) e `synchronous=NORMAL`; le richieste che scrivono (`POST`, `PUT`, `PATCH`, `DELETE`) e i lavori in background prendono subito il lock di scrittura (`BEGIN IMMEDIATE`), le letture no. Con una versione di SQLite precedente alla 3.35 il backend non parte (codice di uscita 3). Le colonne che l'avvio aggiunge ai database già esistenti vengono create solo se mancano, con la stessa procedura condivisa su SQLite e Postgres: il backend parte su un file SQLite nuovo e riparte sullo stesso file senza errori. Tutte le date e gli orari memorizzati, comprese le sessioni dell'accesso locale, vengono gestiti con fuso orario UTC (`UTCDateTime`), garantendo calcoli e confronti temporali corretti sia su SQLite sia su Postgres senza modificare lo schema Postgres di produzione. Server e installazione portable restano su Postgres senza cambiamenti di funzioni, dati o permessi.

Dal 30/10/2026 (#679) il backend non supporta più SQLite come database dell'applicazione: sono stati rimossi la configurazione del motore SQLite (WAL, `BEGIN IMMEDIATE`, controllo di versione), i lock in processo, la ricostruzione delle tabelle SQLite all'avvio, il converter SQLite→PostgreSQL e lo script `migrate_data.py`. Server, portable e nuove app desktop (layout 2) usano solo PostgreSQL: nessuna funzione, dato o permesso cambia. Resta il solo backup pre-aggiornamento dei vecchi profili desktop SQLite (`backend/sqlite_backup.py`), ancora richiesto dal guscio desktop. Nessuna modifica ai controlli della Guida interfaccia.

Le build desktop in preparazione per `2.0.0` includono PostgreSQL 15.12
incorporato (distribuzione 15.12.1), senza richiedere un server installato a
parte. Le nuove cartelle dati hanno layout 2 e health con contratto 2; i vecchi
profili SQLite sono bloccati finché non sarà integrato l’upgrade assistito,
per conservare i dati esistenti. Il converter legacy è verificato separatamente
su import e ripresa, confrontando i conteggi delle sole tabelle migrate senza
confondere seed e receipt tecnici; non costituisce ancora un upgrade guidato.
macOS richiede la versione 15 o successiva.
La finestra usa il portachiavi del sistema; i soli test headless usano profili
isolati e credenziali sintetiche. Le build riutilizzano il backend e il frontend
dell’applicazione web e verificano anche schema, seed, riavvio e arresto del
cluster PostgreSQL. L’app desktop ha accesso locale indipendente dalla Console portable: il
docente condivide il link temporaneo Cloudflare Quick Tunnel e approva gli
studenti dalla propria applicazione, senza bisogno di un dominio. Nessuna modifica a pagine,
permessi o dati del server è applicata automaticamente dalla build desktop.
La guida interfaccia nelle sei lingue è stata rivista senza cambiamenti di
navigazione; procedure e limiti: `docs/operations/desktop-ci-recovery.md`.


Chat, Assistente e lettura vocale rilasciano esplicitamente la transazione della richiesta prima di iniziare lo stream; i log finali e i salvataggi usano transazioni brevi. Anche le verifiche del budget e delle credenziali ChatGPT chiudono la propria sessione prima della risposta del provider. Guida interfaccia e screenshot nelle sei lingue rivisti, senza nuovi controlli o testi utente.

L'inizializzazione degli obiettivi, le impostazioni API personali, i collegamenti ChatGPT e i segnalibri di lettura del forum gestiscono inserimenti ripetuti senza duplicati; le prenotazioni incontro cancellate non impediscono una nuova prenotazione, solo quelle attive restano univoche. Contratto tecnico e limiti: `docs/operations/runtime-sql-compatibility.md`. Nessuna modifica ai controlli della Guida interfaccia.

Per le app desktop è integrato il modulo di backup SQLite pre-aggiornamento: il guscio desktop esegue automaticamente un backup coerente e verificato del database SQLite (invocando la rotta protetta `POST /internal/backup` se il backend è avviato, oppure il sidecar con `--backup` se è fermo) prima di scaricare o applicare qualsiasi aggiornamento software. Se il backup non va a buon fine, l'aggiornamento viene abortito tassativamente per prevenire corruzioni o perdite di dati. I backup mantengono le ultime 7 copie con rotazione protetta nella cartella `backups` dei dati (`DATA_DIR` o `COUNSELORBOT_BACKUP_DIR`). Nel pannello di controllo dell'app docente è disponibile la sezione «Aggiornamenti software» con selezione del canale (stabile o beta), verifica disponibilità e applicazione con feedback immediato del backup di sicurezza. Procedura tecnica e rollback: `docs/operations/desktop-teacher-shell.md` e `docs/operations/sqlite-backups.md`. Guida interfaccia e screenshot nelle sei lingue rivisti, senza variazioni.

Le operazioni concorrenti sulla stessa risorsa (per esempio salvataggi della timeline, obiettivi e impostazioni AI personali o del recupero documenti) usano lock di transazione PostgreSQL (advisory lock), liberati alla conclusione della transazione. Il contratto tecnico e i controlli sono descritti in `docs/operations/transaction-locks.md`.

Per le future app desktop il frontend stabilisce l'origine di ogni richiesta verso il server: «tunnel» se arriva da Internet attraverso Cloudflare (studenti), «locale» se arriva dal PC del docente. Il server la accetta solo se è firmata con il segreto che l'app genera a ogni avvio; senza firma valida la tratta sempre come «tunnel», cioè con le restrizioni più severe. Intestazioni di origine inviate da un browser vengono scartate. Nelle installazioni server attuali (Docker) il segreto non esiste: nessuna funzione, dato o permesso cambia. Contratto in `docs/architecture/adr/0002-desktop-phase-1-contracts.md` §2.7.

**Accesso locale dell'app desktop (PR #591).** Con `COUNSELORBOT_AUTH_PROVIDER=local` il guscio chiede al backend locale un link monouso e apre `/accesso-locale`: il token viaggia nel frammento e non arriva al server, il riscatto imposta il cookie `cb_session` (30 giorni, solo dal PC) e porta a `/docente`. Messaggi localizzati per token assente, scaduto o già usato ed errore in italiano, inglese, spagnolo, francese, tedesco e svedese; `/accesso-locale` e `/logout` sono esclusi dai cancelli di configurazione e orientamento. In assenza della variabile o con un valore diverso resta l'accesso ai4auth di sempre: web e produzione non cambiano. La Guida interfaccia (`/guide`) e gli screenshot restano invariati perché le due pagine esistono solo nell'app desktop.

### Sezioni della configurazione

**Istruzioni di prova.** Un'istruzione nuova per il counselor si prova da sola
prima di entrare nei prompt: ha una chiave (per ora `distress_first`, «prima il
disagio») e si accende con la configurazione `experimental_directives`. Spenta,
non cambia nulla; viene accesa solo nell'istanza di test, per misurarne l'effetto
nella pagina Ricerca → Modifiche.

In **Amministrazione → Configurazione & Prompt** la sezione si sceglie dal
filtro **Sezione**, non da una fila di pulsanti. Il filtro raggruppa
**Impostazioni** (Generale, Mappa dei prompt, Direttive Globali) e ha un campo di
ricerca. Si usa con mouse o tastiera (frecce, Invio, Esc). La sezione scelta resta
nell’indirizzo (`/admin?section=directives`): ricaricando la pagina o condividendo
il link si riapre la stessa sezione; un valore non riconosciuto apre Generale.
La vecchia sezione **Strumenti — vista classica** è stata tolta: i testi e le
impostazioni di ogni strumento si modificano nella **Mappa dei prompt**, e i vecchi
link a uno strumento (`/admin?section=qsa`) aprono Generale.

Nella sezione Generale, le sezioni operative principali presentano in primo piano
**Funzioni**, l'**AI dello studente** (che riunisce in quest'ordine **API personali**,
**Collegamento ChatGPT** e **Protezione dei dati per i modelli esterni**), il
**Recupero documenti** e le **API Keys** con le connessioni locali della piattaforma.
La configurazione dell'IA di sistema ha minor risalto ed è collocata dopo le sezioni
principali come blocco compatto e collassabile denominato **«Riserva di sistema (quando
l'utente non ha ChatGPT o una chiave personale)»**, con un promemoria visibile che
esplicita la gerarchia di scelta del modello a tre livelli: 1) abbonamento ChatGPT
dell'utente (se collegato), 2) connessione API personale o condivisa, 3) riserva di sistema
per chi non possiede 1 o 2.

Le **connessioni ai modelli locali** hanno due indirizzi: **Ollama** e **Server
locale / compatibile OpenAI** (il provider `llamacpp`, che serve llama.cpp,
llama-swap, LM Studio, vLLM, LiteLLM o un server di scuola su `/v1`). Il pulsante
**Rileva server locali** prova con un timeout breve Ollama (`127.0.0.1:11434`),
LM Studio (`127.0.0.1:1234/v1`) e l'indirizzo scritto nel campo del server
compatibile, anche se non ancora salvato. Per ciascuno mostra se risponde, se
chiede una chiave o se è irraggiungibile, l'elenco dei modelli di chat caricati e il
pulsante **Usa questo indirizzo**, che salva l'indirizzo trovato (non quando è
fissato da una variabile d'ambiente). Se il backend gira in Docker, `127.0.0.1` è il
container: il rilevamento prova prima `host.docker.internal`, cioè il computer che
lo ospita, e propone quell'indirizzo. Il server compatibile può avere una **chiave
facoltativa**, necessaria per vLLM o LiteLLM protetti: è un segreto come le altre
chiavi, si imposta come `LLAMACPP_API_KEY` in ai4educ Console (pagina Segreti) e il
pannello ne mostra solo la presenza. La chiave va solo all'indirizzo salvato, mai a
un indirizzo appena scritto o a Ollama e LM Studio. Senza chiave tutto funziona come
prima. Gli indirizzi di Ollama, del server compatibile e di OmniRoute li cambiano
solo gli amministratori, non i ricercatori.

Se provider e modello non sono impostati, il pannello dichiara espressamente lo stato reale
(«Nessuna riserva di sistema configurata: gli utenti senza ChatGPT o chiave personale non
possono chattare»). Il pulsante **«Prova»** (protetto da `browser_mutation` come le altre
mutazioni amministrative) interroga con una richiesta minima il modello primario salvato
e ciascun ripiego in ordine, mostrando latenza in millisecondi, modello effettivo ed
eventuale codice d'errore leggibile (`auth`, `model_not_found`, `quota`, `network`,
`timeout`, `rate_limit`, `invalid_request`, `not_configured`) senza esporre credenziali
o chiavi segrete. La configurazione grezza dei target di ripiego in formato JSON
(`ai_fallback_targets`), il timeout per tentativo (`ai_timeout_seconds`) e la gestione
del contesto risiedono in un dettaglio avanzato espandibile separato.

La scelta del provider e del modello ha ora un corredo di aiuti. Accanto alla tendina
dei modelli serviti dal provider (elenco live, con ricarica manuale) c'è un **campo di
ricerca** che filtra per ID o per nome, utile dove l'elenco è lunghissimo (OpenRouter
espone centinaia di voci): il contatore mostra «N di M modelli», una ✕ cancella la
ricerca e, se il filtro non trova nulla, compare «nessun modello corrispondente». Sotto
la tendina il pannello **Modelli consigliati per CounselorBot** propone, per il provider
corrente, candidati presenti nel catalogo live (`RECOMMENDED_MODELS`) con etichetta di categoria
(consigliato, alta qualità, veloce, gratuito, reasoning), un consiglio di confronto tradotto nelle sei lingue e la
selezione con un click; i candidati assenti dal catalogo non sono proposti. Il selettore ha due modalità: **Scegli dall'elenco** (tendina)
e **Inserisci ID manuale**, per usare un modello che il provider non espone nell'elenco
(l'ID deve essere non vuoto e senza spazi; Invio o Salva lo applicano). Sul modello
attivo compaiono gli avvisi contestuali: se supporta il reasoning, CounselorBot alloca
da sé il budget di pensiero preservando il margine per la risposta; se è in fascia
gratuita, resta soggetto ai limiti del provider. Un richiamo finale ricorda **dove si
regolano le grandezze delle risposte** — breve (1000 token), media (2000 token), lunga
(4000 token) — cioè dal selettore «Lunghezza» nelle impostazioni della conversazione
(prima di iniziare) o dai tre puntini del menu della chat; i passaggi di profilo usano
sempre il profilo esteso.

La stessa ricerca è disponibile nella scheda **Preset**, sia durante la creazione
sia durante la modifica. Filtrare o cancellare la ricerca non cambia il modello
selezionato e non salva nulla: anche un ID salvato assente dal catalogo resta
selezionato. Al cambio di provider il modello e il filtro del preset si azzerano;
le risposte di elenchi precedenti vengono ignorate. Restano disponibili ricarica e
inserimento manuale, anche quando il catalogo non risponde.

L'editor dei preset spiega anche i **budget token**: come punto di partenza 2000
per dialogo, 4000 per sintesi o tabelle, oppure vuoto per i valori automatici.
Un tetto inferiore a 2000 mostra un consiglio contestuale; valori negativi, zero
o frazionari non si salvano. Il budget di ragionamento è distinto e lasciare il
campo vuoto mantiene il valore della famiglia. Per OpenRouter l’editor legge dal
catalogo gli **effort** dichiarati (`minimal`/`low`/`medium`/`high`/`xhigh`/`max`)
e il default del modello: il valore scelto viaggia come `reasoning.effort`, mentre
il budget numerico resta una riserva locale e non viene presentato come limite
effettivo. Se il catalogo non risponde, restano i valori generici e l’ID manuale.
La precedenza è studente → fonte personale → preset → default del catalogo.
Il backend aggiunge il margine
per la risposta visibile; costi, tempi e limiti di output/contesto del provider
restano da considerare. Il limite del preset è usato dal benchmark e dalle chiamate
che lo adottano: **nelle chat guidate decide Lunghezza**, mentre il preset del
counselor determina modello, disattivazione del pensiero e budget di ragionamento.
Nessun preset salvato viene corretto o aumentato automaticamente da questi aiuti.

Per i **reasoner adattivi OpenRouter**, la riserva locale cresce anche con l’effort
e con lo spazio richiesto dalla risposta. Il totale contiene risposta e ragionamento
una sola volta. Gemini 4 Argon usa almeno 32768 token totali: questo spazio non
obbliga a scrivere una risposta più lunga e non viene fatturato se non è usato.
Il campo numerico non limita il pensiero quando il provider riceve un effort.
Nell’anteprima della richiesta il blocco **Budget di output** mostra risposta
richiesta, riserva locale e tetto totale, con i limiti del catalogo e gli avvisi.
Se il piano supera l’output dell’endpoint o il contesto disponibile, la chiamata
si ferma senza tagliare istruzioni, punteggi o artefatti essenziali; serve un modello
compatibile oppure un effort minore. La lettura del profilo conserva almeno 4000
token di risposta. I log distinguono risposta completa, limite raggiunto, output
vuoto, solo ragionamento e ragionamento che esaurisce il totale, conservando anche
i tentativi prima di un ripiego. Anche il benchmark dei preset registra il piano
effettivo e i contatori di output di ogni prova. La diagnostica riparte per ogni
tentativo, così i valori di un modello precedente non passano al successivo.
Uno stream parziale mantiene il testo già mostrato
e non passa a un altro modello dopo l’inizio della risposta visibile.

Il **budget mensile** e i **ripieghi** convivono: quando la spesa registrata
raggiunge il limite, i modelli a pagamento si fermano e l’invio passa al primo
ripiego configurato disponibile fra i provider locali o gratuiti (per esempio
llama.cpp locale, oppure un modello gratuito di un provider con chiave). Il
ripiego **non è più fissato a Ollama**: su un’installazione senza Ollama, se
nessun ripiego è configurato e utilizzabile, la chat si ferma con un messaggio
chiaro e tradotto nelle sei lingue, invece di tentare un servizio assente.
Nella pagina **Costi** la riga «Fallback attivo» mostra il ripiego configurato
(o un trattino se non ce n’è nessuno).

Le **traduzioni del catalogo** — strategie e letture certificate, item e fattori
degli strumenti, descrizioni dei counselor — usano lo stesso provider AI attivo:
non serve più un modello locale dedicato. Il pulsante **Traduci** del catalogo
certificato e gli script di traduzione seguono provider e modello attivi; un
preset `translation_provider`/`translation_model` (anche da variabili
d’ambiente) può scegliere un provider o un modello diversi per le sole
traduzioni. Se non c’è un provider configurato o manca la chiave di sistema, la
traduzione si ferma con un messaggio esplicito invece di un errore di trasporto.
I testi tradotti sono contenuti editoriali e seguono la protezione dei dati per i
modelli esterni. Gli stessi provider valgono per gli script di traduzione del
catalogo e degli strumenti (`scripts/translate_*.py`). La disattivazione delle
traduzioni dei counselor
(`COUNSELOR_TRANSLATE_DISABLED`) resta invariata.

### Mappa dei prompt delle chat guidate

**Amministrazione → Configurazione & Prompt → Mappa dei prompt**
(`/admin?section=prompt-map&instrument=QSA`) mostra tutti i testi che una chat
guidata usa, dal comune al particolare, e permette di modificarli sul posto.
Si sceglie lo strumento (tutti quelli con step guidati, Idea compresa); la pagina
ha quattro livelli, ciascuno apribile e richiudibile dalla propria intestazione,
senza un menu laterale. Comune e Gruppi partono chiusi; Strumento e Step sono
aperti, con il primo step espanso. La scelta delle sezioni aperte viene conservata
nel browser per la mappa; «vai» apre anche la sezione di destinazione.
Su schermo stretto la riga «dal livello …» delle voci ereditate va a capo dentro la card, senza allargare la pagina. Il registro degli strumenti supporta strumenti e percorsi dinamici configurati
nel database con metadati estesi (`is_active`, `tool_category`, `description_i18n`,
`target_audience`, `icon`, `color_theme`, `interview_mode`): la mappa include
automaticamente tutti gli strumenti registrati con risoluzione convenzionale
dei testi, mentre il catalogo studenti filtra solo gli strumenti attivi mantenendo
le bozze visibili agli amministratori.
La testata della Mappa dei prompt e l'editor degli strumenti includono il pulsante
**Nuova Chat Guidata** / **Nuovo Strumento** (con icona più), che apre una procedura guidata
accessibile in 3 passaggi:
1. **Dati base**: codice identificativo univoco (slug maiuscolo, es. `ORIENTA_TEST`),
   titolo e descrizione multilingua nelle 6 lingue, categoria (`guided` per chat
   conversazionali o `assessment` per questionari psicometrici), destinatari
   (`student`, `teacher`, `both`), icona, colore tema, modalità di avanzamento
   (`interactive` o `direct`) e opzione di salvataggio iniziale come bozza (`is_active=false`).
2. **Template passaggi**: scelta della struttura iniziale degli step tra percorso
   riflessivo standard a 3 passi (Introduzione → Esplorazione → Sintesi), colloquio
   tematico a passo singolo o strumento vuoto, con anteprima in tempo reale degli step generati.
3. **Counselor e rilascio**: selezione dei counselor abilitati a condurre il percorso,
   riepilogo della configurazione e invio coordinato che crea lo strumento (`POST /admin/instruments`),
   gli step iniziali (`POST /admin/guided-steps`) e associa i counselor abilitati
   (`PUT /admin/counselors/{id}`). Al termine, la mappa seleziona automaticamente il nuovo percorso.

Ogni step della mappa (anche Domande e Conclusione) ha il riquadro **Skill in
questo step**: le skill che la chat aggancia a quello step, con la stessa regola
del motore: l'aggancio di uno step prevale su quello valido per tutti gli step, anche quando è spento, e così toglie la skill da quello step soltanto. Per ciascuna si legge quando entra in parole («quando chiede un
consiglio», «a ogni turno»…), come viene scelta (una per turno in base
all'intento, sempre, se pertinente), dove va nel prompt (in coda, fra le
conoscenze, sezione dopo il ruolo), se l'aggancio vale per tutti gli step o solo
per questo, e il link **Modifica** che apre la skill nella scheda Skill. Le skill
che oggi non entrano restano visibili con il motivo: aggancio o skill spenti,
bozza, condizione su strumento/step/tipo di step, componente del prompt spenta,
materiale nelle Conoscenze con la componente spenta. Se il motore delle skill è
spento per lo strumento, un avviso dice che nessuna skill entra.

### Skill della chat: creazione guidata e prova

**Amministrazione → Immagini del tavolo** (`/admin?tab=tavoloImages`) carica in blocco
le immagini del Tavolo con il loro CSV di nome e utilizzo, e permette di correggere nome e
utilizzo o eliminare ogni immagine. L'elenco arriva da `GET /admin/tavolo-images` come
`{ images: [...] }`; una risposta di forma diversa mostra un elenco vuoto senza bloccare il
resto dell'Amministrazione.

**Amministrazione → Skill** (`/admin?tab=skills`) elenca le skill della chat:
comportamenti in più che il counselor aggiunge alla risposta quando servono (un
consiglio dal catalogo certificato, letture verificate, una fonte pubblica, un
referente dell'istituto, uno schema, la mappa di Idea). Per ogni skill si vede
quando entra, come viene scelta, lo stato (bozza o pubblicata) e un interruttore
**Attiva**. Le skill di serie hanno l'etichetta «di serie»: si spengono ma non si
cancellano né si rinominano, perché all'avvio verrebbero ricreate.

**Nuova skill guidata** (e la matita su una skill esistente) apre una procedura in
sei passi; nulla si salva prima dell'ultimo:

1. **Cosa fa**: nome, identificatore ricavato dal nome, descrizione (letta anche
   dal selettore automatico quando deve scegliere fra più skill).
2. **Quando entra**: per quali richieste dello studente vale (confronto fra profili,
   a chi rivolgersi, domanda fattuale, letture, consiglio, dubbio su un risultato,
   apertura dello step; nessuna spunta = ogni turno), se servono i punteggi, e per
   ogni strumento se non è agganciata, vale per tutti gli step o solo per quelli
   scelti. Le altre condizioni stanno in un JSON avanzato, controllato al salvataggio.
3. **Contenuto**: le istruzioni per il modello, in inglese, ed eventualmente un
   handler, cioè il materiale verificato che il server recupera (strategie,
   letture, fonti pubbliche, referenti), con la sua spiegazione. Un handler nuovo
   richiede uno sviluppo: dal pannello si usano quelli previsti dal codice.
4. **Posizione**: come viene scelta rispetto alle altre skill (principale: una per
   turno; sempre; supporto; facoltativa) e dove va nel prompt, ciascuna opzione
   spiegata; tetto di caratteri e priorità.
5. **Prova**: strumento, step, lingua, punteggi e messaggio dello studente;
   «Prova questo turno» prepara il turno come la chat vera, con la versione che si
   sta scrivendo e **senza salvarla**. Dice se la skill entra, se il suo testo
   arriva davvero al modello e, se no, perché; dove il motore è spento la prova è
   simulata e lo dice.
6. **Pubblica**: riepilogo, bozza o pubblicata, attiva. Togliere una skill da uno
   strumento spegne l'aggancio invece di cancellarlo.

`/admin?tab=skills&skill=<id>` apre direttamente una skill (è il link della mappa
dei prompt). Dettagli tecnici in `docs/architecture/skills-component.md`.

### Sandbox di collaudo per l'amministratore (Anteprima chat)

La testata della Mappa dei prompt e la barra degli strumenti dell'Editor dei questionari
includono il pulsante **Collauda chat** (`admin.promptMap.testChat` / `admin.q.testChat`),
che consente all'amministratore di verificare immediatamente il funzionamento della
chat guidata per lo strumento selezionato in un ambiente protetto ed effimero:
- **Sessione effimera e isolata**: la chat di collaudo invia il flag `preview: true`
  al backend (`POST /chat`), che disabilita il salvataggio dei log su database (`models.Log`),
  la generazione di raccomandazioni persistenti (`models.SessionRecommendation`), l'inserimento
  nel pool di memoria risposte condivise e il monitoraggio dei thread. I dati degli studenti
  e le statistiche di ricerca rimangono completamente incontaminati.
- **Supporto strumenti in bozza**: la sandbox permette di collaudare e percorrere
  tutti gli step configurati anche quando lo strumento è ancora nello stato di bozza
  (`is_active=false`), verificando la risposta del counselor, le domande suggerite e
  l'avanzamento tra i passaggi prima della pubblicazione nel catalogo.
- **Scelta del counselor e riavvio rapido**: l'amministratore può selezionare al volo
  qualsiasi counselor configurato per osservarne lo stile di conduzione, oppure riavviare
  la sessione azzerando istantaneamente la memoria temporanea (`DELETE /api/memory/:sessionId`).
- **Doppia modalità di visualizzazione**: la sandbox è disponibile sia come comoda
  finestra modale integrata direttamente nella Mappa dei prompt e nell'Editor questionari,
  sia a schermo intero tramite la rotta dedicata `/admin/preview-chat?instrument=<CODICE>`.
- **Protezione accessi**: l'endpoint di chat con `preview=true` e la pagina di anteprima
  sono rigorosamente riservati agli utenti con privilegi di amministrazione (403 per non-admin).
- **Verifica automatizzata e test**: i collaudi della sandbox verificano la completezza delle chiavi i18n nelle sei lingue supportate e l'isolamento dei payload effimeri.

Ogni testo e la sua bozza mostrano il numero stimato di token, compresi persona
del counselor e domande suggerite. Ogni istruzione destinata al modello ha i
pulsanti **Totale**, **Ristretto** e **Minimo**. Sono disponibili anche le
varianti per i livelli personalizzati salvati in Generale. Include direttive, meta prompt,
follow-up, varianti Idea, istruzioni di step e persona. Seleziona il livello,
premi **Modifica**, inserisci il testo e **Salva**: ogni variante è indipendente,
salvata nel database con il proprio storico e la conferma per testi condivisi.
Una variante vuota usa Totale; Minimo non usa il testo di Ristretto. Durante
la modifica, salva o annulla prima di cambiare livello per conservare la bozza.
Totale mantiene il testo esistente; le vecchie varianti brevi valgono soltanto
per Ristretto finché non viene salvata la sua nuova variante.

Il modello usa i testi del livello assegnato quando «Usa i testi del livello,
se presenti» è attivo. I limiti dei blocchi restano validi: per inviare anche
una variante meta, attiva «Includi meta prompt» nel livello; i default Ristretto
e Minimo lo escludono. L'anteprima con preset mostra i testi scelti sia nei
blocchi sia nei messaggi. Il testo libero dello studente non viene sostituito:
nei turni di follow-up la risposta dello studente resta separata dalle istruzioni
interne e il server reinserisce il mandato personalizzato dello step come istruzione
di continuazione, preservando tema e vincoli anche con storico ridotto senza rigenerare
l'analisi o l'introduzione iniziale.

In **Generale → Contesto per modello**, l'amministratore può rinominare e
aggiungere livelli, modificare i tetti dei componenti e assegnare un livello
a un nome esatto di provider/modello. Totale, Ristretto e Minimo sono i livelli
iniziali. Salvataggio dei livelli e delle assegnazioni è esplicito; un errore
conserva la bozza. Senza assegnazione vale il **canale**: i modelli locali
(Ollama, llama.cpp) usano Ristretto, con testi corti dei prompt più lunghi e
contesto essenziale, mentre i modelli via API ricevono il contesto completo di
sempre. La sezione **Canale per modello** mostra canale e livello effettivi di
ogni modello dei counselor attivi; un'assegnazione manuale vince sempre. I testi
corti si vedono e si modificano come variante Ristretto di ciascun prompt. Lo step
mantiene la precedenza per i componenti esclusi; il messaggio corrente e i
contratti obbligatori sono conservati. Con un profilo compatto la teoria
facoltativa viene omessa per intero, intestazioni interne comprese; mandato
dello step, evidenze personali, fonti certificate e contratti JSON restano.
Sui modelli locali il ragionamento cede il posto: la sua riserva ha un tetto
(`local_reasoning_max_tokens`, default 2048) e si riduce allo spazio rimasto
dopo risposta e contesto essenziale; sotto 512 token si spegne per quel turno,
invece di far fallire la chiamata e passare al ripiego. Il log del turno lo
segnala (`local_reasoning_reduced` o `local_reasoning_disabled`).
Configurazione, stime e limiti della verifica automatica:
`docs/operations/model-context-levels.md`.

Prompt Lab conserva negli snapshot questi livelli e le assegnazioni e adatta
ogni prova al modello scelto. Il risultato conserva il rapporto dei token del
contesto effettivamente inviato. Un conteggio minore non dimostra una risposta
migliore: la verifica automatica richiede lettura educativa dei risultati e
non attiva configurazioni o prompt. I casi di calibrazione verificano che il
giudice distingua risposte aderenti alla facilitazione metacognitiva (es. fattore
A6 come percezione di competenza, senza convenevoli né aneddotica situazionale)
da risposte arbitrarie o scorrette.

1. **Comune a tutte le chat guidate**: la persona del counselor (sola lettura;
   «Modifica» apre un riquadro che salva con la stessa funzione del tab Counselor,
   con il suo storico), le sei direttive globali e i testi usati da ogni strumento,
   come il prompt della fase Domande.
2. **Gruppi**: testi condivisi da più strumenti (per esempio i prompt
   dell’intervista e della sintesi dei due Eventi significativi). Ogni insieme di
   strumenti ha un riquadro proprio, che si apre con l’elenco degli strumenti del
   gruppo per nome breve (lo strumento scelto è evidenziato) e con l’avviso che
   una modifica vale per tutti quegli strumenti, citati per nome. Ogni voce dice
   da quali strumenti è usata e, aprendo «N step», quali step di ciascuno.
3. **Strumento**: meta prompt, prompt delle domande dello studente (per QSA e QSAr),
   testi delle fasi Domande e Conclusione e prompt di sistema condivisi da più step.
4. **Step**, in ordine di percorso con le fasi fisse Domande e Conclusione: nome
   nelle sei lingue, colore, istruzione dello step, prompt di sistema proprio dello
   step, meta prompt dello step se sovrascrive quello dello strumento, note per la
   fase, domande suggerite e anteprima. I componenti del contesto compaiono subito
   dopo nome, colore e istruzione dello step. Anche ogni step è apribile e
   richiudibile dalla sua intestazione.

«Modifica domande» apre un popup dello step con le sei lingue: permette di
aggiungere, modificare, eliminare con conferma e spostare le domande suggerite,
con gli stessi dati della scheda Domande suggerite step. Ogni comando salva
esplicitamente; una bozza non salvata chiede conferma prima di essere abbandonata.

Nel livello Step, «Aggiungi step» chiede nome, identificativo, tipo, istruzione
facoltativa e posizione (in fondo o prima di uno step). Le frecce spostano uno
step nel percorso dello strumento. Su mobile i comandi stanno su una riga
separata, sotto il titolo e il conteggio dello step. Domande e Conclusione sono
fasi fisse, senza
comandi di spostamento o eliminazione; dalla mappa non si può eliminare l’unico
step rimasto dello strumento. Per eliminare uno step si apre una conferma con
il numero delle sessioni e dei messaggi registrati che lo usano e l’elenco degli
identificativi delle sessioni, con il numero di messaggi di ciascuna. L’uso è
ricavato dai log conservati dello stesso strumento e della stessa fase: non
ricostruisce sessioni prive di log o già rimosse dalla conservazione. Se l’uso
non è leggibile, l’eliminazione resta bloccata. Occorre digitare l’identificativo
esatto dello step e premere «Elimina step». Configurazioni dei prompt, storico
delle revisioni, trascrizioni e domande suggerite restano conservati; le domande
dello step eliminato non sono più proposte nel percorso. Se la creazione riesce
ma il posizionamento fallisce, lo step resta in fondo e un avviso invita a
riprovare con le frecce.

Ogni testo si modifica in un solo posto, al livello a cui appartiene; agli step
compare **ereditato**, in grigio, con il collegamento «vai» al livello giusto.
Il livello non è scritto a mano: il server lo calcola contando quanti strumenti e
step usano il testo, con le stesse regole della chat. Ogni voce ha un’etichetta
di destinazione: **→ MODELLO · ingresso** (inviato quando lo studente entra nello
step), **→ MODELLO · ogni turno**, **→ MODELLO · domande dello studente**,
**→ STUDENTE** (mostrato, mai inviato al modello), **SOLO ADMIN** (note di lavoro)
e **FILTRO CONTESTO** (componenti). Un testo usato da più strumenti o da più step
chiede una conferma che elenca chi lo usa (strumenti per nome e numero di step)
prima del salvataggio. I testi per lo
studente si modificano lingua per lingua. Ogni salvataggio passa dalle funzioni già
esistenti e resta nello storico delle revisioni, ripristinabile dalla voce stessa;
uno step può ricevere un meta prompt proprio con «Sovrascrivi per questo step».

L’**Anteprima di ciò che riceve il modello** di uno step usa i valori salvati e
colora il bordo dei blocchi secondo il livello da cui provengono: grigio per il
comune, ocra per i gruppi, petrolio per lo strumento, viola per lo step; i blocchi
su fondo grigio arrivano dal codice o dai dati della sessione. Il turno libero dello studente usa
lo stesso tipo di richiesta della chat, per esempio le domande sui fattori in QSA.

Nella mappa ogni step ha anche la **modalità del prompt di sistema** (sceglie quale
prompt di sistema riceve il modello) e, nei componenti del contesto, le **strategie
dello step**: quante strategie certificate proporre per risposta e quali strategie
approvate o certificate sono consentite. L’anteprima di uno step può usare i
punteggi di una compilazione reale dello strumento. Queste impostazioni prima si
trovavano solo nella vista classica, ora rimossa. La pagina funziona anche su
telefono: i livelli diventano una barra scorrevole e lo step si sceglie da un menu.
Testi dell’interfaccia nelle sei lingue.

### Anteprima delle richieste dei questionari nell’amministrazione

Nelle schede **Prompt per step** e **Step guidati** si può consultare l’anteprima
accanto all’editor. In Step guidati si apre con **Anteprima della richiesta**:
non vengono caricate anteprime per tutti gli step automaticamente. Il campo del
prompt è denominato **Istruzione dello step**, perché il testo viene combinato
con istruzioni di sistema, direttive e contesto.

L’anteprima usa i valori dell’editor, anche non salvati, senza modificare il
database. Un indicatore distingue le modifiche non salvate e si può scegliere
di mostrare la configurazione salvata. Si può scegliere counselor, lingua, sessione e simulare ingresso
nello step o risposta dello studente. La vista **Per componenti** mostra i blocchi
preparati, la provenienza disponibile e componenti esclusi o senza contenuto;
**Messaggi completi** mostra sistema, cronologia e messaggio corrente nell’ordine
simulato dopo l’adattamento alla capacità del modello. Sono disponibili ricerca,
copia e il rapporto di riduzione del contesto. Le selezioni dei componenti nella
scheda Prompt per step richiedono un salvataggio esplicito.
Si può scegliere un preset di modello attivo e vedere token per blocco, totale
e budget di ingresso; la capacità non configurata rimane sconosciuta.

È una simulazione amministrativa, non la registrazione della richiesta inviata
al provider: non esegue chiamate LLM, recuperi esterni o handler delle skill.
Senza sessione possono mancare punteggi e dati personali. Il recupero non eseguito
è segnalato; la vista dei componenti precede eventuali riduzioni, mentre i
messaggi completi riflettono il budget simulato. Le trasformazioni specifiche del
provider, compresa l’anonimizzazione esterna, non sono riprodotte. In caso di
aggiornamento o errore, il contenuto precedente è dichiarato non aggiornato e la
copia è disabilitata. I testi di anteprima supportano le sei lingue dell’interfaccia.

Il **Prompt di sistema** mostrato nella scheda Prompt per step è quello che la
chat usa davvero all’ingresso nello step: la chiave viene calcolata dal server
con la stessa regola della chat (per gli step di apertura conta l’id dello step,
per gli altri il tipo di step). Vale per tutti gli strumenti, compresi gli
obiettivi e le aperture di QPCS, QPCC e QAP. Nella scheda Step guidati il menu
del campo Prompt di sistema elenca i tipi di step che il server conosce, compresi
quelli degli obiettivi e di Idea, e mostra sempre il tipo salvato.

L’editor dei prompt per step presenta un solo gruppo di selettori per sessione,
counselor e lingua; i dati della sessione compaiono nell’anteprima, senza duplicati
nell’editor. Appunti e selezioni dei componenti sono approfondimenti richiudibili.
Una risposta dello studente vuota richiede un messaggio di prova prima di generare
l’anteprima. L’assenza del modello e i principali limiti della simulazione sono
spiegati nella lingua dell’interfaccia; gli avvisi originali restano nei dettagli
tecnici. I blocchi distinguono inclusione simulata, esclusione, dato assente e
recupero non eseguito. Tutti gli strumenti che condividono il pannello e le sei
lingue usano lo stesso comportamento.

La stampa delle pagine con anteprima nasconde testata fissa e navigazione,
espande gli approfondimenti e rende stampabili i testi delle bozze senza aree a
scorrimento. Dopo la stampa ripristina l’apertura precedente dei blocchi. Queste
regole non modificano le altre pagine dell’applicazione.
Il testo modificabile di uno step guidato è stampabile anche quando il suo
pannello di anteprima è chiuso; non occorre aprire ogni anteprima per stampare
le istruzioni degli step.

### Prompt QSA di fabbrica e appartenenza degli step

Il percorso QSA di fabbrica contiene dieci step: presentazione, lettura dei
fattori cognitivi e affettivi, sei letture tematiche di secondo livello e sintesi.
Le istruzioni per il modello sono in inglese; la direttiva di lingua determina
le risposte del counselor nelle sei lingue dell’applicazione. I testi di fabbrica
seguono la Guida Costruzione Prompt QSA: lettura dei soli fattori pertinenti,
etichette e inversioni già calcolate, domanda riflessiva e al massimo una
strategia certificata quando il turno la consente. Presentazione e lettura dei
fattori non introducono consigli; la sintesi non introduce strategie nuove.
Un consiglio richiesto esplicitamente in un follow-up può attivare una strategia
nei passaggi consentiti, rispettando le esclusioni salvate dall’amministratore.

Le presentazioni QSAr, ZTPI e Savickas appartengono ai rispettivi strumenti e
non compaiono tra gli step QSA. I record di fabbrica precedentemente classificati
come QSA vengono riclassificati senza riscrivere istruzioni o traduzioni.
Le opzioni dell’editor QSA mostrano i valori di fabbrica dello step quando manca
una configurazione salvata; i valori salvati continuano a prevalere.

Un database esistente mantiene i propri testi: l’allineamento dei vecchi prompt
di fabbrica si applica mediante un piano controllato con hash e storico, con
possibilità di rollback. I prompt personalizzati sono segnalati e preservati.

### Allineamento dei prompt di fabbrica per tutte le chat

In *Amministrazione › Salute dei prompt*, l’azione multipla «Allinea prompt di fabbrica» apre il confronto dei prompt salvati nel database con i default di fabbrica di tutte le chat e dei dodici percorsi guidati (non esiste un secondo pulsante separato nella scheda Configurazione).
Comprende prompt di sistema, step, direttive condivise e contesti configurabili degli assistenti; impostazioni operative, testi dell’interfaccia, varianti per lingua e persone dei counselor restano esclusi. Le istruzioni di fabbrica per il modello mantengono l’inglese; il pannello è disponibile nelle sei lingue.

L’anteprima elenca tutti i prompt che differiscono dalla fabbrica con diff riga per riga, testo prima/dopo e stato:
- **Aggiornamenti di fabbrica da rivedere** (selezionabili singolarmente o tutti insieme);
- **Prompt personalizzati qui**, in un elenco separato e deselezionato per default, che richiede selezione esplicita;
- eventuali step assegnati a un altro strumento (sola lettura, mai sovrascrivibili).

Aprire o chiudere il confronto non modifica il database. Solo «Applica selezione» applica i prompt scelti e conserva ogni testo precedente nello storico append-only con autore e data, rendendolo sempre ripristinabile. Se un prompt cambia dopo l’anteprima, occorre ricaricare il confronto: non viene applicato un lotto parziale e nessuna sovrascrittura silenziosa (`FORCED_FACTORY_KEYS` rimossa) aggiorna più un prompt personalizzato senza scelta esplicita. Non richiama un LLM e non richiede comandi nel terminale.


## Class administration, locks and settings history (#109)

Administrators open Administration → Groups and classes (`/admin?tab=groupsClasses`,
also reached from `/admin/classi`) to search all
classes by name, code or school and filter by owner, institution and active
status. Each entry shows owner/co-teachers, institution, member count, custom
settings and lock count. Settings are also reachable at `/admin/classi/{id}`, whose Back link returns to
the admin classes tab (the teacher route `/docente/classi/{id}` returns to
`/docente/classi`). The admin header also links back to the teacher area.

The shared Tools & counselors editor saves changes explicitly. Administrators
can force any editable tool or institutional counselor ON or OFF with an
immediate per-item lock, optionally recording a reason. Save or reload a pending
draft before using lock controls. Unlock keeps the last value and returns control
to teachers. A locked item must be changed through the lock controls or unlocked
before an ordinary save. Platform-level disable still takes priority over a class
lock ON; a globally disabled item cannot be newly locked ON. Always-available
items and private counselors cannot be locked.

Owners and co-teachers see locked items with disabled inputs, a badge and actor/
time tooltip; category buttons preserve locks. Items last changed by an admin
show a separate badge. Every actual settings change, lock and unlock is recorded
with actor, timestamp, old/new values and optional reason in Change history,
visible only to the class owner, co-teachers and admins. Concurrent changes reject
stale saves while preserving the browser draft. No-op saves add no audit entry.

Forum option values and locks (student discussion opening and premoderation)
are stored and displayed with an explicit future-release notice. Their effect
on forum discussions, and teacher editing of these options, remain the separate
F3 slice; this release does not activate either forum behavior.

## Teacher institutes and class association (#148)

The Notebook remains the first entry in the Teacher area. **Institutes** is the
first entry under Classroom, followed by the existing Classes and Assignments.
A teacher creates an immediately active school or university with an explicit
Save. The same transaction creates their active institute membership. The server
allocates a unique slug; similar institute names can coexist. Check the existing
list before creating an institute; administrators reconcile duplicates later.

A second authenticated teacher searches the existing active institutes, selects
one and explicitly chooses **Join selected institute**. Membership is immediate:
no invitation, institute password or administrator approval is needed. Selecting
a name or knowing a code never creates membership. The two-teacher capacity is
checked under a PostgreSQL row lock; repeated joins are idempotent. Existing
memberships above two teachers remain valid and are flagged for administrator
review. A full or inactive institute cannot accept another teacher.

Members edit institute name, type and public website/orientation URLs with an
explicit Save and revision check. A failed save keeps the local draft; a stale
revision returns a conflict, allowing the teacher to cancel and reload the latest
data. The directory contains selection metadata and join availability, without
credentials or other teachers' identities. Members see the external code and
whether credentials are configured; the credential editor is described in #149.

Open an institute to create a class with that institute preselected, or explicitly
link an existing unlinked class that you manage. Institute membership is required
when attaching or changing an institute; class owner/co-teacher permissions still
apply independently. An institute member cannot see another teacher's classes
without a class share. A co-teacher may edit other class fields without institute
management rights. Classes without an institute continue to work. Institute and
class breadcrumbs provide the route back to the selected context; existing class
bookmarks, notebook placement and research administration routes remain available.

Startup adds institute creator/revision columns and the class-to-institute foreign
key. Legacy orphaned institute IDs become unlinked classes without deleting class
records, membership, or free-text school metadata. No external imports, presets,
questionnaire administration or path-step completion behavior is added here.

The teacher guide includes institute and notebook-first home screenshots in all
six interface languages. A failed creation, including a transaction conflict,
keeps the new institute draft and offers a retry; only a stale metadata revision
reports that another teacher changed an existing institute.

## Institute-owned credentials and canonical administration references (#149)

The code and password issued by competenzestrategiche.it belong to the institute,
the single credential source. In **Teacher area → Institutes** a member teacher
chooses **Enter external credentials** (or **Replace external credentials**),
types the code and password and saves with a revision check. The code is trimmed
and compared case-insensitively; it must be unique across institutes. The
password is never trimmed or transformed and is limited to 72 UTF-8 bytes. The
teacher editor never prefills it and list/detail responses never include it; a
member teacher can reveal it on request from the institute card with **Mostra**.
A separate Fernet-encrypted display copy, kept in the existing
personal-credentials volume, also lets members of the class read the code in the
external administration step; there too the UI masks it behind **Mostra**. The
bcrypt verifier still decides local verification. Credentials saved before this
copy existed must be re-entered once with **Sostituisci credenziali esterne**
before either reveal can show them. A stale revision or a code used by another
institute returns a conflict and keeps the typed code. The administrator password
reset accepts only a plaintext entry, never a raw hash. The reveal endpoint is
available only to active institute members and sends `Cache-Control: no-store`;
the institute card fetches the password only when the teacher presses **Mostra**,
never while loading the list, and clears it again with **Nascondi** or after a
credential save.

Administration plans no longer store their own code or password: create/edit
requests carrying `institution_code` or `institution_password` are rejected
without echoing the value. The plan editor (research view and teacher
**Administrations**) selects an institute instead; lists and edits round-trip its
id, name, code and credential readiness. Administrators may link any active
institute; other plan managers only institutes they belong to. If the plan's
class belongs to an institute, the plan must reference the same one. Plan edits
require the current `revision`; a concurrent edit returns 409 and the draft stays
in the form. Institute membership never grants visibility of research plans.

Plans have three states. **Unlinked** is the explicit no-institute research mode
and keeps the previous behavior. **Linked** plans require local institution
verification before any result is accepted. **Needs reconciliation** marks legacy
rows that could not be mapped safely; they accept no results until staff select an
institute (or explicitly no institute) and tick the confirmation in the editor.
Saving unrelated fields never resolves reconciliation silently.

Before results of a linked plan are saved, the authenticated participant enters
the institute code and password. `POST /user/administrations/{id}/verify-institution`
checks them against the institute verifier and returns a 30-minute grant bound to
that user, plan, institute and credential revision; only its SHA-256 digest is
stored, and the browser keeps it in memory and sends it in the request body, never
in a URL or storage. Ten failed attempts per user and plan in 15 minutes are
throttled. The grant proves a local check only: nothing is verified, submitted or
read on competenzestrategiche.it. Saved scoring (`/instruments/{code}/score`) and
manual scores (`/questionnaire-result`) share one contract and fail before any
result or validation row is written when the grant is missing, invalid, expired,
issued to another user or plan, or older than a credential change, when the
instrument differs from the plan, or when the institute has no credentials.
Standalone results without a plan are unchanged. Telegram score entry cannot carry
a grant, so it refuses institute-linked plans with a localized message. Passwords
or grants sent inside research metadata are dropped and never stored. The in-app
questionnaire runner asks for the code and password when the server requires
them, keeps the answers and saves once after verification.

Startup migration `20261009_institute_credentials` adds the plan institute
reference, link state, reconciliation reason, revision and the institute
credential revision, then classifies each legacy plan once, using only the exact
institute code (never school names). Plans without a legacy code become unlinked.
An unknown, duplicated or inactive code, or a class linked to another institute,
needs reconciliation. An existing institute verifier stays canonical; matching
legacy duplicates are scrubbed and different ones need reconciliation. An empty
institute slot is filled only from one consistent plaintext legacy value; competing
or hash-like values require teacher re-entry. Logs report counts only. Unresolved
legacy plan values remain until reconciliation; dropping the duplicate legacy
columns is left to a later reviewed migration. The bcrypt helper now uses the
`bcrypt` package directly, because passlib 1.7.4 cannot initialise bcrypt 4.1+.


### Italian questionnaire administration in operational plans

Teachers can create or select an Italian administration in the class Operational plans tab.
The class and research views reference the same administration ID; the server
resolves the class and institute. The institute owns the external code and
password. Students open competenzestrategiche.it and log in with the institute
code and the class password, which the external step shows masked behind
**Mostra**; if no readable copy exists, it asks them to request it from the teacher.

A `questionnaire_administration` step is distinct from a legacy `tool` step.
One canonical table in `backend/questionnaire_sources.py` — mirrored by
`frontend/src/lib/questionnaire-sources.ts` — feeds both the First steps / Pick up the thread prompt and
the launch response. The launch response opens the exact questionnaire chosen in
the administration (for example `/QSAr/`, never the site home) and shows the external site's own
labels, **Codice istituto/ente** and **Password di accesso**, both from the
institute (the password masked behind **Mostra**). Opening the external link does not complete
it. Students enter all questionnaire factor scores, locally verify institute
credentials in a separate and explicitly local step, and explicitly use the
scores in guided chat. The server commits the result, guided entry and exact step evidence
atomically and returns their acknowledgement before the chat opens. Manual Italian
scores have source `in-app`, capture method `manual_scores`, and source system
`competenzestrategiche.it`; this does not verify external submission. Failed saves
retain the scoped browser draft and retry identity. Drafts belong to the account,
plan and step; passwords and verification grants are never saved with them.

Completion requires the authenticated student, exact administration, instrument,
locale and step activation time. A future teacher-confirmed import for that student
and administration may complete the questionnaire step without opening guided chat:
this is distinct committed import evidence, never a source label, upload or preview.
The importer itself is not available in this release. A results deep dive is a
separate optional step, never implied by entering scores. Published target identity is
immutable; replace a step rather than reusing its ID for another target. A step
removed before its first publication and restored on a published plan is activated
when restored, so only evidence recorded after that moment completes it. Teacher
progress overrides retain precedence, and unavailable steps never grant access.
Existing tool-key steps and their explicit marks remain supported. Historical
results are `in-app` with unknown capture method; no historical guided entries are
invented.

Concurrent guided-entry retries are serialized for the plan and exact administration;
identical retries reuse the original acknowledgement, while changed retry content
is rejected. Current class settings and administration availability are checked again
at the write, even after switching between All tools and a class view.

The Italian score form validates its fields before the explicit guided-entry save.
Its action stays disabled until an institute grant and a counselor are available;
a failed save leaves the form and scoped draft available for retry.

The public teacher guide describes creating/selecting the Italian administration
in the class Operational plans tab, its shared research identity, explicit save/publication and
replacement of activated targets in all six interface languages.


### In-app questionnaire administration in other languages

A class administration in a language other than Italian runs inside CounselorBot
(`delivery_mode=in_app`). When creating it, teachers can choose only the languages
in which that questionnaire is currently served in the app (pilot or validated
locale); any other language is refused with `administration_locale_unavailable`.
If a language is withdrawn later, the step becomes unavailable with the same reason
and the student sees a clear message: no other language is offered as a fallback.

After verifying the institute credentials, the student answers the items in the
plan language. The step-scoped runner computes the profile on the server and saves
exactly one result bound to the student, administration and locale, with source
`in-app`, capture method `item_runner` and source system `counselorbot`. Saving the
result does not complete the step. The student then brings that saved result into
guided chat: the guided entry references the result itself, reuses its session and
never accepts retyped scores for an in-app plan. Retries of the same submission
return the same result; a different submission on the same session is rejected.
Strict path order, class settings and institute grants are checked at each write.

A future teacher-confirmed import matched to the student and exact administration
can also complete the step without guided chat; an imported source label alone,
an upload or a preview never does. The importer is not available in this release.

Result history shows how each result reached CounselorBot: captured in CounselorBot
(in-app questionnaire, scores entered by hand, Telegram) or imported by the teacher.
Older results keep the honest label "capture method not recorded". Provenance is
always assigned by the server: requests that try to set `source`, `capture_method`,
`source_system` or `source_record_id` are rejected. The standalone in-app
questionnaire records the same `item_runner` provenance, but on its own it never
completes an administration step. Research counts include each in-app result once.


### Optional guided deep dive on an administration result

An operational plan may add a `guided_results_chat` step after a questionnaire
administration step of the same plan. The teacher chooses it in the plan builder
under "Guided results deep dive" by selecting a saved, earlier administration step;
each administration step can have at most one deep dive. Its Add step action uses the
lucide plus icon with a text label, like the administration section. The server rejects a deep
dive placed before its administration (`results_step_order`), one that points to
another plan, a tool step or an unsaved step (`results_step_invalid`) and a second
deep dive on the same administration (`duplicate_results_chat`). Removing an
administration while its deep dive stays in the plan is a conflict
(`results_step_referenced`); remove the deep dive first. The linked administration
is part of the immutable target once the step is activated. Omitting the step keeps
the deep dive optional; removing it later never undoes the administration step.

From the plan, Inizia loads the guided chat directly when its linked result is ready;
Riprendi restores the saved attempt and Rifai, available on the plan step, starts
another while preserving previous attempts. The chat itself has no redundant restart control. A single personal result is selected automatically; several personal results
still require an explicit choice. Data entry is offered only when the required result
is missing or a legacy result needs correction. Returning to the home refreshes the
plan state so the buttons reflect the most recent attempt.

The student opens the step once the administration is complete. CounselorBot binds
a new, server-issued guided session to that student, deep-dive step and the result
that completes the administration (guided entry or a confirmed import); starting
again resumes the same session, also under concurrent requests. Without a recorded
result, including when only a teacher override marks the administration done, the
deep dive cannot start (`results_step_incomplete`). Strict plans keep the step
locked until the earlier steps are done.

The step is done only when the server records the final guided turn of that bound
session for the same student and questionnaire, after the step was activated. The
streamed and non-streamed chat share the same marker. Score entry, the guided-entry
session itself, another student's turn on the session, a failed or truncated stream,
preview turns and markers of other sessions never count. If the bound result is
deleted or its administration evidence is invalidated, the deep dive returns to not
done. Teacher progress shows the completion kind `guided_results_chat`; student and
teacher progress name the step as a deep dive on its administration. The database
upgrade adds `class_path_steps.results_step_id`, widens the step target check and
creates `class_path_deep_dive_sessions`; it is replay-safe and keeps existing steps.


### Goal assignments as operational-plan steps

An operational plan may add an `assignment` step that references one `TeacherAssignment`
by `assignment_id`. The teacher selects an existing assignment in the plan builder
or creates one there with the usual assignment form, fixed to the class and
delivered to the whole class: a published catalog goal is the anchor and certified
strategies and readings are optional attachments. The server builds the delivered
snapshot, so later catalog edits or deletions never change what the step shows.
`GET /teacher/groups/{id}/path-assignments` lists the eligible assignments of the
class to its teachers; the existing `request_id` makes a retried creation return the
same assignment.

On save and publish the server accepts only an assignment of the same class
(`assignment_class_mismatch`), delivered to the whole class rather than to chosen
students (`assignment_targeted`), anchored to a catalog goal (`assignment_not_goal`),
not revoked (`assignment_revoked`) and in an active class
(`assignment_class_inactive`); the same assignment cannot appear twice in an operational plan
(`duplicate_assignment_step`). A rejected save writes nothing and the builder keeps
the draft. Targeted assignments stay available on the standalone Assignments page.
The saved assignment row is locked during the plan save, so a concurrent revocation
applies after it. The referenced assignment is part of the immutable target once
the step is activated; reordering keeps the step identity and activation time.

The plan step and the standalone page open the same assignment and share one
`AssignmentWork` state. The step's link is `/profilo/assegnazioni#assignment-{id}`;
launching it is not evidence. The step is done when the current class member has a
current explicit submission (`submission` present) whose `submitted_at` is at or
after the step's activation. Opening, planning, private reflections and teacher
feedback do not count, and feedback is not required. Withdrawing the submission
removes the automatic completion; a new submission restores it. A revoked assignment
makes the step unavailable: it leaves the progress ratio, cannot be launched or
overridden, and blocks publication until the step is replaced. Teacher marks keep
their precedence and clearing them returns to the submission state. Students cannot
self-mark the step. Progress exposes the completion kind `assignment_submission` and
its time only, never the submitted text. Whole-class delivery follows current class
membership, also for students who join later. The database upgrade adds
`class_path_steps.assignment_id` (restricting deletion of a referenced assignment)
and widens the step target check; it is replay-safe and keeps existing steps.
Deleting such an assignment from Assignments is refused with a message that it is
a step of an operational plan: remove the step first, or revoke the assignment.


### Exact class discussions as operational-plan steps

An operational plan may add a `forum` step that references one discussion of the class
forum by `topic_id`. In the plan builder the "Forum discussion" section lists the
published, visible discussions of this class, read through the forum's own topic
list; the teacher selects one and adds it as a step, once per plan. On save and
publish the server accepts only a discussion of the same class
(`forum_topic_class_mismatch`), published and not hidden (`forum_topic_unavailable`),
in an active class (`forum_class_inactive`) whose own forum setting is on
(`forum_disabled_for_class`); the same discussion cannot appear twice in an operational plan
(`duplicate_forum_step`). A rejected save writes nothing and the builder keeps the
draft. The discussion row is locked during the plan save, so a concurrent hide
applies after it. The referenced discussion is part of the immutable target once
the step is activated; reordering keeps the step identity and activation time.

The step opens `/profilo/classi/{class}/forum?topic={id}`; launching or reading the
discussion is not evidence. The step is done when the current class member has
their own reply in that exact discussion that is published, neither hidden nor
deleted, and written at or after the step's activation. A reply awaiting
moderation does not count; approving it completes the step. Hiding, rejecting or
deleting the reply removes the completion unless another qualifying reply remains;
restoring it brings the completion back, because completion is resolved on read.
Under premoderation an author edit returns the reply to pending until it is
approved again. Replies in other discussions, by other people, the opening message
of the discussion and replies written before activation never count. Locking the
discussion blocks new replies but keeps earlier completions. Hiding the discussion,
archiving the class or switching the class forum off makes the step unavailable:
it leaves the progress ratio, cannot be launched or overridden, and blocks
publication; restoring brings back availability and the existing replies. The class
forum setting decides even when the student uses the All tools view or views
another class. Students cannot self-mark the step; teacher marks keep their
precedence.

Plan responses carry only identifiers and states. The step's target summary is
`{id, group_id, locked}`, without the discussion title. `/user/paths` adds
`forum_state` with four booleans (`pending`, `hidden`, `locked`, `muted`) so the
student page explains the next move: awaiting approval, discussion locked, forum
muted, or a hidden reply that no longer counts. When several apply the page shows
one notice, in that order, and a done step shows none. Progress exposes the
completion kind `forum_reply` and its time, never message text, titles or names.

Forum privacy (class-centred plan decision 18) is unchanged: forum content never
reaches the AI, RAG, context, research exports or PDFs. `backend/forum_completion.py`
is the only module outside the forum boundary that reads forum tables, and it may
name only identifier, author, status and timestamp columns, never a whole row.
`backend/path_step_types.py` is its single consumer, and the privacy tests pin every
module that can load it to the operational-plan routes and their administration seams.
The forum's class-visibility helper moved to `backend/group_visibility.py`, so the
forum router no longer imports the class-management router. The database upgrade
adds `class_path_steps.topic_id` (deleting a referenced discussion is refused,
while deleting the whole class still cascades) and widens the step target check;
it is replay-safe and keeps existing steps.


### Publishing and managing a mixed operational plan

The teacher journey runs Teacher area → Institutes → institute → class → Operational
plans tab (the class card in the institute and class lists also links straight to
that tab). One plan can mix every step type: `questionnaire_administration`,
`guided_results_chat`, `assignment`, `forum` and `tool`. The class tab passes the
class's institute to the builder; when the class has none, the administration
section explains that administration steps need one and links to Institutes.

Publication validates the whole plan at once. `POST /teacher/paths/{id}/publish`
resolves every active step through the shared typed-step descriptor (targets,
platform and class capabilities, institute context, deep-dive source) and, when any
step is blocked, returns `409` with
`{"code": "path_publication_blocked", "problems": [{step_id, position, step_type,
reason}]}` listing every blocked step; nothing is written, so status, published
time, revision and activation times stay unchanged. The builder lists each blocked
step with the action that fixes it and reloads the steps so their reasons appear in
place. Otherwise steps without an activation time receive the same publication
time; steps already active keep their first activation.

Publish, archive and restore accept an optional `{"revision": n}` body; a stale
revision returns `409` (`Class path revision mismatch`) without changes, so two tabs
cannot publish or archive over each other. Clients that send no body keep the
previous behaviour. The builder sends the revision it last loaded (after saving
pending edits, Publish uses the revision returned by that save) and disables
archive/restore while the draft has unsaved edits.

Restore of an operational plan that was already published goes live through the same validation
as publication: blocked steps are reported the same way and the plan stays archived,
and steps added while the plan was archived are activated at restore time (before
this change they stayed without an activation time and could never complete). A
never-published plan returns to draft without validation.

Identity rules are unchanged and now covered together by synthetic tests: reorder
and title, instruction or due-date edits keep step IDs and activation times; the
target of an activated step is immutable (`409 activated_step_target_immutable`);
replacing it means removing the step and adding a new one, which gets a new ID and
its own activation time, while the removed step keeps its rows and teacher marks.

Unavailable steps carry a reason everywhere: each serialized step has
`availability_reason`, and `/user/paths` also reports `tool_unavailable` for a step
the class offers but the student's current tool view excludes (#147 view). The
builder, the progress matrix (below the table) and the student pages show the
reason; teacher texts are grouped by the action that fixes the step (platform tool,
class tool, institute, administration, deep-dive source, assignment, forum, archived
class). Unavailable steps stay out of every ratio, cannot be overridden, and an
existing teacher mark stays visible and can be cleared.

The research view and the classroom view address the same `AdministrationPlan` row:
each administration step in the builder links to
`/docente/somministrazioni#plan-{id}`, which scrolls to and highlights that plan,
and in the teacher research view a plan linked to a class links back to
`/docente/classi/{class}?tab=paths`. Breadcrumbs in the institute and class pages
use lucide icons instead of text arrows. No schema change is needed.

### Protezione delle credenziali delle connessioni

L'installazione può attivare chiavi separate per API personali, connessione ChatGPT e copia
visualizzabile della password istituto. Le connessioni salvate in precedenza restano leggibili.
Senza attivazione resta valida la configurazione esistente; se una chiave della nuova protezione
non è disponibile, l'operazione si interrompe e richiede il ripristino della chiave;
una chiave perduta non viene rigenerata automaticamente per le credenziali già migrate.
La procedura tecnica è in [P12](../docs/privacy/p12-chiavi-fernet.md).

### Builder dei piani: passi autonomi e risorse in pagina

Ogni passo è autonomo: spostamento, rimozione e completamento non impongono
prerequisiti agli altri passi. L’ordine resta solo di visualizzazione; chat e incontri
si aggiungono separatamente. I riferimenti delle analisi storiche sono conservati
come relazione ai dati, senza obbligare a mantenere il passo sorgente nel piano.

Nel builder, **Crea discussione** e **Modifica discussione** aprono una finestra
con i form del forum della classe: titolo e testo si salvano con gli stessi permessi
del forum. La discussione creata si può selezionare come passo e una già collegata
si modifica direttamente dal passo. Errori di salvataggio conservano la bozza.

**Gestisci incontri** e **Modifica incontro** aprono nella stessa pagina il gestore
esistente: incontri di gruppo, colloqui individuali, fasce, prenotazioni e presenze.
La modifica aggiorna i dettagli del passo e conserva le altre modifiche al piano;
il salvataggio della risorsa non segna come modificato un piano già salvato.
Le finestre proteggono le bozze alla chiusura, mantengono il focus e chiedono
conferma prima di scartare modifiche o ricaricare una revisione in conflitto.
La Guida interfaccia descrive questo comportamento nelle sei lingue. Contratto
e verifiche: `docs/operations/independent-plan-steps.md`.

**Controllo documentazione (interno, nessun effetto visibile).** Il controllo
`make guidance-check` non usa più un manifest con hash globale: confronta il diff
con `origin/main` e richiede l'aggiornamento di questo Markdown quando cambiano
sorgenti di prodotto. Nessuna modifica a funzionalità o Guida interfaccia.

### Elenco classi e scheda studenti più veloci (#1001)

L'elenco delle classi e la scheda studenti di una classe caricano ora i dati con
un numero di richieste al database che non cresce con il numero di classi o di
studenti (conteggi di iscritti e condivisioni, risultati, collegamento Telegram
e profilo del discente in blocco). Nessun cambiamento visibile: stessi dati,
stesse autorizzazioni sulla privacy. Nessuna modifica alla Guida interfaccia.

### Backup PostgreSQL prima degli aggiornamenti desktop

Nell'app docente, **Aggiorna ora (con backup preventivo)** ora crea davvero una
copia del database prima di installare: sui profili PostgreSQL l'aggiornamento
si fermava con «Percorso backup non restituito dal backend». Il backend esegue
`pg_dump` con i binari inclusi nell'app, verifica la copia con `pg_restore` e la
salva in `backups/` della cartella dati (ultime 7 copie, file
`postgres-<data>-<id>.dump`). Se la copia non riesce l'aggiornamento non parte.
Il messaggio del pannello parla ora di «backup di sicurezza del database».
Rimosso il vecchio modulo di backup SQLite, non più usato. Nessuna modifica alla
Guida interfaccia. Procedura: `docs/operations/desktop-postgres-backups.md`.

### Indicatori di caricamento (#935)

Le pagine e gli elenchi che si aprono mostrano sagome della forma del contenuto
(righe con riquadro da 40 px e due linee, oppure barre di testo) invece di una
rotella al centro; la pagina non «salta» all'arrivo dei dati. Lo spinner piccolo
resta solo dentro i pulsanti occupati e le chat mostrano tre puntini mentre il
counselor risponde. Con «riduci movimento» attivo le animazioni si fermano.
Nessuna modifica ai dati né alla Guida interfaccia.

### Due soli raggi (#932)

Tutta l'interfaccia usa due raggi: `rounded-control` per pulsanti, campi,
selettori, aree di testo e linguette, `rounded-card` per riquadri, sezioni,
elenchi, immagini e finestre; `rounded-full` resta per avatar e puntini. Le
classi generiche `rounded`, `rounded-md`, `rounded-lg`, `rounded-xl` e
`rounded-2xl` non compaiono più fuori dall'area amministratore, così la forma di
un controllo non dipende più dal file. Dall'audit di novembre (#963) anche le
pagine e i pannelli dell'amministrazione seguono gli stessi due raggi: restano
solo `rounded-full` e due varianti direzionali `rounded-t-xl`/`rounded-t-2xl`
nei dialoghi scritti a mano (`PromptMap`, `CreateInstrumentDialog`). Nessuna
modifica ai dati né alla Guida interfaccia.

### Chat e percorso guidato sul look piatto (#962)

La presentazione iniziale elenca Primi passi / Riprendi il filo, Analisi questionari, Percorsi guidati e
Area personale come voci piatte con immagine, titolo e descrizione, come le home
delle aree: l'intera voce è il comando, senza riquadri né il link «Apri…» separato.
Nell'inserimento dei punteggi ogni fattore è una riga con filetto e i gruppi hanno
un solo colore con il loro nome, senza l'arcobaleno viola/ciano/verde. Nelle chat
(guidata, libera, IDEA) le etichette di sistema non sono più pillole in maiuscolo,
i pulsanti di scelta e le risposte rapide arrivano a 44 px e i colori passano dai
token del tema, così il tema scuro non dipende più dal remap. Nessuna modifica a
dati, flussi o Guida interfaccia.

### Micro-chat dei Cambiamenti sulle primitive condivise

La chat di riflessione di `/profilo/cambiamenti` usa le stesse parti delle altre
chat: l'intestazione interna porta il nome dello strumento, le risposte e i
messaggi dell'utente sono bolle del tema con Markdown unico (tabelle, codice e
diagrammi come altrove), l'attesa mostra i tre puntini con l'etichetta e l'invio
funziona con Invio (Maiusc+Invio va a capo). Il trascritto è annunciato come
registro della conversazione, scorre solo se si è già in fondo e resta dentro la
scheda piatta con altezza contenuta; gli errori compaiono come avviso, non come
testo della risposta. Sotto le risposte ci sono 👍/👎, registrati con lo stesso
meccanismo di feedback delle altre chat. Nessuna modifica ai dati della
riflessione.

### Controlli automatici del frontend (#982, #773)

A ogni modifica del frontend la verifica su GitHub controlla ora anche i tipi
(`tsc`) e i test Node senza browser, oltre a lingue e ESLint. I caricamenti al
montaggio di Chat/QSA/entry, dell'Area docente, dell'Area personale e dei
pannelli di Amministrazione usano i pattern React 19 (`useClientValue`, reset
durante il render e `.then()` con guardia nell'effetto) e portano la soglia
`ESLINT_MAX_ERRORS` della CI a 0 (#773). Nessuna modifica visibile all'app, ai
dati o alla Guida interfaccia.

### Pulizia di file e immagini non usati (#1003)

Sono stati rimossi i file del frontend non più importati da nessuna pagina
(`PersonalAreaEntry`, `GroupAssignments`, `QuestionnaireIcon`,
`guide-institutes`, `AnalysisModeSelector`, `VisualPersonalTransfer`) e le
immagini di `frontend/public/images/` che non erano citate né dal codice né
dalla documentazione (le cartelle `onboarding`, `minimal`, `stylized`,
`functional` e dieci PNG della piattaforma). Il file SQLite vuoto
`backend/app.db` non è più versionato. Nessuna modifica visibile all'app, ai
dati o alla Guida interfaccia; i prompt per le copertine di classe generate con
IA sono ora interamente in inglese.

### Python 3.12 nell'immagine backend (#981)

L'immagine backend usa Python 3.12 come default (`PYTHON_BASE_IMAGE` in
`backend/Dockerfile`, sovrascrivibile con `COUNSELORBOT_PYTHON_BASE_IMAGE` in
entrambi i Compose). Il codice importa `datetime.UTC`, disponibile da Python 3.11:
con il vecchio default 3.10 una nuova installazione non riusciva ad avviare il
backend. Nessuna modifica a funzioni, dati o Guida interfaccia; un deploy già in
esecuzione resta valido finché non si ricostruisce l'immagine.

**Copertina di classe e memoria di sessione protette (#999).** `GET /groups/{id}/image` richiede l'accesso e risponde solo a iscritti, docenti proprietari o con cui la classe e condivisa e amministratori (404 agli altri), con `Cache-Control: private`. `GET /memory/user/{session_id}` risponde solo al proprietario della sessione (403 altrimenti). `GET /groups/info` e rimossa: nessuna schermata la usava. Nessuna modifica alla Guida interfaccia ne ai dati; il deploy richiede solo il backend.

### Integrità dei dati di classe (#1000)

«Elimina classe» cancella ora la classe e tutto ciò che è collegato: iscrizioni,
note docente, condivisioni con altri docenti, link per il consiglio di classe,
voci del catalogo obiettivi e assegnazioni della classe, percorsi, forum,
incontri, codici di abbinamento e studenti locali (profilo desktop, prima davano
errore 500), immagine di copertina. Gli obiettivi personali condivisi con la
classe restano agli studenti (perdono solo il collegamento) e i taccuini degli
profili studenti di prova perdono la classe dall'elenco. La finestra di conferma elenca
cosa viene cancellato, nelle sei lingue. Con piani di somministrazione collegati
l'eliminazione resta bloccata (409): «Disattiva» resta l'azione normale.

Uno studente risulta iscritto una sola volta per classe: all'avvio la migrazione
`20261116_class_data_integrity` unisce le iscrizioni doppie tenendo la più vecchia
e aggiunge il vincolo unico `(group_id, username)`; due ingressi contemporanei
non creano più righe doppie. I destinatari del catalogo obiettivi
(`goal_catalog_targets`) non ammettono più doppioni né righe senza destinatario.

### Proposte di aggiornamento dei prompt di fabbrica (#776)

All'avvio dell'applicazione i prompt mai personalizzati (`factory_owned`) si
aggiornano automaticamente al nuovo testo di fabbrica conservando le versioni
precedenti in `prompt_revisions`. Quando una release cambia il testo di fabbrica
di un prompt personalizzato (o non ancora allineato), in **Amministrazione ›
Salute dei prompt** compare un contatore delle proposte in sospeso e l'elenco
delle proposte con diff rispetto al testo attuale e tre azioni: **Accetta**,
**Ignora** o **Unisci a mano**. Le proposte ignorate o unite manualmente
restano nascoste per quella specifica versione di fabbrica (tabella
`prompt_factory_proposal_dismissals`) e riappaiono automaticamente quando una
release successiva modifica di nuovo il testo di fabbrica. Il pannello
**Allinea prompt di fabbrica** resta nella stessa pagina come azione multipla
sincronizzata con le proposte. Nessuna modifica alla Guida interfaccia; il
deploy crea la nuova tabella via `create_all`.

### Prompt di primo e secondo livello (#778)

Nel registro dei prompt (`backend/prompt_registry.py`) ogni prompt dichiara un
livello (`1` o `2`):
- **1° livello (Nucleo):** contratto del turno, regole di privacy/sicurezza,
  direttive di lingua e qualità, segnali tecnici di avanzamento passo.
- **2° livello (Contenuti e tono):** istruzioni degli step, tono, contesti e
  contenuti specifici.

Nessun prompt è bloccato, ma in **Amministrazione › Salute dei prompt** il livello
è mostrato sulle schede, nel catalogo e nelle proposte; modificare o unire a mano
un prompt di 1° livello richiede una doppia conferma con avviso esplicito sulle
conseguenze (`confirm_first_level`). Nessuna modifica ai dati o alla Guida
interfaccia.

### Regole comuni dei prompt in una sola sede (#57)

Le regole valide in ogni turno (una sola domanda, formato visibile, spiegazioni
solo su richiesta, niente teorie non richieste, niente disclaimer difensivi)
vivono una sola volta nel contratto di turno. I contratti di fase — facilitazione
metacognitiva, auto-interrogazione, obiettivo — e la chat libera non le ripetono
più: aggiungono solo ciò che è specifico della fase. Gli step conservano
obiettivi, domande, fattori e vincoli propri. L'effetto visibile è solo nella
**Salute dei prompt**: il testo di fabbrica della chat libera cambia e, sulle
istanze che lo avevano personalizzato, compare come proposta #776 da accettare,
ignorare o unire; i prompt mai personalizzati si aggiornano da soli. Il confronto
statico prima/dopo di token e istruzioni è in
[`docs/prompting/shared-directives-57.md`](../prompting/shared-directives-57.md).

### Una domanda per tappa, all'apertura (#1201)

Nelle chat guidate di QSA, QPCC, Savickas e «Pensare al futuro» ogni tappa porta
una sola domanda, all'apertura. I turni successivi restituiscono ciò che è
emerso senza rilanci, domande di controllo o domande finali; le letture dei
fattori chiudono collegando la lettura alle parole dello studente senza
domanda, e le sintesi non chiudono con una domanda di riflessione. Restano le
domande necessarie: l'accordo iniziale, la scelta nei passi «Strategie e
consigli» e i chiarimenti chiesti dalla persona. I testi di fabbrica delle nuove
installazioni sono già allineati; sulle installazioni esistenti le righe si
allineano con una revisione registrata, senza toccare i prompt personalizzati.
La chiave sperimentale `no_follow_up` resta disponibile per aggiungere il
blocco esplicito del bilancio delle domande.

### Una domanda per tappa dietro interruttore (#1160)

Esiste una direttiva di prova `no_follow_up` (`backend/experimental_directives.py`),
spenta per default: finché la configurazione `experimental_directives` è vuota i
prompt restano identici. Accesa, il contratto del turno tiene la domanda di tappa
solo all'apertura e vieta la domanda finale nei turni successivi; accordi e passi
«Strategie e consigli» restano invariati e i prompt di passo personalizzati non
vengono riscritti. Le risposte rapide di QSA, QSAr, ZTPI e QPCS si accendono con
la stessa chiave, letta da `/qsa/guided-ui-texts`. La misura prima/dopo con chat gemelle e le
soglie sono in
[`docs/plans/2026-12-09-tappe-a-scelta-e-rilancio.md`](../docs/plans/2026-12-09-tappe-a-scelta-e-rilancio.md)
(§8).

### Modalità maintainer per promozione a testo di fabbrica (#777)

Sulle sole istanze configurate esplicitamente come istanza maintainer
(`PROMPT_MAINTAINER_MODE=true` e token GitHub valido), i prompt modificabili
che differiscono dal default di fabbrica mostrano in **Amministrazione › Salute
dei prompt** l'azione **«Rendi testo di fabbrica»**, che apre una Pull Request su
GitHub (`POST /api/admin/prompt-health/promote-factory`) aggiornando il relativo
file in `backend/prompts/*.md` o `backend/prompt_config.py`. Sulle istanze
distribuite i testi di fabbrica restano in sola lettura e l'azione non compare.

### Suggerimenti al progetto dai prompt personalizzati (#779)

In **Amministrazione › Salute dei prompt**, per ogni prompt modificabile che
differisce dal testo di fabbrica è disponibile l'azione **«Suggerisci al
progetto»** (`POST /api/admin/prompt-health/suggest`), utilizzabile sia dalla
scheda del prompt sia dal confronto affiancato. L'amministratore inserisce la
motivazione e invia chiave, nome dell'istanza e diff al maintainer tramite
email (impostazioni SMTP dell'istanza) oppure come issue GitHub; il testo di
fabbrica resta invariato finché il maintainer non accetta la proposta.

### Stabilità dell’header sorgente AI e badge di ruolo (#911)

Il componente `HeaderAISource` (`frontend/src/components/layout/HeaderAISource.tsx`)
valida ora la forma della risposta di `/api/me/ai-source` (`isAISource`) prima di
mappare il badge di ruolo, evitando errori di runtime sull'intera pagina in caso
di payload inattesi; il commento in `RoleBadge.tsx` è stato riscritto per non
introdurre selettori Tailwind non validi in modalità dev.

### Avvio su database esistenti: copertina delle classi

All'avvio, la colonna `student_groups.image_url` (copertina della classe) viene
aggiunta da una migrazione dedicata e idempotente
(`backend/migrations/20261128_student_group_image_url.py`) eseguita prima di ogni
altra migrazione. Le migrazioni successive leggono le classi tramite ORM: su un
database creato prima delle copertine, la prima lettura non fallisce più per la
colonna mancante.

### Profilo di ragionamento per inkling-2-mini

Il modello locale `inkling-2-mini` (Ollama), che dal 29/11/2026 sostituisce
`muse-glimmer` sui counselor locali, ha un profilo di ragionamento dedicato in
`backend/reasoning_profiles.py`. Come per muse-glimmer, il budget di output
riserva spazio alla risposta visibile anche quando il pensiero è spento, così la
risposta non arriva vuota.

### Guida funzionalità a estratti per Primi passi / Riprendi il filo e Assistente

La Primi passi / Riprendi il filo e l'Assistente (base `counselorbot`) non inviano più al modello
l'intera guida delle funzionalità, ormai troppo grande per i modelli locali
(circa 125.000 token stimati contro un tetto di 10.000): ogni richiesta riceve
solo le sezioni più pertinenti alla domanda e agli ultimi messaggi dello
studente, entro circa 2.500 token. Se nessuna sezione corrisponde, si usa
l'apertura di «Primi passi / Riprendi il filo, Assistente e Guida». Gli estratti stanno in un blocco
`[PLATFORM REFERENCE]` delle istruzioni; quando nemmeno l'estratto entra nel
contesto del modello, il blocco viene tolto per intero prima dello storico,
mentre il contesto della piattaforma configurato resta. Nell'Assistente la
guida resta citata come fonte. La selezione è lessicale: una domanda in una
lingua diversa da quella della guida trova meno corrispondenze.

### Sintesi e pausa senza domanda di rilancio (interruttore `hold_no_question`, dicembre 2026)

Nelle chat guidate, quando lo studente chiede solo un riassunto o una pausa, la
risposta può chiudersi senza l'ultima domanda di rilancio. La regola è un
interruttore sperimentale della config `experimental_directives`, spento per
default: con l'interruttore spento il testo resta identico a prima. Acceso, il
server toglie solo l'ultima frase della sintesi se è interrogativa, mai l'unica
frase e mai un punto interrogativo che sta dentro una citazione o a metà testo;
lo streaming consegna già pulito il testo nel frame finale. Non tocca gli altri
turni della chat né le domande necessarie (accordo iniziale, chiarimenti).
