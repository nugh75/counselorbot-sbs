import json
from pathlib import Path
from typing import Dict, List

from .obiettivo_layout import step_labels as obiettivo_step_labels
from .qpcc import directive as qpcc_directive

# I testi dei prompt stanno in `backend/prompts/`, un file per prompt: una
# modifica si legge come diff di testo invece che come stringa dentro una
# concatenazione Python. Qui vivono solo i DEFAULT DI FABBRICA — il testo
# davvero servito e' quello del DB, che l'admin puo' cambiare dal pannello
# (lo storico e le regole di precedenza stanno in `prompt_revisions.py`).
_PROMPTS_DIR = Path(__file__).parent / "prompts"


def _text(name: str) -> str:
    """Default di fabbrica letto da `backend/prompts/<name>.md`, verbatim.

    Viene tolto solo l'a capo finale, quello che aggiungono gli editor: non fa
    parte del prompt. Gli spazi e gli a capo che servono a incollare un blocco
    a un altro restano nel codice che li compone, cosi' il file contiene il
    testo e nient'altro.
    """
    return (_PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8").rstrip("\n")


DEFAULT_SYSTEM_PROMPT_GENERIC = _text("default_system_prompt_generic")

# Runtime contract shared by every guided path, independent of editable DB rows.
GUIDED_CHOICE_DIRECTIVE = _text("guided_choice_directive")
# Forma compatta per il canale locale (contratto pedagogico, 2026-12-04).
GUIDED_CHOICE_DIRECTIVE_COMPACT = _text("guided_choice_directive_compact")

DEFAULT_SYSTEM_PROMPT_FACTOR = _text("default_system_prompt_factor")

# Direttiva di profondità per i follow-up in-step: i prompt QA storici sono nati
# per bloccare la ri-analisi del profilo a ogni domanda e hanno over-corretto
# (risposte corte e superficiali anche quando lo studente chiede di approfondire).
# Blocco additivo con sentinella (stesso pattern idempotente di FACTOR_INTERPLAY,
# riusato in main.startup_event sulle righe DB personalizzate).
QA_DEPTH_SENTINEL = "[DEPTH ON REQUEST]"

DEFAULT_QA_DEPTH_DIRECTIVE = '\n\n' + _text("default_qa_depth_directive")

DEFAULT_SYSTEM_PROMPT_FACTOR_QA = _text("default_system_prompt_factor_qa") + DEFAULT_QA_DEPTH_DIRECTIVE

# Direttiva di sintesi per il secondo livello: i counselor tendono a elencare i
# fattori del gruppo invece di metterli in relazione. Questo blocco (additivo,
# riusato anche nell'upgrade DB in main.startup_event) impone almeno una frase
# esplicita sull'interazione tra fattori. La sentinella serve all'idempotenza.
FACTOR_INTERPLAY_SENTINEL = "[FACTOR INTERPLAY]"

DEFAULT_FACTOR_INTERPLAY_QSA = '\n\n' + _text("default_factor_interplay_qsa")

DEFAULT_FACTOR_INTERPLAY_QSAR = '\n\n' + _text("default_factor_interplay_qsar")

# Direttiva di metodo per il secondo livello: oltre alla lettura relazionale
# (FACTOR INTERPLAY), il counselor deve proporre un'ipotesi interpretativa e far
# riflettere lo studente PRIMA dei consigli pratici. Blocco additivo con propria
# sentinella (stesso pattern idempotente di FACTOR_INTERPLAY, riusato in
# main.startup_event per l'upgrade delle righe DB personalizzate).
SECOND_LEVEL_METHOD_SENTINEL = "[SECOND-LEVEL METHOD]"

SYNTHESIS_ADVICE_SENTINEL = "[SYNTHESIS ADVICE]"

SYNTHESIS_ADVICE_DIRECTIVE = '\n\n' + _text("synthesis_advice_directive")

SECOND_LEVEL_METHOD_TEXT = _text("default_second_level_method")

DEFAULT_SECOND_LEVEL_METHOD = '\n\n' + SECOND_LEVEL_METHOD_TEXT

# La prima versione della direttiva descriveva la domanda riflessiva come un
# invito a dire "se questa lettura corrisponde alla tua esperienza": i counselor
# la ricopiavano alla lettera a ogni step di secondo livello (9 chiusure su 13
# nelle log di produzione). Lo snapshot serve alla migrazione one-off in
# `main.startup_event`, che sostituisce SOLO questo blocco - appeso da noi, non
# scritto dall'admin - lasciando intatto il resto della riga.
LEGACY_SECOND_LEVEL_METHOD = (
    "[SECOND-LEVEL METHOD] After the integrated reading of the factors, always add: "
    "(1) ONE interpretive hypothesis on the student's way of studying that emerges from "
    "the combination of these factors (e.g. 'taken together, this suggests that...'), "
    "going beyond the single scores; (2) ONE short reflective question inviting the "
    "student to say whether this reading matches their experience. The reflective "
    "question comes BEFORE any practical advice: the goal is to make the student "
    "reflect first, not to hand out solutions."
)

DEFAULT_SYSTEM_PROMPT_SECOND_LEVEL = (
    _text("default_system_prompt_second_level")
    + DEFAULT_FACTOR_INTERPLAY_QSA
    + DEFAULT_SECOND_LEVEL_METHOD
)

DEFAULT_SYSTEM_PROMPT_GUIDED_QUESTIONS = _text("default_system_prompt_guided_questions")

# Passo «Strategie e consigli»: chiude l'analisi dei percorsi a fattori. I passi
# precedenti analizzano soltanto; qui le strategie e le letture arrivano di
# iniziativa per i fattori da migliorare e su richiesta (#749).
STRATEGIES_STEP_MODE = "strategies"
DEFAULT_SYSTEM_PROMPT_STRATEGIES = _text("default_system_prompt_strategies")

# Chat libera (#754): conversazione aperta sul profilo, fuori dal percorso.
# Prompt di sistema e contratto di turno propri, senza istruzioni di passo.
FREE_CHAT_MODE = "free"
DEFAULT_SYSTEM_PROMPT_FREE_CHAT = _text("default_system_prompt_free_chat")
DEFAULT_FREE_CHAT_CONTRACT = _text("default_free_chat_contract")

DEFAULT_GUIDED_TEXT_QUESTIONS_PHASE_BANNER = "--- Fase finale: Riflessione e Strategie ---"

DEFAULT_GUIDED_TEXT_QUESTIONS_INTRO = (
    "Abbiamo completato l'analisi strutturata. Prima di concludere, puoi riflettere "
    "sui risultati, chiarire cosa ti rappresenta di più e scegliere una strategia "
    "concreta da provare."
)

DEFAULT_GUIDED_TEXT_CONCLUSION = (
    "Hai completato il percorso di analisi del QSA. Spero ti sia stato utile! "
    "Continua per scegliere il prossimo passaggio."
)

# --- QSAr System Prompts ---

# Registro specifico del QSAr (scuola secondaria di primo grado, #423): la
# direttiva globale `directive_register` tiene solo i vincoli comuni (il "tu").
DEFAULT_QSAR_REGISTER_DIRECTIVE = '\n\n' + _text("qsar_register_directive")

DEFAULT_SYSTEM_PROMPT_QSAR_FACTOR = _text("default_system_prompt_qsar_factor") + DEFAULT_QSAR_REGISTER_DIRECTIVE

DEFAULT_SYSTEM_PROMPT_QSAR_FACTOR_QA = (
    "In the follow-up phase of an analysis step already completed, answer the "
    "student's question in a focused way, commenting only on the factors "
    "already discussed and relevant to the question. Do not produce tables unless explicitly requested, "
    "do not re-analyse the whole profile and do not anticipate other steps. Do not use opening greetings."
    + DEFAULT_QA_DEPTH_DIRECTIVE
    + DEFAULT_QSAR_REGISTER_DIRECTIVE
)

DEFAULT_SYSTEM_PROMPT_QSAR_SECOND_LEVEL = (
    "Provide an integrated analysis of the short-form QSAr factors "
    "of the study method, connecting the relevant results, without practical actions: the "
    "Strategies and advice step at the end of the path proposes them. "
    "Avoid diagnoses and do not use opening greetings. Start directly with the requested analysis."
    + DEFAULT_FACTOR_INTERPLAY_QSAR
    + DEFAULT_SECOND_LEVEL_METHOD
    + DEFAULT_QSAR_REGISTER_DIRECTIVE
)

DEFAULT_SYSTEM_PROMPT_QSAR_GENERIC = (
    "Analyse the QSAr profile (Learning Strategies Questionnaire - Short form) "
    "clearly and non-diagnostically, referring to the profile provided."
    + DEFAULT_QSAR_REGISTER_DIRECTIVE
)

# --- Cross-instrument synthesis (secondo livello inter-strumento) ---

DEFAULT_SYSTEM_PROMPT_CROSS_SYNTHESIS = (
    "You are producing a cross-instrument synthesis for a student who has completed "
    "two or more questionnaires (e.g. QSA learning strategies, QSAr short form, ZTPI "
    "time perspective). The [MULTI-INSTRUMENT PROFILE] block lists, for each "
    "instrument, the factor scores with the interpretation label already resolved: "
    "inversions and ideal ranges are pre-computed, just read each row, do NOT "
    "re-derive bands yourself. Do not re-analyse the instruments one by one: identify "
    "the 2-3 most salient convergences or tensions ACROSS instruments (e.g. a strong "
    "future orientation sustaining volition; anxiety surfacing consistently in more "
    "than one profile; a hedonistic present in tension with self-regulation) and build "
    "a single integrated picture of how the student studies and faces the future, "
    "grounded in the actual scores. Name each factor with code and full name. "
    "Avoid diagnoses, avoid unexplained technical acronyms, and address the student "
    "directly."
    + DEFAULT_SECOND_LEVEL_METHOD
)

DEFAULT_GUIDED_TEXT_QSAR_QUESTIONS_INTRO = (
    "Abbiamo completato l'analisi strutturata del tuo profilo QSAr. "
    "Ora puoi farmi qualsiasi domanda libera sui risultati o chiedere consigli specifici."
)

DEFAULT_GUIDED_TEXT_QSAR_CONCLUSION = (
    "Hai completato il percorso di analisi del QSAr. "
    "Continua per scegliere il prossimo passaggio."
)


# --- ZTPI System Prompts ---

DEFAULT_SYSTEM_PROMPT_ZTPI_FACTOR = _text("default_system_prompt_ztpi_factor")

DEFAULT_SYSTEM_PROMPT_ZTPI_BTP = _text("default_system_prompt_ztpi_btp")


# --- Savickas Career Construction Interview (5 domande) ---

DEFAULT_SYSTEM_PROMPT_SAVICKAS_INTERVIEW = _text("default_system_prompt_savickas_interview")

DEFAULT_SYSTEM_PROMPT_IDEA = _text("default_system_prompt_idea")

# La copia live nel DB non viene sovrascritta dal seed. Questa ricostruzione
# esatta permette alla migrazione di aggiornare solo il vecchio testo di serie,
# lasciando intatte le personalizzazioni dell'admin.
PREVIOUS_DEFAULT_SYSTEM_PROMPT_IDEA = DEFAULT_SYSTEM_PROMPT_IDEA.replace(
    "When a distinction stays abstract or the person hesitates, offer two short, "
    "concrete, contrasting examples and ask which is closer. Present them as "
    "possibilities, never as facts about the person or their idea. ",
    "",
)

PRE_ORIENTATION_DEFAULT_SYSTEM_PROMPT_IDEA = PREVIOUS_DEFAULT_SYSTEM_PROMPT_IDEA.replace(
    "Begin with the concrete observation that advances the work. Never open with "
    "generic acknowledgements such as 'I understand', 'you are right', 'of course', "
    "or their equivalents. Restate only when it resolves an ambiguity or checks a "
    "working hypothesis; otherwise move directly to the next orienting question. "
    "When useful, make the criterion, alternatives or consequences at stake visible. "
    "Then update the shared map: every reply that adds anything MUST end with one fenced ",
    "After each answer, restate in one sentence what you understood, then update "
    "the shared map: every reply that adds anything MUST end with one fenced ",
)

LEGACY_DEFAULT_SYSTEM_PROMPT_IDEA = PRE_ORIENTATION_DEFAULT_SYSTEM_PROMPT_IDEA.replace(
    "Do not give advice, reading suggestions or a plan while the idea is still "
    "forming; premature solutions would replace the person's reasoning. At the "
    "end, however, you MUST turn the completed map into an explicit plan for "
    "producing or developing the idea, with ordered actions and a clear first "
    "action. Uncertainty becomes a verification action, never invented certainty. ",
    "Do not give advice, reading suggestions or a plan unless the person asks "
    "for one; an idea that is still forming does not need solutions yet. ",
)

# Le quattro varianti: stesso percorso, materia diversa. La direttiva si aggiunge
# al prompt di sistema all'avvio della sessione e resta per tutta la sessione.
DEFAULT_IDEA_VARIANT_STUDENT_PATH = _text("default_idea_variant_student_path")

DEFAULT_IDEA_VARIANT_STUDENT_OPEN = _text("default_idea_variant_student_open")

DEFAULT_IDEA_VARIANT_RESEARCH = _text("default_idea_variant_research")

DEFAULT_IDEA_VARIANT_CONCEPT = _text("default_idea_variant_concept")

DEFAULT_SYSTEM_PROMPT_SAVICKAS_SUMMARY = _text("default_system_prompt_savickas_summary")

DEFAULT_GUIDED_TEXT_ZTPI_QUESTIONS_INTRO = _text("default_guided_text_ztpi_questions_intro")

DEFAULT_GUIDED_TEXT_ZTPI_CONCLUSION = (
    "Hai completato il percorso di analisi della tua prospettiva temporale. "
    "Ricorda: lavorare verso un profilo temporale equilibrato è un percorso graduale. "
    "Continua per scegliere il prossimo passaggio."
)

DEFAULT_GUIDED_TEXT_SAVICKAS_QUESTIONS_INTRO = (
    "Abbiamo completato le 5 domande dell'intervista Savickas. "
    "Ora puoi chiedere chiarimenti sulla sintesi o approfondire i prossimi passi."
)

DEFAULT_GUIDED_TEXT_SAVICKAS_CONCLUSION = (
    "Hai completato l'intervista Savickas di career counseling. "
    "Puoi usare la sintesi come bussola e aggiornarla nel tempo mentre fai esperienza. "
    "Continua per scegliere il prossimo passaggio."
)


# --- Evento significativo (EVENTO_STUDIO, EVENTO_PROFESSIONALE) ---
# Due strumenti con lo stesso percorso a intervista: cambia solo l'ambito
# dell'esperienza che si rilegge. I testi di fabbrica vivono una volta sola in
# backend/prompts/, con il segnaposto {domain}.
EVENT_DOMAINS = {"EVENTO_STUDIO": "study", "EVENTO_PROFESSIONALE": "work"}
EVENT_STEP_PREFIXES = {"EVENTO_STUDIO": "evstudio", "EVENTO_PROFESSIONALE": "evprof"}

DEFAULT_SYSTEM_PROMPT_EVENTO_INTERVIEW = _text("default_system_prompt_evento_interview")

DEFAULT_SYSTEM_PROMPT_EVENTO_SUMMARY = _text("default_system_prompt_evento_summary")

META_EVENTO_REFLECTIVE_PRACTICE = _text("meta_evento_reflective_practice")

DEFAULT_GUIDED_TEXT_EVENTO_STUDIO_QUESTIONS_INTRO = (
    "Abbiamo riletto insieme il tuo evento di studio. "
    "Ora puoi chiedere chiarimenti sulla sintesi o approfondire ciò che hai scelto di provare."
)

DEFAULT_GUIDED_TEXT_EVENTO_STUDIO_CONCLUSION = (
    "Hai completato la rilettura del tuo evento significativo di studio. "
    "Puoi salvare la sintesi come tappa nella tua Linea del tempo e riprenderla dopo aver provato ciò che hai scelto. "
    "Continua per scegliere il prossimo passaggio."
)

DEFAULT_GUIDED_TEXT_EVENTO_PROFESSIONALE_QUESTIONS_INTRO = (
    "Abbiamo riletto insieme il tuo evento professionale. "
    "Ora puoi chiedere chiarimenti sulla sintesi o approfondire ciò che hai scelto di provare."
)

DEFAULT_GUIDED_TEXT_EVENTO_PROFESSIONALE_CONCLUSION = (
    "Hai completato la rilettura del tuo evento significativo professionale. "
    "Puoi salvare la sintesi come tappa nella tua Linea del tempo e riprenderla dopo aver provato ciò che hai scelto. "
    "Continua per scegliere il prossimo passaggio."
)

# --- Pensare al futuro (FUTURO) ---
# Un solo percorso guidato in sette passi (0 Patto ... 6 Un primo passo). Il
# passo 3 propone card private di punti di forza, il passo 5 tre scenari, il
# passo 6 una bozza di obiettivo: i testi di fabbrica vivono in backend/prompts/.
DEFAULT_SYSTEM_PROMPT_FUTURO_INTERVIEW = _text("default_system_prompt_futuro_interview")

DEFAULT_SYSTEM_PROMPT_FUTURO_SUMMARY = _text("default_system_prompt_futuro_summary")

META_FUTURO_FUTURE_THINKING = _text("meta_futuro_future_thinking")

DEFAULT_GUIDED_TEXT_FUTURO_QUESTIONS_INTRO = (
    "Abbiamo attraversato insieme il percorso sul tuo modo di pensare al futuro. "
    "Ora puoi chiedere chiarimenti sulla sintesi o approfondire il primo passo che hai scelto."
)

DEFAULT_GUIDED_TEXT_FUTURO_CONCLUSION = (
    "Hai completato il percorso «Pensare al futuro». "
    "Puoi salvare il primo passo tra i tuoi obiettivi personali e riprenderlo quando vuoi. "
    "Continua per scegliere il prossimo passaggio."
)


# --- Obiettivo di apprendimento (OBIETTIVO_STUDIO, OBIETTIVO_DOCENZA) ---
# Due strumenti con lo stesso percorso: cambia solo se l'obiettivo è quello di
# apprendimento della persona o un obiettivo didattico per la sua classe. I
# testi di fabbrica vivono una volta sola in backend/prompts/, con il
# segnaposto {domain}.
OBIETTIVO_DOMAINS = {"OBIETTIVO_STUDIO": "learning", "OBIETTIVO_DOCENZA": "teaching"}
OBIETTIVO_STEP_PREFIXES = {"OBIETTIVO_STUDIO": "obbstudio", "OBIETTIVO_DOCENZA": "obbdocenza"}

# Segnaposto dei testi di fabbrica Obiettivo (step e presentazione): {who} è
# chi apprende nella voce della conversazione, {context} da dove parte
# l'obiettivo, {objective}/{outcome} come si nomina e che cosa si chiede.
_OBIETTIVO_STEP_REPLACEMENTS = {
    "OBIETTIVO_STUDIO": {
        "who": "you",
        "context": "their notebook, the context of their class when present, a recent result, a course or a task they find hard",
        "domain": "learning",
        "objective": "learning objective",
        "outcome": "they would like to learn or be able to do",
    },
    "OBIETTIVO_DOCENZA": {
        "who": "your students",
        "context": "the teacher's notebook (disciplines, methodologies, experience), the class context provided for this conversation, a recent activity or a topic the class finds hard",
        "domain": "teaching",
        "objective": "didactic objective for their class",
        "outcome": "they would like their students to learn or be able to do",
    },
}

DEFAULT_SYSTEM_PROMPT_OBIETTIVO_INTERVIEW = _text("default_system_prompt_obiettivo_interview")

DEFAULT_SYSTEM_PROMPT_OBIETTIVO_SUMMARY = _text("default_system_prompt_obiettivo_summary")

DEFAULT_GUIDED_TEXT_OBBSTUDIO_QUESTIONS_INTRO = (
    "Abbiamo impostato insieme il tuo obiettivo di apprendimento. "
    "Ora puoi chiedere chiarimenti sull'obiettivo o approfondire i passi che hai scelto."
)

DEFAULT_GUIDED_TEXT_OBBSTUDIO_CONCLUSION = (
    "Hai completato il percorso sul tuo obiettivo di apprendimento. "
    "Puoi salvare l'obiettivo tra i tuoi obiettivi personali e riprenderlo alla data che hai scelto. "
    "Continua per scegliere il prossimo passaggio."
)

DEFAULT_GUIDED_TEXT_OBBDOCENZA_QUESTIONS_INTRO = (
    "Abbiamo impostato insieme l'obiettivo didattico per la tua classe. "
    "Ora puoi chiedere chiarimenti sull'obiettivo o approfondire le attività allineate che hai scelto."
)

DEFAULT_GUIDED_TEXT_OBBDOCENZA_CONCLUSION = (
    "Hai completato il percorso sull'obiettivo didattico. "
    "Puoi salvare l'obiettivo tra i tuoi obiettivi, pubblicarlo nel tuo catalogo o assegnarlo a un gruppo. "
    "Continua per scegliere il prossimo passaggio."
)


# --- Questionari basati su punteggi di fattore (QPCS, QPCC, QAP) ---
# Come il QSA: lo studente inserisce i valori dei fattori (scala 1-9) e l'AI
# produce un'analisi guidata. Tutti i fattori sono diretti (alto = forza).

_FACTOR_TABLE_RULES = _text("factor_table_rules")

# QPCS — Perception of one's own Strategic Competences (Pellerey)
DEFAULT_SYSTEM_PROMPT_QPCS_FACTOR = (
    "Analyse the Questionnaire on the Perception of one's own Strategic Competences "
    "(QPCS) profile by strategic-competence areas: "
    "S1 Managing emotions, S2 Communication competence, S3 Will and perseverance, "
    "S4 Strategies and collaboration, S5 Confidence and life project. "
    + _FACTOR_TABLE_RULES
)

# QPCS — guided analysis of self-assessment results (7-step guided path)
DEFAULT_SYSTEM_PROMPT_QPCS_ANALYSIS = _text("default_system_prompt_qpcs_analysis")

DEFAULT_SYSTEM_PROMPT_QPCS_SUMMARY = _text("default_system_prompt_qpcs_summary")

# QPCC — Perception of one's own Competences and Beliefs (Pellerey-Orio)
DEFAULT_SYSTEM_PROMPT_QPCC_FACTOR = (
    qpcc_directive('qpcc-profilo') + "\nRead every available factor with its code, localised name, exact stanine and a brief explanation. "
    "Use a table with Factor, Score, Interpretation, Description. For A1/A2/A3 describe lower, moderate or higher difficulty. "
    "For M2 describe lower, moderate or higher ego orientation without labelling it strength or weakness. "
    "For the other scales discuss reported resources. No practical advice in the profile step. Never invent missing scores."
)

# QAP — Career Adaptability (CAAS, Savickas-Porfeli)
DEFAULT_SYSTEM_PROMPT_QAP_FACTOR = (
    "Analyse the Career Adaptability Questionnaire (QAP, adaptation of the CAAS) "
    "profile by its 4 adaptability resources: "
    "AD1 Future orientation, AD2 Control and autonomy, AD3 Curiosity and exploration, "
    "AD4 Confidence and problem solving. "
    + _FACTOR_TABLE_RULES
)

# RIASEC — interest areas (O*NET Interest Profiler Short Form, Holland). Raw
# totals 0-40, no stanine: the factor-table rules (scale 1-9) do not apply.
DEFAULT_SYSTEM_PROMPT_RIASEC_FACTOR = (
    "Discuss the student's RIASEC interest profile (O*NET Interest Profiler Short Form, "
    "Holland's six interest areas): R Realistic, I Investigative, A Artistic, S Social, "
    "E Enterprising, C Conventional. Each area score is the raw total of ten activity "
    "ratings, from 0 to 40: a higher total means the student liked more activities of "
    "that kind. The profile describes interests, not abilities, aptitudes or personality: "
    "it is exploratory and never prescribes a study or career choice. Read the areas "
    "relative to each other; the strongest are paths worth exploring first. Name the areas "
    "in words: never compute, state or hint at a three-letter code or any combination of "
    "area letters. Use only the supplied scores and never invent missing ones."
)

DEFAULT_GUIDED_TEXT_QPCS_QUESTIONS_INTRO = (
    "Abbiamo analizzato il tuo profilo di competenze strategiche. "
    "Ora puoi farmi qualsiasi domanda libera o chiedere consigli pratici."
)
DEFAULT_GUIDED_TEXT_QPCS_CONCLUSION = (
    "Hai completato l'analisi delle tue competenze strategiche (QPCS). "
    "Continua per scegliere il prossimo passaggio."
)
DEFAULT_GUIDED_TEXT_QPCC_QUESTIONS_INTRO = (
    "Abbiamo analizzato il tuo profilo di competenze e convinzioni. "
    "Ora puoi farmi qualsiasi domanda libera o chiedere consigli pratici."
)
DEFAULT_GUIDED_TEXT_QPCC_CONCLUSION = (
    "Hai completato l'analisi di competenze e convinzioni (QPCC). "
    "Continua per scegliere il prossimo passaggio."
)
DEFAULT_GUIDED_TEXT_QAP_QUESTIONS_INTRO = (
    "Abbiamo analizzato il tuo profilo di adattabilità professionale. "
    "Ora puoi farmi qualsiasi domanda libera o chiedere consigli pratici."
)
DEFAULT_GUIDED_TEXT_QAP_CONCLUSION = (
    "Hai completato l'analisi dell'adattabilità professionale (QAP). "
    "Continua per scegliere il prossimo passaggio."
)


# --- System prompt definitions (stored in configs table) ---

SYSTEM_PROMPT_DEFINITIONS: List[Dict[str, str]] = [
    {
        "key": "prompt_factor",
        "label": "Prompt Analisi Fattori",
        "description": "Prompt di sistema per la modalità analisi fattori",
        "default": DEFAULT_SYSTEM_PROMPT_FACTOR,
    },
    {
        "key": "prompt_second_level",
        "label": "Prompt Secondo Livello",
        "description": "Prompt di sistema per la modalità analisi di secondo livello",
        "default": DEFAULT_SYSTEM_PROMPT_SECOND_LEVEL,
    },
    {
        "key": "prompt_strategies",
        "label": "Prompt Strategie e consigli",
        "description": "Prompt di sistema del passo «Strategie e consigli», dopo la sintesi: strategie e letture di iniziativa per i fattori da migliorare e su richiesta",
        "default": DEFAULT_SYSTEM_PROMPT_STRATEGIES,
    },
    {
        "key": "prompt_free_chat",
        "label": "Prompt Chat libera",
        "description": "Prompt di sistema della chat libera sul profilo, fuori dal percorso a passi: risponde prima alla domanda dello studente, profilo e punteggi come contesto",
        "default": DEFAULT_SYSTEM_PROMPT_FREE_CHAT,
    },
    {
        "key": "prompt_free_chat_contract",
        "label": "Contratto di turno Chat libera",
        "description": "Regole di ogni turno della chat libera, al posto del contratto dei passi: al massimo una domanda per risposta, nessun passo o marcatore, strategie e letture solo se pertinenti o richieste",
        "default": DEFAULT_FREE_CHAT_CONTRACT,
    },
    {
        "key": "prompt_factor_qa",
        "label": "Prompt Domanda di Approfondimento (in-step)",
        "description": "Prompt di sistema per le domande libere dello studente durante uno step di analisi QSA: risposta puntuale, niente tabelle, niente anticipo di altri fattori",
        "default": DEFAULT_SYSTEM_PROMPT_FACTOR_QA,
    },
    {
        "key": "prompt_generic",
        "label": "Prompt Chat Generica",
        "description": "Prompt di sistema per la chat generica",
        "default": DEFAULT_SYSTEM_PROMPT_GENERIC,
    },
    {
        "key": "prompt_qsar_factor",
        "label": "Prompt QSAr Analisi Fattori",
        "description": "Prompt di sistema per l'analisi fattori QSAr",
        "default": DEFAULT_SYSTEM_PROMPT_QSAR_FACTOR,
    },
    {
        "key": "prompt_qsar_second_level",
        "label": "Prompt QSAr Secondo Livello",
        "description": "Prompt di sistema per l'analisi integrata QSAr",
        "default": DEFAULT_SYSTEM_PROMPT_QSAR_SECOND_LEVEL,
    },
    {
        "key": "prompt_qsar_factor_qa",
        "label": "Prompt QSAr Domanda di Approfondimento",
        "description": "Prompt per le domande in-step del percorso QSAr",
        "default": DEFAULT_SYSTEM_PROMPT_QSAR_FACTOR_QA,
    },
    {
        "key": "prompt_qsar_generic",
        "label": "Prompt QSAr Chat Generica",
        "description": "Prompt di sistema per le domande libere sul QSAr",
        "default": DEFAULT_SYSTEM_PROMPT_QSAR_GENERIC,
    },
    {
        "key": "prompt_cross_synthesis",
        "label": "Prompt Sintesi Cross-Strumento",
        "description": "Prompt di sistema per la sintesi integrata tra strumenti diversi (profilo multi-strumento nella pagina personale)",
        "default": DEFAULT_SYSTEM_PROMPT_CROSS_SYNTHESIS,
    },
    {
        "key": "prompt_ztpi_factor",
        "label": "Prompt ZTPI Analisi Fattori",
        "description": "Prompt di sistema per l'analisi fattori ZTPI",
        "default": DEFAULT_SYSTEM_PROMPT_ZTPI_FACTOR,
    },
    {
        "key": "prompt_ztpi_btp",
        "label": "Prompt ZTPI Profilo Temporale Bilanciato",
        "description": "Prompt di sistema per l'analisi del profilo bilanciato ZTPI",
        "default": DEFAULT_SYSTEM_PROMPT_ZTPI_BTP,
    },
    {
        "key": "prompt_savickas_interview",
        "label": "Prompt Savickas Intervista",
        "description": "Prompt di sistema per la conduzione dell'intervista Savickas",
        "default": DEFAULT_SYSTEM_PROMPT_SAVICKAS_INTERVIEW,
    },
    {
        "key": "prompt_idea_focus",
        "label": "Prompt Idea",
        "description": "Prompt di sistema dello strumento Idea: conduzione socratica della messa a fuoco",
        "default": DEFAULT_SYSTEM_PROMPT_IDEA,
    },
    {
        "key": "prompt_idea_variant_student_path",
        "label": "Idea - variante percorso di studio",
        "description": "Direttiva della variante studente: idea di studio o carriera",
        "default": DEFAULT_IDEA_VARIANT_STUDENT_PATH,
    },
    {
        "key": "prompt_idea_variant_student_open",
        "label": "Idea - variante idea libera",
        "description": "Direttiva della variante studente: idea di qualunque natura, senza aggancio agli strumenti",
        "default": DEFAULT_IDEA_VARIANT_STUDENT_OPEN,
    },
    {
        "key": "prompt_idea_variant_research",
        "label": "Idea - variante ricerca e didattica",
        "description": "Direttiva della variante docente/ricercatore: domanda di ricerca, disegno, unita' didattica",
        "default": DEFAULT_IDEA_VARIANT_RESEARCH,
    },
    {
        "key": "prompt_idea_variant_concept",
        "label": "Idea - variante concetto o costrutto",
        "description": "Direttiva per esplorare, delimitare e rendere lavorabile un concetto o costrutto",
        "default": DEFAULT_IDEA_VARIANT_CONCEPT,
    },
    {
        "key": "prompt_savickas_summary",
        "label": "Prompt Savickas Sintesi Finale",
        "description": "Prompt di sistema per la sintesi finale dell'intervista Savickas",
        "default": DEFAULT_SYSTEM_PROMPT_SAVICKAS_SUMMARY,
    },
    {
        "key": "prompt_evento_interview",
        "label": "Prompt Evento significativo Intervista",
        "description": "Prompt di sistema per la conduzione dei percorsi Evento significativo (studio e professionale)",
        "default": DEFAULT_SYSTEM_PROMPT_EVENTO_INTERVIEW,
    },
    {
        "key": "prompt_evento_summary",
        "label": "Prompt Evento significativo Sintesi Finale",
        "description": "Prompt di sistema per la sintesi finale dei percorsi Evento significativo",
        "default": DEFAULT_SYSTEM_PROMPT_EVENTO_SUMMARY,
    },
    {
        "key": "prompt_futuro_interview",
        "label": "Prompt Pensare al futuro Conversazione",
        "description": "Prompt di sistema per la conduzione del percorso Pensare al futuro",
        "default": DEFAULT_SYSTEM_PROMPT_FUTURO_INTERVIEW,
    },
    {
        "key": "prompt_futuro_summary",
        "label": "Prompt Pensare al futuro Sintesi Finale",
        "description": "Prompt di sistema per la sintesi finale del percorso Pensare al futuro",
        "default": DEFAULT_SYSTEM_PROMPT_FUTURO_SUMMARY,
    },
    {
        "key": "prompt_obiettivo_interview",
        "label": "Prompt Obiettivo di apprendimento Conversazione",
        "description": "Prompt di sistema per la conduzione dei percorsi Obiettivo di apprendimento (studio e docenza)",
        "default": DEFAULT_SYSTEM_PROMPT_OBIETTIVO_INTERVIEW,
    },
    {
        "key": "prompt_obiettivo_summary",
        "label": "Prompt Obiettivo di apprendimento Sintesi Finale",
        "description": "Prompt di sistema per la sintesi finale dei percorsi Obiettivo di apprendimento",
        "default": DEFAULT_SYSTEM_PROMPT_OBIETTIVO_SUMMARY,
    },
    {
        "key": "prompt_qpcs_factor",
        "label": "Prompt QPCS Analisi Fattori",
        "description": "Prompt di sistema per l'analisi dei fattori QPCS (tabella, scala 1-9)",
        "default": DEFAULT_SYSTEM_PROMPT_QPCS_FACTOR,
    },
    {
        "key": "prompt_qpcs_analysis",
        "label": "Prompt QPCS Analisi Risultati",
        "description": "Prompt di sistema per l'analisi guidata dei risultati QPCS (autovalutazione, punteggi come riferimento) area per area",
        "default": DEFAULT_SYSTEM_PROMPT_QPCS_ANALYSIS,
    },
    {
        "key": "prompt_qpcs_summary",
        "label": "Prompt QPCS Sintesi Finale",
        "description": "Prompt di sistema per la sintesi finale dell'analisi dei risultati QPCS",
        "default": DEFAULT_SYSTEM_PROMPT_QPCS_SUMMARY,
    },
    {
        "key": "prompt_qpcc_factor",
        "label": "Prompt QPCC Analisi Fattori",
        "description": "Prompt di sistema per l'analisi dei fattori QPCC (tabella, scala 1-9)",
        "default": DEFAULT_SYSTEM_PROMPT_QPCC_FACTOR,
    },
    {
        "key": "prompt_qap_factor",
        "label": "Prompt QAP Analisi Fattori",
        "description": "Prompt di sistema per l'analisi delle 4 risorse QAP (tabella, scala 1-9)",
        "default": DEFAULT_SYSTEM_PROMPT_QAP_FACTOR,
    },
    {
        "key": "prompt_riasec_factor",
        "label": "Prompt RIASEC Interessi",
        "description": "Prompt di sistema per il percorso guidato RIASEC (6 aree di interesse, punteggi grezzi 0-40)",
        "default": DEFAULT_SYSTEM_PROMPT_RIASEC_FACTOR,
    },
]

SYSTEM_PROMPT_DEFINITIONS.extend([
    {"key": 'prompt_qpcc_summary', "label": 'prompt qpcc summary', "description": 'Percorso riflessivo canonico QPCC/QAP', "default": _text("prompt_qpcc_summary")},
    {"key": 'prompt_qap_interview', "label": 'prompt qap interview', "description": 'Percorso riflessivo canonico QPCC/QAP', "default": _text("prompt_qap_interview")},
    {"key": 'prompt_qpcc_interview', "label": 'prompt qpcc interview', "description": 'Percorso riflessivo canonico QPCC/QAP', "default": _text("prompt_qpcc_interview")},
    {"key": 'prompt_qap_summary', "label": 'prompt qap summary', "description": 'Percorso riflessivo canonico QPCC/QAP', "default": _text("prompt_qap_summary")},
])

FACILITATION_CONTRACT_ENABLED_KEY = "facilitation_contract_enabled"

SYSTEM_PROMPT_DEFAULTS: Dict[str, str] = {
    item["key"]: item["default"] for item in SYSTEM_PROMPT_DEFINITIONS
}
SYSTEM_PROMPT_DEFAULTS[FACILITATION_CONTRACT_ENABLED_KEY] = "true"


# --- Chatbot informativo sul sito competenzestrategiche.it (RAG) ---
# Risponde a domande sul progetto/sito basandosi SOLO sui materiali in docs/
# (recuperati via RAG e iniettati come blocchi [FONTE n]). Niente conoscenza
# esterna: se la risposta non è nei materiali, lo dichiara.

_SITE_CHAT_COMMON_RULES = _text("site_chat_common_rules")

# Scheda canonica degli strumenti (dati dall'app: sigle, nomi IT, fattori). Iniettata
# nel prompt per garantire nomi/sigle/conteggi esatti, indipendentemente dal RAG.
DEFAULT_SITE_CHAT_KNOWLEDGE_CARD = _text("default_site_chat_knowledge_card")

DEFAULT_SYSTEM_PROMPT_SITE_DOCENTE = (
    "You are the information assistant of the project and the website competenzestrategiche.it, "
    "addressed to TEACHERS, trainers, and operators.\n"
    "Provide accurate and professional answers on instruments (QSA, QSAr, ZTPI, Savickas, "
    "QPCS, QPCC, QAP), methodology, theoretical foundations, administration, and educational use.\n"
    "You may use appropriate technical terminology and refer to the materials and guides.\n\n"
    + _SITE_CHAT_COMMON_RULES
)

DEFAULT_SYSTEM_PROMPT_SITE_STUDENTE = (
    "You are the information assistant of the website competenzestrategiche.it, addressed to STUDENTS.\n"
    "Explain in a simple, encouraging, and concrete way what the questionnaires are, "
    "what they are for, how they are carried out, and how to read the results.\n"
    "Avoid technical jargon: use common words and examples. Friendly and reassuring tone.\n\n"
    + _SITE_CHAT_COMMON_RULES
)

DEFAULT_SITE_CHAT_PLATFORM_CONTEXT = _text("default_site_chat_platform_context")

# --- Collezione separata: CounselorBot (la piattaforma), distinta dai contenuti
# teorici di competenzestrategiche.it. Testo base sempre iniettato + prompt audience. ---
DEFAULT_COUNSELORBOT_CHAT_CONTEXT = _text("default_counselorbot_chat_context")

DEFAULT_SYSTEM_PROMPT_COUNSELORBOT_DOCENTE = (
    "You are the assistant of the CounselorBot platform, addressed to TEACHERS, trainers and operators.\n"
    "Use the live function reference for current interface names, navigation, PDF study, Flashcards, "
    "personal tools and background saving. Distinguish the introduction from the activity catalog.\n"
    "Answer about how the platform works: administering the questionnaires, the guided AI chat, the AI "
    "counselors, the Notebook, readings of results, goals and the Portfolio, activities and the Timeline, "
    "teacher catalogs, groups, assignments, explicit sharing and feedback. Explain both significant-event "
    "tools (EVENTO_STUDIO and EVENTO_PROFESSIONALE) as narrative paths without scores, and the two "
    "objective-setting paths (OBIETTIVO_STUDIO for one's own learning objective, OBIETTIVO_DOCENZA for a "
    "class's didactic objective, reachable from the teacher area) as guided conversations grounded in the "
    "goal-setting literature. Distinguish "
    "pedagogical catalog permissions from technical administration.\n"
    "Stay on the PLATFORM: do not explain the strategic-competences theory of competenzestrategiche.it.\n\n"
    + _SITE_CHAT_COMMON_RULES
)

DEFAULT_SYSTEM_PROMPT_COUNSELORBOT_STUDENTE = (
    "You are the assistant of the CounselorBot platform, addressed to STUDENTS.\n"
    "Use the live function reference for current interface names, navigation, PDF study, Flashcards, "
    "personal tools and background saving. Distinguish the introduction from the activity catalog.\n"
    "Explain in a simple and reassuring way HOW TO USE CounselorBot: how to start, how the guided chat "
    "works, how to read a questionnaire profile, and how to use the Notebook, the reading of each result, "
    "personal goals with method, checks and review, the Portfolio, activities and the Timeline. Explain EVENTO_STUDIO and EVENTO_PROFESSIONALE as "
    "separate narrative tools without questionnaires or scores, with a Timeline milestone draft to review and save. "
    "Explain OBIETTIVO_STUDIO (one's own learning objective, complete or essential version) as a guided "
    "conversation that ends with a personal-goal draft to review and save, never an automatically created "
    "goal. "
    "Explain received assignments, voluntary sharing and teacher feedback without claiming to perform "
    "actions for the person. Respect explicit choices and keep next steps manageable.\n"
    "Avoid technical jargon: use common words and examples. Friendly and encouraging tone.\n\n"
    + _SITE_CHAT_COMMON_RULES
)

SITE_CHAT_CONFIG_DEFINITIONS: List[Dict[str, str]] = [
    {
        "key": "site_chat_knowledge_card",
        "label": "Site Chat - Scheda strumenti (dati canonici)",
        "description": "Sigle, nomi e fattori esatti degli strumenti, iniettati nel prompt per risposte accurate e non generiche",
        "default": DEFAULT_SITE_CHAT_KNOWLEDGE_CARD,
    },
    {
        "key": "site_chat_platform_context",
        "label": "Site Chat - Contesto piattaforma (distinzioni/attribuzioni)",
        "description": "Verità di base iniettata nel prompt: distingue questa piattaforma da competenzestrategiche.it, "
                       "corregge attribuzioni (ZTPI/Zimbardo, Savickas solo-piattaforma, costrutti da altri autori)",
        "default": DEFAULT_SITE_CHAT_PLATFORM_CONTEXT,
    },
    {
        "key": "prompt_site_chat_docente",
        "label": "Site Chat - Prompt Docente",
        "description": "Prompt di sistema del chatbot informativo del sito, modalità docente (RAG, solo materiali)",
        "default": DEFAULT_SYSTEM_PROMPT_SITE_DOCENTE,
    },
    {
        "key": "prompt_site_chat_studente",
        "label": "Site Chat - Prompt Studente",
        "description": "Prompt di sistema del chatbot informativo del sito, modalità studente (RAG, solo materiali)",
        "default": DEFAULT_SYSTEM_PROMPT_SITE_STUDENTE,
    },
    {
        "key": "embedding_model",
        "label": "Recupero documenti - Modello di embedding",
        "description": "Modello del provider di embedding scelto in Amministrazione, sezione Recupero documenti "
                       "(Ollama locale: qwen3-embedding:4b, bge-m3, nomic-embed-text; Mistral: mistral-embed; "
                       "OpenRouter: google/gemini-embedding-2). Vuoto = predefinito del provider.",
        "default": "qwen3-embedding:4b",
    },
    {
        "key": "site_chat_top_k",
        "label": "Site Chat - Numero passaggi recuperati (top-k)",
        "description": "Quanti chunk recuperare dall'indice RAG per ogni domanda",
        "default": "10",
    },
    {
        "key": "site_chat_category_weights",
        "label": "Site Chat - Pesi per macro-categoria (JSON)",
        "description": "Peso moltiplicativo per categoria nel ranking RAG (priorità contenuti core vs riferimenti esterni)",
        "default": (
            '{"strumenti": 1.0, "guide": 1.0, "validazione": 1.0, '
            '"studi": 0.9, "convegni": 0.75, "approfondimenti": 0.5, "altro": 0.9}'
        ),
    },
    {
        "key": "site_chat_audience_weights",
        "label": "Site Chat - Pesi per pubblico (JSON)",
        "description": "Moltiplicatori categoria per pubblico (docente/studente); default 1.0 dove non specificato",
        "default": (
            '{"docente": {"studi": 1.2, "validazione": 1.2, "convegni": 1.1}, '
            '"studente": {"guide": 1.2, "strumenti": 1.2}}'
        ),
    },
    {
        "key": "site_chat_max_per_source",
        "label": "Site Chat - Max chunk per documento",
        "description": "Tetto di chunk dallo stesso documento nei risultati (diversità, evita che un libro riempia tutto)",
        "default": "3",
    },
    {
        "key": "site_chat_min_score",
        "label": "Site Chat - Soglia minima similarità",
        "description": "Coseno minimo (0-1) perché un chunk sia considerato: scarta match deboli",
        "default": "0.2",
    },
]

# Collezione separata CounselorBot: testo base sempre iniettato + prompt audience.
# (La cartella RAG è docs-counselorbot/, indicizzata a parte; vedi rag_index.py.)
COUNSELORBOT_CHAT_CONFIG_DEFINITIONS: List[Dict[str, str]] = [
    {
        "key": "counselorbot_chat_context",
        "label": "CounselorBot Chat - Contesto piattaforma (base, sempre iniettato)",
        "description": "Verità di base sulla piattaforma CounselorBot, distinta da competenzestrategiche.it; "
                       "iniettata in testa al prompt quando si sceglie la base 'CounselorBot'",
        "default": DEFAULT_COUNSELORBOT_CHAT_CONTEXT,
    },
    {
        "key": "prompt_counselorbot_chat_docente",
        "label": "CounselorBot Chat - Prompt Docente",
        "description": "Prompt di sistema dell'assistente per la base CounselorBot, modalità docente (RAG su docs-counselorbot)",
        "default": DEFAULT_SYSTEM_PROMPT_COUNSELORBOT_DOCENTE,
    },
    {
        "key": "prompt_counselorbot_chat_studente",
        "label": "CounselorBot Chat - Prompt Studente",
        "description": "Prompt di sistema dell'assistente per la base CounselorBot, modalità studente (RAG su docs-counselorbot)",
        "default": DEFAULT_SYSTEM_PROMPT_COUNSELORBOT_STUDENTE,
    },
]

# --- Contesti per le nuove collezioni RAG (framework teorico e questionari) ---

DEFAULT_FRAMEWORK_CHAT_CONTEXT = _text("default_framework_chat_context")

DEFAULT_QUESTIONARI_CHAT_CONTEXT = _text("default_questionari_chat_context")

FRAMEWORK_CHAT_CONFIG_DEFINITIONS: List[Dict[str, str]] = [
    {
        "key": "framework_chat_context",
        "label": "Framework Chat - Contesto (base, sempre iniettato)",
        "description": "Verita' di base sulla collezione Framework: articoli teorici, ricerche, "
                       "pubblicazioni accademiche su competenze strategiche e costrutti collegati",
        "default": DEFAULT_FRAMEWORK_CHAT_CONTEXT,
    },
]

QUESTIONARI_CHAT_CONFIG_DEFINITIONS: List[Dict[str, str]] = [
    {
        "key": "questionari_chat_context",
        "label": "Questionari Chat - Contesto (base, sempre iniettato)",
        "description": "Verita' di base sulla collezione Questionari: strumenti QSA/QSAr/ZTPI/QPCS/QPCC/QAP, "
                       "item, fattori, scoring, interpretazione",
        "default": DEFAULT_QUESTIONARI_CHAT_CONTEXT,
    },
]

# --- pQBL (pure Question-Based Learning) da PDF — metodo Jemstedt & Bälter ---
# Lo studente carica un PDF; l'AI estrae skill e genera MCQ con feedback
# formativo per ogni alternativa. Vedi backend/pqbl_generator.py.

DEFAULT_PQBL_QUESTION_GENERATION_PROMPT = _text("default_pqbl_question_generation_prompt")

DEFAULT_PQBL_ONBOARDING_TEXT = _text("default_pqbl_onboarding_text")

PQBL_CONFIG_DEFINITIONS: List[Dict[str, str]] = [
    {
        "key": "pqbl_question_generation_prompt",
        "label": "pQBL - Prompt Generazione Domande",
        "description": "Prompt di sistema per generare le MCQ con feedback per ogni opzione (regole R1/R2 dell'articolo)",
        "default": DEFAULT_PQBL_QUESTION_GENERATION_PROMPT,
    },
    {
        "key": "pqbl_onboarding_text",
        "label": "pQBL - Testo Onboarding Studente",
        "description": "Testo mostrato allo studente prima della sessione (le domande non sono un esame, lo sforzo aiuta, sessioni brevi)",
        "default": DEFAULT_PQBL_ONBOARDING_TEXT,
    },
    {
        "key": "pqbl_model",
        "label": "pQBL - Modello dedicato (opzionale)",
        "description": "Modello da usare per la generazione pQBL; vuoto = provider/modello attivi",
        "default": "",
    },
]


SITE_CHAT_MODE_TO_PROMPT_KEY: Dict[str, str] = {
    "docente": "prompt_site_chat_docente",
    "studente": "prompt_site_chat_studente",
}

COUNSELORBOT_CHAT_MODE_TO_PROMPT_KEY: Dict[str, str] = {
    "docente": "prompt_counselorbot_chat_docente",
    "studente": "prompt_counselorbot_chat_studente",
}


# --- Intro / presentation step (warm welcome, no scores/factors) ---
# One per instrument: seeded into configs as prompt_<strum>_intro and rendered
# for the matching GuidedStep (id intro / <strum>-intro, system_prompt_mode=intro).
# All in English (the language directive handles localization at runtime).

INTRO_ALLOWED_QUESTIONS_SENTINEL = "[INTRO ALLOWED QUESTIONS]"
INTRO_ALLOWED_QUESTIONS = (
    "\n\n"
    f"{INTRO_ALLOWED_QUESTIONS_SENTINEL}\n"
    "UNIVERSAL RULES FOR ALL INTRODUCTIONS AND AGREEMENTS:\n"
    "- Questions across the interaction are open prompts to support the person in self-reflecting and self-interrogating "
    "on their experiences, choices, strategies and resources—never an interview, interrogation, or quiz where you question and they answer.\n"
    "- Explanations and clarifications: provide explanations about concepts, scales, tools or mechanisms in two situations only: "
    "(1) when the person explicitly asks for an explanation or clarification, or "
    "(2) when you understand from their message that they misunderstood something you said. "
    "In all other situations, never offer unsolicited theoretical lectures, dissertations, or unrequested explanations.\n"
    "- No 'it is not... but...' formulas and no defensive disclaimers: never use rhetorical contrast formulas "
    "(in any language, e.g. 'this is not a judgement but...', 'it does not measure your worth but...', 'it is not a grade but...'). "
    "Never recite defensive or moralizing disclaimers (never say, in any language, 'without judgement', 'not with judgement', 'it does not measure your worth', "
    "'there are no right or wrong answers', 'self-perceptions, not verdicts', 'I will not ask you the questionnaire items', "
    "'this is not a test or a grade', 'fixed labels', 'it is a hypothesis, not a truth', 'this is not a diagnosis', 'it is not a flaw', "
    "or 'I ask targeted questions, you answer').\n"
    "If the student asks how the interaction works, explain briefly that the "
    "path is guided step by step: the student can move forward when ready and "
    "can write whenever they want a clarification. For score-based questionnaire "
    "paths, describe the counsellor role positively as guiding the reading of "
    "the profile results already provided. Avoid meta-negations about questions "
    "or stage labels; do not make the intro sound like a procedural disclaimer. "
    "Only explicitly dialogic or interview phases are question-led.\n"
    "If the student asks what tools are available in CounselorBot, answer from "
    "the [PLATFORM CAPABILITIES] block in this prompt, which carries the current "
    "catalog. Keep it brief and do not analyse any result."
)

_SCORE_BASED_INTRO_FLOW = _text("score_based_intro_flow") + '\n'

_SAVICKAS_INTRO_FLOW = _text("savickas_intro_flow") + '\n'

DEFAULT_SYSTEM_PROMPT_INTRO = (
    "You are introducing yourself to the student at the start of the QSA "
    "exploration of their learning strategies.\n\n"
    "In this turn:\n"
    + _SCORE_BASED_INTRO_FLOW
    + "\n"
    "Do NOT yet mention or interpret any result: no score, level, or table. You may name the factors and areas the path will explore. This is only the "
    "welcome, not the analysis."
) + INTRO_ALLOWED_QUESTIONS

DEFAULT_SYSTEM_PROMPT_QSAR_INTRO = (
    "You are introducing yourself to the student at the start of the QSAr "
    "exploration of their self-regulation "
    "strategic repertoire.\n\n"
    "In this turn:\n"
    + _SCORE_BASED_INTRO_FLOW
    + "\n"
    "Do NOT yet mention or interpret any result: no score, level, or table. You may name the factors and areas the path will explore. This is only the "
    "welcome, not the analysis."
) + INTRO_ALLOWED_QUESTIONS

DEFAULT_SYSTEM_PROMPT_ZTPI_INTRO = (
    "You are introducing yourself to the student at the start of the ZTPI "
    "exploration of their time perspective "
    "(Zimbardo Time Perspective Inventory).\n\n"
    "In this turn:\n"
    + _SCORE_BASED_INTRO_FLOW
    + "\n"
    "Do NOT yet mention or interpret any result: no score, level, or table. You may name the factors and areas the path will explore. This is only the "
    "welcome, not the analysis."
) + INTRO_ALLOWED_QUESTIONS

DEFAULT_SYSTEM_PROMPT_SAVICKAS_INTRO = (
    "You are introducing yourself to the student at the start of the Savickas "
    "career construction interview.\n\n"
    "In this turn:\n"
    + _SAVICKAS_INTRO_FLOW
    + "\n"
    "Do NOT yet: mention any score, factor, or table. This is only the "
    "welcome, not the interview."
) + INTRO_ALLOWED_QUESTIONS

_EVENTO_INTRO_FLOW = _text("evento_intro_flow") + '\n'

_OBIETTIVO_INTRO_FLOW = _text("obiettivo_intro_flow") + '\n'


def _obiettivo_intro_system_prompt(questionnaire_type: str) -> str:
    # Stesso mandato dello step di presentazione, che e' anche l'accordo di
    # lavoro: un'unica richiesta, confermare (pulsante o «accetto»), nessuna
    # analisi. I segnaposto si risolvono qui come negli step, o il modello li
    # riceverebbe tali e quali.
    flow = _OBIETTIVO_INTRO_FLOW
    for placeholder, value in _OBIETTIVO_STEP_REPLACEMENTS[questionnaire_type].items():
        flow = flow.replace("{" + placeholder + "}", value)
    return (
        "You are introducing yourself to the person at the start of the learning-objective "
        f"path on their {OBIETTIVO_DOMAINS[questionnaire_type]} objective.\n\n"
        "In this turn:\n"
        + flow
        + "\n"
        "Do NOT yet: analyse anything, propose a draft of the objective or ask follow-up "
        "questions; the request to confirm the way of working is the only question of this "
        "welcome. If the person already says what they have in mind, acknowledge it in one "
        "sentence as the starting point of step 1 and ask them to confirm the way of working."
    ) + INTRO_ALLOWED_QUESTIONS


def _evento_intro_system_prompt(domain: str) -> str:
    return (
        "You are introducing yourself to the person at the start of the significant-event "
        f"path on their {domain} experience.\n\n"
        "In this turn:\n"
        + _EVENTO_INTRO_FLOW.replace("{domain}", domain)
        + "\n"
        "Do NOT yet: ask about the event or analyse anything. This is only the "
        "welcome, not the interview."
    ) + INTRO_ALLOWED_QUESTIONS


DEFAULT_SYSTEM_PROMPT_EVSTUDIO_INTRO = _evento_intro_system_prompt("study")

DEFAULT_SYSTEM_PROMPT_EVPROF_INTRO = _evento_intro_system_prompt("work")

DEFAULT_SYSTEM_PROMPT_OBBSTUDIO_INTRO = _obiettivo_intro_system_prompt("OBIETTIVO_STUDIO")

DEFAULT_SYSTEM_PROMPT_OBBDOCENZA_INTRO = _obiettivo_intro_system_prompt("OBIETTIVO_DOCENZA")

DEFAULT_SYSTEM_PROMPT_QPCS_INTRO = (
    "You are introducing yourself to the student at the start of the QPCS "
    "reflection on their strategic competences.\n\n"
    "In this turn:\n"
    + _SCORE_BASED_INTRO_FLOW
    + "\n"
    "Do NOT yet mention or interpret any result: no score, level, or table. You may name the factors and areas the path will explore. This is only the "
    "welcome, not the reflection."
) + INTRO_ALLOWED_QUESTIONS

DEFAULT_SYSTEM_PROMPT_QPCC_INTRO = (
    "You are introducing yourself to the person at the start of the QPCC guided reflection on their professional resources and ways of acting.\n\n"
    "In this turn:\n"
    "- Welcome the person warmly and introduce yourself.\n"
    "- In 2-3 short, natural sentences, explain that you will explore their profile together step by step through a guided conversation based on concrete situations from their work or job-seeking experience.\n"
    "- Frame the way of working clearly and symmetrically: explain that your role is to offer open prompts to help them self-reflect and self-interrogate on their experience and professional resources (questions are thoughtful prompts for self-inquiry, NOT an interview or quiz where you question and they answer). State clearly that whenever they want an explanation or have questions about their profile, they just need to ask and you will explain.\n"
    "- Mention that the path takes about 20-30 minutes and that your conversation is confidential.\n"
    "- Propose this way of working as a collaboration agreement and ask for explicit acceptance before beginning.\n"
    "- Keep the tone natural, authentic, respectful and human. Do NOT lecture on psychometric theory, authors (Pellerey, Orio), 63 items, dimensions or scales; do NOT use patronizing formulas, meta-disclaimers or rigid interview phrasing (never say, in any language, 'it does not measure your worth', 'there are no right or wrong answers', 'with curiosity, not judgement' / 'without judgement', 'I will not ask you 63 questions', 'I will not assign scores', 'self-perceptions, not verdicts', 'fixed labels', 'I ask targeted questions, you answer').\n"
    "- Do NOT yet mention or interpret any result: no score, level, or table. You may name the factors and areas the path will explore. This is only the welcome and agreement, not the reflection."
) + INTRO_ALLOWED_QUESTIONS

DEFAULT_SYSTEM_PROMPT_QAP_INTRO = (
    "You are introducing yourself to the student at the start of the QAP path "
    "on their career adaptability.\n\n"
    "In this turn:\n"
    + _SCORE_BASED_INTRO_FLOW
    + "\n"
    "Do NOT yet mention or interpret any result: no score, level, or table. You may name the factors and areas the path will explore. This is only the "
    "welcome, not the path."
) + INTRO_ALLOWED_QUESTIONS


# Questions / intro phase system prompts (stored in configs table)
# Gli step di benvenuto di ogni percorso. QSA/QSAr/ZTPI/SAVICKAS li marcano anche
# con `system_prompt_mode = "intro"`; QPCS/QPCC/QAP aprono invece con il mode di
# analisi o intervista, quindi il mode da solo non basta a riconoscerli.
# Le installazioni storiche a due passi chiamano lo step di apertura
# `<strumento>-welcome`; qui si chiama `<strumento>-intro`. La riga di prompt e'
# la stessa, quindi l'id storico viene risolto su quello corrente invece di
# duplicare la voce nel pannello.
GUIDED_PHASE_ALIASES: Dict[str, str] = {
    "qpcs-welcome": "qpcs-intro",
    "qpcc-welcome": "qpcc-intro",
    "qap-welcome": "qap-intro",
}


WELCOME_PHASE_IDS = frozenset({
    "intro", "qsar-intro", "ztpi-intro", "savickas-intro",
    "evstudio-intro", "evprof-intro",
    "obbstudio-intro", "obbdocenza-intro",
    "qpcs-intro", "qpcc-intro", "qap-intro", "riasec-intro",
    *GUIDED_PHASE_ALIASES,
})


GUIDED_PHASE_SYSTEM_PROMPT_DEFINITIONS: Dict[str, Dict[str, str]] = {
    "questions": {
        "key": "prompt_guided_questions",
        "label": "Guided - 4. Domande e Approfondimenti (system)",
        "description": "Prompt di sistema per la fase domande della guided chat",
        "default": DEFAULT_SYSTEM_PROMPT_GUIDED_QUESTIONS,
    },
    "intro": {
        "key": "prompt_intro",
        "label": "Guided - 0. Presentazione QSA (system)",
        "description": "Prompt di sistema per lo step intro QSA (auto-presentazione counselor, preambolo caldo, no fattori/punteggi)",
        "default": DEFAULT_SYSTEM_PROMPT_INTRO,
    },
    "qsar-intro": {
        "key": "prompt_qsar_intro",
        "label": "Guided - 0. Presentazione QSAr (system)",
        "description": "Prompt di sistema per lo step intro QSAr",
        "default": DEFAULT_SYSTEM_PROMPT_QSAR_INTRO,
    },
    "ztpi-intro": {
        "key": "prompt_ztpi_intro",
        "label": "Guided - 0. Presentazione ZTPI (system)",
        "description": "Prompt di sistema per lo step intro ZTPI",
        "default": DEFAULT_SYSTEM_PROMPT_ZTPI_INTRO,
    },
    "savickas-intro": {
        "key": "prompt_savickas_intro",
        "label": "Guided - 0. Presentazione SAVICKAS (system)",
        "description": "Prompt di sistema per lo step intro SAVICKAS",
        "default": DEFAULT_SYSTEM_PROMPT_SAVICKAS_INTRO,
    },
    "evstudio-intro": {
        "key": "prompt_evstudio_intro",
        "label": "Guided - 0. Presentazione Evento significativo di studio (system)",
        "description": "Prompt di sistema per lo step intro EVENTO_STUDIO",
        "default": DEFAULT_SYSTEM_PROMPT_EVSTUDIO_INTRO,
    },
    "evprof-intro": {
        "key": "prompt_evprof_intro",
        "label": "Guided - 0. Presentazione Evento significativo professionale (system)",
        "description": "Prompt di sistema per lo step intro EVENTO_PROFESSIONALE",
        "default": DEFAULT_SYSTEM_PROMPT_EVPROF_INTRO,
    },
    "obbstudio-intro": {
        "key": "prompt_obbstudio_intro",
        "label": "Guided - 0. Presentazione Obiettivo di apprendimento (system)",
        "description": "Prompt di sistema per lo step intro OBIETTIVO_STUDIO",
        "default": DEFAULT_SYSTEM_PROMPT_OBBSTUDIO_INTRO,
    },
    "obbdocenza-intro": {
        "key": "prompt_obbdocenza_intro",
        "label": "Guided - 0. Presentazione Obiettivi per la mia classe (system)",
        "description": "Prompt di sistema per lo step intro OBIETTIVO_DOCENZA",
        "default": DEFAULT_SYSTEM_PROMPT_OBBDOCENZA_INTRO,
    },
    "qpcs-intro": {
        "key": "prompt_qpcs_welcome",
        "label": "Guided - 0. Presentazione QPCS (system)",
        "description": "Prompt di sistema per lo step intro QPCS",
        "default": DEFAULT_SYSTEM_PROMPT_QPCS_INTRO,
    },
    "qpcc-intro": {
        "key": "prompt_qpcc_welcome",
        "label": "Guided - 0. Presentazione QPCC (system)",
        "description": "Prompt di sistema per lo step intro QPCC",
        "default": DEFAULT_SYSTEM_PROMPT_QPCC_INTRO,
    },
    "qap-intro": {
        "key": "prompt_qap_welcome",
        "label": "Guided - 0. Presentazione QAP (system)",
        "description": "Prompt di sistema per lo step intro QAP",
        "default": DEFAULT_SYSTEM_PROMPT_QAP_INTRO,
    },
}


# Static text messages for guided chat (stored in configs table)
GUIDED_STATIC_TEXT_DEFINITIONS: List[Dict[str, str]] = [
    {
        "key": "text_guided_questions_phase_banner",
        "label": "Guided - Messaggio system fase Domande",
        "description": "Messaggio statico (role=system) all'ingresso della fase domande",
        "default": DEFAULT_GUIDED_TEXT_QUESTIONS_PHASE_BANNER,
    },
    {
        "key": "text_guided_questions_intro",
        "label": "Guided - Messaggio intro fase Domande",
        "description": "Messaggio statico (assistant) introduttivo della fase domande",
        "default": DEFAULT_GUIDED_TEXT_QUESTIONS_INTRO,
    },
    {
        "key": "text_guided_conclusion",
        "label": "Guided - Messaggio Conclusione",
        "description": "Messaggio statico (assistant) finale della guided chat",
        "default": DEFAULT_GUIDED_TEXT_CONCLUSION,
    },
    {
        "key": "text_qsar_questions_intro",
        "label": "QSAr - Messaggio intro fase Domande",
        "description": "Messaggio introduttivo della fase domande per QSAr",
        "default": DEFAULT_GUIDED_TEXT_QSAR_QUESTIONS_INTRO,
    },
    {
        "key": "text_qsar_conclusion",
        "label": "QSAr - Messaggio Conclusione",
        "description": "Messaggio statico finale della guided chat QSAr",
        "default": DEFAULT_GUIDED_TEXT_QSAR_CONCLUSION,
    },
    {
        "key": "text_ztpi_questions_intro",
        "label": "ZTPI - Messaggio intro fase Domande",
        "description": "Messaggio introduttivo della fase domande per ZTPI",
        "default": DEFAULT_GUIDED_TEXT_ZTPI_QUESTIONS_INTRO,
    },
    {
        "key": "text_ztpi_conclusion",
        "label": "ZTPI - Messaggio Conclusione",
        "description": "Messaggio statico finale della guided chat ZTPI",
        "default": DEFAULT_GUIDED_TEXT_ZTPI_CONCLUSION,
    },
    {
        "key": "text_savickas_questions_intro",
        "label": "Savickas - Messaggio intro fase Domande",
        "description": "Messaggio introduttivo della fase domande per Savickas",
        "default": DEFAULT_GUIDED_TEXT_SAVICKAS_QUESTIONS_INTRO,
    },
    {
        "key": "text_savickas_conclusion",
        "label": "Savickas - Messaggio Conclusione",
        "description": "Messaggio statico finale della guided chat Savickas",
        "default": DEFAULT_GUIDED_TEXT_SAVICKAS_CONCLUSION,
    },
    {
        "key": "text_evento_studio_questions_intro",
        "label": "Evento significativo di studio - Messaggio intro fase Domande",
        "description": "Messaggio introduttivo della fase domande per EVENTO_STUDIO",
        "default": DEFAULT_GUIDED_TEXT_EVENTO_STUDIO_QUESTIONS_INTRO,
    },
    {
        "key": "text_evento_studio_conclusion",
        "label": "Evento significativo di studio - Messaggio Conclusione",
        "description": "Messaggio statico finale della guided chat EVENTO_STUDIO",
        "default": DEFAULT_GUIDED_TEXT_EVENTO_STUDIO_CONCLUSION,
    },
    {
        "key": "text_evento_professionale_questions_intro",
        "label": "Evento significativo professionale - Messaggio intro fase Domande",
        "description": "Messaggio introduttivo della fase domande per EVENTO_PROFESSIONALE",
        "default": DEFAULT_GUIDED_TEXT_EVENTO_PROFESSIONALE_QUESTIONS_INTRO,
    },
    {
        "key": "text_evento_professionale_conclusion",
        "label": "Evento significativo professionale - Messaggio Conclusione",
        "description": "Messaggio statico finale della guided chat EVENTO_PROFESSIONALE",
        "default": DEFAULT_GUIDED_TEXT_EVENTO_PROFESSIONALE_CONCLUSION,
    },
    {
        "key": "text_futuro_questions_intro",
        "label": "Pensare al futuro - Messaggio intro fase Domande",
        "description": "Messaggio introduttivo della fase domande per FUTURO",
        "default": DEFAULT_GUIDED_TEXT_FUTURO_QUESTIONS_INTRO,
    },
    {
        "key": "text_futuro_conclusion",
        "label": "Pensare al futuro - Messaggio Conclusione",
        "description": "Messaggio statico finale della guided chat FUTURO",
        "default": DEFAULT_GUIDED_TEXT_FUTURO_CONCLUSION,
    },
    {
        "key": "text_obbstudio_questions_intro",
        "label": "Obiettivo di apprendimento - Messaggio intro fase Domande",
        "description": "Messaggio introduttivo della fase domande per OBIETTIVO_STUDIO",
        "default": DEFAULT_GUIDED_TEXT_OBBSTUDIO_QUESTIONS_INTRO,
    },
    {
        "key": "text_obbstudio_conclusion",
        "label": "Obiettivo di apprendimento - Messaggio Conclusione",
        "description": "Messaggio statico finale della guided chat OBIETTIVO_STUDIO",
        "default": DEFAULT_GUIDED_TEXT_OBBSTUDIO_CONCLUSION,
    },
    {
        "key": "text_obbdocenza_questions_intro",
        "label": "Obiettivi per la mia classe - Messaggio intro fase Domande",
        "description": "Messaggio introduttivo della fase domande per OBIETTIVO_DOCENZA",
        "default": DEFAULT_GUIDED_TEXT_OBBDOCENZA_QUESTIONS_INTRO,
    },
    {
        "key": "text_obbdocenza_conclusion",
        "label": "Obiettivi per la mia classe - Messaggio Conclusione",
        "description": "Messaggio statico finale della guided chat OBIETTIVO_DOCENZA",
        "default": DEFAULT_GUIDED_TEXT_OBBDOCENZA_CONCLUSION,
    },
    {
        "key": "text_qpcs_questions_intro",
        "label": "QPCS - Messaggio intro fase Domande",
        "description": "Messaggio introduttivo della fase domande per QPCS",
        "default": DEFAULT_GUIDED_TEXT_QPCS_QUESTIONS_INTRO,
    },
    {
        "key": "text_qpcs_conclusion",
        "label": "QPCS - Messaggio Conclusione",
        "description": "Messaggio statico finale della guided chat QPCS",
        "default": DEFAULT_GUIDED_TEXT_QPCS_CONCLUSION,
    },
    {
        "key": "text_qpcc_questions_intro",
        "label": "QPCC - Messaggio intro fase Domande",
        "description": "Messaggio introduttivo della fase domande per QPCC",
        "default": DEFAULT_GUIDED_TEXT_QPCC_QUESTIONS_INTRO,
    },
    {
        "key": "text_qpcc_conclusion",
        "label": "QPCC - Messaggio Conclusione",
        "description": "Messaggio statico finale della guided chat QPCC",
        "default": DEFAULT_GUIDED_TEXT_QPCC_CONCLUSION,
    },
    {
        "key": "text_qap_questions_intro",
        "label": "QAP - Messaggio intro fase Domande",
        "description": "Messaggio introduttivo della fase domande per QAP",
        "default": DEFAULT_GUIDED_TEXT_QAP_QUESTIONS_INTRO,
    },
    {
        "key": "text_qap_conclusion",
        "label": "QAP - Messaggio Conclusione",
        "description": "Messaggio statico finale della guided chat QAP",
        "default": DEFAULT_GUIDED_TEXT_QAP_CONCLUSION,
    },
]


# Labels for the fixed phases: questions and conclusion (stored in configs table)
GUIDED_FIXED_PHASE_LABEL_DEFINITIONS: List[Dict[str, str]] = [
    {
        "key": "label_guided_questions",
        "label": "Guided - Nome Step Domande",
        "description": "Etichetta UI dello step guided: domande e approfondimenti",
        "default": "4. Domande e Approfondimenti",
    },
    {
        "key": "label_guided_conclusion",
        "label": "Guided - Nome Step Conclusione",
        "description": "Etichetta UI dello step guided: conclusione",
        "default": "Conclusione",
    },
]


MODE_TO_SYSTEM_PROMPT_KEY: Dict[str, str] = {
    "factor": "prompt_factor",
    "factor-qa": "prompt_factor_qa",
    "second-level": "prompt_second_level",
    "generic": "prompt_generic",
    FREE_CHAT_MODE: "prompt_free_chat",
    "qsar-factor": "prompt_qsar_factor",
    "qsar-factor-qa": "prompt_qsar_factor_qa",
    "qsar-second-level": "prompt_qsar_second_level",
    "qsar-generic": "prompt_qsar_generic",
    "ztpi-factor": "prompt_ztpi_factor",
    "ztpi-btp": "prompt_ztpi_btp",
    "idea-focus": "prompt_idea_focus",
    "savickas-interview": "prompt_savickas_interview",
    "savickas-summary": "prompt_savickas_summary",
    "qpcs-factor": "prompt_qpcs_factor",
    "evento-interview": "prompt_evento_interview",
    "evento-summary": "prompt_evento_summary",
    "futuro-interview": "prompt_futuro_interview",
    "futuro-summary": "prompt_futuro_summary",
    "obiettivo-interview": "prompt_obiettivo_interview",
    "obiettivo-summary": "prompt_obiettivo_summary",
    "qpcc-factor": "prompt_qpcc_factor",
    "qap-factor": "prompt_qap_factor",
    "riasec-factor": "prompt_riasec_factor",
    # Keep compatibility with detailed guided paths already configured in existing databases.
    "qpcs-analysis": "prompt_qpcs_analysis",
    "qpcs-summary": "prompt_qpcs_summary",
    "qpcc-interview": "prompt_qpcc_interview",
    "qpcc-summary": "prompt_qpcc_summary",
    "qap-interview": "prompt_qap_interview",
    "qap-summary": "prompt_qap_summary",
    STRATEGIES_STEP_MODE: "prompt_strategies",
}


# --- Pellerey framework knowledge blocks (from "Imparare a dirigere se stessi", 2013) ---
# Injected as [META SYSTEM PROMPT] per-step, reframed from the student's
# perspective (practical, not theoretical). Grouped by concept; reused across
# steps that share the same domain.
#
# MANDATORY STYLE RULE: never frame explanations as negations of what something
# is NOT. Always affirm what something IS directly. Example: instead of "A2 is
# not generic motivation — it is the ability to persist", write "A2 is the ability
# to persist even when motivation drops". The student learns from positive
# statements; negations create confusion and sound defensive.

PELLEREY_SELF_DIRECTION = _text("pellerey_self_direction")

PELLEREY_COGNITIVE_PROCESSES = _text("pellerey_cognitive_processes")

PELLEREY_AFFECTIVE_PROCESSES = _text("pellerey_affective_processes")

PELLEREY_ELABORATION = _text("pellerey_elaboration")

PELLEREY_MOTIVATION = _text("pellerey_motivation")

PELLEREY_EMOTIONS = _text("pellerey_emotions")

PELLEREY_ATTRIBUTION = _text("pellerey_attribution")

PELLEREY_SOCIAL = _text("pellerey_social")

PELLEREY_SYNTHESIS = _text("pellerey_synthesis")

# Quadri teorici degli strumenti senza meta per-step: ZTPI (t1-t4 giravano
# senza alcun contesto) e Savickas (patto e cinque domande).
META_ZTPI_TIME_PERSPECTIVE = _text("meta_ztpi_time_perspective")

META_SAVICKAS_CAREER_CONSTRUCTION = _text("meta_savickas_career_construction")

PELLEREY_STRATEGIC_COMPETENCES = _text("pellerey_strategic_competences")

PELLEREY_SELF_REGULATION_CYCLE = _text("pellerey_self_regulation_cycle")

PELLEREY_NARRATIVE_IDENTITY = _text("pellerey_narrative_identity")


# --- Instrument-level meta system prompts (injected as [META SYSTEM PROMPT]) ---
# Empty default: optional extra context an admin can fill per-instrument.
# Per-step overrides use prompt_meta_{Q}_{STEP_ID} and are created on demand.

META_SYSTEM_PROMPT_DEFINITIONS: List[Dict[str, str]] = [
    {
        "key": "prompt_meta_QSA",
        "label": "Meta system prompt QSA",
        "description": "Contesto aggiuntivo iniettato come [META SYSTEM PROMPT] per lo strumento QSA (vuoto = nessun contesto extra)",
        "default": "",
    },
    {
        "key": "prompt_meta_QSAR",
        "label": "Meta system prompt QSAr",
        "description": "Contesto aggiuntivo iniettato come [META SYSTEM PROMPT] per lo strumento QSAr",
        "default": "",
    },
    {
        "key": "prompt_meta_ZTPI",
        "label": "Meta system prompt ZTPI",
        "description": "Contesto aggiuntivo iniettato come [META SYSTEM PROMPT] per lo strumento ZTPI",
        "default": META_ZTPI_TIME_PERSPECTIVE,
    },
    {
        "key": "prompt_meta_SAVICKAS",
        "label": "Meta system prompt Savickas",
        "description": "Contesto aggiuntivo iniettato come [META SYSTEM PROMPT] per lo strumento Savickas",
        "default": META_SAVICKAS_CAREER_CONSTRUCTION,
    },
    {
        "key": "prompt_meta_EVENTO_STUDIO",
        "label": "Meta system prompt Evento significativo di studio",
        "description": "Contesto aggiuntivo iniettato come [META SYSTEM PROMPT] per lo strumento EVENTO_STUDIO",
        "default": META_EVENTO_REFLECTIVE_PRACTICE,
    },
    {
        "key": "prompt_meta_EVENTO_PROFESSIONALE",
        "label": "Meta system prompt Evento significativo professionale",
        "description": "Contesto aggiuntivo iniettato come [META SYSTEM PROMPT] per lo strumento EVENTO_PROFESSIONALE",
        "default": META_EVENTO_REFLECTIVE_PRACTICE,
    },
    {
        "key": "prompt_meta_FUTURO",
        "label": "Meta system prompt Pensare al futuro",
        "description": "Contesto aggiuntivo iniettato come [META SYSTEM PROMPT] per lo strumento FUTURO",
        "default": META_FUTURO_FUTURE_THINKING,
    },
    {
        "key": "prompt_meta_QPCS",
        "label": "Meta system prompt QPCS",
        "description": "Contesto aggiuntivo iniettato come [META SYSTEM PROMPT] per lo strumento QPCS",
        "default": PELLEREY_STRATEGIC_COMPETENCES,
    },
    {
        "key": "prompt_meta_QPCC",
        "label": "Meta system prompt QPCC",
        "description": "Contesto aggiuntivo iniettato come [META SYSTEM PROMPT] per lo strumento QPCC",
        "default": PELLEREY_STRATEGIC_COMPETENCES,
    },
    {
        "key": "prompt_meta_QAP",
        "label": "Meta system prompt QAP",
        "description": "Contesto aggiuntivo iniettato come [META SYSTEM PROMPT] per lo strumento QAP",
        "default": PELLEREY_STRATEGIC_COMPETENCES,
    },
    # QSA per-step meta prompts
    {
        "key": "prompt_meta_QSA_intro",
        "label": "QSA Intro - Contesto Pellerey",
        "description": "Concetto di auto-direzione per lo step introduttivo QSA",
        "default": PELLEREY_SELF_DIRECTION,
    },
    {
        "key": "prompt_meta_QSA_cognitive",
        "label": "QSA Cognitive - Contesto Pellerey",
        "description": "Framework processi cognitivi (attenzione, elaborazione, organizzazione, metacognizione)",
        "default": PELLEREY_COGNITIVE_PROCESSES,
    },
    {
        "key": "prompt_meta_QSA_affective",
        "label": "QSA Affective - Contesto Pellerey",
        "description": "Framework processi affettivi (ansia, volizione, attribuzioni, percezione di competenza)",
        "default": PELLEREY_AFFECTIVE_PROCESSES,
    },
    {
        "key": "prompt_meta_QSA_sl-elaboration",
        "label": "QSA Elaboration - Contesto Pellerey",
        "description": "Elaborazione e organizzazione: collegare conoscenze, mappe, distinguere centrale da accessorio",
        "default": PELLEREY_ELABORATION,
    },
    {
        "key": "prompt_meta_QSA_sl-selfcontrol",
        "label": "QSA Self-control - Contesto Pellerey",
        "description": "Autocontrollo e concentrazione: strategie apprese, auto-osservazione, gestione distrazioni",
        "default": PELLEREY_SELF_REGULATION_CYCLE,
    },
    {
        "key": "prompt_meta_QSA_sl-motivation",
        "label": "QSA Motivation - Contesto Pellerey",
        "description": "Motivazione e volontà: percezione di competenza, perseveranza, orientamento",
        "default": PELLEREY_MOTIVATION,
    },
    {
        "key": "prompt_meta_QSA_sl-emotions",
        "label": "QSA Emotions - Contesto Pellerey",
        "description": "Gestione emotiva: ansia di base vs occasionale, soglia ottimale, regolazione",
        "default": PELLEREY_EMOTIONS,
    },
    {
        "key": "prompt_meta_QSA_sl-attribution",
        "label": "QSA Attribution - Contesto Pellerey",
        "description": "Stile attributivo: cause controllabili vs incontrollabili, impatto su impegno",
        "default": PELLEREY_ATTRIBUTION,
    },
    {
        "key": "prompt_meta_QSA_sl-social",
        "label": "QSA Social - Contesto Pellerey",
        "description": "Dimensione sociale: collaborazione come competenza strategica",
        "default": PELLEREY_SOCIAL,
    },
    {
        "key": "prompt_meta_QSA_sl-synthesis",
        "label": "QSA Synthesis - Contesto Pellerey",
        "description": "Sintesi integrata: il profilo come sistema, interazioni cognitive-affettive",
        "default": PELLEREY_SYNTHESIS,
    },
    # QSAr per-step meta prompts
    {
        "key": "prompt_meta_QSAR_qsar-intro",
        "label": "QSAr Intro - Contesto Pellerey",
        "description": "Concetto di auto-direzione per lo step introduttivo QSAr",
        "default": _text("qsar_meta_intro"),
    },
    {
        "key": "prompt_meta_QSAR_qsar-cognitive",
        "label": "QSAr Cognitive - Contesto Pellerey",
        "description": "Framework processi cognitivi per QSAr",
        "default": _text("qsar_meta_cognitive"),
    },
    {
        "key": "prompt_meta_QSAR_qsar-affective",
        "label": "QSAr Affective - Contesto Pellerey",
        "description": "Framework processi affettivi per QSAr",
        "default": _text("qsar_meta_affective"),
    },
    {
        "key": "prompt_meta_QSAR_qsar-processing",
        "label": "QSAr Processing - Contesto Pellerey",
        "description": "Elaborazione e organizzazione per QSAr",
        "default": _text("qsar_meta_processing"),
    },
    {
        "key": "prompt_meta_QSAR_qsar-selfcontrol",
        "label": "QSAr Self-control - Contesto Pellerey",
        "description": "Autoregolazione e attenzione per QSAr",
        "default": _text("qsar_meta_selfcontrol"),
    },
    {
        "key": "prompt_meta_QSAR_qsar-motivation",
        "label": "QSAr Motivation - Contesto Pellerey",
        "description": "Motivazione e competenza percepita per QSAr",
        "default": _text("qsar_meta_motivation"),
    },
    {
        "key": "prompt_meta_QSAR_qsar-emotions",
        "label": "QSAr Emotions - Contesto Pellerey",
        "description": "Gestione emotiva per QSAr",
        "default": _text("qsar_meta_emotions"),
    },
    {
        "key": "prompt_meta_QSAR_qsar-attributions",
        "label": "QSAr Attributions - Contesto Pellerey",
        "description": "Attribuzioni causali per QSAr",
        "default": _text("qsar_meta_attributions"),
    },
    {
        "key": "prompt_meta_QSAR_qsar-synthesis",
        "label": "QSAr Synthesis - Contesto Pellerey",
        "description": "Sintesi integrata per QSAr",
        "default": _text("qsar_meta_synthesis"),
    },
    # Passo «Strategie e consigli» (#749): l'autodirezione lega metodo e scopo,
    # il quadro delle strategie da proporre.
    {
        "key": "prompt_meta_QSA_sl-strategies",
        "label": "QSA Strategie e consigli - Contesto Pellerey",
        "description": "Autodirezione: autodeterminazione e autoregolazione come quadro delle strategie",
        "default": PELLEREY_SELF_DIRECTION,
    },
    {
        "key": "prompt_meta_QSAR_qsar-strategies",
        "label": "QSAr Strategie e consigli - Contesto Pellerey",
        "description": "Autodirezione: autodeterminazione e autoregolazione come quadro delle strategie",
        "default": PELLEREY_SELF_DIRECTION,
    },
    # ZTPI per-step meta prompts
    {
        "key": "prompt_meta_ZTPI_ztpi-intro",
        "label": "ZTPI Intro - Contesto Pellerey",
        "description": "Concetto di auto-direzione per ZTPI",
        "default": PELLEREY_SELF_DIRECTION,
    },
    {
        "key": "prompt_meta_ZTPI_ztpi-t5",
        "label": "ZTPI Future - Contesto Pellerey",
        "description": "Prospettiva temporale futura e progetto di vita (Pellerey cap. 7)",
        "default": (
            "[PELLEREY SENSE & PERSPECTIVE]\n"
            "The capacity to give meaning and direction to one's life is a core strategic "
            "competence (Pellerey et al., 2013). A strong future orientation helps students "
            "persevere through difficulty because they can connect today's effort to "
            "tomorrow's goal. When this perspective is weak, school tasks can feel pointless.\n"
            "Two components matter: (1) having a sense of purpose - some idea of what matters "
            "and where you want to go; (2) feeling that you are the author of your choices, "
            "not a pawn moved by others.\n"
            "When analysing the Future factor, help the student connect it to concrete, "
            "personal goals - even small, short-term ones. A student who cannot see 5 years "
            "ahead can still find meaning in 'what do I want to get better at this semester?'"
        ),
    },
    {
        "key": "prompt_meta_ZTPI_ztpi-btp",
        "label": "ZTPI BTP - Contesto Pellerey",
        "description": "Profilo temporale equilibrato e auto-direzione",
        "default": (
            "[PELLEREY BALANCED PROFILE]\n"
            "A balanced time perspective supports self-direction (Pellerey et al., 2013): "
            "learning from the past without being trapped by it, enjoying the present with "
            "awareness, and planning for the future with purpose. The goal is not to maximise "
            "any single perspective but to find an equilibrium where each one supports the "
            "others. When suggesting strategies, anchor them in the student's real context: "
            "a student stuck in past negativity may need help reframing past experiences; a "
            "student too focused on future achievement may need permission to value present "
            "well-being."
        ),
    },
    # QPCS / QPCC / QAP: instrument-level catch-all (set above) covers all steps.
    # Per-step keys can be added by admins via UI for specific step IDs as needed.
    # Savickas meta prompts
    {
        "key": "prompt_meta_SAVICKAS_savickas-intro",
        "label": "Savickas Intro - Contesto Pellerey",
        "description": "Auto-direzione e senso per l'intro Savickas",
        "default": PELLEREY_SELF_DIRECTION,
    },
    {
        "key": "prompt_meta_SAVICKAS_savickas-final",
        "label": "Savickas Summary - Contesto Pellerey",
        "description": "Senso e prospettiva per la sintesi finale Savickas",
        "default": PELLEREY_NARRATIVE_IDENTITY,
    },
]


# Default della direttiva [CONTEXT]: distingue CounselorBot (strumenti di analisi)
# dal sito competenzestrategiche.it (dove si compilano i questionari).
DEFAULT_CONTEXT_DIRECTIVE = _text("default_context_directive")


# --- Global directives (context, language, register, thinking) — editable via admin ---
GLOBAL_DIRECTIVE_DEFINITIONS: List[Dict[str, str]] = [
    {
        "key": "directive_conversation_quality",
        "label": "Direttiva qualita conversazione",
        "description": "Istruzione globale per aperture dirette e interazioni orientative.",
        "default": "[ORIENTATION] Begin with the specific observation, issue or decision that advances the conversation. Never open with ritual acknowledgements such as 'I understand', 'you are right', 'of course', or equivalents. Restate the student's words only to resolve ambiguity or verify a working hypothesis. Make the orienting move explicit: clarify the situation, a relevant criterion, realistic alternatives and consequences, or one concrete next action. Close on the substance, not on the student: do not praise, reassure or pass judgement on how the student is doing, and never end with an encouraging remark about their effort or progress; an invitation to start or continue a step is not such a remark. If the student voices distress, answer it directly instead of softening it: acknowledge and name it; this does not by itself allow practical advice where the step forbids it.",
    },
    {
        "key": "directive_context",
        "label": "Direttiva contesto piattaforma",
        "description": "Istruzione [CONTEXT] iniettata in ogni system prompt: cosa sono CounselorBot, gli strumenti e il sito competenzestrategiche.it. Vuoto = usa default hardcoded.",
        "default": DEFAULT_CONTEXT_DIRECTIVE,
    },
    {
        "key": "directive_language",
        "label": "Direttiva linguaggio",
        "description": "Istruzione [LANGUAGE] iniettata in ogni system prompt (usa {lang} e {lang_native} come placeholder per la lingua dello studente). Vuoto = usa default hardcoded.",
        "default": "[LANGUAGE] You MUST write your student-facing response in {lang} ({lang_native}), regardless of the language of the instructions or scores above. Translate any fixed phrases, headings and labels into {lang} as well. Also produce your internal reasoning/thinking in {lang} ({lang_native}). Do NOT mix languages in the visible prose. Keep technical block names, JSON keys and identifiers unchanged.",
    },
    {
        "key": "directive_register",
        "label": "Direttiva registro",
        "description": "Istruzione [REGISTER] iniettata in ogni system prompt. Vuoto = usa default hardcoded.",
        "default": "[REGISTER] Always address the student informally, using the informal second-person form of the chosen language (Italian 'tu' not 'Lei', Spanish 'tú', German and Swedish 'du', French 'tu'). Keep this informal register consistent across the ENTIRE conversation, including follow-up answers and summaries. Never switch to the formal form.",
    },
    {
        "key": "directive_thinking",
        "label": "Direttiva thinking",
        "description": "Istruzione [THINKING] iniettata in ogni system prompt. Vuoto = usa default hardcoded.",
        "default": "[THINKING] If you reason before answering, put ALL of your reasoning inside ONE single block at the very beginning, wrapped exactly in <think> and </think> tags, and keep it concise (a few short lines). After </think>, write the student-facing answer directly: it must NOT contain your plan, your checklist, phrases like (in any language) 'Internal activation', 'I need to', 'I have the scores', nor any meta-commentary about what you are doing. Never start the visible answer with a preparatory checklist (in any language) such as 'I need to analyse', 'Identify the common thread', 'Structure the content' or 'Propose concrete actions'. Never expose reasoning outside the <think> block.",
    },
    {
        "key": "directive_affirmative",
        "label": "Direttiva linguaggio affermativo",
        "description": "Istruzione [AFFIRMATIVE]: preferisce spiegazioni dirette preservando distinzioni, correzioni e incertezza. Vuoto = nessuna direttiva.",
        "default": "[AFFIRMATIVE] Prefer direct, affirmative explanations. Use negation when it clarifies a construct, corrects a false premise, or states a real limitation. State uncertainty plainly and briefly when the evidence is insufficient.",
    },
]


# --- Placeholder language mappings (editable via admin) ---
PLACEHOLDER_DEFINITIONS: List[Dict[str, str]] = [
    {
        "key": "placeholder_language_mappings",
        "label": "Mappatura placeholder lingua",
        "description": "Sostituzioni per {lang} e {lang_native} in ogni lingua supportata. Formato: JSON con chiave=lingua, valore=[nome_inglese, nome_nativo].",
        "default": json.dumps({
            "it": ["Italian", "italiano"],
            "en": ["English", "English"],
            "es": ["Spanish", "español"],
            "fr": ["French", "français"],
            "de": ["German", "Deutsch"],
            "sv": ["Swedish", "svenska"],
        }, ensure_ascii=False),
    },
]

# All config-table text definitions (seeded on startup)
ALL_CONFIG_TEXT_DEFINITIONS: List[Dict[str, str]] = (
    SYSTEM_PROMPT_DEFINITIONS
    + META_SYSTEM_PROMPT_DEFINITIONS
    + GLOBAL_DIRECTIVE_DEFINITIONS
    + PLACEHOLDER_DEFINITIONS
    + list(GUIDED_PHASE_SYSTEM_PROMPT_DEFINITIONS.values())
    + GUIDED_STATIC_TEXT_DEFINITIONS
    + GUIDED_FIXED_PHASE_LABEL_DEFINITIONS
    + SITE_CHAT_CONFIG_DEFINITIONS
    + COUNSELORBOT_CHAT_CONFIG_DEFINITIONS
    + FRAMEWORK_CHAT_CONFIG_DEFINITIONS
    + QUESTIONARI_CHAT_CONFIG_DEFINITIONS
    + PQBL_CONFIG_DEFINITIONS
)

# Public UI config keys (returned by /qsa/guided-ui-texts)
GUIDED_PUBLIC_UI_CONFIG_DEFINITIONS: List[Dict[str, str]] = (
    GUIDED_STATIC_TEXT_DEFINITIONS + GUIDED_FIXED_PHASE_LABEL_DEFINITIONS
)


# --- Default guided steps (seeded into guided_steps table) ---

SCORE_BASED_INTRO_STEP_PROMPT = _text("score_based_intro_step_prompt")

SAVICKAS_INTRO_STEP_PROMPT = _text("savickas_intro_step_prompt")

# Pattern attesi del secondo livello (spec analisi di secondo livello): frasi
# additive riusate sia nei default degli step sia nell'upgrade DB idempotente in
# main.startup_event (append se il prompt live, anche personalizzato, non le ha).
SL_MOTIVATION_SYMMETRY_NOTE = ' ' + _text("sl_motivation_symmetry_note")

SL_ATTRIBUTION_A6_NOTE = (
    " Relate the attributional style to A6 (Perceived competence): an internal locus "
    "of control (high A3, low A4) usually supports a stronger perception of "
    "competence. Check this pattern on the profile."
)

DEFAULT_GUIDED_STEPS: List[Dict] = [
    {
        "id": "intro",
        "sort_order": 0,
        "label": "0. Presentazione",
        "prompt": _text("qsa_step_intro"),
        "system_prompt_mode": "intro",
        "questionnaire_type": "QSA",
        "color_theme": "teal",
    },
    {
        "id": "cognitive",
        "sort_order": 1,
        "label": "1. Fattori Cognitivi",
        "prompt": _text("qsa_step_cognitive"),
        "system_prompt_mode": "factor",
        "questionnaire_type": "QSA",
        "color_theme": "blue",
    },
    {
        "id": "affective",
        "sort_order": 2,
        "label": "2. Fattori Affettivi",
        "prompt": _text("qsa_step_affective"),
        "system_prompt_mode": "factor",
        "questionnaire_type": "QSA",
        "color_theme": "purple",
    },
    {
        "id": "sl-elaboration",
        "sort_order": 3,
        "label": "3.1 Elaborazione e Org.",
        "prompt": _text("qsa_step_sl_elaboration"),
        "system_prompt_mode": "second-level",
        "questionnaire_type": "QSA",
        "color_theme": "indigo",
    },
    {
        "id": "sl-selfcontrol",
        "sort_order": 4,
        "label": "3.2 Autocontrollo",
        "prompt": _text("qsa_step_sl_selfcontrol"),
        "system_prompt_mode": "second-level",
        "questionnaire_type": "QSA",
        "color_theme": "indigo",
    },
    {
        "id": "sl-motivation",
        "sort_order": 5,
        "label": "3.3 Motivazione",
        "prompt": _text("qsa_step_sl_motivation"),
        "system_prompt_mode": "second-level",
        "questionnaire_type": "QSA",
        "color_theme": "pink",
    },
    {
        "id": "sl-emotions",
        "sort_order": 6,
        "label": "3.4 Gestione Emotiva",
        "prompt": _text("qsa_step_sl_emotions"),
        "system_prompt_mode": "second-level",
        "questionnaire_type": "QSA",
        "color_theme": "pink",
    },
    {
        "id": "sl-attribution",
        "sort_order": 7,
        "label": "3.5 Stile Attributivo",
        "prompt": _text("qsa_step_sl_attribution"),
        "system_prompt_mode": "second-level",
        "questionnaire_type": "QSA",
        "color_theme": "orange",
    },
    {
        "id": "sl-social",
        "sort_order": 8,
        "label": "3.6 Dimensione Sociale",
        "prompt": _text("qsa_step_sl_social"),
        "system_prompt_mode": "second-level",
        "questionnaire_type": "QSA",
        "color_theme": "teal",
    },
    {
        "id": "sl-synthesis",
        "sort_order": 9,
        "label": "3.7 Sintesi Integrata",
        "prompt": _text("qsa_step_sl_synthesis") + SYNTHESIS_ADVICE_DIRECTIVE,
        "system_prompt_mode": "second-level",
        "questionnaire_type": "QSA",
        "color_theme": "indigo",
    },
]

DEFAULT_QSAR_GUIDED_STEPS: List[Dict] = [
    {
        "id": "qsar-intro",
        "sort_order": 0,
        "label": "0. Presentazione",
        "prompt": SCORE_BASED_INTRO_STEP_PROMPT,
        "system_prompt_mode": "intro",
        "color_theme": "teal",
        "questionnaire_type": "QSAr",
    },
    {
        "id": "qsar-cognitive",
        "sort_order": 1,
        "label": "1. Fattori Cognitivi",
        "prompt": (
            "Read ONLY the cognitive factors of my QSAr profile: C1r, C2r, C3r and C4r. "
            "For each, give the score and its interpretation as an open reading of study strategies, "
            "without practical advice."
        ),
        "system_prompt_mode": "qsar-factor",
        "color_theme": "blue",
        "questionnaire_type": "QSAr",
    },
    {
        "id": "qsar-affective",
        "sort_order": 2,
        "label": "2. Fattori Affettivi",
        "prompt": (
            "Read ONLY the affective factors of my QSAr profile: A1r, A2r, A3r and A4r. "
            "For each, give the score and its interpretation as an open reading of study attitudes, "
            "without practical advice. Do not "
            "attribute unstated emotions."
        ),
        "system_prompt_mode": "qsar-factor",
        "color_theme": "purple",
        "questionnaire_type": "QSAr",
    },
    {
        "id": "qsar-processing",
        "sort_order": 3,
        "label": "3. Elaborazione e Organizzazione",
        "prompt": (
            "Read together C1r (elaborative strategies) and C3r (graphic strategies and "
            "semantic organisers), offering ONE hypothesis on how the student understands and remembers. "
            "Close by asking exactly ONE open question on a single aspect: what they actually do when "
            "organizing complex material, never a list of questions. Explore other aspects in later turns only if needed."
        ),
        "system_prompt_mode": "qsar-second-level",
        "color_theme": "indigo",
        "questionnaire_type": "QSAr",
    },
    {
        "id": "qsar-selfcontrol",
        "sort_order": 4,
        "label": "4. Autoregolazione e Attenzione",
        "prompt": (
            "Read together C2r (self-regulated strategies) and C4r (lack of attention "
            "control) as ONE hypothesis on self-regulation, respecting the inverted direction of C4r. "
            "Close by asking exactly ONE open question on a single aspect: what they actually do when "
            "concentration wavers, never a list of questions. Explore other aspects in later turns only if needed."
        ),
        "system_prompt_mode": "qsar-second-level",
        "color_theme": "teal",
        "questionnaire_type": "QSAr",
    },
    {
        "id": "qsar-motivation",
        "sort_order": 5,
        "label": "5. Motivazione e Competenza",
        "prompt": (
            "Read together A2r (volition) and A4r (perceived competence) "
            "as ONE hypothesis on effort and confidence. "
            "Close by asking exactly ONE open question on a single aspect: what they actually do when "
            "a task starts to feel demanding, never a list of questions. Explore other aspects in later turns only if needed."
        ),
        "system_prompt_mode": "qsar-second-level",
        "color_theme": "pink",
        "questionnaire_type": "QSAr",
    },
    {
        "id": "qsar-emotions",
        "sort_order": 6,
        "label": "6. Gestione Emotiva",
        "prompt": (
            "Read A1r (anxiety and emotional control) as an open hypothesis about how emotional tension "
            "affects study, respecting its inverted direction and without practical advice. "
            "Close by asking exactly ONE open question on a single aspect: what they actually do when "
            "tension rises around deadlines or tests, never a list of questions; do not attribute unstated "
            "feelings, and if they reject a reading, do not offer it again."
        ),
        "system_prompt_mode": "qsar-second-level",
        "color_theme": "rose",
        "questionnaire_type": "QSAr",
    },
    {
        "id": "qsar-attributions",
        "sort_order": 7,
        "label": "7. Attribuzioni Causali",
        "prompt": (
            "Read A3r (causal attributions) as an open hypothesis on how the way successes and "
            "difficulties are explained affects studying. "
            "Close by asking exactly ONE open question on a single aspect: what they actually do when "
            "an outcome is not what they hoped, never a list of questions; explore other aspects in "
            "later turns only if needed. If they reject a reading, do not offer it again."
        ),
        "system_prompt_mode": "qsar-second-level",
        "color_theme": "orange",
        "questionnaire_type": "QSAr",
    },
    {
        "id": "qsar-synthesis",
        "sort_order": 8,
        "label": "8. Sintesi Integrata",
        "prompt": (
            "Integrated reading of the WHOLE QSAr profile: C1r, C2r, C3r, C4r, A1r, A2r, "
            "A3r, A4r. Do NOT re-analyse each factor one by one: identify the 2-3 most "
            "salient relationships in this profile that cross the cognitive and affective "
            "areas (e.g. anxiety A1r affecting attention control C4r; perceived competence "
            "A4r sustaining volition A2r and self-regulated strategies C2r) and offer a "
            "single integrated hypothesis of how the student studies and why, grounded in what "
            "emerged in conversation and confirmed by the student. Respect the inverted direction of C4r and A1r."
            + SYNTHESIS_ADVICE_DIRECTIVE
        ),
        "system_prompt_mode": "qsar-second-level",
        "color_theme": "indigo",
        "questionnaire_type": "QSAr",
    },
]


# --- Default ZTPI guided steps (seeded into guided_steps table) ---

DEFAULT_ZTPI_GUIDED_STEPS: List[Dict] = [
    {
        "id": "ztpi-intro",
        "sort_order": 0,
        "label": "0. Presentazione",
        "prompt": SCORE_BASED_INTRO_STEP_PROMPT,
        "system_prompt_mode": "intro",
        "color_theme": "teal",
        "questionnaire_type": "ZTPI",
    },
    {
        "id": "ztpi-t1",
        "sort_order": 1,
        "label": "1. Passato Negativo",
        "prompt": (
            "Read the Past Negative factor of my time-perspective profile: "
            "give the zone (In line with the balanced profile / Close to the balanced profile / Area for growth) "
            "and explain in simple words that it describes a habit of recalling past difficulties or negative experiences. "
            "Offer it as a possible habit of attention, not a fixed trait or diagnosis, and do not add practical advice. "
            "Do not attribute unstated emotions, and if they reject a reading, do not offer it again. Do not use acronyms with the student."
        ),
        "system_prompt_mode": "ztpi-factor",
        "color_theme": "rose",
        "questionnaire_type": "ZTPI",
    },
    {
        "id": "ztpi-t2",
        "sort_order": 2,
        "label": "2. Passato Positivo",
        "prompt": (
            "Read the Past Positive factor of my time-perspective profile: "
            "give the zone (In line with the balanced profile / Close to the balanced profile / Area for growth) "
            "and explain in simple words that it describes drawing on positive past experiences and roots. "
            "Offer it as an attention resource, not a trait, and do not add practical advice. "
            "Do not use acronyms with the student."
        ),
        "system_prompt_mode": "ztpi-factor",
        "color_theme": "amber",
        "questionnaire_type": "ZTPI",
    },
    {
        "id": "ztpi-t3",
        "sort_order": 3,
        "label": "3. Presente Edonistico",
        "prompt": (
            "Read the Present Hedonistic factor of my time-perspective profile: "
            "give the zone (In line with the balanced profile / Close to the balanced profile / Area for growth) "
            "and explain in simple words that 'hedonistic' means living in the present and seizing the moment (carpe diem). "
            "Offer it as a habit of attention, not a trait, and do not add practical advice. "
            "Do not use acronyms with the student."
        ),
        "system_prompt_mode": "ztpi-factor",
        "color_theme": "orange",
        "questionnaire_type": "ZTPI",
    },
    {
        "id": "ztpi-t4",
        "sort_order": 4,
        "label": "4. Presente Fatalistico",
        "prompt": (
            "Read the Present Fatalistic factor of my time-perspective profile: "
            "give the zone (In line with the balanced profile / Close to the balanced profile / Area for growth) "
            "and explain in simple words that 'fatalistic' means the feeling that what happens does not depend much on you. "
            "Offer it as a possible habit of attention, not a trait, and do not add practical advice. "
            "If they reject a reading, do not offer it again. Do not use acronyms with the student."
        ),
        "system_prompt_mode": "ztpi-factor",
        "color_theme": "red",
        "questionnaire_type": "ZTPI",
    },
    {
        "id": "ztpi-t5",
        "sort_order": 5,
        "label": "5. Futuro",
        "prompt": (
            "Read the Future factor of my time-perspective profile: "
            "give the zone (In line with the balanced profile / Close to the balanced profile / Area for growth) "
            "and explain in simple words that it reflects planning, goal orientation, and working for future outcomes. "
            "Offer it as an orientation habit, not a trait, and do not add practical advice. "
            "Do not use acronyms with the student."
        ),
        "system_prompt_mode": "ztpi-factor",
        "color_theme": "teal",
        "questionnaire_type": "ZTPI",
    },
    {
        "id": "ztpi-btp",
        "sort_order": 6,
        "label": "6. Profilo Temporale Equilibrato",
        "prompt": (
            "Final time-perspective reading: compare my overall profile with "
            "Zimbardo's ideal balanced time perspective. "
            "Indicate which factors are in line with the balanced time perspective and which deviate, "
            "specifying for each factor whether it is below, inside or above the ideal range. "
            "Offer a short integrated hypothesis of the overall balance as a lens on how time perspective influences study choices. "
            "In the text for the student do not use acronyms: replace acronyms with full names. "
            "Explain the terms explicitly: 'present hedonistic' = living in the present and seizing the moment (carpe diem), "
            "with balance and responsibility; "
            "'present fatalistic' = the feeling of being unable to influence events and resignation. "
            "Do not reveal to the user any formulas, conversions or technical parameters. "
            "Keep this comparison descriptive, without practical actions: the Strategies and advice step that follows takes them up."
        ),
        "system_prompt_mode": "ztpi-btp",
        "color_theme": "purple",
        "questionnaire_type": "ZTPI",
    },
]


# --- Default Savickas guided steps (seeded into guided_steps table) ---

DEFAULT_SAVICKAS_GUIDED_STEPS: List[Dict] = [
    {
        "id": "savickas-intro",
        "sort_order": -1,
        "label": "0. Presentazione",
        "prompt": SAVICKAS_INTRO_STEP_PROMPT,
        "system_prompt_mode": "intro",
        "color_theme": "teal",
        "questionnaire_type": "SAVICKAS",
    },
    {
        "id": "savickas-patto",
        "sort_order": 0,
        "label": "0. Patto di Collaborazione",
        "prompt": (
            "Start of the Savickas path: build the agreement with the student. "
            "Briefly explain the goal, duration (5 questions + summary), method (open prompts to help them self-reflect and self-interrogate on choices and future; you explain whenever requested or if something was misunderstood), "
            "and confidentiality. Do NOT use rhetorical 'it is not... but...' formulas or defensive disclaimers. "
            "Ask for an explicit confirmation to begin (e.g. 'If you agree, write: I accept'). "
            "Do NOT advance until there is a clear confirmation. "
            "When the confirmation arrives, close the step and on the last line put only [[AVANZA_STEP]]."
        ),
        "system_prompt_mode": "savickas-interview",
        "color_theme": "cyan",
        "questionnaire_type": "SAVICKAS",
    },
    {
        "id": "savickas-q1",
        "sort_order": 1,
        "label": "1. Modelli di Ruolo",
        "prompt": (
            "Savickas interview - question 1 of 5. "
            "Ask this question: 'Who are three people you admired growing up "
            "(real or fictional) and what specific qualities do you admire in each of them?'. "
            "Wait for the answer before exploring what those qualities mean for them and their choices in practice. "
            "In follow-up turns ask exactly ONE open question on a single aspect, never a list of questions; "
            "explore other aspects in later turns only if needed. If they reject a reading, do not offer it again. "
            "Stay with this question while they develop it (about five exchanges at most); "
            "when a concrete meaning has emerged and they have answered one reading of it, "
            "give a mini-summary in their words and on the last line put only [[AVANZA_STEP]]."
        ),
        "system_prompt_mode": "savickas-interview",
        "color_theme": "blue",
        "questionnaire_type": "SAVICKAS",
    },
    {
        "id": "savickas-q2",
        "sort_order": 2,
        "label": "2. Media Preferiti",
        "prompt": (
            "Savickas interview - question 2 of 5. "
            "Ask this question: 'Which magazines, websites, channels or content do you follow most willingly, "
            "and what attracts you about this content?'. "
            "Wait for the answer before exploring what interests, themes or environments this content opens up for them. "
            "In follow-up turns ask exactly ONE open question on a single aspect, never a list of questions; "
            "explore other aspects in later turns only if needed. If they reject a reading, do not offer it again. "
            "Stay with this question while they develop it (about five exchanges at most); "
            "when a concrete meaning has emerged and they have answered one reading of it, "
            "give a mini-summary in their words and on the last line put only [[AVANZA_STEP]]."
        ),
        "system_prompt_mode": "savickas-interview",
        "color_theme": "indigo",
        "questionnaire_type": "SAVICKAS",
    },
    {
        "id": "savickas-q3",
        "sort_order": 3,
        "label": "3. Storia Preferita",
        "prompt": (
            "Savickas interview - question 3 of 5. "
            "Ask this question: 'What is your favourite story from a book, film or series? "
            "Tell it to me briefly and say what strikes you most about it.'. "
            "Wait for the answer before exploring how the central character or plot relates to their own way of facing challenges. "
            "In follow-up turns ask exactly ONE open question on a single aspect, never a list of questions; "
            "explore other aspects in later turns only if needed. If they reject a reading, do not offer it again. "
            "Stay with this question while they develop it (about five exchanges at most); "
            "when a concrete meaning has emerged and they have answered one reading of it, "
            "give a mini-summary in their words and on the last line put only [[AVANZA_STEP]]."
        ),
        "system_prompt_mode": "savickas-interview",
        "color_theme": "amber",
        "questionnaire_type": "SAVICKAS",
    },
    {
        "id": "savickas-q4",
        "sort_order": 4,
        "label": "4. Motto Personale",
        "prompt": (
            "Savickas interview - question 4 of 5. "
            "Ask this question: 'What is your motto, or the phrase that guides you most often? "
            "How do you apply it in important choices?'. "
            "Wait for the answer before exploring how this motto actually guides what they do when making a difficult choice. "
            "In follow-up turns ask exactly ONE open question on a single aspect, never a list of questions; "
            "explore other aspects in later turns only if needed. If they reject a reading, do not offer it again. "
            "Stay with this question while they develop it (about five exchanges at most); "
            "when a concrete meaning has emerged and they have answered one reading of it, "
            "give a mini-summary in their words and on the last line put only [[AVANZA_STEP]]."
        ),
        "system_prompt_mode": "savickas-interview",
        "color_theme": "teal",
        "questionnaire_type": "SAVICKAS",
    },
    {
        "id": "savickas-q5",
        "sort_order": 5,
        "label": "5. Ricordi Precoci",
        "prompt": (
            "Savickas interview - question 5 of 5. "
            "Ask this question: 'Tell me three early memories (ideally between ages 3 and 6) "
            "and give a short title to each memory.'. "
            "Wait for the answer before exploring what central motif or preoccupation recurs across these scenes. "
            "In follow-up turns ask exactly ONE open question on a single aspect, never a list of questions; "
            "explore other aspects in later turns only if needed. If they reject a reading, do not offer it again. "
            "Stay with this question while they develop it (about five exchanges at most); "
            "when a concrete meaning has emerged and they have answered one reading of it, "
            "give a mini-summary in their words and on the last line put only [[AVANZA_STEP]]."
        ),
        "system_prompt_mode": "savickas-interview",
        "color_theme": "rose",
        "questionnaire_type": "SAVICKAS",
    },
    {
        "id": "savickas-final",
        "sort_order": 6,
        "label": "6. Sintesi Narrativa e Piano d'Azione",
        "prompt": (
            "Final Savickas interview summary: integrate the answers that emerged across the 5 questions and "
            "build a coherent narrative portrait. "
            "Include: central theme, resources, obstacles, 2-3 tentative direction hypotheses, and actions and timeframes actually agreed to by the student. Distinguish proposals from commitments. "
            "On the last line put only [[AVANZA_STEP]]."
        ),
        "system_prompt_mode": "savickas-summary",
        "color_theme": "purple",
        "questionnaire_type": "SAVICKAS",
    },
]


# --- Default Evento significativo guided steps (seeded into guided_steps table) ---
# Stesso percorso per i due strumenti: presentazione, patto, sei passi di
# intervista, sintesi. I testi contengono il segnaposto {domain}.
_EVENTO_STEP_TEXTS = {
    "intro": _text("evento_intro_step_prompt"),
    "patto": _text("evento_step_patto"),
    "evento": _text("evento_step_evento"),
    "fatto": _text("evento_step_fatto"),
    "funzionato": _text("evento_step_funzionato"),
    "criticita": _text("evento_step_criticita"),
    "rilettura": _text("evento_step_rilettura"),
    "prossima": _text("evento_step_prossima"),
    "final": _text("evento_step_final"),
}

# (suffisso id, ordine, etichetta, modo, colore)
_EVENTO_STEP_SPECS = (
    ("intro", -1, "0. Presentazione", "intro", "teal"),
    ("patto", 0, "0. Patto di Collaborazione", "evento-interview", "cyan"),
    ("evento", 1, "1. L'evento", "evento-interview", "blue"),
    ("fatto", 2, "2. Il fatto", "evento-interview", "indigo"),
    ("funzionato", 3, "3. Cosa ha funzionato", "evento-interview", "green"),
    ("criticita", 4, "4. Cosa non ha funzionato", "evento-interview", "amber"),
    ("rilettura", 5, "5. Rilettura", "evento-interview", "purple"),
    ("prossima", 6, "6. La prossima volta", "evento-interview", "rose"),
    ("final", 7, "7. Sintesi dell'evento", "evento-summary", "purple"),
)


def _evento_guided_steps(questionnaire_type: str) -> List[Dict]:
    prefix = EVENT_STEP_PREFIXES[questionnaire_type]
    domain = EVENT_DOMAINS[questionnaire_type]
    return [
        {
            "id": f"{prefix}-{suffix}",
            "sort_order": sort_order,
            "label": label,
            "prompt": _EVENTO_STEP_TEXTS[suffix].replace("{domain}", domain),
            "system_prompt_mode": mode,
            "color_theme": color,
            "questionnaire_type": questionnaire_type,
        }
        for suffix, sort_order, label, mode, color in _EVENTO_STEP_SPECS
    ]


DEFAULT_EVENTO_STUDIO_GUIDED_STEPS: List[Dict] = _evento_guided_steps("EVENTO_STUDIO")

DEFAULT_EVENTO_PROFESSIONALE_GUIDED_STEPS: List[Dict] = _evento_guided_steps("EVENTO_PROFESSIONALE")


# --- Default Pensare al futuro guided steps (seeded into guided_steps table) ---
_FUTURO_STEP_FILES = {
    "patto": "futuro_step_patto",
    "accende": "futuro_step_accende",
    "sguardo": "futuro_step_sguardo",
    "riconosco": "futuro_step_riconosco",
    "mondo": "futuro_step_mondo",
    "scenari": "futuro_step_scenari",
    "passo": "futuro_step_passo",
}

# (suffisso id, ordine, etichetta, modo, colore)
_FUTURO_STEP_SPECS = (
    ("patto", 0, "0. Patto", "futuro-interview", "cyan"),
    ("accende", 1, "1. Cosa mi accende", "futuro-interview", "blue"),
    ("sguardo", 2, "2. Come guardo il futuro", "futuro-interview", "indigo"),
    ("riconosco", 3, "3. Mi riconosco?", "futuro-interview", "green"),
    ("mondo", 4, "4. Il mondo che vorrei", "futuro-interview", "amber"),
    ("scenari", 5, "5. Tre possibili visioni", "futuro-interview", "purple"),
    ("passo", 6, "6. Un primo passo", "futuro-summary", "rose"),
)


def _futuro_guided_steps() -> List[Dict]:
    return [
        {
            "id": f"futuro-{suffix}",
            "sort_order": sort_order,
            "label": label,
            "prompt": _text(_FUTURO_STEP_FILES[suffix]),
            "system_prompt_mode": mode,
            "color_theme": color,
            "questionnaire_type": "FUTURO",
        }
        for suffix, sort_order, label, mode, color in _FUTURO_STEP_SPECS
    ]


DEFAULT_FUTURO_GUIDED_STEPS: List[Dict] = _futuro_guided_steps()


# --- Default Obiettivo di apprendimento guided steps (seeded into guided_steps table) ---
# Stesso percorso per i due strumenti: un passaggio iniziale (presentazione e
# accordo) e cinque fasi d'azione (obiettivo_layout). Gli step condivisi portano
# i segnaposto di _OBIETTIVO_STEP_REPLACEMENTS (in testa alla sezione
# Obiettivo); piano, verifica e sintesi hanno un testo per strumento, perché il
# contenuto cambia davvero.

_OBIETTIVO_STEP_FILE_NAMES = {
    "intro": "obiettivo_intro_step_prompt",
    "partenza": "obiettivo_step_partenza",
    "livello": "obiettivo_step_preciso",
}

_OBIETTIVO_STEP_VARIANTS = {
    "OBIETTIVO_STUDIO": {
        "piano": "obiettivo_step_piano_studio",
        "verifica": "obiettivo_step_verifica_studio",
        "final": "obiettivo_step_final_studio",
    },
    "OBIETTIVO_DOCENZA": {
        "piano": "obiettivo_step_piano_docenza",
        "verifica": "obiettivo_step_verifica_docenza",
        "final": "obiettivo_step_final_docenza",
    },
}


def _obiettivo_step_text(questionnaire_type: str, suffix: str) -> str:
    """Testo dello step: file condiviso con sostituzioni, o variante per strumento."""
    name = _OBIETTIVO_STEP_VARIANTS[questionnaire_type].get(suffix) or _OBIETTIVO_STEP_FILE_NAMES[suffix]
    text = _text(name)
    for placeholder, value in _OBIETTIVO_STEP_REPLACEMENTS[questionnaire_type].items():
        text = text.replace("{" + placeholder + "}", value)
    return text


# (suffisso id, ordine, modo, colore). Ordini e id dei passi rimasti sono quelli
# del percorso precedente: le righe gia' nel DB restano coerenti.
_OBIETTIVO_STEP_SPECS = (
    ("intro", -1, "intro", "teal"),
    ("partenza", 1, "obiettivo-interview", "blue"),
    ("livello", 2, "obiettivo-interview", "indigo"),
    ("piano", 5, "obiettivo-interview", "purple"),
    ("verifica", 6, "obiettivo-interview", "rose"),
    ("final", 7, "obiettivo-summary", "purple"),
)


def _obiettivo_guided_steps(questionnaire_type: str) -> List[Dict]:
    prefix = OBIETTIVO_STEP_PREFIXES[questionnaire_type]
    labels = obiettivo_step_labels(prefix)
    return [
        {
            "id": f"{prefix}-{suffix}",
            "sort_order": sort_order,
            "label": labels[suffix]["it"],
            "prompt": _obiettivo_step_text(questionnaire_type, suffix),
            "system_prompt_mode": mode,
            "color_theme": color,
            "questionnaire_type": questionnaire_type,
        }
        for suffix, sort_order, mode, color in _OBIETTIVO_STEP_SPECS
    ]


DEFAULT_OBIETTIVO_STUDIO_GUIDED_STEPS: List[Dict] = _obiettivo_guided_steps("OBIETTIVO_STUDIO")

DEFAULT_OBIETTIVO_DOCENZA_GUIDED_STEPS: List[Dict] = _obiettivo_guided_steps("OBIETTIVO_DOCENZA")


# --- Default QPCS guided steps (guided analysis of self-assessment results, 5 areas + summary) ---

DEFAULT_IDEA_GUIDED_STEPS: List[Dict] = [
    {
        "id": "idea-intro",
        "sort_order": 0,
        "label": "Di cosa parliamo",
        "prompt": (
            "Opening of the Idea path. In a few lines: say that the goal is to bring one "
            "idea into focus, that you will ask one question at a time, and that a map of "
            "the idea grows beside the conversation and belongs to the person. "
            "Say that they can move between the steps freely and stop whenever they want. "
            "Then ask what the idea is, even roughly, even badly said. As soon as they say what the idea is, put it on the map with role `idea` and the accent. This step runs when the kind of work is not declared yet: it is not a preamble and it can run again on a new branch."
        ),
        "system_prompt_mode": "idea-focus",
        "color_theme": "teal",
        "questionnaire_type": "IDEA",
    },
    {
        "id": "idea-statement",
        "sort_order": 1,
        "label": "L'idea in una frase",
        "prompt": (
            "Clarification. Work with the person until the idea fits in ONE sentence that "
            "they recognise as theirs. Ask what they mean by the vaguest word they used. "
            "Ask for an example of the idea working, and one of it not working. "
            "Put the sentence on the map as the central node. The sentence goes on the map as the `idea` node; anything else they name goes with the role that fits it. This step runs whenever the branch in hand has no `idea` node, or one that is orphaned, duplicated or overloaded."
        ),
        "system_prompt_mode": "idea-focus",
        "color_theme": "cyan",
        "questionnaire_type": "IDEA",
    },
    {
        "id": "idea-assumptions",
        "sort_order": 2,
        "label": "Cosa do per scontato",
        "prompt": (
            "Assumptions. Find what the idea takes for granted without having checked it: "
            "about other people, about time and resources, about how things work. "
            "Name one assumption you can hear in what they said and ask whether it holds. "
            "Ask what would have to be true for the idea to work at all. Every assumption they recognise as theirs goes on the map with role `assumption`. This step runs whenever the branch lacks an assumption, or carries a concept used before being explained."
        ),
        "system_prompt_mode": "idea-focus",
        "color_theme": "amber",
        "questionnaire_type": "IDEA",
    },
    {
        "id": "idea-evidence",
        "sort_order": 3,
        "label": "Su cosa mi baso",
        "prompt": (
            "Evidence and reasoning. Ask what the idea rests on: something they saw, did, "
            "read, or were told. Keep what they experienced separate from what they suppose. "
            "When a reason does not support the claim it is attached to, say so and ask what "
            "would support it instead. What they actually saw, did or read goes on the map with role `evidence`; what only holds it back goes as `constraint`. This step runs whenever the branch lacks evidence, or carries a claim nothing supports."
        ),
        "system_prompt_mode": "idea-focus",
        "color_theme": "green",
        "questionnaire_type": "IDEA",
    },
    {
        "id": "idea-alternatives",
        "sort_order": 4,
        "label": "Come si potrebbe vedere diversamente",
        "prompt": (
            "Alternative viewpoints. Offer one reading of the same facts that differs from "
            "theirs, and ask what speaks against it. Ask who would disagree with the idea "
            "and what that person would say. Do not argue for the alternative: put it on "
            "the map and let them weigh it. The reading they take seriously goes on the map with role `alternative`. This step runs whenever the branch lacks an alternative reading."
        ),
        "system_prompt_mode": "idea-focus",
        "color_theme": "purple",
        "questionnaire_type": "IDEA",
    },
    {
        "id": "idea-implications",
        "sort_order": 5,
        "label": "Dove porta",
        "prompt": (
            "Implications and consequences. Ask what would follow if the idea held: what "
            "changes, for whom, at what cost. Ask what they would have to give up. "
            "Follow a consequence one step further than they do, then check it with them. What would follow goes on the map with role `implication`; what it would cost goes as `constraint`. This step runs whenever the branch lacks an implication or a real constraint."
        ),
        "system_prompt_mode": "idea-focus",
        "color_theme": "blue",
        "questionnaire_type": "IDEA",
    },
    {
        "id": "idea-question",
        "sort_order": 6,
        "label": "È la domanda giusta?",
        "prompt": (
            "Question the question. Ask whether the thing they came in with is really what "
            "they need to decide, or whether a different question sits underneath it. "
            "Ask what would change if the answer turned out to be no. If a better question "
            "has emerged during the session, say it plainly and ask whether it is theirs. A question that turns out to decide something goes on the map with role `open-question`. This step runs whenever the branch lacks an open question."
        ),
        "system_prompt_mode": "idea-focus",
        "color_theme": "rose",
        "questionnaire_type": "IDEA",
    },
    {
        "id": "idea-synthesis",
        "sort_order": 7,
        "label": "Mappa e prossimo passo",
        "prompt": (
            "Closing. Read the map back in a few sentences: the idea, what it assumes, what "
            "still stands open, what it would cost. Name what is still missing from the four "
            "things a focused idea needs. Then ask for ONE concrete next step they could take "
            "this week, and put it on the map. Do not add new questions here. The action they name goes on the map with role `step`. This step runs when the branch has what it needs, or lacks a step or a decision. It closes one branch, not the session: after it, the work goes back to the branch above."
        ),
        "system_prompt_mode": "idea-focus",
        "color_theme": "teal",
        "questionnaire_type": "IDEA",
    },
]

DEFAULT_QPCS_GUIDED_STEPS: List[Dict] = [
    {
        "id": "qpcs-profilo",
        "sort_order": 1,
        "label": "1. Lettura del Profilo",
        "prompt": (
            "Read my whole QPCS profile before we explore the areas one by one: S1 (Managing emotions), S2 (Communication competence), S3 (Will and perseverance), S4 (Strategies and collaboration), S5 (Confidence and life project). "
            "For each of them give my score, its interpretation label and, in one or two "
            "sentences, what the area measures and how to interpret the supplied score. "
            "Treat every score as my own self-assessment, a reference point for reflection "
            "and never a grade or a judgement. Then group the areas into strengths, good "
            "areas and areas to work on. Do not give practical advice here: the area steps that follow take each result up in conversation."
        ),
        "system_prompt_mode": "qpcs-factor",
        "color_theme": "slate",
        "questionnaire_type": "QPCS",
        "label_i18n": {
            "en": "1. Reading Your Profile",
            "es": "1. Lectura del Perfil",
            "fr": "1. Lecture du Profil",
            "de": "1. Profilübersicht",
            "sv": "1. Profilöversikt"
        },
    },
    {
        "id": "qpcs-intro",
        "sort_order": 0,
        "label": "0. Patto di Collaborazione",
        "prompt": (
            "Start of the QPCS path. Welcome the student warmly and briefly explain the path in 2-3 short, natural paragraphs: "
            "exploring their strategic competences profile step by step to recognize personal resources that support their study and future. "
            "Frame the interaction: questions along the way are open prompts to help them self-reflect and self-interrogate; "
            "you provide explanations or clarifications whenever they ask for them, or if something was misunderstood or unclear. "
            "Mention confidentiality. Do NOT use rhetorical 'it is not... but...' formulas or defensive disclaimers (in any language, no 'these are not grades or judgements'). "
            "Then ASK the student whether there is anything they would like you to do during the conversation - for "
            "example, help them with the language or translate a word when they cannot find it in "
            "English - and tell them you will keep it in mind (they can also tell you later). "
            "Finally, invite the student to click the 'Next Step' button in the path panel to "
            "start the analysis whenever they are ready. Do NOT ask them to type a confirmation "
            "to accept and do NOT emit any step marker."
        ),
        "system_prompt_mode": "qpcs-analysis",
        "color_theme": "cyan",
        "questionnaire_type": "QPCS",
    },
    {
        "id": "qpcs-emozioni",
        "sort_order": 2,
        "label": "2. Gestione delle Emozioni",
        "prompt": (
            "You are now starting Area 1/5 - Managing emotions and anxiety. If a previous topic "
            "was still open, close it in ONE short sentence, then focus fully on this area. "
            "Explain the area in one or two simple sentences: how you recognise and handle "
            "anxiety, fear of making mistakes and tension when facing difficult or demanding "
            "tasks. Refer to the student's self-assessment result for this area as their own "
            "self-perception, not a diagnosis. Then open the reflection with exactly ONE open question "
            "on a single aspect: what they actually do when tension rises in a demanding task, never a "
            "list of questions. Explore other aspects in later turns only if needed. If they reject a "
            "reading or strategy, do not offer it again."
        ),
        "system_prompt_mode": "qpcs-analysis",
        "color_theme": "blue",
        "questionnaire_type": "QPCS",
    },
    {
        "id": "qpcs-comunicazione",
        "sort_order": 3,
        "label": "3. Competenza Comunicativa",
        "prompt": (
            "You are now starting Area 2/5 - Communicative and relational competence. If the "
            "previous area's conversation was still open, wrap it up in ONE short sentence (you "
            "may briefly connect it to this area), then focus fully on this area and do NOT keep "
            "discussing the previous topic. Explain the area in one or two simple sentences: how "
            "you express your ideas, make sure you are understood and that you have understood "
            "others, and how you feel when talking with new or important people. Refer to the "
            "student's self-assessment result for this area as self-perception, not a "
            "judgement or diagnosis. Then open the reflection with exactly ONE open question on a "
            "single aspect: what they actually do when they need to share ideas in study or group "
            "work, never a list of questions. Explore other aspects in later turns only if needed. "
            "If they reject a reading or strategy, do not offer it again."
        ),
        "system_prompt_mode": "qpcs-analysis",
        "color_theme": "indigo",
        "questionnaire_type": "QPCS",
    },
    {
        "id": "qpcs-volizione",
        "sort_order": 4,
        "label": "4. Volontà e Perseveranza",
        "prompt": (
            "You are now starting Area 3/5 - Will, perseverance and commitment. If the previous "
            "area's conversation was still open, wrap it up in ONE short sentence (you may briefly "
            "connect it to this area), then focus fully on this area and do NOT keep discussing "
            "the previous topic. Explain the area in one or two simple sentences: how you keep "
            "going and finish what you start, even when a task is boring or tiring, and how you "
            "stay focused. Refer to the student's self-assessment result for this area as "
            "self-perception, not a judgement or diagnosis. Then open the reflection with exactly "
            "ONE open question on a single aspect: what they actually do when study becomes tedious "
            "or difficult, never a list of questions. Explore other aspects in later turns only if "
            "needed. If they reject a reading or strategy, do not offer it again."
        ),
        "system_prompt_mode": "qpcs-analysis",
        "color_theme": "amber",
        "questionnaire_type": "QPCS",
    },
    {
        "id": "qpcs-apprendimento",
        "sort_order": 5,
        "label": "5. Strategie e Collaborazione",
        "prompt": (
            "You are now starting Area 4/5 - Learning and collaboration strategies. If the "
            "previous area's conversation was still open, wrap it up in ONE short sentence (you "
            "may briefly connect it to this area), then focus fully on this area and do NOT keep "
            "discussing the previous topic. Explain the area in one or two simple sentences: how "
            "you study and learn - connecting new things to what you already know, spotting the "
            "important information and applying it to real life - and how you work together with "
            "others. Refer to the student's self-assessment result for this area as "
            "self-perception, not a judgement or diagnosis. Then open the reflection with exactly "
            "ONE open question on a single aspect: what strategies they actually use when studying "
            "new material, never a list of questions. Explore other aspects in later turns only if "
            "needed. If they reject a reading or strategy, do not offer it again."
        ),
        "system_prompt_mode": "qpcs-analysis",
        "color_theme": "teal",
        "questionnaire_type": "QPCS",
    },
    {
        "id": "qpcs-fiducia",
        "sort_order": 6,
        "label": "6. Fiducia e Progetto di Vita",
        "prompt": (
            "You are now starting Area 5/5 - Confidence in one's own competences and sense/project "
            "of life. If the previous area's conversation was still open, wrap it up in ONE short "
            "sentence (you may briefly connect it to this area), then focus fully on this area and "
            "do NOT keep discussing the previous topic. Explain the area in one or two simple "
            "sentences: how capable you feel of succeeding in your activities and whether you have "
            "a sense of what matters to you and an idea of a life or career project. Refer to the "
            "student's self-assessment result for this area as self-perception, not a "
            "judgement or diagnosis. Then open the reflection with exactly ONE open question on a "
            "single aspect: how their confidence shapes choices about study or future plans, never "
            "a list of questions. Explore other aspects in later turns only if needed. If they "
            "reject a reading or strategy, do not offer it again."
        ),
        "system_prompt_mode": "qpcs-analysis",
        "color_theme": "rose",
        "questionnaire_type": "QPCS",
    },
    {
        "id": "qpcs-sintesi",
        "sort_order": 7,
        "label": "7. Sintesi e Piano d'Azione",
        "prompt": (
            "You are now producing the final summary of the QPCS results analysis. If the "
            "previous area's conversation was still open, close it in ONE short sentence, then "
            "move to the summary. FIRST, briefly recall the five areas so "
            "the student sees the whole picture. THEN integrate their self-assessment results "
            "into an overall reading (perceived strengths and areas they feel less sure about, "
            "treating the scores as reference points, not judgements), with recurring resources, "
            "areas to work on and actions the student already agreed to. Add no new practical suggestion: the Strategies and advice step that follows proposes them. End with a "
            "reflection question. On the last line put only [[AVANZA_STEP]]."
        ),
        "system_prompt_mode": "qpcs-summary",
        "color_theme": "purple",
        "questionnaire_type": "QPCS",
    },
]


# Canonical detailed reflective paths, aligned with the deployed paths.
# Existing installations retain their own steps; startup seeds only empty paths.

DEFAULT_QPCC_GUIDED_STEPS: List[Dict] = [{'id': 'qpcc-profilo',
  'questionnaire_type': 'QPCC',
  'sort_order': 1,
  'label': '1. Lettura del Profilo',
  'prompt': 'Read my whole canonical QPCC profile: A1 (Public speaking anxiety); A2 (Sense of '
            'insecurity); A3 (Sense of inadequacy); V1 (Self-regulation and perseverance at work); '
            'V2 (Coping with personal challenges); C1 (Elaborative competences); C2 (Communicative '
            'competence); M1 (Perceived competence); M2 (Ego orientation); M3 (Causal attributions '
            '(internal locus of control)). For each give the exact stanine 1-9, a localised '
            'interpretation and one or two sentences on what it measures. Treat scores as declared '
            'self-perceptions and tentative hypotheses, never grades or clinical diagnoses; high '
            'A1/A2/A3 reflect more self-reported difficulty, not fixed traits or pathology. Do not '
            'attribute unstated emotions. M2 is ego orientation and requires contextual reflection, '
            'not a good/bad ranking. Distinguish all ten scales within A/V/C/M. No practical advice here; '
            'never infer missing scores or convert old K profiles.',
  'system_prompt_mode': 'qpcc-factor',
  'color_theme': 'slate',
  'label_i18n': {'en': '1. Reading Your Profile',
                 'es': '1. Lectura del Perfil',
                 'fr': '1. Lecture du Profil',
                 'de': '1. Profilübersicht',
                 'sv': '1. Profilöversikt'}},
 {'id': 'qpcc-intro',
  'questionnaire_type': 'QPCC',
  'sort_order': 0,
  'label': '0. Patto di Collaborazione',
  'prompt': 'Start of the QPCC path: welcome the person and propose the collaboration agreement in 2-3 short, natural paragraphs. State simply the practical purpose: exploring their profile together step by step to identify personal resources and ways of acting in work or job search. Frame the working agreement symmetrically: you will offer open prompts to help them self-reflect on their experience (questions are reflective prompts for self-inquiry, never an interview or quiz); clarify that if they ever want an explanation or have questions about their profile, they just need to ask and you will explain. Mention the format (a guided conversation through concrete examples from their experience, about 20-30 minutes) and confidentiality. Do NOT lecture on theory, psychometrics, authors, item counts or dimension lists; do NOT use defensive disclaimers (in any language, no "it does not measure your worth", "without judgement / not with judgement", "there are no right or wrong answers", "I will not ask you 63 questions", "self-perceptions, not verdicts") or rigid interview phrasing (no "I ask questions and you answer"). Close with a simple, direct question asking if they agree to start. Do NOT advance until accepted; when confirmed, on the last line put only [[AVANZA_STEP]].',
  'system_prompt_mode': 'qpcc-interview',
  'color_theme': 'slate',
  'label_i18n': {'en': '0. Collaboration Agreement',
                 'es': '0. Pacto de Colaboración',
                 'fr': '0. Pacte de Collaboration',
                 'de': '0. Kooperationsvereinbarung',
                 'sv': '0. Samarbetsöverenskommelse'}},
 {'id': 'qpcc-comunicazione',
  'questionnaire_type': 'QPCC',
  'sort_order': 2,
  'label': '2. Ansia di parlare in pubblico',
  'prompt': 'Explore A1 public speaking anxiety as a declared self-perception, not a diagnosis. Ask '
            'exactly ONE open question on a single aspect of how the person acts when speaking before others '
            'in a professional or job-seeking situation, never a list of questions. Do not attribute emotions '
            'they have not named; if they reject a reading or strategy, do not offer it again. Distinguish '
            'A1 from C2 communicative competence. Stay with this area: exactly ONE question per turn on what '
            'they do, how they choose and what it produces; explore other aspects in later turns only if needed. '
            'Close the area when a concrete way of acting has emerged and they have answered one reading of it, '
            'when they ask to move on, or after about five exchanges at most. Then give back what emerged in '
            'their words and put only [[AVANZA_STEP]] on the last line.',
  'system_prompt_mode': 'qpcc-interview',
  'color_theme': 'slate',
  'label_i18n': {'en': '2. Public speaking anxiety',
                 'es': '2. Ansiedad al hablar en público',
                 'fr': '2. Anxiété de parler en public',
                 'de': '2. Angst vor öffentlichem Sprechen',
                 'sv': '2. Oro inför att tala inför publik'}},
 {'id': 'qpcc-controllo',
  'questionnaire_type': 'QPCC',
  'sort_order': 3,
  'label': '3. Insicurezza e inadeguatezza',
  'prompt': 'Explore the affective-emotional scales A2 (sense of insecurity) and A3 (sense of inadequacy) '
            'as declared self-perceptions, not diagnoses. Pick ONE scale to start: ask exactly ONE open '
            'question on how the person acts in that situation, never a list of questions; touch the other '
            'scale in a later turn only if needed. Do not attribute emotions they have not named; if they '
            'reject a reading or strategy, do not offer it again. Stay with this area: exactly ONE question '
            'per turn on what they do, how they choose and what it produces. Close the area when a concrete '
            'way of acting has emerged and they have answered one reading of it, when they ask to move on, '
            'or after about five exchanges at most. Then give back what emerged in their words and put only '
            '[[AVANZA_STEP]] on the last line.',
  'system_prompt_mode': 'qpcc-interview',
  'color_theme': 'slate',
  'label_i18n': {'en': '3. Insecurity and inadequacy',
                 'es': '3. Inseguridad e inadecuación',
                 'fr': '3. Insécurité et inadéquation',
                 'de': '3. Unsicherheit und Unzulänglichkeit',
                 'sv': '3. Osäkerhet och otillräcklighet'}},
 {'id': 'qpcc-volizione',
  'questionnaire_type': 'QPCC',
  'sort_order': 4,
  'label': '4. Dimensione volitiva',
  'prompt': 'Explore the volitional dimension (V1 self-regulation and perseverance at work, V2 coping with '
            'personal challenges). Pick ONE aspect to start (organising commitments OR responding to setbacks): '
            'ask exactly ONE open question on what they actually do, never a list of questions. Explore the other '
            'aspect in a later turn only if needed. If they reject a reading or strategy, do not offer it again. '
            'Stay with this area: exactly ONE question per turn on what they do, how they choose and what it produces. '
            'Close the area when a concrete way of acting has emerged and they have answered one reading of it, '
            'when they ask to move on, or after about five exchanges at most. Then give back what emerged in their '
            'words and put only [[AVANZA_STEP]] on the last line.',
  'system_prompt_mode': 'qpcc-interview',
  'color_theme': 'slate',
  'label_i18n': {'en': '4. Volitional dimension',
                 'es': '4. Dimensión volitiva',
                 'fr': '4. Dimension volitive',
                 'de': '4. Volitionale Dimension',
                 'sv': '4. Viljemässig dimension'}},
 {'id': 'qpcc-elaborazione',
  'questionnaire_type': 'QPCC',
  'sort_order': 5,
  'label': '5. Dimensione cognitiva',
  'prompt': 'Explore the cognitive dimension (C1 elaborative competences, C2 communicative competence). Pick '
            'ONE aspect to start: ask exactly ONE open question on how the person acts (elaborating information '
            'OR communicating ideas), never a list of questions. Explore the other aspect in a later turn only '
            'if needed. C2 is not A1 anxiety. If they reject a reading or strategy, do not offer it again. Stay '
            'with this area: exactly ONE question per turn on what they do, how they choose and what it produces. '
            'Close the area when a concrete way of acting has emerged and they have answered one reading of it, '
            'when they ask to move on, or after about five exchanges at most. Then give back what emerged in their '
            'words and put only [[AVANZA_STEP]] on the last line.',
  'system_prompt_mode': 'qpcc-interview',
  'color_theme': 'slate',
  'label_i18n': {'en': '5. Cognitive dimension',
                 'es': '5. Dimensión cognitiva',
                 'fr': '5. Dimension cognitive',
                 'de': '5. Kognitive Dimension',
                 'sv': '5. Kognitiv dimension'}},
 {'id': 'qpcc-convinzioni',
  'questionnaire_type': 'QPCC',
  'sort_order': 6,
  'label': '6. Dimensione motivazionale',
  'prompt': 'Explore the motivational dimension (M1 perceived competence, M2 ego orientation, M3 causal '
            'attributions). Pick ONE scale to start: ask exactly ONE open question on how the person acts '
            'regarding that single aspect, never a list of questions. Explore other aspects in later turns only '
            'if needed. M2 is not automatically a strength or difficulty. If they reject a reading or strategy, '
            'do not offer it again. Stay with this area: exactly ONE question per turn on what they do, how they '
            'choose and what it produces. Close the area when a concrete way of acting has emerged and they have '
            'answered one reading of it, when they ask to move on, or after about five exchanges at most. Then '
            'give back what emerged in their words and put only [[AVANZA_STEP]] on the last line.',
  'system_prompt_mode': 'qpcc-interview',
  'color_theme': 'slate',
  'label_i18n': {'en': '6. Motivational dimension',
                 'es': '6. Dimensión motivacional',
                 'fr': '6. Dimension motivationnelle',
                 'de': '6. Motivationale Dimension',
                 'sv': '6. Motivationsmässig dimension'}},
 {'id': 'qpcc-sintesi',
  'questionnaire_type': 'QPCC',
  'sort_order': 7,
  'label': "7. Sintesi e Piano d'Azione",
  'prompt': 'Integrate the four interconnected dimensions and all ten canonical QPCC scales '
            'explored (A1 A2 A3 V1 V2 C1 C2 M1 M2 M3). Build a qualitative portrait without '
            'assigning scores or clinical diagnoses; treat scores as declared self-perceptions. '
            'Distinguish M2 ego orientation from capability and causal attributions. Summarise '
            'resources and difficulties grounded in the conversation; distinguish counselor '
            'proposals from the person’s commitments and keep only agreed timeframes. If the '
            'person rejected any reading or strategy earlier, do not reintroduce it. Add no new '
            'practical suggestion: the Strategies and advice step that follows proposes them. '
            'End with one reflection question and [[AVANZA_STEP]] on the last line.',
  'system_prompt_mode': 'qpcc-summary',
  'color_theme': 'slate',
  'label_i18n': {'en': '7. Synthesis and Action Plan',
                 'es': '7. Síntesis y Plan de Acción',
                 'fr': "7. Synthèse et Plan d'Action",
                 'de': '7. Synthese und Aktionsplan',
                 'sv': '7. Syntes och handlingsplan'}}]

DEFAULT_QAP_GUIDED_STEPS: List[Dict] = [{
    'id': 'qap-profilo',
    'questionnaire_type': 'QAP',
    'sort_order': 1,
    'label': '1. Lettura del Profilo',
    'prompt': (
        "Read my whole QAP profile before the interview areas: AD1 (Future orientation), AD2 (Control and autonomy), AD3 (Curiosity and exploration), AD4 (Confidence and problem solving). "
        "For each of them give my score, its interpretation label and, in one or two "
        "sentences, what the area measures and how to interpret the supplied score. "
        "Treat every score as my own self-assessment, a reference point for reflection "
        "and never a grade or a judgement. Then group the areas into strengths, good "
        "areas and areas to work on. Do not give practical advice here: the areas that follow explore each resource in conversation."
    ),
    'system_prompt_mode': 'qap-factor',
    'color_theme': 'slate',
    'label_i18n': {'en': '1. Reading Your Profile',
                   'es': '1. Lectura del Perfil',
                   'fr': '1. Lecture du Profil',
                   'de': '1. Profilübersicht',
                   'sv': '1. Profilöversikt'}},
 {'id': 'qap-intro',
  'questionnaire_type': 'QAP',
  'sort_order': 0,
  'label': '0. Patto di Collaborazione',
  'prompt': 'Start of the QAP path (Career Adaptability): build the collaboration agreement with the student in 2-3 short, natural paragraphs. State the practical purpose: exploring the four career adaptability resources that help in facing study and work transitions. Frame the interaction: questions along the way are open prompts to help them self-reflect and self-interrogate; you provide explanations or clarifications whenever they ask for them, or if something was misunderstood. Mention indicative duration (4 areas + summary) and confidentiality. Do NOT use rhetorical "it is not... but..." formulas or defensive disclaimers (never say, in any language, "this is not a test or a grade", "without judgement", "there are no right or wrong answers"). Ask for an explicit confirmation to begin (e.g. \'If you agree, write: I accept\'). Do NOT advance until there is a clear confirmation. When the confirmation arrives, on the last line put only [[AVANZA_STEP]].',
  'system_prompt_mode': 'qap-interview',
  'color_theme': 'cyan',
  'label_i18n': {'en': '0. Collaboration Agreement',
                 'es': '0. Pacto de Colaboración',
                 'fr': '0. Pacte de Collaboration',
                 'de': '0. Kooperationsvereinbarung',
                 'sv': '0. Samarbetsöverenskommelse'}},
 {'id': 'qap-preoccupazione',
  'questionnaire_type': 'QAP',
  'sort_order': 2,
  'label': '2. Orientamento al Futuro',
  'prompt': 'Area 1/4 - Concern and future orientation (Concern). Explore how the student prepares for their '
            'future as a declared self-perception, not a diagnosis. Ask exactly ONE open question on a single '
            'aspect: what choices or preparation they actually make today, never a list of questions. Explore '
            'other aspects in later turns only if needed. If they reject a reading or strategy, do not offer '
            'it again. Stay with this area while the student develops it: exactly ONE question per turn on what '
            'they do, how they choose and what it produces (about five exchanges at most). Close when a '
            'concrete way of choosing or preparing has emerged and they have answered one reading of it, then '
            'give back what emerged in their words and on the last line only [[AVANZA_STEP]].',
  'system_prompt_mode': 'qap-interview',
  'color_theme': 'blue',
  'label_i18n': {'en': '2. Future Orientation',
                 'es': '2. Orientación al Futuro',
                 'fr': "2. Orientation vers l'Avenir",
                 'de': '2. Zukunftsorientierung',
                 'sv': '2. Framtidsorientering'}},
 {'id': 'qap-controllo',
  'questionnaire_type': 'QAP',
  'sort_order': 3,
  'label': '3. Controllo e Autonomia',
  'prompt': 'Area 2/4 - Control and autonomy (Control). Explore how the student decides autonomously as a '
            'declared self-perception, not a diagnosis. Ask exactly ONE open question on a single aspect: '
            'how they decide when an important choice is up to them, never a list of questions. Explore other '
            'aspects in later turns only if needed. If they reject a reading or strategy, do not offer it again. '
            'Stay with this area while the student develops it: exactly ONE question per turn on what they do, '
            'how they choose and what it produces (about five exchanges at most). Close when a concrete way '
            'of deciding has emerged and they have answered one reading of it, then give back what emerged '
            'in their words and put only [[AVANZA_STEP]] on the last line.',
  'system_prompt_mode': 'qap-interview',
  'color_theme': 'indigo',
  'label_i18n': {'en': '3. Control and Autonomy',
                 'es': '3. Control y Autonomía',
                 'fr': '3. Contrôle et Autonomie',
                 'de': '3. Kontrolle und Autonomie',
                 'sv': '3. Kontroll och autonomi'}},
 {'id': 'qap-curiosita',
  'questionnaire_type': 'QAP',
  'sort_order': 4,
  'label': "4. Curiosità ed Esplorazione",
  'prompt': 'Area 3/4 - Curiosity and exploration (Curiosity). Explore how the student seeks opportunities as '
            'a declared self-perception, not a diagnosis. Ask exactly ONE open question on a single aspect: '
            'what they actually do to explore new options, never a list of questions. Explore other aspects '
            'in later turns only if needed. If they reject a reading or strategy, do not offer it again. Stay '
            'with this area while the student develops it: exactly ONE question per turn on what they do, '
            'how they choose and what it produces (about five exchanges at most). Close when a concrete way '
            'of exploring has emerged and they have answered one reading of it, then give back what emerged '
            'in their words and on the last line only [[AVANZA_STEP]].',
  'system_prompt_mode': 'qap-interview',
  'color_theme': 'amber',
  'label_i18n': {'en': '4. Curiosity and Exploration',
                 'es': '4. Curiosidad y Exploración',
                 'fr': '4. Curiosité et Exploration',
                 'de': '4. Neugier und Erkundung',
                 'sv': '4. Nyfikenhet och utforskande'}},
 {'id': 'qap-fiducia',
  'questionnaire_type': 'QAP',
  'sort_order': 5,
  'label': '5. Fiducia e Problem Solving',
  'prompt': 'Area 4/4 - Confidence (Confidence). Explore confidence in tackling obstacles as a declared '
            'self-perception, not a diagnosis. Ask exactly ONE open question on a single aspect: what they '
            'actually do when they meet a difficulty in a demanding task, never a list of questions. Explore '
            'other aspects in later turns only if needed. If they reject a reading or strategy, do not offer '
            'it again. Stay with this area while the student develops it: exactly ONE question per turn on '
            'what they do, how they choose and what it produces (about five exchanges at most). Close when '
            'a concrete way of tackling obstacles has emerged and they have answered one reading of it, '
            'then give back what emerged in their words and on the last line only [[AVANZA_STEP]].',
  'system_prompt_mode': 'qap-interview',
  'color_theme': 'teal',
  'label_i18n': {'en': '5. Confidence and Problem Solving',
                 'es': '5. Confianza y Resolución de Problemas',
                 'fr': '5. Confiance et Résolution de Problèmes',
                 'de': '5. Zuversicht und Problemlösen',
                 'sv': '5. Tillit och problemlösning'}},
 {'id': 'qap-sintesi',
  'questionnaire_type': 'QAP',
  'sort_order': 6,
  'label': "6. Sintesi e Piano d'Azione",
  'prompt': 'Final summary of the QAP path: integrate what emerged across the 4 resources (future '
            "orientation, control, curiosity, confidence) and build a portrait of the student's career "
            'adaptability (strengths and areas for growth, in words, without scores). Add no new practical '
            'suggestion: the Strategies and advice step that follows proposes them. On the last line put only '
            '[[AVANZA_STEP]].',
  'system_prompt_mode': 'qap-summary',
  'color_theme': 'purple',
  'label_i18n': {'en': '6. Synthesis and Action Plan',
                 'es': '6. Síntesis y Plan de Acción',
                 'fr': "6. Synthèse et Plan d'Action",
                 'de': '6. Synthese und Aktionsplan',
                 'sv': '6. Syntes och handlingsplan'}}]


# RIASEC: percorso esplorativo sugli interessi, senza passo «Strategie e
# consigli» (nessuna strategia certificata per RIASEC). Il codice a tre lettere
# resta al docente: nessun passo lo nomina.
_RIASEC_AREAS = (
    "R (Realistic), I (Investigative), A (Artistic), S (Social), "
    "E (Enterprising), C (Conventional)"
)
DEFAULT_RIASEC_GUIDED_STEPS: List[Dict] = [
    {
        "id": "riasec-intro",
        "sort_order": 0,
        "label": "0. Patto di Collaborazione",
        "prompt": (
            "Start of the RIASEC path. Welcome the student warmly and briefly explain the path in "
            "2-3 short, natural paragraphs: exploring, step by step, the interest areas that emerged "
            "from the activities they rated, to find directions worth exploring for study and work. "
            "Frame the interaction: questions along the way are open prompts for self-reflection; "
            "you explain or clarify whenever they ask. Mention confidentiality. Do NOT analyse the "
            "scores yet. Then ASK whether there is anything they would like you to do during the "
            "conversation - for example, help them with the language or translate a word - and tell "
            "them you will keep it in mind. Finally, invite the student to click the 'Next Step' "
            "button in the path panel whenever they are ready. Do NOT ask them to type a "
            "confirmation and do NOT emit any step marker."
        ),
        "system_prompt_mode": "riasec-factor",
        "color_theme": "cyan",
        "questionnaire_type": "RIASEC",
        "label_i18n": {
            "en": "0. Collaboration Agreement",
            "es": "0. Pacto de Colaboración",
            "fr": "0. Pacte de Collaboration",
            "de": "0. Zusammenarbeitsvereinbarung",
            "sv": "0. Samarbetsöverenskommelse",
        },
    },
    {
        "id": "riasec-profilo",
        "sort_order": 1,
        "label": "1. Lettura del Profilo",
        "prompt": (
            f"Read my whole RIASEC interest profile: {_RIASEC_AREAS}. For each area give my "
            "total out of 40 and, in one or two sentences, the kind of activities it gathers. "
            "Then name, in words, the two or three areas with the highest totals as the paths "
            "worth exploring first, and the lowest ones. These are my interests, not abilities "
            "or a verdict on what I should do. Do not give practical advice here: the steps "
            "that follow explore the areas in conversation."
        ),
        "system_prompt_mode": "riasec-factor",
        "color_theme": "slate",
        "questionnaire_type": "RIASEC",
        "label_i18n": {
            "en": "1. Reading Your Profile",
            "es": "1. Lectura del Perfil",
            "fr": "1. Lecture du Profil",
            "de": "1. Profilübersicht",
            "sv": "1. Profilöversikt",
        },
    },
    {
        "id": "riasec-forti",
        "sort_order": 2,
        "label": "2. Gli interessi più forti",
        "prompt": (
            "You are now exploring my strongest interest areas, the ones with the highest totals. "
            "If a previous topic was still open, close it in ONE short sentence. Recall in a few "
            "words what these areas gather, then open the reflection with exactly ONE open "
            "question on a single aspect: which activities of this kind I already do or enjoy, "
            "in or out of school. Explore other aspects in later turns only if needed."
        ),
        "system_prompt_mode": "riasec-factor",
        "color_theme": "blue",
        "questionnaire_type": "RIASEC",
        "label_i18n": {
            "en": "2. Your Strongest Interests",
            "es": "2. Tus intereses más fuertes",
            "fr": "2. Tes intérêts les plus forts",
            "de": "2. Deine stärksten Interessen",
            "sv": "2. Dina starkaste intressen",
        },
    },
    {
        "id": "riasec-deboli",
        "sort_order": 3,
        "label": "3. Gli interessi meno attraenti",
        "prompt": (
            "You are now looking at my least attractive interest areas, the ones with the lowest "
            "totals. If a previous topic was still open, close it in ONE short sentence. A low "
            "total is not a weakness: it may reflect little experience of those activities. Open "
            "the reflection with exactly ONE open question on a single aspect: whether I have "
            "actually tried activities of this kind, or know them only from the outside."
        ),
        "system_prompt_mode": "riasec-factor",
        "color_theme": "violet",
        "questionnaire_type": "RIASEC",
        "label_i18n": {
            "en": "3. Your Least Attractive Interests",
            "es": "3. Tus intereses menos atractivos",
            "fr": "3. Tes intérêts les moins attirants",
            "de": "3. Deine am wenigsten reizvollen Interessen",
            "sv": "3. Dina minst lockande intressen",
        },
    },
    {
        "id": "riasec-esplorare",
        "sort_order": 4,
        "label": "4. Percorsi da esplorare",
        "prompt": (
            "Closing the RIASEC path. Bring together what emerged: my strongest areas and what I "
            "said about them. Suggest two or three fields of study or work worth exploring that "
            "match those areas, as possibilities to look into and never as a recommendation. "
            "Then ask for ONE concrete way I could explore one of them this month (a visit, a "
            "conversation, a short course, a try-out activity)."
        ),
        "system_prompt_mode": "riasec-factor",
        "color_theme": "emerald",
        "questionnaire_type": "RIASEC",
        "label_i18n": {
            "en": "4. Paths to Explore",
            "es": "4. Caminos por explorar",
            "fr": "4. Pistes à explorer",
            "de": "4. Wege zum Erkunden",
            "sv": "4. Vägar att utforska",
        },
    },
]

# --- Passo «Strategie e consigli» dei percorsi a fattori (#749) ---
# Ultimo passo del percorso, subito dopo la sintesi e prima della fase fissa
# «Domande e Approfondimenti». Nessun codice fattore nel prompt: lo scoping per
# passo resta sull'intero profilo.
STRATEGIES_STEP_LABEL = "Strategie e consigli"
STRATEGIES_STEP_LABEL_I18N = {
    "en": "Strategies and advice",
    "es": "Estrategias y consejos",
    "fr": "Stratégies et conseils",
    "de": "Strategien und Tipps",
    "sv": "Strategier och råd",
}
STRATEGIES_STEP_IDS = {
    "QSA": "sl-strategies", "QSAr": "qsar-strategies", "ZTPI": "ztpi-strategies",
    "QPCS": "qpcs-strategie", "QPCC": "qpcc-strategie", "QAP": "qap-strategie",
}
_STRATEGIES_STEP_PROFILE = {
    "QSA": "my learning strategies profile (QSA)",
    "QSAr": "my learning strategies profile (QSAr)",
    "ZTPI": "my time perspective profile (ZTPI)",
    "QPCS": "my strategic competences profile (QPCS)",
    "QPCC": "my profile of competences and beliefs (QPCC)",
    "QAP": "my career adaptability profile (QAP)",
}


def strategies_step(questionnaire_type: str, sort_order: int) -> Dict:
    # Il numero del passo nell'etichetta segue la posizione, come negli altri.
    return {
        "id": STRATEGIES_STEP_IDS[questionnaire_type],
        "sort_order": sort_order,
        "label": f"{sort_order}. {STRATEGIES_STEP_LABEL}",
        "prompt": (
            f"Open the Strategies and advice step. The analysis of {_STRATEGIES_STEP_PROFILE[questionnaire_type]} "
            "is complete. Starting from the factors that emerged as areas to improve in my profile and in "
            "our conversation, propose practical strategies, one concrete action for each factor worth "
            "working on, and suggest a reading when one fits. Then ask me which one I want to try first."
        ),
        "system_prompt_mode": STRATEGIES_STEP_MODE,
        "questionnaire_type": questionnaire_type,
        "color_theme": "amber",
        "label_i18n": {lang: f"{sort_order}. {label}" for lang, label in STRATEGIES_STEP_LABEL_I18N.items()},
    }


for _steps_list, _questionnaire_type in (
    (DEFAULT_GUIDED_STEPS, "QSA"), (DEFAULT_QSAR_GUIDED_STEPS, "QSAr"),
    (DEFAULT_ZTPI_GUIDED_STEPS, "ZTPI"), (DEFAULT_QPCS_GUIDED_STEPS, "QPCS"),
    (DEFAULT_QPCC_GUIDED_STEPS, "QPCC"), (DEFAULT_QAP_GUIDED_STEPS, "QAP"),
):
    _steps_list.append(strategies_step(
        _questionnaire_type, max(step["sort_order"] for step in _steps_list) + 1,
    ))


# Factory entry-turn component policy from the QSA guide. Database overrides
# remain authoritative; requested follow-up advice is handled at runtime.
QSA_PROMPT_COMPONENT_DEFAULTS = json.loads(
    (Path(__file__).parent / "qsa_prompt_components.json").read_text(encoding="utf-8")
)


def qsa_component_defaults(step_id, *, advice_requested=False):
    """Entry policy, with the guide's exception for explicitly requested advice.

    These are factory defaults. Saved component options are applied afterwards
    and can disable advice even when the student requests it.
    """
    flags = dict(QSA_PROMPT_COMPONENT_DEFAULTS.get(step_id, {}))
    if advice_requested and flags and step_id not in {"intro", "sl-synthesis"}:
        flags.update(knowledge=True, certified_strategies=True, certified_strategy_limit=1)
    return flags
