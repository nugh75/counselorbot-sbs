# Direttive condivise: una sola sede (#57)

Confronto **statico prima/dopo** della consolidazione delle regole comuni dei
prompt: prima duplicavano tra contratto di turno e contratti di fase; ora vivono
una sola volta nel contratto di turno. Gli step conservano obiettivi, domande,
fattori e vincoli propri. Nessuna chiamata LLM.

## Metodo

- **Assemblatore**: lo stesso percorso di runtime, `build_prompt_audit` (via
  `prepare_chat_turn`), con testi di fabbrica seminati nel DB; nessun modello,
  nessun recupero, nessuna cronologia.
- **Token**: `backend.model_context.estimate_tokens` (`ceil(byte UTF-8 / 3) + 8`),
  la stima conservativa già usata dal repo per i budget di contesto. Non è un
  tokenizer del modello: i valori servono al confronto, non a un conteggio esatto.
- **Perimetro**: 101 turni d'ingresso (tutti gli step attivi dei 12 strumenti) ×
  6 lingue, senza knowledge e senza cronologia; più la chat libera.
- **Riproduzione**: per ogni strumento, step e lingua si costruisce l'envelope con
  `build_prompt_audit` su un DB seminato dai testi di fabbrica (come nei test), si
  sommano i token dei turni d'ingresso e si contano le frasi comuni; il confronto
  non chiama alcun modello.

## Cosa è cambiato nei testi

Il contratto di turno (`backend/prompt_contract.py`, livello 1) è l'unica sede
delle regole comuni: una sola domanda per turno, formato visibile, spiegazioni
solo su richiesta, divieto di teorie non richieste, divieto di disclaimer
difensivi/moralistici. I contratti di fase — facilitazione metacognitiva,
auto-interrogazione, fuoco sull'obiettivo — aggiungono solo ciò che è proprio
della fase: esplorare azioni e conseguenze, profondità flessibile, costruire un
obiettivo unico, stato del filo riflessivo. La chat libera (`prompt_free_chat`,
livello 2) non ripete più le regole già dette dal suo contratto di livello 1.

Nessun testo personalizzato è stato riscritto: per i prompt di fabbrica la
propagazione passa dal meccanismo #776 (aggiornamento automatico se mai
personalizzato, altrimenti proposta con diff in **Salute dei prompt**). Il
vecchio hash del prompt della chat libera è registrato in
`backend/prompt_factory_legacy.json`.

## Token: somma dei turni d'ingresso per strumento e lingua

Celle: `prima → dopo (Δ, % )`. La somma è su tutti gli step attivi dello
strumento (esclusi i turni di follow-up e di consiglio).

| Strumento | Italiano | Inglese | Spagnolo | Francese | Tedesco | Svedese |
|---|---:|---:|---:|---:|---:|---:|
| **QSA** | 81059 → 77701 (-3358, -4.1%) | 81006 → 77647 (-3359, -4.1%) | 81133 → 77773 (-3360, -4.1%) | 81190 → 77831 (-3359, -4.1%) | 81081 → 77721 (-3360, -4.1%) | 81064 → 77704 (-3360, -4.1%) |
| **QSAr** | 69337 → 66392 (-2945, -4.2%) | 69295 → 66349 (-2946, -4.3%) | 69416 → 66470 (-2946, -4.2%) | 69430 → 66485 (-2945, -4.2%) | 69344 → 66401 (-2943, -4.2%) | 69388 → 66445 (-2943, -4.2%) |
| **ZTPI** | 48710 → 48191 (-519, -1.1%) | 48720 → 48201 (-519, -1.1%) | 48736 → 48217 (-519, -1.1%) | 48734 → 48215 (-519, -1.1%) | 48740 → 48220 (-520, -1.1%) | 48725 → 48206 (-519, -1.1%) |
| **SAVICKAS** | 54117 → 51603 (-2514, -4.6%) | 54111 → 51594 (-2517, -4.7%) | 54122 → 51605 (-2517, -4.7%) | 54132 → 51616 (-2516, -4.6%) | 54114 → 51597 (-2517, -4.7%) | 54104 → 51590 (-2514, -4.6%) |
| **EVENTO_STUDIO** | 50661 → 50526 (-135, -0.3%) | 50644 → 50509 (-135, -0.3%) | 50668 → 50533 (-135, -0.3%) | 50700 → 50565 (-135, -0.3%) | 50679 → 50544 (-135, -0.3%) | 50672 → 50537 (-135, -0.3%) |
| **EVENTO_PROFESSIONALE** | 50679 → 50544 (-135, -0.3%) | 50662 → 50527 (-135, -0.3%) | 50685 → 50550 (-135, -0.3%) | 50718 → 50583 (-135, -0.3%) | 50697 → 50562 (-135, -0.3%) | 50690 → 50555 (-135, -0.3%) |
| **OBIETTIVO_STUDIO** | 38691 → 38031 (-660, -1.7%) | 38692 → 38032 (-660, -1.7%) | 38681 → 38021 (-660, -1.7%) | 38703 → 38043 (-660, -1.7%) | 38692 → 38032 (-660, -1.7%) | 38694 → 38034 (-660, -1.7%) |
| **OBIETTIVO_DOCENZA** | 39451 → 38791 (-660, -1.7%) | 39457 → 38797 (-660, -1.7%) | 39438 → 38778 (-660, -1.7%) | 39471 → 38811 (-660, -1.7%) | 39438 → 38778 (-660, -1.7%) | 39446 → 38786 (-660, -1.7%) |
| **QPCS** | 66655 → 63724 (-2931, -4.4%) | 66651 → 63720 (-2931, -4.4%) | 66667 → 63737 (-2930, -4.4%) | 66664 → 63734 (-2930, -4.4%) | 66634 → 63702 (-2932, -4.4%) | 66633 → 63702 (-2931, -4.4%) |
| **QPCC** | 70076 → 67146 (-2930, -4.2%) | 70069 → 67139 (-2930, -4.2%) | 70085 → 67156 (-2929, -4.2%) | 70083 → 67155 (-2928, -4.2%) | 70068 → 67137 (-2931, -4.2%) | 70075 → 67144 (-2931, -4.2%) |
| **QAP** | 54853 → 52336 (-2517, -4.6%) | 54850 → 52333 (-2517, -4.6%) | 54865 → 52348 (-2517, -4.6%) | 54867 → 52352 (-2515, -4.6%) | 54834 → 52319 (-2515, -4.6%) | 54840 → 52323 (-2517, -4.6%) |
| **IDEA** | 46759 → 46639 (-120, -0.3%) | 46754 → 46634 (-120, -0.3%) | 46759 → 46639 (-120, -0.3%) | 46756 → 46636 (-120, -0.3%) | 46746 → 46626 (-120, -0.3%) | 46754 → 46634 (-120, -0.3%) |

Totale su tutti gli strumenti:

| Lingua | Prima | Dopo | Δ | Δ% |
|---|---:|---:|---:|---:|
| Italiano | 671048 | 651624 | -19424 | -2.89% |
| Inglese | 670911 | 651482 | -19429 | -2.90% |
| Spagnolo | 671255 | 651827 | -19428 | -2.89% |
| Francese | 671448 | 652026 | -19422 | -2.89% |
| Tedesco | 671067 | 651639 | -19428 | -2.90% |
| Svedese | 671085 | 651660 | -19425 | -2.89% |

La riduzione è concentrata nei turni con un contratto di fase (≈414 token per
turno: facilitazione, interviste, strategie), nei passi Obiettivo (≈129) e nei
passi descrittivi/profilo (≈15). ZTPI, Evento e IDEA non hanno il contratto di
facilitazione e restano quasi invariati.

## Token per step (italiano)

<details><summary>Tabella completa dei 101 turni d'ingresso</summary>

| Strumento | Step | Prima | Dopo | Δ |
|---|---|---:|---:|---:|
| QSA | intro | 6715 | 6700 | -15 |
| QSA | cognitive | 6274 | 6259 | -15 |
| QSA | affective | 6372 | 6357 | -15 |
| QSA | sl-elaboration | 7441 | 7027 | -414 |
| QSA | sl-selfcontrol | 7997 | 7583 | -414 |
| QSA | sl-motivation | 7592 | 7178 | -414 |
| QSA | sl-emotions | 7424 | 7010 | -414 |
| QSA | sl-attribution | 7744 | 7329 | -415 |
| QSA | sl-social | 7535 | 7121 | -414 |
| QSA | sl-synthesis | 8329 | 7915 | -414 |
| QSA | sl-strategies | 7636 | 7222 | -414 |
| QSAr | qsar-intro | 6535 | 6520 | -15 |
| QSAr | qsar-cognitive | 5911 | 5896 | -15 |
| QSAr | qsar-affective | 5858 | 5843 | -15 |
| QSAr | qsar-processing | 7194 | 6779 | -415 |
| QSAr | qsar-selfcontrol | 7169 | 6755 | -414 |
| QSAr | qsar-motivation | 7136 | 6722 | -414 |
| QSAr | qsar-emotions | 7212 | 6798 | -414 |
| QSAr | qsar-attributions | 7200 | 6785 | -415 |
| QSAr | qsar-synthesis | 7676 | 7262 | -414 |
| QSAr | qsar-strategies | 7446 | 7032 | -414 |
| ZTPI | ztpi-intro | 6677 | 6662 | -15 |
| ZTPI | ztpi-t1 | 5881 | 5866 | -15 |
| ZTPI | ztpi-t2 | 5838 | 5823 | -15 |
| ZTPI | ztpi-t3 | 5848 | 5833 | -15 |
| ZTPI | ztpi-t4 | 5863 | 5848 | -15 |
| ZTPI | ztpi-t5 | 5639 | 5624 | -15 |
| ZTPI | ztpi-btp | 6013 | 5998 | -15 |
| ZTPI | ztpi-strategies | 6951 | 6537 | -414 |
| SAVICKAS | savickas-intro | 6541 | 6526 | -15 |
| SAVICKAS | savickas-patto | 6006 | 5991 | -15 |
| SAVICKAS | savickas-q1 | 6955 | 6541 | -414 |
| SAVICKAS | savickas-q2 | 6955 | 6541 | -414 |
| SAVICKAS | savickas-q3 | 6959 | 6545 | -414 |
| SAVICKAS | savickas-q4 | 6951 | 6537 | -414 |
| SAVICKAS | savickas-q5 | 6953 | 6539 | -414 |
| SAVICKAS | savickas-final | 6797 | 6383 | -414 |
| EVENTO_STUDIO | evstudio-intro | 6690 | 6675 | -15 |
| EVENTO_STUDIO | evstudio-patto | 6007 | 5992 | -15 |
| EVENTO_STUDIO | evstudio-evento | 5320 | 5305 | -15 |
| EVENTO_STUDIO | evstudio-fatto | 5350 | 5335 | -15 |
| EVENTO_STUDIO | evstudio-funzionato | 5318 | 5303 | -15 |
| EVENTO_STUDIO | evstudio-criticita | 5352 | 5337 | -15 |
| EVENTO_STUDIO | evstudio-rilettura | 5468 | 5453 | -15 |
| EVENTO_STUDIO | evstudio-prossima | 5406 | 5391 | -15 |
| EVENTO_STUDIO | evstudio-final | 5750 | 5735 | -15 |
| EVENTO_PROFESSIONALE | evprof-intro | 6686 | 6671 | -15 |
| EVENTO_PROFESSIONALE | evprof-patto | 6009 | 5994 | -15 |
| EVENTO_PROFESSIONALE | evprof-evento | 5322 | 5307 | -15 |
| EVENTO_PROFESSIONALE | evprof-fatto | 5353 | 5338 | -15 |
| EVENTO_PROFESSIONALE | evprof-funzionato | 5321 | 5306 | -15 |
| EVENTO_PROFESSIONALE | evprof-criticita | 5355 | 5340 | -15 |
| EVENTO_PROFESSIONALE | evprof-rilettura | 5471 | 5456 | -15 |
| EVENTO_PROFESSIONALE | evprof-prossima | 5409 | 5394 | -15 |
| EVENTO_PROFESSIONALE | evprof-final | 5753 | 5738 | -15 |
| OBIETTIVO_STUDIO | obbstudio-intro | 6481 | 6466 | -15 |
| OBIETTIVO_STUDIO | obbstudio-partenza | 6695 | 6566 | -129 |
| OBIETTIVO_STUDIO | obbstudio-livello | 6732 | 6603 | -129 |
| OBIETTIVO_STUDIO | obbstudio-piano | 6042 | 5913 | -129 |
| OBIETTIVO_STUDIO | obbstudio-verifica | 6047 | 5918 | -129 |
| OBIETTIVO_STUDIO | obbstudio-final | 6694 | 6565 | -129 |
| OBIETTIVO_DOCENZA | obbdocenza-intro | 6521 | 6506 | -15 |
| OBIETTIVO_DOCENZA | obbdocenza-partenza | 6813 | 6684 | -129 |
| OBIETTIVO_DOCENZA | obbdocenza-livello | 6827 | 6698 | -129 |
| OBIETTIVO_DOCENZA | obbdocenza-piano | 6118 | 5989 | -129 |
| OBIETTIVO_DOCENZA | obbdocenza-verifica | 6211 | 6082 | -129 |
| OBIETTIVO_DOCENZA | obbdocenza-final | 6961 | 6832 | -129 |
| QPCS | qpcs-intro | 7280 | 7265 | -15 |
| QPCS | qpcs-profilo | 6190 | 6175 | -15 |
| QPCS | qpcs-emozioni | 7767 | 7353 | -414 |
| QPCS | qpcs-comunicazione | 7883 | 7469 | -414 |
| QPCS | qpcs-volizione | 7841 | 7427 | -414 |
| QPCS | qpcs-apprendimento | 7892 | 7477 | -415 |
| QPCS | qpcs-fiducia | 7884 | 7469 | -415 |
| QPCS | qpcs-sintesi | 6994 | 6579 | -415 |
| QPCS | qpcs-strategie | 6924 | 6510 | -414 |
| QPCC | qpcc-intro | 8166 | 8151 | -15 |
| QPCC | qpcc-profilo | 6600 | 6585 | -15 |
| QPCC | qpcc-comunicazione | 7986 | 7572 | -414 |
| QPCC | qpcc-controllo | 7968 | 7554 | -414 |
| QPCC | qpcc-volizione | 7954 | 7540 | -414 |
| QPCC | qpcc-elaborazione | 7956 | 7541 | -415 |
| QPCC | qpcc-convinzioni | 7964 | 7549 | -415 |
| QPCC | qpcc-sintesi | 7759 | 7345 | -414 |
| QPCC | qpcc-strategie | 7723 | 7309 | -414 |
| QAP | qap-intro | 6875 | 6860 | -15 |
| QAP | qap-profilo | 5972 | 5957 | -15 |
| QAP | qap-preoccupazione | 7123 | 6709 | -414 |
| QAP | qap-controllo | 7114 | 6699 | -415 |
| QAP | qap-curiosita | 7114 | 6699 | -415 |
| QAP | qap-fiducia | 7117 | 6703 | -414 |
| QAP | qap-sintesi | 6616 | 6202 | -414 |
| QAP | qap-strategie | 6922 | 6507 | -415 |
| IDEA | idea-intro | 6347 | 6332 | -15 |
| IDEA | idea-statement | 5760 | 5745 | -15 |
| IDEA | idea-assumptions | 5749 | 5734 | -15 |
| IDEA | idea-evidence | 5747 | 5732 | -15 |
| IDEA | idea-alternatives | 5708 | 5693 | -15 |
| IDEA | idea-implications | 5700 | 5685 | -15 |
| IDEA | idea-question | 5737 | 5722 | -15 |
| IDEA | idea-synthesis | 6011 | 5996 | -15 |

</details>

## Istruzioni effettive: regole comuni per turno

Conteggio delle frasi comuni esatte nell'envelope assemblato (101 turni, italiano):

| Regola | Prima (max/turni con doppione) | Dopo (max/turni con doppione) |
|---|---|---|
| `FORMAT_RULE` | 2 / 52 | 1 / 0 |
| `SHORT_DEFINITION` | 1 / 0 | 1 / 0 |
| `ONE_QUESTION` | 1 / 0 | 1 / 0 |
| `OPEN_PROMPTS` | 1 / 0 | 1 / 0 |
| `EXPLANATIONS` | 1 / 0 | 1 / 0 |
| `UNSOLICITED` | 1 / 0 | 1 / 0 |
| `DISCLAIMERS` | 1 / 0 | 1 / 0 |

Oltre alle frasi identiche, i contratti di fase ripetevano con altre parole la
regola della domanda singola, il divieto di interviste/quiz, la politica delle
spiegazioni, i disclaimer e il divieto di teoria non richiesta: ora quelle
regole compaiono solo nel contratto di turno. Il test
`backend/tests/test_shared_directives_57.py` verifica che ogni regola comune
compaia esattamente una volta in ogni envelope assemblato; la sola regola
«domande aperte, non quiz» tace nei passi descrittivi del profilo, dove vale il
contratto specifico della descrizione (`at most once`).

## Chat libera

| Lingua | Prima | Dopo | Δ |
|---|---:|---:|---:|
| Italiano | 3917 | 3801 | -116 |
| Inglese | 3907 | 3792 | -115 |
| Spagnolo | 3929 | 3814 | -115 |
| Francese | 3938 | 3822 | -116 |
| Tedesco | 3924 | 3809 | -115 |
| Svedese | 3925 | 3809 | -116 |

## Conservazioni verificate

- **Lingua**: la direttiva `[LANGUAGE]` compare una volta in ognuna delle 6
  lingue e la riga `Response language: <lang>.` resta nel contratto.
- **Permessi sui consigli**: gli step di analisi mantengono «Introduce no new
  practical action in this turn»; il passo Strategie mantiene il ricorso ai soli
  candidati certificati/approvati.
- **Formati privati**: `[SESSION NOTES]`, il blocco `recommendations` e il
  marcatore `[[AVANZA_STEP]]` restano nell'envelope.
- **Personalizzazioni**: nessun testo del DB viene riscritto; gli aggiornamenti
  arrivano come proposte #776 con hash.

I controlli sono in `backend/tests/test_shared_directives_57.py`
(`test_every_common_rule_appears_at_most_once`,
`test_language_directive_is_present_once_in_every_selected_language`,
`test_advice_permissions_are_preserved`,
`test_private_formats_and_step_marker_stay_in_the_envelope`).

