"""State machine del bot Telegram CounselorBot.

Riusa la pipeline chat esistente (routes.chat.chat) con l'identita' dello
studente collegato: envelope, memoria di sessione, retrieval e logging restano
identici alla web app. Qui vivono solo parsing punteggi, formatter del profilo
e la conversazione Telegram (stato persistito in TelegramConversationState).
"""
import hashlib
import logging
import re
import uuid
from datetime import UTC, datetime, timedelta, timezone

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from . import administration_context, class_access, database, models, stage_layout, telegram_bot
from .api_models import ChatRequest
from .chat_logic import _ensure_questionnaire_guided_steps, strip_markdown
from .control_markers import strip_control_markers
from .diagram_blocks import extract as extract_diagrams
from .diagram_render import DiagramSpecError
from .diagram_render import render as render_diagram
from .guided_step_label_i18n import resolve_step_label
from .qsa_extractor import QUESTIONNAIRE_FACTORS

logger = logging.getLogger(__name__)

LINK_CODE_TTL_MINUTES = 10
SCORE_QUESTIONNAIRES = ("QSA", "QSAr", "ZTPI", "QPCS", "QPCC", "QAP")
# Strumenti senza punteggi: si va dritti agli step guidati.
NARRATIVE_QUESTIONNAIRES = ("SAVICKAS", "IDEA")
ALL_QUESTIONNAIRES = SCORE_QUESTIONNAIRES + NARRATIVE_QUESTIONNAIRES
# Variante Idea usata dal bot: la stessa che il web propone di default.
IDEA_DEFAULT_VARIANT = "student-path"
# Percorsi a intervista: ogni turno ripete le istruzioni del passo
# (speculare a frontend/src/lib/interview-path.ts).
INTERVIEW_PATH_QUESTIONNAIRES = ("SAVICKAS", "QPCC", "QAP")
# Fallback quando la tabella Factor non ha righe per lo strumento.
FALLBACK_FACTORS = {**QUESTIONNAIRE_FACTORS, "ZTPI": ("T1", "T2", "T3", "T4", "T5")}

# ponytail: testi bot solo it/en; le altre lingue cadono su en (le risposte AI
# seguono comunque la lingua dello studente). Aggiungere es/fr/de/sv se serve.
BOT_TEXTS = {
    "welcome_unlinked": {
        "it": "Benvenuto su CounselorBot. Per iniziare collega il tuo account: apri la pagina Profilo della web app, genera il codice e scrivimi:\n/link CODICE",
        "en": "Welcome to CounselorBot. First link your account: open the Profile page of the web app, generate the code and send me:\n/link CODE",
    },
    "welcome_linked": {
        "it": "Ciao {name}! Vuoi iniziare una nuova analisi?",
        "en": "Hi {name}! Do you want to start a new analysis?",
    },
    "help": {
        "it": "Comandi:\n/start - avvia il bot\n/link CODICE - collega il tuo account\n/unlink - scollega Telegram\n/strumenti - scegli uno strumento\n/pqbl - allenati su un PDF con domande\n/counselor - scegli il counselor\n/nuovo - nuova analisi\n/stato - percorso corrente\n/annulla - annulla il flusso corrente",
        "en": "Commands:\n/start - start the bot\n/link CODE - link your account\n/unlink - unlink Telegram\n/strumenti - choose an instrument\n/pqbl - practise on a PDF with questions\n/counselor - choose the counselor\n/nuovo - new analysis\n/stato - current progress\n/annulla - cancel the current flow",
    },
    "need_link": {
        "it": "Prima devi collegare il tuo account CounselorBot: genera il codice nella pagina Profilo della web app e invia /link CODICE.",
        "en": "You need to link your CounselorBot account first: generate the code in the web app Profile page and send /link CODE.",
    },
    "link_usage": {
        "it": "Uso: /link CODICE (il codice si genera nella pagina Profilo della web app).",
        "en": "Usage: /link CODE (generate the code in the web app Profile page).",
    },
    "link_invalid": {
        "it": "Codice non valido o scaduto. Genera un nuovo codice dalla web app e riprova.",
        "en": "Invalid or expired code. Generate a new code from the web app and try again.",
    },
    "link_ok": {
        "it": "Account collegato! Ora scegli uno strumento con /strumenti.",
        "en": "Account linked! Now choose an instrument with /strumenti.",
    },
    "unlink_ok": {
        "it": "Telegram scollegato dal tuo account CounselorBot.",
        "en": "Telegram unlinked from your CounselorBot account.",
    },
    "choose_instrument": {
        "it": "Scegli lo strumento:",
        "en": "Choose the instrument:",
    },
    "enter_scores": {
        "it": "Inviami i punteggi {qtype} (valori 1-9), ad esempio:\n{example}\n\nFattori attesi:\n{factors}",
        "en": "Send me your {qtype} scores (values 1-9), for example:\n{example}\n\nExpected factors:\n{factors}",
    },
    "scores_recap": {
        "it": "Ho letto questi punteggi {qtype}:\n{recap}\n\nVuoi salvarli e avviare l'analisi?",
        "en": "I read these {qtype} scores:\n{recap}\n\nDo you want to save them and start the analysis?",
    },
    "scores_missing": {
        "it": "Mancano questi fattori: {missing}. Inviami solo quelli.",
        "en": "Missing factors: {missing}. Send just those.",
    },
    "scores_extra": {
        "it": "Codici non riconosciuti per {qtype}: {extra}. Non ho salvato nulla, ricontrolla.",
        "en": "Unrecognized codes for {qtype}: {extra}. Nothing saved, please check.",
    },
    "scores_invalid": {
        "it": "Valori non validi (devono essere interi 1-9): {invalid}",
        "en": "Invalid values (must be integers 1-9): {invalid}",
    },
    "qpcs_legacy_profile": {
        "it": "Per aprire la lettura QPCS, inserisci le sei stanine ufficiali F1–F6.",
        "en": "To open the QPCS reading, enter the six official stanines F1–F6.",
    },
    "qpcc_legacy_profile": {
        "it": "Il vecchio profilo K1–K5 non è riutilizzabile. Inserisci un nuovo profilo QPCC con dieci stanine 1–9.",
        "en": "The old K1–K5 profile cannot be reused. Enter a new QPCC profile with ten stanines 1–9.",
    },
    "scores_none": {
        "it": "Non ho riconosciuto punteggi nel messaggio. Formato: C1=7 C2=5 ...",
        "en": "I could not read any scores. Format: C1=7 C2=5 ...",
    },
    "cancelled": {
        "it": "Flusso annullato. Usa /strumenti per ripartire.",
        "en": "Flow cancelled. Use /strumenti to start again.",
    },
    "no_flow": {
        "it": "Nessun percorso attivo. Usa /strumenti per iniziare.",
        "en": "No active flow. Use /strumenti to start.",
    },
    "status": {
        "it": "Percorso attivo: {qtype}, passo \"{step}\". Scrivi una domanda o premi Prossimo passo.",
        "en": "Active flow: {qtype}, step \"{step}\". Ask a question or press Next step.",
    },
    "conclusion": {
        "it": "Percorso concluso. Grazie! Puoi iniziare una nuova analisi con /strumenti.",
        "en": "Flow completed. Thank you! You can start a new analysis with /strumenti.",
    },
    "ai_error": {
        "it": "Si e' verificato un problema nel generare la risposta. Riprova tra poco.",
        "en": "There was a problem generating the answer. Please retry shortly.",
    },
    "thinking": {
        "it": "Sto preparando la risposta...",
        "en": "Preparing the answer...",
    },
    "group_login": {
        "it": "Per partecipare accedi con il bottone qui sotto (puoi entrare anche come ospite anonimo): la pagina ti mostra il codice e ti riporta qui.\n\nNota: il docente/ricercatore del gruppo puo' vedere i tuoi risultati e le conversazioni con il counselor AI.",
        "en": "To join, log in with the button below (anonymous guest access works too): the page shows your code and brings you back here.\n\nNote: the group teacher/researcher can see your results and your conversations with the AI counselor.",
    },
    "group_enrolled": {
        "it": "Sei nel gruppo: {label}.",
        "en": "You joined the group: {label}.",
    },
    "group_instrument": {
        "it": "Il tuo gruppo usa lo strumento {qtype}. Vuoi iniziare?",
        "en": "Your group uses the {qtype} instrument. Do you want to start?",
    },
    "btn_start_instrument": {"it": "Inizia {qtype}", "en": "Start {qtype}"},
    "counselor_choose": {
        "it": "Scegli il counselor che ti accompagna:",
        "en": "Choose the counselor who guides you:",
    },
    "counselor_set": {
        "it": "Counselor selezionato: {name}.",
        "en": "Selected counselor: {name}.",
    },
    "counselor_line": {
        "it": "Counselor: {name} (cambia con /counselor)",
        "en": "Counselor: {name} (change with /counselor)",
    },
    "counselor_default": {"it": "predefinito", "en": "default"},
    "teacher_message": {
        "it": "\U0001F4E9 Messaggio dal tuo docente:",
        "en": "\U0001F4E9 Message from your teacher:",
    },
    "pqbl_intro": {
        "it": "pQBL: ti alleni su un PDF con domande a scelta multipla e feedback immediato.",
        "en": "pQBL: practise on a PDF with multiple-choice questions and instant feedback.",
    },
    "pqbl_pick": {
        "it": "Scegli il documento, oppure mandami un PDF (max 20 MB) e preparo le domande.",
        "en": "Pick a document, or send me a PDF (max 20 MB) and I will prepare the questions.",
    },
    "pqbl_no_docs": {
        "it": "Non hai ancora un documento pronto. Mandami un PDF (max 20 MB) e preparo le domande.",
        "en": "You have no document ready yet. Send me a PDF (max 20 MB) and I will prepare the questions.",
    },
    "pqbl_not_pdf": {
        "it": "Per pQBL serve un PDF. Mandamene uno e preparo le domande.",
        "en": "pQBL needs a PDF. Send me one and I will prepare the questions.",
    },
    "pqbl_too_big": {
        "it": "Telegram non mi lascia scaricare file oltre 20 MB: carica questo PDF dalla web app.",
        "en": "Telegram does not let me download files over 20 MB: upload this PDF from the web app.",
    },
    "pqbl_generating": {
        "it": "Ho ricevuto {filename}. Sto preparando le domande, ci vogliono un paio di minuti: ti avviso appena sono pronte.",
        "en": "Got {filename}. I am preparing the questions, it takes a couple of minutes: I will let you know when they are ready.",
    },
    "pqbl_ready": {
        "it": "Domande pronte per {filename}.",
        "en": "Questions ready for {filename}.",
    },
    "pqbl_failed": {
        "it": "Non sono riuscito a preparare le domande da questo PDF. Prova dalla web app.",
        "en": "I could not prepare the questions from this PDF. Try from the web app.",
    },
    "pqbl_question": {
        "it": "Domanda {n}/{total} - {skill}\n\n{text}",
        "en": "Question {n}/{total} - {skill}\n\n{text}",
    },
    "pqbl_correct": {"it": "Giusto. {feedback}", "en": "Correct. {feedback}"},
    "pqbl_wrong": {"it": "Non ancora. {feedback}\n\nRiprova:", "en": "Not yet. {feedback}\n\nTry again:"},
    "pqbl_summary": {
        "it": "Sessione conclusa.\nCorrette al primo tentativo: {ok}/{total} ({pct}%)\nTentativi totali: {attempts}",
        "en": "Session finished.\nCorrect on first try: {ok}/{total} ({pct}%)\nTotal attempts: {attempts}",
    },
    "pqbl_no_session": {
        "it": "Nessuna sessione pQBL attiva. Usa /pqbl per iniziare.",
        "en": "No active pQBL session. Use /pqbl to start.",
    },
    "btn_open_login": {"it": "Accedi e collega", "en": "Log in and link"},
    "btn_new": {"it": "Nuova analisi", "en": "New analysis"},
    "btn_resume": {"it": "Riprendi", "en": "Resume"},
    "btn_next": {"it": "Prossimo passo", "en": "Next step"},
    "btn_synthesis": {"it": "Sintesi", "en": "Summary"},
    "btn_end": {"it": "Concludi", "en": "Finish"},
    "stage_pick": {
        "it": "Scegli la prossima tappa tra quelle che mancano.",
        "en": "Choose the next stage among the ones still open.",
    },
    "stage_invalid": {
        "it": "Quella tappa non è disponibile adesso. Scegli tra quelle proposte.",
        "en": "That stage is not available now. Choose among the suggested ones.",
    },
    "btn_confirm": {"it": "Conferma", "en": "Confirm"},
    "btn_redo": {"it": "Correggi", "en": "Fix"},
    "btn_cancel": {"it": "Annulla", "en": "Cancel"},
    "tool_disabled_for_class": {
        "it": "Questo strumento non è abilitato per la tua classe.",
        "en": "This instrument is not enabled for your class.",
        "es": "Este instrumento no está habilitado para tu clase.",
        "fr": "Cet instrument n'est pas activé pour votre classe.",
        "de": "Dieses Instrument ist für Ihre Klasse nicht freigeschaltet.",
        "sv": "Detta verktyg är inte aktiverat för din klass.",
    },
    "institution_verification_required": {
        "it": "Questa somministrazione richiede il codice e la password del tuo istituto. Apri la web app per verificarli e salvare i punteggi.",
        "en": "This administration requires your institute code and password. Open the web app to verify them and save your scores.",
        "es": "Esta administración requiere el código y la contraseña de tu instituto. Abre la aplicación web para verificarlos y guardar tus puntuaciones.",
        "fr": "Cette passation exige le code et le mot de passe de ton établissement. Ouvre l'application web pour les vérifier et enregistrer tes scores.",
        "de": "Diese Durchführung erfordert den Code und das Passwort deiner Schule. Öffne die Web-App, um sie zu prüfen und deine Werte zu speichern.",
        "sv": "Den här administreringen kräver din skolas kod och lösenord. Öppna webbappen för att verifiera dem och spara dina poäng.",
    },
    "administration_unavailable": {
        "it": "Questa somministrazione non può ricevere risultati in questo momento. Chiedi al tuo docente.",
        "en": "This administration cannot accept results right now. Please ask your teacher.",
        "es": "Esta administración no puede recibir resultados en este momento. Pregunta a tu docente.",
        "fr": "Cette passation ne peut pas recevoir de résultats pour le moment. Demande à ton enseignant.",
        "de": "Diese Durchführung kann derzeit keine Ergebnisse annehmen. Bitte frage deine Lehrkraft.",
        "sv": "Den här administreringen kan inte ta emot resultat just nu. Fråga din lärare.",
    },
    "tool_unavailable": {
        "it": "Questo strumento non è al momento disponibile.",
        "en": "This instrument is currently unavailable.",
        "es": "Este instrumento no está disponible actualmente.",
        "fr": "Cet instrument n'est pas disponible actuellement.",
        "de": "Dieses Instrument ist derzeit nicht verfügbar.",
        "sv": "Detta verktyg är för närvarande inte tillgängligt.",
    },
    "no_instruments_available": {
        "it": "Nessuno strumento è abilitato per la tua classe al momento.",
        "en": "No instruments are enabled for your class at the moment.",
        "es": "Ningún instrumento está habilitado para tu clase en este momento.",
        "fr": "Aucun instrument n'est activé pour votre classe pour le moment.",
        "de": "Derzeit ist für Ihre Klasse kein Instrument freigeschaltet.",
        "sv": "Inga verktyg är aktiverade för din klass just nu.",
    },
    "counselor_disabled_for_class": {
        "it": "Questo counselor non è abilitato per la tua classe.",
        "en": "This counselor is not enabled for your class.",
        "es": "Este consejero no está habilitado para tu clase.",
        "fr": "Ce conseiller n'est pas activé pour votre classe.",
        "de": "Dieser Counselor ist für Ihre Klasse nicht freigeschaltet.",
        "sv": "Denna vägledare är inte aktiverad för din klass.",
    },
    "error": {
        "it": "Si è verificato un errore. Riprova più tardi.",
        "en": "An error occurred. Please try again later.",
        "es": "Ocurrió un error. Por favor inténtalo de nuevo más tarde.",
        "fr": "Une erreur s'est produite. Veuillez réessayer plus tard.",
        "de": "Ein Fehler ist aufgetreten. Bitte versuchen Sie es später erneut.",
        "sv": "Ett fel uppstod. Försök igen senare.",
    },
}

SCORE_EXAMPLES = {
    "QSA": "C1=7 C2=5 C3=3 C4=6 C5=4 C6=8 C7=5 A1=6 A2=7 A3=5 A4=3 A5=6 A6=7 A7=4",
    "QSAr": "C1r=7 C2r=5 C3r=3 C4r=6 A1r=6 A2r=7 A3r=5 A4r=3",
    "ZTPI": "T1=4 T2=7 T3=5 T4=3 T5=6",
    "QPCS": "F1=5 F2=6 F3=4 F4=7 F5=5 F6=6",
    "QPCC": "A1=5 A2=6 A3=4 V1=7 V2=5 C1=6 C2=7 M1=5 M2=4 M3=6",
    "QAP": "AD1=5 AD2=6 AD3=4 AD4=7",
}


def _t(key: str, language: str, **kwargs) -> str:
    texts = BOT_TEXTS[key]
    template = texts.get(language) or texts["en"]
    return template.format(**kwargs) if kwargs else template


def normalize_language(language_code: str | None) -> str:
    from .routes.chat import _normalize_language
    return _normalize_language(language_code)


def public_base_url() -> str:
    """Base pubblica della web app, derivata da TELEGRAM_PUBLIC_WEBHOOK_URL."""
    import os
    from urllib.parse import urlsplit
    raw = os.environ.get("TELEGRAM_PUBLIC_WEBHOOK_URL", "").strip()
    if not raw:
        return ""
    parts = urlsplit(raw)
    return f"{parts.scheme}://{parts.netloc}"


def resolve_group(db: Session, code: str) -> dict:
    """Codice invito -> {group_id, plan_id, contact_id, label, instrument}.

    Prima classe (GR-...), poi piano (AP-..., legacy) e contatto ricercatore
    (stessa risoluzione dello study code web in routes/survey.py). Per la classe
    lo strumento proposto e' quello del piano attivo agganciato, se esiste.
    """
    empty = {"group_id": None, "plan_id": None, "contact_id": None, "label": None, "instrument": None}
    normalized = (code or "").strip().upper()
    if not normalized:
        return empty
    group = (
        db.query(models.StudentGroup)
        .filter(models.StudentGroup.code == normalized, models.StudentGroup.is_active.is_(True))
        .first()
    )
    if group:
        plan = _active_plan_for_group(db, group.id)
        return {
            "group_id": group.id, "plan_id": None, "contact_id": None,
            "label": group.name or group.code,
            "instrument": plan.instrument_code if plan else None,
        }
    plan = (
        db.query(models.AdministrationPlan)
        .filter(models.AdministrationPlan.code == normalized)
        .first()
    )
    if plan:
        return {"group_id": None, "plan_id": plan.id, "contact_id": None,
                "label": plan.title or plan.code, "instrument": plan.instrument_code}
    contact = (
        db.query(models.ResearchContact)
        .filter(models.ResearchContact.code == normalized, models.ResearchContact.is_active.is_(True))
        .first()
    )
    if contact:
        return {"group_id": None, "plan_id": None, "contact_id": contact.id,
                "label": contact.name or contact.code, "instrument": None}
    return empty


def _active_plan_for_group(db: Session, group_id: int, questionnaire_type: str | None = None):
    """Piano non archiviato agganciato alla classe (opzionale: per strumento)."""
    query = (
        db.query(models.AdministrationPlan)
        .filter(
            models.AdministrationPlan.group_id == group_id,
            models.AdministrationPlan.status.in_(("planned", "active")),
        )
    )
    if questionnaire_type:
        query = query.filter(models.AdministrationPlan.instrument_code == questionnaire_type)
    return query.order_by(models.AdministrationPlan.created_at.desc()).first()


def plan_context_for_result(db: Session, username: str, questionnaire_type: str,
                            link: models.TelegramAccountLink | None) -> tuple[int | None, int | None]:
    """(administration_plan_id, research_contact_id) per un nuovo risultato.

    Prima i piani agganciati alle classi dello studente (strumento corrispondente),
    poi il fallback legacy sul collegamento Telegram.
    """
    group_ids = [
        m.group_id
        for m in db.query(models.GroupMembership)
        .filter(models.GroupMembership.username == username)
        .all()
    ]
    for group_id in group_ids:
        plan = _active_plan_for_group(db, group_id, questionnaire_type)
        if plan:
            return plan.id, None
    if link:
        return link.administration_plan_id, link.research_contact_id
    return None, None


# --- Link codes -----------------------------------------------------------

def hash_link_code(code: str) -> str:
    return hashlib.sha256(code.strip().upper().encode("utf-8")).hexdigest()


def create_link_code(db: Session, username: str) -> str:
    """Genera un codice monouso (6 char non ambigui) e lo salva hashato."""
    import secrets
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    code = "".join(secrets.choice(alphabet) for _ in range(6))
    db.add(models.TelegramLinkCode(
        username=username,
        code_hash=hash_link_code(code),
        expires_at=datetime.now(UTC) + timedelta(minutes=LINK_CODE_TTL_MINUTES),
    ))
    db.commit()
    return code


def consume_link_code(db: Session, code: str) -> str | None:
    """Valida e brucia il codice; ritorna lo username o None."""
    row = (
        db.query(models.TelegramLinkCode)
        .filter(
            models.TelegramLinkCode.code_hash == hash_link_code(code),
            models.TelegramLinkCode.used_at.is_(None),
            models.TelegramLinkCode.expires_at > datetime.now(UTC),
        )
        .first()
    )
    if not row:
        return None
    row.used_at = datetime.now(UTC)
    db.commit()
    return row.username


def get_active_link(db: Session, telegram_user_id: int) -> models.TelegramAccountLink | None:
    return (
        db.query(models.TelegramAccountLink)
        .filter(
            models.TelegramAccountLink.telegram_user_id == telegram_user_id,
            models.TelegramAccountLink.revoked_at.is_(None),
        )
        .first()
    )


# --- Punteggi -------------------------------------------------------------

def allowed_factor_codes(db: Session, questionnaire_type: str) -> list[str]:
    """Codici fattore ammessi, dal DB (Factor) con fallback al catalogo statico."""
    if questionnaire_type in ('QPCS', 'QPCC'):
        from . import qpcs, qpcc
        return list((qpcs if questionnaire_type == 'QPCS' else qpcc).CODES)
    rows = (
        db.query(models.Factor)
        .filter(models.Factor.instrument_code == questionnaire_type)
        .order_by(models.Factor.sort_order)
        .all()
    )
    if rows:
        return [r.code for r in rows]
    return list(FALLBACK_FACTORS.get(questionnaire_type, ()))


_SCORE_TOKEN = re.compile(r"([A-Za-z]+\d*r?)\s*[:=]\s*(\S+)")


def parse_scores(text: str, allowed_codes: list[str]) -> tuple[dict, list[str], list[str]]:
    """Estrae punteggi `CODICE=valore` dal testo libero.

    Ritorna (scores, extra_codes, invalid_tokens). Separatori accettati:
    spazio, virgola, punto e virgola, newline; `:` oltre a `=`; codici
    case-insensitive normalizzati alla forma canonica dello strumento.
    """
    canonical = {c.lower(): c for c in allowed_codes}
    scores: dict[str, int] = {}
    extra: list[str] = []
    invalid: list[str] = []
    for raw_code, raw_value in _SCORE_TOKEN.findall(text or ""):
        code = canonical.get(raw_code.lower())
        value_str = raw_value.rstrip(",;")
        if not code:
            extra.append(raw_code)
            continue
        try:
            value = int(value_str)
        except ValueError:
            invalid.append(f"{raw_code}={value_str}")
            continue
        if not 1 <= value <= 9:
            invalid.append(f"{raw_code}={value_str}")
            continue
        scores[code] = value
    return scores, extra, invalid


def _factor_label(factor: models.Factor | None, code: str, language: str) -> str:
    if not factor:
        return code
    by_lang = {
        "it": factor.label_it,
        "en": factor.label_en,
        "es": factor.label_es,
        "sv": factor.label_sv,
    }
    return by_lang.get(language) or factor.label_it or factor.label_en or code


def format_scores_context(db: Session, questionnaire_type: str, scores: dict | None, language: str = "it") -> str:
    """Equivalente backend di buildScoresFormatter (GuidedChatInterface.tsx)."""
    if questionnaire_type == "SAVICKAS":
        return "CONTESTO INTERVISTA SAVICKAS: percorso narrativo qualitativo senza punteggi numerici."
    if questionnaire_type == "IDEA":
        return "CONTESTO STRUMENTO IDEA: messa a fuoco di un'idea attraverso una mappa, senza punteggi numerici."
    scores = scores or {}
    if questionnaire_type in ('QPCS', 'QPCC'):
        from . import qpcs, qpcc
        instrument = qpcs if questionnaire_type == 'QPCS' else qpcc
        instrument.validate_scores(scores)
        labels = instrument.names(language)
        return '\n'.join(f'- {code} ({label}): {scores[code]}/9' for code, label in labels.items())
    factors = {
        f.code: f
        for f in db.query(models.Factor)
        .filter(models.Factor.instrument_code == questionnaire_type)
        .all()
    }
    ordered = sorted(scores.items(), key=lambda kv: kv[0])
    if questionnaire_type == "ZTPI":
        parts = " ".join(
            f"{code} ({_factor_label(factors.get(code), code, language)}): {value}/9"
            for code, value in ordered
        )
        return f"PROFILO TEMPORALE DELLO STUDENTE:\n{parts}"
    lines = "\n".join(
        f"- {code} ({_factor_label(factors.get(code), code, language)}): {value}/9"
        for code, value in ordered
    )
    return f"PROFILO {questionnaire_type} DELLO STUDENTE:\n{lines}"


# --- Stato conversazione ---------------------------------------------------

def _get_state(db: Session, telegram_user_id: int, chat_id: int, username: str, language: str) -> models.TelegramConversationState:
    state = (
        db.query(models.TelegramConversationState)
        .filter(models.TelegramConversationState.telegram_user_id == telegram_user_id)
        .first()
    )
    if not state:
        state = models.TelegramConversationState(
            telegram_user_id=telegram_user_id,
            telegram_chat_id=chat_id,
            username=username,
            state="idle",
            language=language,
        )
        db.add(state)
        db.commit()
        db.refresh(state)
    else:
        state.telegram_chat_id = chat_id
        state.username = username
        state.language = language
    return state


def _reset_state(state: models.TelegramConversationState) -> None:
    state.state = "idle"
    state.questionnaire_type = None
    state.session_id = None
    state.conversation_id = None
    state.scores = None
    state.step_id = None
    state.pqbl_state = None


# --- Flusso guidato (riuso pipeline chat) -----------------------------------

def _steps(db: Session, questionnaire_type: str) -> list[models.GuidedStep]:
    _ensure_questionnaire_guided_steps(db, questionnaire_type)
    return (
        db.query(models.GuidedStep)
        .filter(models.GuidedStep.questionnaire_type == questionnaire_type)
        .order_by(models.GuidedStep.sort_order)
        .all()
    )


def _identity_for(username: str, db: Session | None = None, *, is_admin: bool | None = None) -> dict:
    admin = False
    if is_admin is not None:
        admin = is_admin
    elif db is not None and username:
        user = db.query(models.User).filter(models.User.username == username).first()
        if user and user.is_admin:
            admin = True
    return {
        "email": "",
        "username": username,
        "name": username,
        "groups": ["admins"] if admin else [],
        "is_admin": admin,
        "is_researcher": False,
        "authenticated": bool(username),
        "channel": "telegram",  # prompt health counts Telegram turns apart (#762)
    }


async def _deny_tool(db: Session, state: models.TelegramConversationState, tool_key: str | None,
                     *, reset: bool = True) -> bool:
    """Same resolved class access as the web guards (#94): refuse before any write.

    Sends the localized reason and, with `reset`, drops the flow so a disabled
    session cannot be resumed. Returns True when the tool is refused.
    """
    try:
        class_access.require_tool(db, _identity_for(state.username, db), tool_key)
    except class_access.ToolAccessDenied as exc:
        chat_id, language = state.telegram_chat_id, state.language
        if reset:
            _reset_state(state)
            db.commit()
        key = "tool_unavailable" if exc.detail == "tool_unavailable" else "tool_disabled_for_class"
        await telegram_bot.send_message(chat_id, _t(key, language))
        return True
    return False


def _interactive_mode(questionnaire_type: str, step: models.GuidedStep | None) -> str:
    """Mode per i follow-up in-step (speculare a resolveInteractiveMode nel frontend)."""
    step_mode = step.system_prompt_mode if step else "generic"
    if questionnaire_type == "QSA" and step_mode in ("factor", "second-level"):
        return "factor-qa"
    if questionnaire_type == "QSAr" and step_mode in ("qsar-factor", "qsar-second-level"):
        return "qsar-factor-qa"
    if questionnaire_type == "SAVICKAS":
        return "savickas-interview"
    return step_mode


async def _call_chat(db: Session, state: models.TelegramConversationState, *, message: str,
                     mode: str, phase: str | None, use_phase_prompt: bool,
                     memory_message: str | None = None, internal: bool = False) -> str | None:
    """Invoca la pipeline chat web con l'identita' dello studente collegato."""
    from .routes.chat import chat as chat_endpoint
    if not await _require_official_profile(db, state):
        return None
    request = ChatRequest(
        message=message,
        memory_message=memory_message,
        internal_message=internal,
        mode=mode,
        phase=phase,
        use_phase_prompt=use_phase_prompt,
        scores_context=format_scores_context(db, state.questionnaire_type, state.scores, state.language),
        session_id=state.session_id,
        conversation_id=state.conversation_id,
        questionnaire_type=state.questionnaire_type,
        language=state.language,
        max_tokens=700,
        counselor_id=state.counselor_id,
        idea_variant=IDEA_DEFAULT_VARIANT if state.questionnaire_type == "IDEA" else None,
    )
    try:
        result = await chat_endpoint(request, BackgroundTasks(), db, _identity_for(state.username, db))
    except Exception:
        logger.exception("Telegram: errore pipeline chat (session %s)", state.session_id)
        return None
    state.conversation_id = result.get("conversation_id") or state.conversation_id
    text = strip_control_markers(result.get("response"))
    return strip_markdown(text)


def _stage_choice_enabled(db: Session) -> bool:
    """Interruttore del selettore delle tappe (F4/F7): spento = tastiera di oggi."""
    row = db.query(models.Config).filter(models.Config.key == "stage_choice_ui").first()
    if not row or row.value in (None, ""):
        return False
    return str(row.value).strip().lower() in {"true", "1", "on", "yes"}


def _stage_options(db: Session, state: models.TelegramConversationState,
                   *, include_closing: bool = False) -> dict | None:
    """Tappe mancanti + sintesi per un percorso libero, o None per la tastiera di oggi.

    Compare solo con l'interruttore acceso, un percorso a scelta (QSA/QSAr) e la
    tappa corrente nel blocco libero (o nella chiusura, alla ripresa). Gli id
    seguono `stage_layout`; i passi aggiunti a mano restano fuori.
    """
    if not _stage_choice_enabled(db) or not stage_layout.is_free_order(state.questionnaire_type):
        return None
    steps = {step.id: step for step in _steps(db, state.questionnaire_type)}
    current = steps.get(state.step_id)
    if current is None:
        return None
    kind = stage_layout.stage_kind(current)
    if kind != "free" and not (include_closing and kind == "closing"):
        return None
    qtype = stage_layout._norm(state.questionnaire_type)
    progress = stage_layout.stage_progress(db, state.session_id, qtype, state.username)
    stages = [
        (step_id, resolve_step_label(steps[step_id], state.language))
        for step_id in progress.missing
        if step_id in steps and step_id != state.step_id
    ]
    closing = stage_layout.CLOSING_ORDER.get(qtype, ())
    synthesis = closing[0] if closing else None
    if synthesis and (synthesis not in steps or (include_closing and kind == "closing")):
        synthesis = None
    if not stages and synthesis is None:
        return None
    return {"stages": stages, "synthesis": synthesis}


def _step_keyboard(language: str,
                   options: dict | None = None) -> list[list[dict]]:
    """Tastiera in-step: Avanti/Concludi, oppure le tappe mancanti + sintesi (F7)."""
    if options is None:
        return [[
            {"text": _t("btn_next", language), "callback_data": "step:next"},
            {"text": _t("btn_end", language), "callback_data": "step:end"},
        ]]
    rows = [
        [{"text": label, "callback_data": f"step:go:{step_id}"}]
        for step_id, label in options["stages"]
    ]
    tail = [{"text": _t("btn_end", language), "callback_data": "step:end"}]
    if options.get("synthesis"):
        tail.insert(0, {"text": _t("btn_synthesis", language),
                        "callback_data": f"step:go:{options['synthesis']}"})
    rows.append(tail)
    return rows


def _keyboard_for(db: Session, state: models.TelegramConversationState,
                  *, include_closing: bool = False) -> list[list[dict]]:
    options = _stage_options(db, state, include_closing=include_closing)
    return _step_keyboard(state.language, options)


async def _send_answer(chat_id: int, text: str, language: str,
                       keyboard: list[list[dict]] | None = None) -> None:
    """Manda la risposta del modello e, se contiene diagrammi, le immagini PNG.

    Telegram non ha un tema per le immagini caricate: il PNG usa sempre la
    palette chiara, con il titolo dentro l'immagine perche' qui non c'e' la card
    che lo mostra accanto.
    """
    cleaned, specs = extract_diagrams(text)
    await telegram_bot.send_message(chat_id, cleaned or text, keyboard=keyboard)
    for spec in specs:
        try:
            image = await run_in_threadpool(
                render_diagram, spec, theme="light", fmt="png", embed_title=True, lang=language,
            )
        except DiagramSpecError as exc:
            logger.info("Diagramma non inviato su Telegram: %s", exc)
            continue
        await telegram_bot.send_photo(chat_id, image, caption=spec.title)


async def _run_step(db: Session, state: models.TelegramConversationState, step: models.GuidedStep) -> None:
    if not await _require_official_profile(db, state):
        return
    state.state = "in_step"
    state.step_id = step.id
    db.commit()
    label = resolve_step_label(step, state.language)
    await telegram_bot.send_message(state.telegram_chat_id, f"--- {label} ---\n{_t('thinking', state.language)}")
    text = await _call_chat(
        db, state, message="", mode=step.system_prompt_mode,
        phase=step.id, use_phase_prompt=True,
    )
    db.commit()
    if text is None:
        await telegram_bot.send_message(state.telegram_chat_id, _t("ai_error", state.language), keyboard=_keyboard_for(db, state))
        return
    await _send_answer(state.telegram_chat_id, text, state.language, _keyboard_for(db, state))


async def _start_flow(db: Session, state: models.TelegramConversationState) -> None:
    if await _deny_tool(db, state, state.questionnaire_type):
        return

    if not await _require_official_profile(db, state):
        return
    state.session_id = str(uuid.uuid4())
    state.conversation_id = None
    if state.questionnaire_type in SCORE_QUESTIONNAIRES:
        link = get_active_link(db, state.telegram_user_id)
        plan_id, contact_id = plan_context_for_result(db, state.username, state.questionnaire_type, link)
        try:
            # Telegram cannot carry a verification grant: institute-backed plans refuse here.
            administration_context.require_result_context(db, plan_id, state.username, None, state.questionnaire_type)
        except HTTPException as exc:
            chat_id, language = state.telegram_chat_id, state.language
            _reset_state(state)
            db.commit()
            key = ("institution_verification_required" if exc.detail.get("code") == "institution_verification_required"
                   else "administration_unavailable")
            await telegram_bot.send_message(chat_id, _t(key, language))
            return
        db.add(models.QuestionnaireResult(
            session_id=state.session_id,
            questionnaire_type=state.questionnaire_type,
            scores=state.scores,
            username=state.username,
            administration_plan_id=plan_id,
            research_contact_id=contact_id,
            source="in-app",
            capture_method="telegram_scores",
        ))
    db.commit()
    steps = _steps(db, state.questionnaire_type)
    if not steps:
        await telegram_bot.send_message(state.telegram_chat_id, _t("ai_error", state.language))
        _reset_state(state)
        db.commit()
        return
    await _run_step(db, state, steps[0])


async def _advance_step(db: Session, state: models.TelegramConversationState) -> None:
    if await _deny_tool(db, state, state.questionnaire_type):
        return

    steps = _steps(db, state.questionnaire_type)
    current = next((s for s in steps if s.id == state.step_id), None)
    if current is not None and stage_layout.stage_kind(current) == "free":
        options = _stage_options(db, state)
        if options is not None:
            await telegram_bot.send_message(
                state.telegram_chat_id, _t("stage_pick", state.language),
                keyboard=_step_keyboard(state.language, options),
            )
            return
    ids = [s.id for s in steps]
    try:
        index = ids.index(state.step_id)
    except ValueError:
        index = -1
    if index + 1 < len(steps):
        await _run_step(db, state, steps[index + 1])
    else:
        await _finish_flow(db, state)


async def _handle_stage_go(db: Session, state: models.TelegramConversationState,
                           step_id: str) -> None:
    """Callback `step:go:<id>` (F7): solo tappe libere e sintesi dello strumento.

    Rifiuta id fuori dal blocco, di un altro strumento o con l'interruttore
    spento; il flusso resta dov'e' e si ripropone la tastiera corrente.
    """
    if _stage_choice_enabled(db) and stage_layout.is_free_order(state.questionnaire_type):
        qtype = stage_layout._norm(state.questionnaire_type)
        allowed = set(stage_layout.FREE_ORDER.get(qtype, ()))
        closing = stage_layout.CLOSING_ORDER.get(qtype, ())
        if closing:
            allowed.add(closing[0])
        step = next((s for s in _steps(db, state.questionnaire_type) if s.id == step_id), None)
        if step is not None and step_id in allowed:
            if await _deny_tool(db, state, state.questionnaire_type):
                return
            await _run_step(db, state, step)
            return
    await telegram_bot.send_message(
        state.telegram_chat_id, _t("stage_invalid", state.language),
        keyboard=_keyboard_for(db, state, include_closing=True),
    )


async def _finish_flow(db: Session, state: models.TelegramConversationState) -> None:
    language = state.language
    chat_id = state.telegram_chat_id
    _reset_state(state)
    db.commit()
    await telegram_bot.send_message(chat_id, _t("conclusion", language))


# --- Handler update --------------------------------------------------------

def _counselor_name(db: Session, counselor_id: int | None, language: str) -> str:
    if counselor_id:
        counselor = (
            db.query(models.Counselor).filter(models.Counselor.owner_username.is_(None))
            .filter(models.Counselor.id == counselor_id, models.Counselor.is_active.is_(True))
            .first()
        )
        if counselor:
            return counselor.name
    return _t("counselor_default", language)


def _counselor_keyboard(db: Session, language: str, username: str | None = None) -> list[list[dict]]:
    counselors = (
        db.query(models.Counselor).filter(models.Counselor.owner_username.is_(None))
        .filter(models.Counselor.is_active.is_(True))
        .order_by(models.Counselor.id)
        .all()
    )
    if username:
        allowed = class_access.allowed_counselor_ids(db, _identity_for(username, db))
        if allowed is not None:
            counselors = [c for c in counselors if c.id in allowed]
    rows: list[list[dict]] = []
    row: list[dict] = []
    for counselor in counselors:
        row.append({"text": counselor.name, "callback_data": f"couns:{counselor.id}"})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([{"text": _t("counselor_default", language).capitalize(), "callback_data": "couns:0"}])
    return rows


def _choose_instrument_text(db: Session, state: models.TelegramConversationState, language: str) -> str:
    counselor = _counselor_name(db, state.counselor_id, language)
    available = _available_questionnaires(db, state.username)
    if not available:
        return f"{_t('no_instruments_available', language)}\n{_t('counselor_line', language, name=counselor)}"
    return f"{_t('choose_instrument', language)}\n{_t('counselor_line', language, name=counselor)}"


def _instrument_label(qtype: str) -> str:
    """Le sigle restano maiuscole; i nomi propri no (SAVICKAS -> Savickas)."""
    return qtype.capitalize() if qtype in ("SAVICKAS", "IDEA") else qtype


def _bot_questionnaires(db: Session) -> tuple[str, ...]:
    """Idea compare solo se il suo feature flag e' acceso, come nel web."""
    from .routes.idea_map import feature_enabled as idea_enabled

    if idea_enabled(db):
        return ALL_QUESTIONNAIRES
    return tuple(q for q in ALL_QUESTIONNAIRES if q != "IDEA")


def _available_questionnaires(db: Session, username: str | None = None) -> tuple[str, ...]:
    """Bot instruments the user may start now: the resolved class access of the web (#94)."""
    identity = _identity_for(username or "", db)
    return tuple(q for q in _bot_questionnaires(db) if class_access.can_access_tool(db, identity, q))


def _instrument_keyboard(db: Session, username: str | None = None) -> list[list[dict]]:
    rows, row = [], []
    for qtype in _available_questionnaires(db, username):
        row.append({"text": _instrument_label(qtype), "callback_data": f"instr:{qtype}"})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return rows


async def _require_official_profile(db: Session, state: models.TelegramConversationState) -> bool:
    if state.questionnaire_type not in ('QPCS', 'QPCC'):
        return True
    from . import qpcs, qpcc
    instrument = qpcs if state.questionnaire_type == 'QPCS' else qpcc
    try:
        instrument.validate_scores(state.scores)
    except ValueError:
        state.state = 'enter_scores'
        state.scores = {}
        db.commit()
        await telegram_bot.send_message(state.telegram_chat_id, _t(f'{state.questionnaire_type.lower()}_legacy_profile', state.language))
        await _prompt_scores(db, state)
        return False
    return True


async def _prompt_scores(db: Session, state: models.TelegramConversationState) -> None:
    qtype = state.questionnaire_type
    codes = allowed_factor_codes(db, qtype)
    factors = {
        f.code: f
        for f in db.query(models.Factor)
        .filter(models.Factor.instrument_code == qtype)
        .all()
    }
    from . import qpcs, qpcc
    official = {'QPCS': qpcs, 'QPCC': qpcc}.get(qtype)
    official_labels = official.names(state.language) if official else {}
    factor_lines = "\n".join(
        f"- {code} ({official_labels.get(code) or _factor_label(factors.get(code), code, state.language)})"
        for code in codes
    )
    example = SCORE_EXAMPLES.get(qtype) or " ".join(f"{c}=5" for c in codes[:4])
    await telegram_bot.send_message(
        state.telegram_chat_id,
        _t("enter_scores", state.language, qtype=qtype, example=example, factors=factor_lines),
    )


async def _handle_scores_text(db: Session, state: models.TelegramConversationState, text: str) -> None:
    if await _deny_tool(db, state, state.questionnaire_type):
        return

    qtype = state.questionnaire_type
    codes = allowed_factor_codes(db, qtype)
    parsed, extra, invalid = parse_scores(text, codes)
    language = state.language
    if extra:
        await telegram_bot.send_message(state.telegram_chat_id, _t("scores_extra", language, qtype=qtype, extra=", ".join(extra)))
        return
    if invalid:
        await telegram_bot.send_message(state.telegram_chat_id, _t("scores_invalid", language, invalid=", ".join(invalid)))
        return
    if not parsed:
        await telegram_bot.send_message(state.telegram_chat_id, _t("scores_none", language))
        return
    merged = dict(state.scores or {})
    merged.update(parsed)
    state.scores = merged
    missing = [c for c in codes if c not in merged]
    if missing:
        db.commit()
        await telegram_bot.send_message(state.telegram_chat_id, _t("scores_missing", language, missing=", ".join(missing)))
        return
    state.state = "confirm_scores"
    db.commit()
    recap = ", ".join(f"{c}={merged[c]}" for c in codes)
    keyboard = [[
        {"text": _t("btn_confirm", language), "callback_data": "scores:confirm"},
        {"text": _t("btn_redo", language), "callback_data": "scores:redo"},
        {"text": _t("btn_cancel", language), "callback_data": "scores:cancel"},
    ]]
    await telegram_bot.send_message(state.telegram_chat_id, _t("scores_recap", language, qtype=qtype, recap=recap), keyboard=keyboard)


def step_instructions_message(questionnaire_type: str, step_prompt: str | None, language: str, text: str) -> str:
    if questionnaire_type not in INTERVIEW_PATH_QUESTIONNAIRES or not step_prompt:
        return text
    return (
        f"CURRENT STEP INTERNAL INSTRUCTIONS (use them only as guidance; "
        f"answer the student in language \"{language}\"):\n{step_prompt}\n\nSTUDENT ANSWER:\n{text}"
    )


async def _handle_free_text(db: Session, state: models.TelegramConversationState, text: str) -> None:
    if await _deny_tool(db, state, state.questionnaire_type):
        return
    if not await _require_official_profile(db, state):
        return

    steps = {s.id: s for s in _steps(db, state.questionnaire_type)}
    step = steps.get(state.step_id)
    mode = _interactive_mode(state.questionnaire_type, step)
    message = step_instructions_message(state.questionnaire_type, step.prompt if step else None, state.language, text)
    response = await _call_chat(
        db, state, message=message, memory_message=text,
        mode=mode, phase=state.step_id, use_phase_prompt=False,
    )
    db.commit()
    if response is None:
        await telegram_bot.send_message(state.telegram_chat_id, _t("ai_error", state.language), keyboard=_keyboard_for(db, state))
        return
    await _send_answer(state.telegram_chat_id, response, state.language, _keyboard_for(db, state))


async def _do_link(db: Session, sender: dict, chat_id: int, language: str,
                   code: str, group_code: str | None = None) -> None:
    """Consuma un codice /link e collega l'account; opzionale iscrizione gruppo."""
    user_id = sender.get("id")
    username = consume_link_code(db, code)
    if not username:
        await telegram_bot.send_message(chat_id, _t("link_invalid", language))
        return
    link = (
        db.query(models.TelegramAccountLink)
        .filter(models.TelegramAccountLink.telegram_user_id == user_id)
        .first()
    )
    if link:
        link.username = username
        link.telegram_chat_id = chat_id
        link.telegram_username = sender.get("username")
        link.revoked_at = None
    else:
        link = models.TelegramAccountLink(
            username=username,
            telegram_user_id=user_id,
            telegram_chat_id=chat_id,
            telegram_username=sender.get("username"),
        )
        db.add(link)
    group_label = None
    group_instrument = None
    if group_code:
        invite = resolve_group(db, group_code)
        group_label = invite["label"]
        group_instrument = invite["instrument"]
        if invite["group_id"]:
            from .routes.groups import ensure_membership
            ensure_membership(db, invite["group_id"], username, "telegram")
        elif invite["plan_id"] or invite["contact_id"]:
            # Legacy: invito diretto con codice piano/contatto (senza classe).
            link.administration_plan_id = invite["plan_id"]
            link.research_contact_id = invite["contact_id"]
    db.commit()
    message = _t("link_ok", language)
    keyboard = None
    if group_label:
        message = f"{message}\n{_t('group_enrolled', language, label=group_label)}"
    if group_instrument:
        if class_access.can_access_tool(db, _identity_for(username, db), group_instrument):
            # Propone subito lo strumento del gruppo: un tap e si passa ai punteggi
            # (con l'elenco dei fattori attesi per QUELLO strumento).
            message = f"{message}\n{_t('group_instrument', language, qtype=group_instrument)}"
            keyboard = [[{
                "text": _t("btn_start_instrument", language, qtype=group_instrument),
                "callback_data": f"instr:{group_instrument}",
            }]]
    await telegram_bot.send_message(chat_id, message, keyboard=keyboard)


# --- pQBL: allenamento a domande su un PDF ----------------------------------
#
# Il bot non reimplementa nulla: chiama gli stessi endpoint della web app
# (routes/pqbl.py), che restano l'unico posto dove si decide cosa e' corretto.
# Qui vive solo la resa in chat: una domanda per messaggio, quattro bottoni,
# feedback subito e ritentativo sulla stessa domanda finche' non ci si arriva.

PQBL_OPTION_LETTERS = ("A", "B", "C", "D")
PQBL_DOC_LIST_LIMIT = 6


def _pqbl_ready_documents(db: Session, username: str) -> list[models.PqblDocument]:
    return (
        db.query(models.PqblDocument)
        .filter(
            models.PqblDocument.username == username,
            models.PqblDocument.status == "ready",
        )
        .order_by(models.PqblDocument.created_at.desc())
        .limit(PQBL_DOC_LIST_LIMIT)
        .all()
    )


def _pqbl_document_keyboard(documents: list[models.PqblDocument]) -> list[list[dict]]:
    return [
        [{"text": (doc.filename or doc.id)[:60], "callback_data": f"pqbl:doc:{doc.id}"}]
        for doc in documents
    ]


async def _pqbl_offer_documents(db: Session, state: models.TelegramConversationState) -> None:
    if await _deny_tool(db, state, "pqbl", reset=False):
        return
    documents = _pqbl_ready_documents(db, state.username)
    language = state.language
    if not documents:
        await telegram_bot.send_message(state.telegram_chat_id, _t("pqbl_no_docs", language))
        return
    text = f"{_t('pqbl_intro', language)}\n{_t('pqbl_pick', language)}"
    await telegram_bot.send_message(
        state.telegram_chat_id, text, keyboard=_pqbl_document_keyboard(documents),
    )


def _pqbl_question_keyboard(question: dict) -> list[list[dict]]:
    """Una riga per opzione: i testi delle MCQ sono lunghi, due per riga non ci stanno."""
    rows = []
    for letter, option in zip(PQBL_OPTION_LETTERS, question.get("options") or []):
        label = f"{letter}) {option.get('text') or ''}"
        rows.append([{
            "text": label[:64],
            "callback_data": f"pqbl:ans:{question['id']}:{option.get('key')}",
        }])
    return rows


async def _pqbl_send_current_question(db: Session, state: models.TelegramConversationState,
                                      prefix: str = "") -> None:
    payload = state.pqbl_state or {}
    queue = payload.get("queue") or []
    index = payload.get("index") or 0
    if index >= len(queue):
        await _pqbl_finish(db, state)
        return
    question = (payload.get("questions") or {}).get(str(queue[index]))
    if not question:
        await _pqbl_finish(db, state)
        return
    body = _t(
        "pqbl_question", state.language,
        n=index + 1, total=len(queue),
        skill=question.get("skill") or "",
        text=question.get("question") or "",
    )
    text = f"{prefix}\n\n{body}" if prefix else body
    await telegram_bot.send_message(
        state.telegram_chat_id, text, keyboard=_pqbl_question_keyboard(question),
    )


async def _pqbl_start_session(db: Session, state: models.TelegramConversationState,
                              document_id: str) -> None:
    from .api_models import PqblSessionCreate
    from .routes.pqbl import create_pqbl_session, get_pqbl_session_questions

    if await _deny_tool(db, state, "pqbl", reset=False):
        return
    identity = _identity_for(state.username, db)

    try:
        created = await create_pqbl_session(
            PqblSessionCreate(document_id=document_id, mode="learning"),
            db, identity,
        )
        fetched = await get_pqbl_session_questions(created["session_id"], db, identity)
    except Exception:
        logger.exception("Telegram pQBL: avvio sessione fallito (documento %s)", document_id)
        await telegram_bot.send_message(state.telegram_chat_id, _t("error", state.language))
        return

    questions = fetched.get("questions") or []
    if not questions:
        await telegram_bot.send_message(state.telegram_chat_id, _t("pqbl_no_docs", state.language))
        return

    _reset_state(state)
    state.state = "pqbl"
    state.pqbl_state = {
        "session_id": created["session_id"],
        "document_id": document_id,
        "queue": [q["id"] for q in questions],
        "index": 0,
        "questions": {str(q["id"]): q for q in questions},
    }
    db.commit()
    await _pqbl_send_current_question(db, state)


async def _pqbl_handle_answer(db: Session, state: models.TelegramConversationState,
                              question_id: int, option_key: str) -> None:
    from .api_models import PqblAnswerRequest
    from .routes.pqbl import answer_pqbl_question

    if await _deny_tool(db, state, "pqbl"):
        return

    payload = state.pqbl_state or {}
    session_id = payload.get("session_id")
    if not session_id:
        await telegram_bot.send_message(state.telegram_chat_id, _t("pqbl_no_session", state.language))
        return
    try:
        result = await answer_pqbl_question(
            session_id, PqblAnswerRequest(question_id=question_id, option_key=option_key), db,
            _identity_for(state.username, db),
        )
    except Exception:
        logger.exception("Telegram pQBL: risposta rifiutata (sessione %s)", session_id)
        await telegram_bot.send_message(state.telegram_chat_id, _t("error", state.language))
        return

    feedback = (result.get("feedback") or "").strip()
    if result.get("correct"):
        await telegram_bot.send_message(
            state.telegram_chat_id, _t("pqbl_correct", state.language, feedback=feedback).strip(),
        )
        payload["index"] = (payload.get("index") or 0) + 1
        state.pqbl_state = dict(payload)
        db.commit()
        await _pqbl_send_current_question(db, state)
        return

    # Sbagliata: in learning si ritenta la stessa domanda (R5), il primo
    # tentativo resta registrato per la metrica.
    await _pqbl_send_current_question(
        db, state, prefix=_t("pqbl_wrong", state.language, feedback=feedback).strip(),
    )


async def _pqbl_finish(db: Session, state: models.TelegramConversationState) -> None:
    from .routes.pqbl import get_pqbl_session_summary

    payload = state.pqbl_state or {}
    session_id = payload.get("session_id")
    summary = None
    if session_id:
        try:
            summary = await get_pqbl_session_summary(session_id, db, _identity_for(state.username, db))
        except Exception:
            logger.exception("Telegram pQBL: riepilogo non disponibile (sessione %s)", session_id)
    _reset_state(state)
    db.commit()
    if summary:
        await telegram_bot.send_message(state.telegram_chat_id, _t(
            "pqbl_summary", state.language,
            ok=summary.get("first_try_correct", 0),
            total=summary.get("total_questions", 0),
            pct=summary.get("first_try_pct", 0),
            attempts=summary.get("total_attempts", 0),
        ))


async def _pqbl_handle_pdf(db: Session, state: models.TelegramConversationState,
                           document: dict) -> None:
    """PDF mandato in chat: stessa strada dell'upload web, generazione inclusa."""
    import asyncio
    import io

    from fastapi import UploadFile

    from .routes.pqbl import upload_pqbl_document

    language = state.language
    chat_id = state.telegram_chat_id
    if await _deny_tool(db, state, "pqbl", reset=False):
        return
    identity = _identity_for(state.username, db)

    filename = document.get("file_name") or "documento.pdf"
    if not filename.lower().endswith(".pdf") and document.get("mime_type") != "application/pdf":
        await telegram_bot.send_message(chat_id, _t("pqbl_not_pdf", language))
        return
    if (document.get("file_size") or 0) > telegram_bot.MAX_DOWNLOAD_BYTES:
        await telegram_bot.send_message(chat_id, _t("pqbl_too_big", language))
        return

    content = await telegram_bot.download_file(document.get("file_id") or "")
    if not content:
        await telegram_bot.send_message(chat_id, _t("pqbl_failed", language))
        return

    background = BackgroundTasks()
    try:
        uploaded = await upload_pqbl_document(
            background,
            UploadFile(file=io.BytesIO(content), filename=filename),
            10, state.counselor_id or 0, "",
            db, identity,
        )
    except Exception:
        logger.exception("Telegram pQBL: upload fallito per %s", filename)
        await telegram_bot.send_message(chat_id, _t("pqbl_failed", language))
        return

    document_id = uploaded.get("document_id")
    if uploaded.get("status") == "ready":
        await telegram_bot.send_message(chat_id, _t("pqbl_ready", language, filename=filename))
        await _pqbl_start_session(db, state, document_id)
        return

    # La generazione e' il background task dell'endpoint: qui non c'e' una
    # risposta HTTP che lo faccia partire, quindi lo si lancia a mano e si
    # avvisa lo studente a cose fatte.
    await telegram_bot.send_message(chat_id, _t("pqbl_generating", language, filename=filename))
    asyncio.create_task(_pqbl_generate_then_notify(
        document_id, state.telegram_user_id, chat_id, filename, language,
    ))


async def _pqbl_generate_then_notify(document_id: str, telegram_user_id: int, chat_id: int,
                                     filename: str, language: str) -> None:
    """Genera il question bank fuori dal webhook e avvisa quando e' pronto."""
    from .routes.pqbl import _generate_all_chunks

    try:
        await run_in_threadpool(_generate_all_chunks, document_id)
    except Exception:
        logger.exception("Telegram pQBL: generazione fallita (documento %s)", document_id)

    db = database.SessionLocal()
    try:
        doc = db.query(models.PqblDocument).filter(models.PqblDocument.id == document_id).first()
        if not doc or doc.status != "ready":
            await telegram_bot.send_message(chat_id, _t("pqbl_failed", language))
            return
        await telegram_bot.send_message(chat_id, _t("pqbl_ready", language, filename=filename))
        state = (
            db.query(models.TelegramConversationState)
            .filter(models.TelegramConversationState.telegram_user_id == telegram_user_id)
            .first()
        )
        if state:
            await _pqbl_start_session(db, state, document_id)
    finally:
        db.close()


async def _handle_message(db: Session, message: dict) -> None:
    chat = message.get("chat") or {}
    sender = message.get("from") or {}
    if chat.get("type") != "private" or sender.get("is_bot"):
        return
    chat_id = chat.get("id")
    user_id = sender.get("id")
    if not chat_id or not user_id:
        return
    text = (message.get("text") or "").strip()
    language = normalize_language(sender.get("language_code"))
    link = get_active_link(db, user_id)

    document = message.get("document")
    if document:
        if not link:
            await telegram_bot.send_message(chat_id, _t("need_link", language))
            return
        state = _get_state(db, user_id, chat_id, link.username, language)
        db.commit()
        await _pqbl_handle_pdf(db, state, document)
        return

    command = text.split()[0].lower() if text.startswith("/") and text.split() else ""
    command = command.split("@", 1)[0]  # /cmd@botname -> /cmd

    if command == "/link":
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            await telegram_bot.send_message(chat_id, _t("link_usage", language))
            return
        await _do_link(db, sender, chat_id, language, parts[1])
        return

    if command == "/start":
        # Deep link t.me/<bot>?start=<payload>: g_<gruppo> arriva dal link del
        # docente, l_<codice>[__<gruppo>] dal bottone "torna al bot" della pagina
        # /telegram-link. Flusso stateless: il gruppo viaggia nel payload.
        parts = text.split(maxsplit=1)
        payload = parts[1].strip() if len(parts) > 1 else ""
        if payload.startswith("g_"):
            group_code = payload[2:]
            base = public_base_url()
            keyboard = None
            if base:
                keyboard = [[{
                    "text": _t("btn_open_login", language),
                    "url": f"{base}/telegram-link?g={group_code}",
                }]]
            await telegram_bot.send_message(chat_id, _t("group_login", language), keyboard=keyboard)
            return
        if payload.startswith("l_"):
            code, _, group_code = payload[2:].partition("__")
            await _do_link(db, sender, chat_id, language, code, group_code or None)
            return

    if command in ("/aiuto", "/help"):
        await telegram_bot.send_message(chat_id, _t("help", language))
        return

    if not link:
        await telegram_bot.send_message(chat_id, _t("need_link", language) if command != "/start" else _t("welcome_unlinked", language))
        return

    state = _get_state(db, user_id, chat_id, link.username, language)

    if command == "/unlink":
        link.revoked_at = datetime.now(UTC)
        _reset_state(state)
        db.commit()
        await telegram_bot.send_message(chat_id, _t("unlink_ok", language))
        return

    if command == "/start":
        db.commit()
        keyboard = [[{"text": _t("btn_new", language), "callback_data": "flow:new"}]]
        if state.state == "in_step":
            if class_access.can_access_tool(db, _identity_for(state.username, db), state.questionnaire_type):
                keyboard[0].append({"text": _t("btn_resume", language), "callback_data": "flow:resume"})
            else:
                _reset_state(state)
                db.commit()
        name = sender.get("first_name") or link.username
        await telegram_bot.send_message(chat_id, _t("welcome_linked", language, name=name), keyboard=keyboard)
        return

    if command in ("/strumenti", "/nuovo"):
        _reset_state(state)
        state.state = "choose_instrument"
        db.commit()
        await telegram_bot.send_message(chat_id, _choose_instrument_text(db, state, language), keyboard=_instrument_keyboard(db, state.username))
        return

    if command == "/pqbl":
        db.commit()
        await _pqbl_offer_documents(db, state)
        return

    if command == "/counselor":
        db.commit()
        await telegram_bot.send_message(chat_id, _t("counselor_choose", language), keyboard=_counselor_keyboard(db, language, state.username))
        return

    if command == "/stato":
        db.commit()
        counselor_line = _t("counselor_line", language, name=_counselor_name(db, state.counselor_id, language))
        if state.state == "pqbl":
            if await _deny_tool(db, state, "pqbl"):
                return
            payload = state.pqbl_state or {}
            done, total = (payload.get("index") or 0), len(payload.get("queue") or [])
            await telegram_bot.send_message(chat_id, f"pQBL {done}/{total}\n{counselor_line}")
        elif state.state == "in_step" and state.step_id:
            if await _deny_tool(db, state, state.questionnaire_type):
                return
            steps = {s.id: s for s in _steps(db, state.questionnaire_type)}
            step = steps.get(state.step_id)
            label = resolve_step_label(step, language) if step else state.step_id
            await telegram_bot.send_message(chat_id, f"{_t('status', language, qtype=state.questionnaire_type, step=label)}\n{counselor_line}")
        else:
            await telegram_bot.send_message(chat_id, f"{_t('no_flow', language)}\n{counselor_line}")
        return

    if command == "/annulla":
        _reset_state(state)
        db.commit()
        await telegram_bot.send_message(chat_id, _t("cancelled", language))
        return

    if command:
        db.commit()
        await telegram_bot.send_message(chat_id, _t("help", language))
        return

    # Testo libero: dipende dallo stato corrente.
    if state.state == "enter_scores":
        await _handle_scores_text(db, state, text)
    elif state.state == "pqbl":
        # In pQBL si risponde con i bottoni: il testo libero non ha un posto.
        await _pqbl_send_current_question(db, state)
    elif state.state == "in_step":
        await telegram_bot.send_message(chat_id, _t("thinking", language))
        await _handle_free_text(db, state, text)
    else:
        db.commit()
        await telegram_bot.send_message(chat_id, _t("no_flow", language))


async def _handle_callback(db: Session, callback: dict) -> None:
    message = callback.get("message") or {}
    chat = message.get("chat") or {}
    sender = callback.get("from") or {}
    data = callback.get("data") or ""
    if callback.get("id"):
        await telegram_bot.answer_callback_query(callback["id"])
    if chat.get("type") != "private":
        return
    chat_id = chat.get("id")
    user_id = sender.get("id")
    if not chat_id or not user_id:
        return
    language = normalize_language(sender.get("language_code"))
    link = get_active_link(db, user_id)
    if not link:
        await telegram_bot.send_message(chat_id, _t("need_link", language))
        return
    state = _get_state(db, user_id, chat_id, link.username, language)

    if data in ("flow:new",):
        _reset_state(state)
        state.state = "choose_instrument"
        db.commit()
        await telegram_bot.send_message(chat_id, _choose_instrument_text(db, state, language), keyboard=_instrument_keyboard(db, state.username))
        return

    if data.startswith("couns:"):
        try:
            counselor_id = int(data.split(":", 1)[1])
        except ValueError:
            return
        identity = _identity_for(state.username, db)
        if counselor_id:
            try:
                class_access.require_counselor(db, identity, counselor_id)
            except class_access.CounselorAccessDenied:
                await telegram_bot.send_message(chat_id, _t("counselor_disabled_for_class", language))
                return
        state.counselor_id = counselor_id or None
        db.commit()
        name = _counselor_name(db, state.counselor_id, language)
        await telegram_bot.send_message(chat_id, _t("counselor_set", language, name=name))
        return

    if data == "flow:resume":
        db.commit()
        if state.state == "in_step" and state.step_id:
            if await _deny_tool(db, state, state.questionnaire_type):
                return
            steps = {s.id: s for s in _steps(db, state.questionnaire_type)}
            step = steps.get(state.step_id)
            label = resolve_step_label(step, language) if step else state.step_id
            await telegram_bot.send_message(chat_id, _t("status", language, qtype=state.questionnaire_type, step=label), keyboard=_keyboard_for(db, state, include_closing=True))
        else:
            await telegram_bot.send_message(chat_id, _t("no_flow", language))
        return

    if data.startswith("pqbl:doc:"):
        await _pqbl_start_session(db, state, data.split(":", 2)[2])
        return

    if data.startswith("pqbl:ans:"):
        _, _, question_id, option_key = data.split(":", 3)
        if state.state != "pqbl":
            await telegram_bot.send_message(chat_id, _t("pqbl_no_session", language))
            return
        await _pqbl_handle_answer(db, state, int(question_id), option_key)
        return

    if data.startswith("instr:"):
        qtype = data.split(":", 1)[1]
        if qtype not in _bot_questionnaires(db):
            return
        if await _deny_tool(db, state, qtype, reset=False):
            return
        _reset_state(state)
        state.questionnaire_type = qtype
        if qtype in NARRATIVE_QUESTIONNAIRES:
            db.commit()
            await _start_flow(db, state)
        else:
            state.state = "enter_scores"
            state.scores = {}
            db.commit()
            await _prompt_scores(db, state)
        return

    if data == "scores:confirm" and state.state == "confirm_scores":
        await _start_flow(db, state)
        return

    if data == "scores:redo":
        if await _deny_tool(db, state, state.questionnaire_type):
            return
        state.state = "enter_scores"
        state.scores = {}
        db.commit()
        await _prompt_scores(db, state)
        return

    if data == "scores:cancel":
        _reset_state(state)
        db.commit()
        await telegram_bot.send_message(chat_id, _t("cancelled", language))
        return

    if data.startswith("step:go:") and state.state == "in_step":
        await _handle_stage_go(db, state, data.split(":", 2)[2])
        return

    if data == "step:next" and state.state == "in_step":
        await _advance_step(db, state)
        return

    if data == "step:end" and state.state == "in_step":
        await _finish_flow(db, state)
        return


async def process_update(update: dict) -> None:
    """Entry point (eseguito fuori dal ciclo request del webhook): sessione DB propria."""
    db = database.SessionLocal()
    try:
        if "callback_query" in update:
            await _handle_callback(db, update["callback_query"])
        elif "message" in update:
            await _handle_message(db, update["message"])
    except Exception:
        logger.exception("Telegram: errore nella gestione dell'update")
    finally:
        db.close()
