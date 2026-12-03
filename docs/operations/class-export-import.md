# Esportare e importare classi tra istanze (script da riga di comando)

Due script spostano le classi da un'istanza di CounselorBot a un'altra (es. dal Mac
portatile al server ai4educ), senza copiare il database: `scripts/export_classes.py`
scrive un pacchetto verificabile, `scripts/import_classes.py` lo importa con anteprima.
Sono una soluzione da amministratore in attesa dell'export/import dall'interfaccia (#1075).

Gli script non importano moduli del backend: leggono le tabelle con la reflection di
SQLAlchemy dal `DATABASE_URL` del container, quindi funzionano anche se le due istanze
hanno versioni leggermente diverse (le colonne che la destinazione non ha vengono ignorate).

## Cosa viene trasferito

| Dato | Note |
|---|---|
| Classi (`student_groups`) | Nome, scuola, livello, descrizione, metodologie, proprietario. Senza istituto. L'immagine caricata dal docente non viene trasferita (quella predefinita sì). |
| Impostazioni (`class_settings`) | Senza counselor disattivati/predefiniti: gli id cambiano tra istanze. |
| Iscritti (`group_memberships`) | Username abbinati con `users_mapping.csv`. |
| Piani (`administration_plans`) | Senza istituto e senza credenziali d'istituto. |
| Percorsi e passi (`class_paths`, `class_path_steps`) | Passi rimossi esclusi. I passi incontro, forum e compito non vengono importati: l'import li elenca da ricreare a mano. |
| Risultati (`questionnaire_results`) | Tutti i risultati degli iscritti, con data e punteggi originali, collegati ai nuovi piani. |
| Nomi ed email (`user_display_names`) | Solo se mancano sulla destinazione. |

Non vengono trasferiti: chat, taccuino, obiettivi, linea del tempo, note del docente,
avanzamento dei percorsi, incontri, forum, consiglio di classe.

Il pacchetto contiene dati personali (email, risultati): va trasferito con `scp` o
supporto fisico, non via email in chiaro, e cancellato dopo l'import.

## 1. Export (istanza di origine)

Il container backend è `counselorbot_backend` nell'installazione standard e
`counselorbot-portable-counselorbot-backend-1` nella portable (`docker ps` per verificare).

```bash
B=counselorbot_backend
docker cp scripts/export_classes.py $B:/tmp/export_classes.py
docker exec $B python -I /tmp/export_classes.py /tmp/classi-export   # --group ID per una sola classe
docker cp $B:/tmp/classi-export ./counselorbot-classi
docker exec $B rm -rf /tmp/classi-export /tmp/export_classes.py
cp scripts/import_classes.py counselorbot-classi/
zip -r counselorbot-classi.zip counselorbot-classi
```

Il pacchetto contiene `data.json` (letto dall'import), `users_mapping.csv` e le copie
leggibili `classi.csv`, `iscritti.csv`, `percorsi.csv`, `risultati.csv`.

## 2. Abbinamento delle persone

In `users_mapping.csv` la colonna `target_username` è lo username della persona
**sull'istanza di destinazione**, precompilato uguale all'origine:

- username diverso sulla destinazione: scrivi quello nuovo;
- persona da non importare: svuota `target_username` (iscrizioni e risultati esclusi);
- docente proprietario svuotato: la sua classe non viene importata.

Con Excel/LibreOffice salva come CSV UTF-8 con la virgola, senza cambiare le intestazioni.

## 3. Import (istanza di destinazione)

Backup consigliato:

```bash
docker exec counselorbot_postgres sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > backup-prima-import-classi.sql
```

Anteprima (esegue tutto e poi fa rollback; un errore non lascia nulla nel database):

```bash
unzip counselorbot-classi.zip
docker cp counselorbot-classi counselorbot_backend:/tmp/classi
docker exec counselorbot_backend python -I /tmp/classi/import_classes.py /tmp/classi
```

Dopo una correzione di `users_mapping.csv` ricopia il file e rilancia l'anteprima:

```bash
docker cp counselorbot-classi/users_mapping.csv counselorbot_backend:/tmp/classi/users_mapping.csv
```

Import vero e pulizia:

```bash
docker exec counselorbot_backend python -I /tmp/classi/import_classes.py /tmp/classi --apply
docker exec counselorbot_backend rm -rf /tmp/classi
```

L'output riporta i conteggi (creati, già presenti, esclusi) e le azioni manuali.

## Reimport e collisioni

Rilanciare `--apply` non duplica: classi e piani con stesso codice e nome, iscrizioni
esistenti, percorsi con lo stesso titolo nella classe già importata e risultati identici
(persona, tipo, data, punteggi) vengono saltati. Se il codice di una classe o di un piano
è già usato da un altro oggetto, l'import assegna un codice nuovo e lo segnala: in quel
caso non rilanciare `--apply`, perché l'oggetto verrebbe creato di nuovo.

## Dopo l'import

- Rigenera e ricondividi i link d'invito: quelli vecchi puntano all'istanza di origine.
- Ricrea i passi incontro/forum/compito elencati e ricarica le immagini delle classi.
- Ricollega i piani all'istituto dall'area admin se servono le credenziali di
  competenzestrategiche.it.

## Verifica fatta

Prova del 3/12/2026 con i dati di counselorbot.labform.net (4 classi, 11 iscrizioni,
3 piani, 3 percorsi, 44 risultati) su un PostgreSQL 15 temporaneo con lo schema di
produzione: anteprima, import, reimport senza duplicati, username rinominato, persona
esclusa, codice classe già occupato.
