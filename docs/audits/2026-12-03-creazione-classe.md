# Audit — Creazione della classe (issue #1084)

Data: 2026-12-03 · Branch: `docs/audit-creazione-classe` · Base: `origin/main` `c66a9c31`
Ambito: sola lettura del codice; nessuna modifica applicativa. La chat del 30/11 non
indica il punto di blocco: qui si documenta il flusso e si isolano gli attriti probabili.
Verifica eseguita: `python3 -m pytest backend/tests/test_class_covers.py::test_student_group_image_url_model_and_create -q` → 1 passed.

## Flusso attuale, passo per passo

1. **Ingresso.** Area docenti → «Gruppi e classi» (`frontend/src/lib/teacher-area.ts:9`); la pagina `/docente/classi` monta `GroupsPanel` (`frontend/src/app/docente/classi/page.tsx:4-7`). Lo stesso pannello è riusato in `/admin?tab=groupsClasses` (`frontend/src/app/admin/page.tsx:311`) e nella pagina istituto (`frontend/src/components/teacher/InstitutesPanel.tsx:164`).
2. **Permessi di area.** Il client ammette admin, docenti e ricercatori (`frontend/src/components/teacher/useTeacherAccessState.ts:9-20`; `frontend/src/lib/roles.ts:27-29`). Il backend richiede `get_current_plan_manager` (`backend/routes/groups.py:681`; `backend/auth.py:269-277`), che accetta admin, ricercatori o gruppi con marcatore docente (`backend/auth.py:50,264-266`).
3. **Elenco.** `GroupsPanel` legge `GET /api/admin/groups` (`frontend/src/components/admin/GroupsPanel.tsx:35`); la visibilità è classi proprie o condivise, tutte per l'admin (`backend/group_visibility.py:72-89`). Il pulsante «Nuovo gruppo o classe» resta disabilitato finché l'elenco non è caricato (`GroupsPanel.tsx:115-121`).
4. **Form di creazione.** Campi: nome (`classLayoutText`), scuola/ente libero, fascia (Secondaria/Università/Adulti), istituto (`GroupsPanel.tsx:126-178`). I testi stanno in `frontend/src/components/teacher/class-group-texts.ts:4-18` e `frontend/src/lib/i18n-class-layout.ts:1-9`. Fascia e istituto hanno spiegazioni solo nel tooltip `title` (`GroupsPanel.tsx:151,167`). Gli istituti vengono da `GET /teacher/institutions` (`GroupsPanel.tsx:52-54`; `frontend/src/lib/referrals-api.ts:68-71`).
5. **Invio.** Validazione client solo nome non vuoto (`GroupsPanel.tsx:72,182`); payload `{name, school, school_level, institution_id}` (`GroupsPanel.tsx:79-84`). Il codice classe non è scelto dal docente: lo genera il server.
6. **Creazione server.** `POST /admin/groups` (`backend/routes/groups.py:678-708`): nome obbligatorio 400; codice automatico `GR-XXXXXX` (`:84-91`); formato codice 400; codice duplicato 409; istituto non abilitato 403 (`:692-693`; `backend/institution_access.py:37-43`); fascia validata su `secondaria|universita|adulti` (`:125-133`; `backend/reading_audience.py:18`); immagine validata; owner = utente corrente; commit.
7. **Errore.** Qualunque risposta non 2xx, errore di rete o JSON non valido diventa `texts.error` (`GroupsPanel.tsx:86-101`), cioè «Operazione non riuscita.» (`class-group-texts.ts:40`, equivalente nelle sei lingue). Il messaggio è un `<p>` senza `role="alert"` (`GroupsPanel.tsx:204`) e non indica il campo.
8. **Dopo la creazione.** Nessuna conferma: redirect immediato all'hub classe (`GroupsPanel.tsx:88-95`), che ricarica elenco e impostazioni (`frontend/src/components/teacher/ClassSettingsPage.tsx:402-437`).
9. **Invito studenti.** Nell'Overview: codice copiabile, link invito, inviti email e inviti colleghi (`frontend/src/components/teacher/ClassPeopleSection.tsx:45-99`). Il link viene da `GET /admin/groups/{id}/share-link` (`backend/routes/groups.py:1544-1562`; `frontend/src/lib/use-class-share-link.ts:15-39`). Con auth locale il blocco diventa abbinamento dispositivi (`ClassPeopleSection.tsx:58-61`). Gli inviti email sono righe pendenti + `mailto`, non un invio dal server (`backend/routes/groups.py:1104-1137`).
10. **Contesto e percorsi.** Il contesto classe si compila dopo, in «Anagrafica» (`frontend/src/components/teacher/ClassOverviewTab.tsx:280-440`); i piani operativi nascono dalla tab dedicata (`frontend/src/components/teacher/ClassPathsTab.tsx:1132-1180`). I permessi di dettaglio: tutor in sola lettura, owner/admin gestiscono (`frontend/src/components/teacher/class-group-types.ts:23-33`).

## Punti di attrito probabili

- **A. Errore unico e non annunciato (impatto alto, prova certa).** Ogni fallimento del POST mostra solo «Operazione non riuscita.» (`GroupsPanel.tsx:86-101,204`; `class-group-texts.ts:40`). Copre 400 nome, 403 istituto, 409/422 e 5xx. Il docente non sa se riprovare, correggere un campo o chiedere aiuto.
- **B. «Scuola, università o ente» e «Istituto» sembrano lo stesso dato (impatto alto).** Due campi opachi e affini (`GroupsPanel.tsx:137-178`; testi `class-group-texts.ts:8-9,16`); le differenze sono solo tooltip (`:151,167`). Chi non ha ancora aderito a un istituto vede il menu con il solo «Nessun istituto» e può credere che il campo sia obbligatorio.
- **C. Istituti non caricati in silenzio (impatto medio).** `fetchTeacherInstitutions().catch(() => setInstitutions([]))` (`GroupsPanel.tsx:52-54`) nasconde 403/5xx. Con un ricercatore l'endpoint risponde 403 per costruzione (`institution_access.py:15-18` contro `auth.py:272`) e il menu resta vuoto senza spiegazione.
- **D. Nomi duplicati ammessi (impatto medio).** Il server controlla solo il codice (`groups.py:684-691`); due classi «3B» coesistono e in elenco si distinguono solo per codice/altro (`GroupsPanel.tsx:230-236`). Rischio di creazioni doppie dopo un errore percepito (vedi A).
- **E. Creazione legata al caricamento dell'elenco (impatto medio-basso, prova certa).** Se `GET /api/admin/groups` fallisce, «Nuovo» e «Crea» restano disabilitati (`GroupsPanel.tsx:117,182`) e l'unica via è «Riprova» (`:206-216`). Il POST non dipende dall'elenco: il docente non può creare nemmeno se il solo elenco è rotto.
- **F. Link invito vuoto senza stato (impatto medio, bug registrato).** `useClassShareLink` parte e fallisce con `webLink: ''` (`use-class-share-link.ts:16-34`); `ClassShareLinkBlock` mostra l'etichetta «Link invito» ma, senza link e senza `missingTunnel`, non rende né input né errore (`frontend/src/components/teacher/ClassShareLinkBlock.tsx:33-63`). Lo stesso link vuoto finisce nel corpo dell'invito email (`ClassPeopleSection.tsx:30`).
- **G. Dopo «Crea» nessun riscontro (impatto basso-medio).** Redirect diretto in un hub con nove tab (`ClassSettingsPage.tsx:438`); codice e invito stanno sotto (`ClassPeopleSection.tsx:45-99`). Chi si aspettava una conferma può non riconoscere la classe appena creata.
- **H. Fascia senza «primaria» (da confermare).** Le opzioni sono solo secondaria/università/adulti (`GroupsPanel.tsx:155-158`; `reading_audience.py:18`). Un docente di primaria non trova la propria fascia e il tooltip non dice cosa scegliere (`class-group-texts.ts:15`).

## Proposte, ordinate per impatto/costo

1. **Mappare gli errori di creazione** (basso costo, impatto alto): messaggio localizzato per 400/403/409/422/5xx, `role="alert"`, focus sul campo, form conservato. Risolve A e rende diagnosticabile il report del docente.
2. **Chiarire scuola vs istituto** (costo basso-medio, impatto alto): testo visibile «Scuola/ente (testo libero)» e «Istituto registrato (opzionale)»; se la lista è vuota, spiegare come aderire a un istituto e offrire il link alla pagina Istituti. Copre B e C.
3. **Conferma e prossimo passo dopo la creazione** (costo basso-medio, impatto medio): banner «Classe creata», codice/link in evidenza e azione «Invita studenti» prima delle altre tab. Riduce G e gli inviti a vuoto.
4. **Sbloccare la creazione dall'elenco** (basso costo, impatto medio): mostrare il form anche con elenco in errore e usare il POST indipendente, lasciando il retry per la sola lista. Copre E.
5. **Avviso nomi duplicati** (basso costo): confronto client con l'elenco già caricato, non bloccante; eventualmente vincolo per owner lato server. Copre D.
6. **Stato loading/errore del link invito** (basso costo): spinner, messaggio con riprova e fallback `origin + /gruppo?g=CODICE` quando `/share-link` non risponde. Copre F.

## Domande per il docente

1. In quale punto si è fermato: prima di premere «Crea», dopo il click, o nella pagina della classe?
2. Che testo ha visto? «Operazione non riuscita.» oppure un altro messaggio/errore del browser?
3. La classe è stata creata lo stesso (compare in elenco, anche doppia) o non c'è?
4. Usava l'app desktop del docente (`teacher-pc`, link di abbinamento) o il sito normale? Su quale browser/dispositivo?
5. Voleva collegare un istituto? Il suo istituto compariva nel menu «Istituto»?
6. Che tipo di classe era (secondaria, università, adulti, primaria) e doveva subito invitare studenti?

## Bug registrati

- `b8876005-5e68-4f3e-8e99-ebf1ca9a86c2` — errore di creazione sempre generico e non annunciato (sospetto, Diario locale; `sync: not-linked`).
- `f4a95285-ee6d-4f7e-8240-95fa64da1128` — link invito vuoto senza stato durante caricamento/errore (sospetto, Diario locale; `sync: not-linked`).
- Bug non registrati: nessuno.
