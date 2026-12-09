import bcrypt
from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    event,
    text,
)
from sqlalchemy.sql import func

from .database import Base
from .db_compat import UTCDateTime
from .privacy.encrypted_types import EncryptedLogDetails, EncryptedText

# bcrypt directly: passlib 1.7.4 cannot initialise its bcrypt backend with bcrypt>=4.1.
BCRYPT_MAX_BYTES = 72


def get_password_hash(password: str) -> str:
    '''Crittografia della password con bcrypt; rifiuta invece di troncare oltre 72 byte.'''
    data = password.encode("utf-8")
    if len(data) > BCRYPT_MAX_BYTES:
        raise ValueError("password longer than 72 bytes")
    return bcrypt.hashpw(data, bcrypt.gensalt()).decode("ascii")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    '''Verifica che una password corrispondano a un hash bcrypt.'''
    if not hashed_password or not isinstance(plain_password, str):
        return False
    data = plain_password.encode("utf-8")
    if len(data) > BCRYPT_MAX_BYTES:
        return False
    try:
        return bcrypt.checkpw(data, hashed_password.encode("utf-8"))
    except ValueError:
        return False

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    is_admin = Column(Boolean, default=False)

class AccountPreferences(Base):
    """Account-owned defaults; session counselor choices remain session-owned."""
    __tablename__ = "account_preferences"

    username = Column(String, primary_key=True)
    counselor_id = Column(Integer, nullable=True)
    notebook_completed = Column(Boolean, nullable=False, default=False)
    # Student view (#146): NULL = class view, "all" = full view, "<group id>" = one class.
    class_view = Column(String, nullable=True)


class ChatGPTConnection(Base):
    """One renewable SIWC registration owned by an authenticated app account."""
    __tablename__ = "chatgpt_connections"
    username = Column(String, primary_key=True)
    client_id = Column(String, nullable=True)
    subject = Column(String, nullable=True)
    email = Column(String, nullable=True)
    encrypted_credentials = Column(Text, nullable=True)
    use_subscription = Column(Boolean, nullable=False, default=False)
    preferred_model = Column(String, nullable=True)
    catalog = Column(JSON, nullable=True)
    last_error = Column(String, nullable=True)
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class ChatGPTLink(Base):
    """Short-lived, single-use capability for an authorized local OAuth helper."""
    __tablename__ = "chatgpt_links"
    token_hash = Column(String(64), primary_key=True)
    username = Column(String, nullable=False, index=True)
    nonce = Column(String, nullable=False)
    expected_client_id = Column(String, nullable=True)
    expires_at = Column(UTCDateTime, nullable=False)


class LocalSession(Base):
    """`cb_session` of the local identity provider (ADR-0002 §3.2); only the token's SHA-256."""
    __tablename__ = "local_sessions"
    __table_args__ = (
        CheckConstraint("kind IN ('teacher', 'student')", name="ck_local_session_kind"),
    )
    id = Column(Integer, primary_key=True)
    token_hash = Column(String(64), nullable=False, unique=True)
    username = Column(String, nullable=False, index=True)
    kind = Column(String(16), nullable=False)
    # Ruolo admin per-sessione (#208): sul server di scuola l'admin d'istituto
    # e' distinto dal docente. Sul PC del docente il docente resta admin per
    # profilo (ADR-0002 §3.3), a prescindere da questo flag.
    is_admin = Column(Boolean, nullable=False, default=False, server_default="false")
    device_label = Column(String, nullable=True)
    created_at = Column(UTCDateTime, nullable=False)
    last_seen_at = Column(UTCDateTime, nullable=False)
    expires_at = Column(UTCDateTime, nullable=False)
    revoked_at = Column(UTCDateTime, nullable=True)


class Config(Base):
    __tablename__ = "configs"

    key = Column(String, primary_key=True, index=True)
    value = Column(Text) # JSON or String value
    description = Column(String, nullable=True)


class PersonalAPISettings(Base):
    """One active AI connection per ai4auth account; credentials are encrypted."""
    __tablename__ = "personal_api_settings"

    username = Column(String, primary_key=True)
    provider = Column(String, nullable=False)
    model_name = Column(String, nullable=False)
    encrypted_key = Column(Text, nullable=False)
    enabled = Column(Boolean, nullable=False, default=False)
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class APISecret(Base):
    """Legacy local key storage, retained for schema compatibility and never read at runtime."""
    __tablename__ = "api_secrets"

    provider = Column(String, primary_key=True, index=True)
    encrypted_value = Column(Text, nullable=False)
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())
    updated_by = Column(String, nullable=True)


class PersonalAPIConnection(Base):
    __tablename__ = "personal_api_connections"
    id = Column(String(32), primary_key=True)
    username = Column(String, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    provider = Column(String, nullable=False)
    model_name = Column(String, nullable=False)
    encrypted_key = Column(Text, nullable=False)
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class PersonalAIRouting(Base):
    __tablename__ = "personal_ai_routing"
    username = Column(String, primary_key=True)
    enabled = Column(Boolean, nullable=False, default=False)
    default_connection_id = Column(String(32), ForeignKey("personal_api_connections.id", ondelete="SET NULL"), nullable=True)
    # #200: the default source may be a ChatGPT model instead of an API connection.
    default_chatgpt_model = Column(String(200), nullable=True)
    # #202: reasoning level for the default source; None = the model's default.
    default_reasoning = Column(String(16), nullable=True)
    # A teacher's counselors bound to their API connections, offered to the students
    # of their classes; the key itself never leaves the server.
    share_with_classes = Column(Boolean, nullable=False, default=False, server_default=text("false"))
    share_last_error = Column(String(64), nullable=True)  # last failure, shown to the teacher


class PersonalCounselorConnection(Base):
    __tablename__ = "personal_counselor_connections"
    username = Column(String, primary_key=True)
    counselor_id = Column(Integer, ForeignKey("counselors.id", ondelete="CASCADE"), primary_key=True)
    # Exactly one source per counselor: an API connection or a ChatGPT model (#200).
    connection_id = Column(String(32), ForeignKey("personal_api_connections.id", ondelete="CASCADE"), nullable=True)
    chatgpt_model = Column(String(200), nullable=True)
    reasoning = Column(String(16), nullable=True)  # #202: None = the model's default

class Log(Base):
    __tablename__ = "logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    conversation_id = Column(String, index=True, nullable=True)
    user_id = Column(Integer, nullable=True)
    # Identita' testuale (ai4auth fornisce username/email, non un User.id integer).
    username = Column(String, index=True, nullable=True)
    email = Column(EncryptedText("logs", "email"), nullable=True)
    # Indice cieco HMAC dell'email (P11): ricerca senza leggere la colonna cifrata.
    email_idx = Column(String, index=True, nullable=True)
    anonymous_research_code = Column(String, index=True, nullable=True)
    timestamp = Column(UTCDateTime, server_default=func.now())
    action = Column(String) # e.g., "login", "chat_message", "qsa_analysis"
    # Campi chiave denormalizzati e indicizzati per filtri rapidi.
    provider = Column(String, index=True, nullable=True)
    model_name = Column(String, nullable=True)
    questionnaire_type = Column(String, index=True, nullable=True)
    phase = Column(String, nullable=True)
    mode = Column(String, nullable=True)
    # FK logica -> shared_chat_responses.id (per join feedback inline).
    response_id = Column(String, index=True, nullable=True)
    cost_usd = Column(Float, nullable=True)
    details = Column(EncryptedLogDetails) # e.g., prompt used, score data, message content (P11: chiavi di contenuto cifrate)

class UserDisplayName(Base):
    """Nome visualizzato per utenti (docenti, ricercatori, admin).

    Popolato automaticamente quando l'utente crea piani, classi o note.
    """

    __tablename__ = "user_display_names"

    username = Column(String, primary_key=True, index=True)
    display_name = Column(String, nullable=True)
    email = Column(String, nullable=True)
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class GuidedStep(Base):
    __tablename__ = "guided_steps"

    id = Column(String, primary_key=True)
    sort_order = Column(Integer, nullable=False)
    label = Column(String, nullable=False)
    label_i18n = Column(JSON, nullable=True)  # traduzioni {lang: label}, 'it' = colonna label
    prompt = Column(Text, nullable=False)
    system_prompt_mode = Column(String, nullable=False, default="generic")
    color_theme = Column(String, nullable=False, default="blue")
    questionnaire_type = Column(String, nullable=False, default="QSA")


class GuidedStepQuestion(Base):
    """Domanda suggerita nella chat guidata, legata a questionario e step."""

    __tablename__ = "guided_step_questions"

    id = Column(Integer, primary_key=True, index=True)
    questionnaire_type = Column(String, nullable=False, index=True)
    step_id = Column(String, nullable=False, index=True)
    language = Column(String, nullable=False, default="it", index=True)
    text = Column(Text, nullable=False)
    sort_order = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())

class SurveyResponse(Base):
    __tablename__ = "survey_responses"
    
    id = Column(Integer, primary_key=True, index=True)
    submitted_at = Column(UTCDateTime, server_default=func.now())
    
    # Dati di base
    eta = Column(String, nullable=True)
    sesso = Column(String, nullable=True)
    istruzione = Column(String, nullable=True)
    tipo_istituto = Column(String, nullable=True)
    provenienza = Column(String, nullable=True)
    area_studio = Column(String, nullable=True)
    paese = Column(String, nullable=True)
    
    # Valutazioni quantitative (nullable = può essere NR)
    q_utile = Column(Integer, nullable=True)
    q_pertinente = Column(Integer, nullable=True)
    q_chiaro = Column(Integer, nullable=True)
    q_dettaglio = Column(Integer, nullable=True)
    q_facile = Column(Integer, nullable=True)
    q_veloce = Column(Integer, nullable=True)
    q_fiducia = Column(Integer, nullable=True)
    q_riflettere = Column(Integer, nullable=True)
    q_coinvolgente = Column(Integer, nullable=True)
    q_consiglierei = Column(Integer, nullable=True)

    # Feedback qualitativo opzionale
    strumenti_utilizzati = Column(JSON, nullable=True)
    counselor_utilizzato = Column(String, nullable=True)
    feedback_aperto = Column(Text, nullable=True)


class StrategyFeedback(Base):
    """Valutazione anonima di una strategia condivisa gia approvata."""

    __tablename__ = "strategy_feedback"

    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(String, nullable=False, index=True)
    questionnaire_type = Column(String, nullable=True)
    phase = Column(String, nullable=True)
    language = Column(String, nullable=True)
    helpful = Column(Boolean, nullable=False)
    submitted_at = Column(UTCDateTime, server_default=func.now())


class SharedChatResponse(Base):
    """Risposta AI anonima recuperabile solo dopo una valutazione positiva."""

    __tablename__ = "shared_chat_responses"

    id = Column(String, primary_key=True)
    questionnaire_type = Column(String, nullable=False, index=True)
    phase = Column(String, nullable=True, index=True)
    language = Column(String, nullable=False, default="it")
    response_text = Column(Text, nullable=False)
    helpful = Column(Boolean, nullable=True, index=True)
    created_at = Column(UTCDateTime, server_default=func.now())
    rated_at = Column(UTCDateTime, nullable=True)


class QuestionnaireResult(Base):
    """Risultati di un questionario compilato (QSA, QSAr, ZTPI, Savickas)."""

    __tablename__ = "questionnaire_results"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    questionnaire_type = Column(String, nullable=False, index=True)
    scores = Column(JSON, nullable=True)
    username = Column(String, nullable=True, index=True)
    administration_plan_id = Column(Integer, index=True, nullable=True)
    research_contact_id = Column(Integer, index=True, nullable=True)
    source = Column(String(24), nullable=False, default="in-app", server_default="in-app")
    capture_method = Column(String(32), nullable=False, default="legacy_unknown", server_default="legacy_unknown")
    source_system = Column(String(64), nullable=True)
    source_record_id = Column(String, nullable=True)
    locale = Column(String(8), nullable=True)
    submitted_at = Column(UTCDateTime, server_default=func.now())


class ValidationResponse(Base):
    """Dataset grezzo per validazione psicometrica.

    Conserva risposte item-per-item e metadati di raccolta. I profili sintetici
    restano in `questionnaire_results` per la UI ordinaria dello studente.
    """

    __tablename__ = "validation_responses"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    instrument_code = Column(String, index=True, nullable=False)
    locale = Column(String, index=True, nullable=False)
    version_label = Column(String, index=True, nullable=False, default="draft")
    answers = Column(JSON, nullable=False)
    factor_scores = Column(JSON, nullable=True)
    response_metadata = Column(JSON, nullable=True)
    username = Column(String, nullable=True, index=True)
    administration_plan_id = Column(Integer, index=True, nullable=True)
    research_contact_id = Column(Integer, index=True, nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    submitted_at = Column(UTCDateTime, server_default=func.now())


class AnonymousResearchCode(Base):
    """Codice anonimo stabile usato per incrociare risultati senza esporre username."""

    __tablename__ = "anonymous_research_codes"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False, unique=True, index=True)
    code = Column(String, nullable=False, unique=True, index=True)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class ResearchContact(Base):
    """Referente di ricerca autorizzato a somministrare questionari sperimentali."""

    __tablename__ = "research_contacts"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, nullable=False, unique=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    institution = Column(String, nullable=True)
    role = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    # 'manual' (creato da admin) o 'admin-sync' (sincronizzato dalla access matrix ai4auth)
    source = Column(String, nullable=False, default="manual")
    # username ai4auth per i contatti sincronizzati (chiave di idempotenza)
    ext_username = Column(String, nullable=True, index=True)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class AdministrationPlan(Base):
    """Piano operativo per una somministrazione con codice, luogo e ricercatori."""

    __tablename__ = "administration_plans"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, nullable=False, unique=True, index=True)
    title = Column(String, nullable=False)
    instrument_code = Column(String, index=True, nullable=False)
    # Classe/gruppo a cui e' rivolta la somministrazione (student_groups.id)
    group_id = Column(Integer, index=True, nullable=True)
    locale = Column(String, index=True, nullable=False, default="en")
    # Fascia dei partecipanti al piano: primaria | secondaria | universita | adulti.
    school_level = Column(String, nullable=True)
    scheduled_at = Column(UTCDateTime, nullable=True)
    location = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="planned", index=True)
    # Canonical institute reference: the institute owns the external credentials.
    institution_id = Column(Integer, ForeignKey("institutions.id", name="fk_administration_plan_institution"),
                            index=True, nullable=True)
    # linked | unlinked (explicit no-institute mode) | needs_reconciliation (legacy rows).
    institution_link_state = Column(String(32), nullable=False, default="unlinked", server_default="unlinked")
    reconciliation_reason = Column(String(64), nullable=True)
    revision = Column(Integer, nullable=False, default=1, server_default="1")
    delivery_mode = Column(String(32), nullable=False, default="in_app", server_default="in_app")
    # Legacy duplicates read only by migration/reconciliation; no writer sets them.
    institution_code = Column(String(50), nullable=True, index=True)
    institution_password = Column(String(100), nullable=True)
    created_by_username = Column(String, nullable=True, index=True)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class AdministrationPlanResearcher(Base):
    """Ricercatore collegato a un piano: contatto registrato o nome libero."""

    __tablename__ = "administration_plan_researchers"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, index=True, nullable=False)
    research_contact_id = Column(Integer, index=True, nullable=True)
    external_name = Column(String, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class AssistantQuestion(Base):
    """Domanda suggerita dell'assistente docenti, per topic e lingua.

    Alimenta il pulsante "Prepara domanda": ogni topic ha piu' varianti, ruotate
    nella UI. Modificabile da admin; le lingue prive di righe ricadono sulle
    varianti i18n del frontend.
    """

    __tablename__ = "assistant_questions"

    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String, nullable=False, index=True)
    language = Column(String, nullable=False, default="it", index=True)
    text = Column(Text, nullable=False)
    sort_order = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class TrainingExample(Base):
    """Esempio candidato per dataset SFT, revisionato da admin prima dell'export."""

    __tablename__ = "training_examples"

    id = Column(Integer, primary_key=True, index=True)
    instrument_code = Column(String, index=True, nullable=False, default="QSA")
    locale = Column(String, index=True, nullable=False, default="it")
    phase = Column(String, index=True, nullable=False)
    step_label = Column(String, nullable=True)
    scores = Column(JSON, nullable=True)
    scores_context = Column(Text, nullable=False)
    student_message = Column(Text, nullable=False)
    assistant_answer = Column(Text, nullable=False)
    status = Column(String, index=True, nullable=False, default="pending")
    review_notes = Column(Text, nullable=True)
    auto_score = Column(JSON, nullable=True)
    source = Column(String, nullable=False, default="synthetic-template-v1")
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


# --- Catalogo strumenti editabile da admin (item + regole di scala, DB-driven) ---
# Vedi docs/validazione/progetto-validazione-qsa-qsar-sv-en.md §9.

class Instrument(Base):
    """Metadati e scala di risposta di uno strumento (QSA, QSAr, ZTPI, QPCS, QPCC, QAP)."""

    __tablename__ = "instruments"

    code = Column(String, primary_key=True, index=True)
    name_it = Column(String, nullable=True)
    name_en = Column(String, nullable=True)
    name_es = Column(String, nullable=True)
    name_sv = Column(String, nullable=True)
    name_i18n = Column(JSON, nullable=True)   # {lingua: nome}; le colonne name_* restano in ripiego
    # Scala di RISPOSTA agli item (es. 1-4 frequenza, 1-5 Likert)
    response_scale_min = Column(Integer, nullable=False, default=1)
    response_scale_max = Column(Integer, nullable=False, default=4)
    # Etichette della scala per locale: {"en": [...], "sv": [...]}
    response_labels = Column(JSON, nullable=True)
    # Scala del PROFILO restituito: "stanine" | "raw"
    report_scale_type = Column(String, nullable=False, default="stanine")
    # "experimental" finché non esistono norm_thresholds validate
    status = Column(String, nullable=False, default="experimental")
    # Dynamic Instrument Registry & visibilità studenti/bozze
    is_active = Column(Boolean, nullable=False, default=False)
    tool_category = Column(String, nullable=False, default="guided")
    description_i18n = Column(JSON, nullable=True)
    target_audience = Column(String, nullable=False, default="student")
    icon = Column(String, nullable=False, default="compass")
    color_theme = Column(String, nullable=False, default="blue")
    interview_mode = Column(String, nullable=False, default="interactive")


class Factor(Base):
    """Fattore/scala di uno strumento. Direzione interpretativa != reverse-scoring."""

    __tablename__ = "factors"

    id = Column(Integer, primary_key=True, index=True)
    instrument_code = Column(String, index=True, nullable=False)
    code = Column(String, nullable=False)  # es. C1, A1, T1, AD1...
    sort_order = Column(Integer, nullable=False, default=0)
    dimension = Column(String, nullable=True)  # raggruppamento (cognitive/affective/pn...)
    # Come si LEGGE il punteggio: resource | difficulty | neutral
    orientation = Column(String, nullable=False, default="resource")
    is_interpretation_inverted = Column(Boolean, nullable=False, default=False)
    label_it = Column(String, nullable=True)
    label_en = Column(String, nullable=True)
    label_es = Column(String, nullable=True)
    label_sv = Column(String, nullable=True)
    description_it = Column(Text, nullable=True)
    description_en = Column(Text, nullable=True)
    description_es = Column(Text, nullable=True)
    description_sv = Column(Text, nullable=True)
    label_i18n = Column(JSON, nullable=True)
    description_i18n = Column(JSON, nullable=True)


class QuestionnaireItem(Base):
    """Singolo item di uno strumento, multilingue, con regola di reverse-scoring."""

    __tablename__ = "questionnaire_items"

    id = Column(Integer, primary_key=True, index=True)
    instrument_code = Column(String, index=True, nullable=False)
    item_number = Column(Integer, nullable=False)  # numero d'ordine 1-based (chiave scala)
    sort_order = Column(Integer, nullable=False, default=0)
    factor_code = Column(String, nullable=True, index=True)
    reverse_scoring = Column(Boolean, nullable=False, default=False)
    text_it = Column(Text, nullable=True)
    text_en = Column(Text, nullable=True)
    text_es = Column(Text, nullable=True)
    text_sv = Column(Text, nullable=True)
    text_i18n = Column(JSON, nullable=True)
    active = Column(Boolean, nullable=False, default=True)


class NormThreshold(Base):
    """Tabella normativa raw->stanine per strumento/lingua/fattore (post-validazione).
    Finché vuota per uno strumento, lo scoring usa il fallback lineare sperimentale."""

    __tablename__ = "norm_thresholds"

    id = Column(Integer, primary_key=True, index=True)
    instrument_code = Column(String, index=True, nullable=False)
    locale = Column(String, nullable=False, default="en")
    factor_code = Column(String, nullable=False, index=True)
    raw_min = Column(Integer, nullable=False)
    raw_max = Column(Integer, nullable=False)
    stanine = Column(Integer, nullable=False)
    norm_set_label = Column(String, nullable=True)
    status = Column(String, nullable=False, default="provisional")


# --- pQBL da PDF (pure Question-Based Learning, Jemstedt & Bälter 2025) ---

class PqblDocument(Base):
    """PDF caricato dallo studente da cui è generato un question bank pQBL."""

    __tablename__ = "pqbl_documents"

    id = Column(String, primary_key=True)
    counselor_id = Column(Integer, nullable=True)
    username = Column(String, nullable=True, index=True)
    filename = Column(String, nullable=True)
    text_hash = Column(String, index=True, nullable=False)
    language = Column(String, nullable=False, default="it")
    size = Column(Integer, nullable=False, default=10)  # 10 | 20 | 30 domande richieste
    status = Column(String, nullable=False, default="processing")  # processing | ready | error
    error_detail = Column(Text, nullable=True)
    provider = Column(String, nullable=True)  # provider AI richiesto (None = active_provider)
    file_path = Column(String, nullable=True)  # path al PDF salvato (pulito dopo la generazione)
    chunks_total = Column(Integer, nullable=False, default=0)
    chunks_done = Column(Integer, nullable=False, default=0)
    created_at = Column(UTCDateTime, server_default=func.now())


class PqblQuestion(Base):
    """MCQ generata: 4 opzioni con feedback per opzione (mai esposte al client
    con il flag `correct`: la verifica è solo server-side)."""

    __tablename__ = "pqbl_questions"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(String, index=True, nullable=False)
    skill = Column(String, nullable=False)
    position = Column(Integer, nullable=False, default=0)
    question_text = Column(Text, nullable=False)
    options = Column(JSON, nullable=False)  # [{key, text, correct, feedback}]


class PqblSession(Base):
    """Sessione di apprendimento (learning) o test finale (final_test) su un documento."""

    __tablename__ = "pqbl_sessions"

    id = Column(String, primary_key=True)
    document_id = Column(String, index=True, nullable=False)
    username = Column(String, nullable=True, index=True)
    mode = Column(String, nullable=False, default="learning")  # learning | final_test
    started_at = Column(UTCDateTime, server_default=func.now())
    finished_at = Column(UTCDateTime, nullable=True)


class PqblAttempt(Base):
    """Singolo tentativo di risposta (R5: tentativi multipli ammessi in learning;
    first_try alimenta la metrica '% corrette al primo tentativo' R8)."""

    __tablename__ = "pqbl_attempts"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    question_id = Column(Integer, index=True, nullable=False)
    selected_key = Column(String, nullable=False)
    correct = Column(Boolean, nullable=False)
    first_try = Column(Boolean, nullable=False, default=False)
    created_at = Column(UTCDateTime, server_default=func.now())


class GoalCatalogEntry(Base):
    """Versioned proposals. Personal adoption keeps a snapshot of this version."""
    __tablename__ = "goal_catalog"
    id = Column(Integer, primary_key=True)
    slug = Column(String, unique=True, nullable=True)
    author_username = Column(String, nullable=False, index=True)
    group_id = Column(Integer, nullable=True, index=True)
    status = Column(String, nullable=False, default="draft", index=True)
    version = Column(Integer, nullable=False, default=1)
    data = Column(JSON, nullable=False, default=dict)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class GoalCatalogEdge(Base):
    """Catalog hierarchy (#906): same shape as GoalEdge; each entry keeps its own visibility."""

    __tablename__ = "goal_catalog_edges"
    __table_args__ = (
        UniqueConstraint("parent_id", "child_id", name="uq_goal_catalog_edge"),
        CheckConstraint("parent_id <> child_id", name="ck_goal_catalog_edge_not_self"),
    )
    id = Column(Integer, primary_key=True)
    parent_id = Column(Integer, ForeignKey("goal_catalog.id", ondelete="CASCADE"), nullable=False, index=True)
    child_id = Column(Integer, ForeignKey("goal_catalog.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class GoalCatalogTarget(Base):
    """Teacher-only note of whom a catalog entry was written for (#904).

    One row per class (username and practice_notebook_id null), per student of a
    class (group_id + username) or per test student (practice_notebook_id). Kept
    out of goal_catalog.data so /user/goal-catalog and assignment snapshots never
    carry it."""

    __tablename__ = "goal_catalog_targets"
    __table_args__ = (
        CheckConstraint("group_id IS NOT NULL OR practice_notebook_id IS NOT NULL", name="ck_goal_catalog_target_recipient"),
        Index("uq_goal_catalog_target_class", "catalog_id", "group_id", unique=True,
              postgresql_where=text("username IS NULL AND practice_notebook_id IS NULL"),
              sqlite_where=text("username IS NULL AND practice_notebook_id IS NULL")),
        Index("uq_goal_catalog_target_student", "catalog_id", "group_id", "username", unique=True,
              postgresql_where=text("username IS NOT NULL"), sqlite_where=text("username IS NOT NULL")),
        Index("uq_goal_catalog_target_practice", "catalog_id", "practice_notebook_id", unique=True,
              postgresql_where=text("practice_notebook_id IS NOT NULL"), sqlite_where=text("practice_notebook_id IS NOT NULL")),
    )
    id = Column(Integer, primary_key=True)
    catalog_id = Column(Integer, ForeignKey("goal_catalog.id", ondelete="CASCADE"), nullable=False, index=True)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), nullable=True, index=True)
    username = Column(String, nullable=True)
    practice_notebook_id = Column(Integer, ForeignKey("teacher_practice_notebooks.id", ondelete="CASCADE"), nullable=True, index=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class TeacherAssignment(Base):
    """An explicit delivery of a catalog snapshot, separate from personal goals."""
    __tablename__ = "teacher_assignments"
    __table_args__ = (UniqueConstraint("author_username", "request_id", name="uq_teacher_assignment_request"),)
    id = Column(Integer, primary_key=True)
    author_username = Column(String, nullable=False, index=True)
    author_name = Column(String, nullable=False)
    group_id = Column(Integer, nullable=False, index=True)
    group_name = Column(String, nullable=False)
    recipient_username = Column(String, nullable=True)
    source_kind = Column(String, nullable=False)
    source_id = Column(Integer, nullable=False)
    snapshot = Column(JSON, nullable=False)
    # Optional add-ons delivered with the goal: [{source_kind, source_id, title}].
    attachments = Column(JSON, nullable=True, default=list)
    # #174: personal tools the student opens inside the activity; older rows have none.
    tool_keys = Column(JSON, nullable=True)
    instructions = Column(Text, nullable=False, default="")
    request_id = Column(String, nullable=False)
    request_hash = Column(String, nullable=False)
    created_at = Column(UTCDateTime, server_default=func.now())
    revoked_at = Column(UTCDateTime, nullable=True)


class AssignmentLearningSettings(Base):
    """Additive settings; assignments predating this table remain proposals."""
    __tablename__ = "assignment_learning_settings"
    assignment_id = Column(Integer, ForeignKey("teacher_assignments.id", ondelete="CASCADE"), primary_key=True)
    intent = Column(String, nullable=False, default="proposal")
    due_date = Column(Date, nullable=True)
    response_prompt = Column(Text, nullable=False, default="")


class AssignmentWork(Base):
    """Private workspace references and the student's explicitly shared snapshot."""
    __tablename__ = "assignment_work"
    __table_args__ = (UniqueConstraint("assignment_id", "username", name="uq_assignment_work_student"),)
    id = Column(Integer, primary_key=True)
    assignment_id = Column(Integer, ForeignKey("teacher_assignments.id", ondelete="CASCADE"), nullable=False, index=True)
    username = Column(String, nullable=False, index=True)
    action_id = Column(String, nullable=True)
    event_id = Column(String, nullable=True)
    revision = Column(Integer, nullable=False, default=1)
    submission = Column(JSON, nullable=True)
    submitted_at = Column(UTCDateTime, nullable=True)
    feedback = Column(Text, nullable=False, default="")
    feedback_at = Column(UTCDateTime, nullable=True)


class AssignmentSubmissionHistory(Base):
    """Previous submitted snapshots, visible only to their owner."""
    __tablename__ = "assignment_submission_history"
    id = Column(Integer, primary_key=True)
    work_id = Column(Integer, ForeignKey("assignment_work.id", ondelete="CASCADE"), nullable=False, index=True)
    submission = Column(JSON, nullable=False)
    submitted_at = Column(UTCDateTime, nullable=True)
    feedback = Column(Text, nullable=False, default="")
    feedback_at = Column(UTCDateTime, nullable=True)
    archived_at = Column(UTCDateTime, nullable=False)


class AssignmentRecipient(Base):
    __tablename__ = "assignment_recipients"
    __table_args__ = (UniqueConstraint("assignment_id", "username", name="uq_assignment_recipient"),)
    id = Column(Integer, primary_key=True)
    assignment_id = Column(Integer, ForeignKey("teacher_assignments.id", ondelete="CASCADE"), nullable=False, index=True)
    username = Column(String, nullable=False, index=True)


class PersonalGoal(Base):
    __tablename__ = "personal_goals"
    __table_args__ = (UniqueConstraint("username", "request_id", name="uq_personal_goal_request"),)
    request_id = Column(String, nullable=True)
    id = Column(Integer, primary_key=True)
    username = Column(String, nullable=False, index=True)
    catalog_id = Column(Integer, nullable=True, index=True)
    catalog_snapshot = Column(JSON, nullable=False, default=dict)
    title = Column(String, nullable=False)
    motivation = Column(Text, nullable=False, default="")
    criteria = Column(Text, nullable=False, default="")
    reflection = Column(Text, nullable=False, default="")
    status = Column(String, nullable=False, default="active")
    priority = Column(Integer, nullable=False, default=2)
    review_date = Column(String, nullable=True)
    shared_group_id = Column(Integer, nullable=True, index=True)
    revision = Column(Integer, nullable=False, default=1)
    # Metodo: strategie certificate {kind:'certified', slug} o proprie {kind:'own', id}.
    method = Column(JSON, nullable=False, default=list)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class GoalResourceLink(Base):
    __tablename__ = "goal_resource_links"
    __table_args__ = (UniqueConstraint("goal_id", "kind", "target_id", name="uq_goal_resource"),)
    id = Column(Integer, primary_key=True)
    goal_id = Column(Integer, ForeignKey("personal_goals.id", ondelete="CASCADE"), nullable=False, index=True)
    kind = Column(String, nullable=False)
    target_id = Column(String, nullable=False)
    # origin (da dove nasce) | means (azione) | evidence (prova) | related
    role = Column(String, nullable=False, default='related', server_default='related')


class GoalEdge(Base):
    """Rete degli obiettivi: il figlio serve il genitore; un figlio può avere più genitori.

    L'eliminazione di un obiettivo rimuove i suoi archi (il ramo si spezza, i figli restano).
    """

    __tablename__ = "goal_edges"
    __table_args__ = (
        UniqueConstraint("parent_id", "child_id", name="uq_goal_edge"),
        CheckConstraint("parent_id <> child_id", name="ck_goal_edge_not_self"),
    )
    id = Column(Integer, primary_key=True)
    parent_id = Column(Integer, ForeignKey("personal_goals.id", ondelete="CASCADE"), nullable=False, index=True)
    child_id = Column(Integer, ForeignKey("personal_goals.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class PersonalStrategy(Base):
    """Strategia scritta dallo studente, riusabile nel metodo di più obiettivi. Mai certificata."""
    __tablename__ = "personal_strategies"
    id = Column(Integer, primary_key=True)
    username = Column(String, nullable=False, index=True)
    text = Column(String(300), nullable=False)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class GoalReview(Base):
    """Bilancio di chiusura di un obiettivo. Append-only: riaprire e richiudere ne aggiunge un altro."""
    __tablename__ = "goal_reviews"
    id = Column(Integer, primary_key=True)
    goal_id = Column(Integer, ForeignKey("personal_goals.id", ondelete="CASCADE"), nullable=False, index=True)
    commitment = Column(String, nullable=True)    # full|enough|partial|none
    outcome = Column(String, nullable=False)      # reached|partial|not_reached|abandoned
    satisfaction = Column(String, nullable=True)  # much|enough|little|none
    obstacles = Column(Text, nullable=False, default="")
    change = Column(Text, nullable=False, default="")
    learned = Column(Text, nullable=False, default="")
    next_step = Column(Text, nullable=False, default="")
    created_at = Column(UTCDateTime, server_default=func.now())


class ResultReading(Base):
    """«La mia lettura» di una compilazione: forza, aree da far crescere, cosa mi dice di me."""
    __tablename__ = "result_readings"
    __table_args__ = (UniqueConstraint("username", "session_id", name="uq_result_reading_session"),)
    id = Column(Integer, primary_key=True)
    username = Column(String, nullable=False, index=True)
    session_id = Column(String, nullable=False, index=True)
    questionnaire_type = Column(String, nullable=False)
    strengths = Column(JSON, nullable=False, default=list)
    growth_areas = Column(JSON, nullable=False, default=list)
    note = Column(Text, nullable=False, default="")
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class TeacherProfileRevision(Base):
    """Taccuino del docente: auto-descrizione del suo ruolo professionale.

    A differenza dello studente, non parla di se come persona che studia ma di
    se come docente: discipline, metodologie, esperienze, interessi di
    formazione. I salvataggi sono append-only, come `LearnerProfileRevision`,
    e il contesto entra solo nelle chat guidate del percorso docenza.
    """

    __tablename__ = "teacher_profile_revisions"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False, index=True)
    data = Column(JSON, nullable=False)
    source = Column(String, nullable=False, default="manual")  # manual|orientation
    created_at = Column(UTCDateTime, server_default=func.now())


class TeacherPracticeNotebook(Base):
    """Profilo studente di prova: uno studente immaginario del docente.

    Il docente lo sceglie dalle Opzioni di una chat guidata per allenarsi a
    condurla. Il proprietario gestisce il taccuino. Il profilo simulato è
    leggibile dai docenti delle classi associate e usa una tabella dedicata.
    """

    __tablename__ = "teacher_practice_notebooks"

    id = Column(Integer, primary_key=True, index=True)
    owner_username = Column(String, nullable=False, index=True)
    title = Column(String(120), nullable=False)
    data = Column(JSON, nullable=False, default=dict)
    # Classi dello studente simulato (del docente o condivise con lui): in
    # prova il loro contesto entra solo dove uno studente vero lo riceverebbe.
    group_ids = Column(JSON, nullable=False, default=list)
    archived_at = Column(UTCDateTime, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class TeacherPracticeResult(Base):
    """Profilo di questionario di uno studente simulato (repertorio di prove).

    Punteggi inseriti a mano, generati o arrivati da una chat in prova. Non
    sono `QuestionnaireResult`: non entrano nelle Compilazioni del docente,
    nei confronti tra i suoi profili ne' nei dati di ricerca. `session_id`
    lega il profilo alle chat in prova che lo usano.
    """

    __tablename__ = "teacher_practice_results"

    id = Column(Integer, primary_key=True, index=True)
    notebook_id = Column(Integer, nullable=False, index=True)
    owner_username = Column(String, nullable=False, index=True)
    questionnaire_type = Column(String, nullable=False, index=True)
    scores = Column(JSON, nullable=False, default=dict)
    session_id = Column(String, nullable=False, index=True)
    source = Column(String, nullable=False, default="manual")  # manual|generated|chat
    created_at = Column(UTCDateTime, server_default=func.now())

    @property
    def username(self) -> str:
        return self.owner_username

    @property
    def submitted_at(self):
        return self.created_at


class LearnerProfileRevision(Base):
    """Modello del discente auto-dichiarato con revisioni e bozza corrente.

    I salvataggi espliciti sono append-only. L'autosalvataggio usa al massimo
    una riga con source="autosave", aggiornata in-place e nascosta dallo
    storico. Cancellare il profilo elimina sia revisioni sia bozza.
    """

    __tablename__ = "learner_profile_revisions"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False, index=True)
    data = Column(JSON, nullable=False)
    source = Column(String, nullable=False, default="manual")  # autosave|intake|session_start|session_end|orientation|manual
    session_id = Column(String, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class LearnerProfileReflection(Base):
    """Nota dello studente sui cambiamenti osservati nel proprio profilo."""

    __tablename__ = "learner_profile_reflections"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False, index=True)
    note = Column(EncryptedText("learner_profile_reflections", "note"), nullable=False)
    current_revision_id = Column(Integer, nullable=True, index=True)
    previous_revision_id = Column(Integer, nullable=True, index=True)
    session_id = Column(String, nullable=True, index=True)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class OrientationSession(Base):
    """Conversazione della Bussola, separata da profili e questionari.

    La prima sessione conclusa sblocca gli altri strumenti per i nuovi studenti;
    le sessioni successive restano riapribili senza alterare le compilazioni.
    """

    __tablename__ = "orientation_sessions"

    session_id = Column(String, primary_key=True)
    username = Column(String, nullable=False, index=True)
    language = Column(String, nullable=False, default="it")
    counselor_id = Column(Integer, nullable=True, index=True)
    status = Column(String, nullable=False, default="in_progress", index=True)
    messages = Column(JSON, nullable=False, default=list)
    recommendations = Column(JSON, nullable=False, default=list)
    notebook_draft = Column(JSON, nullable=False, default=dict)
    notebook_reviewed = Column(Boolean, nullable=False, default=False)
    notebook_revision_id = Column(Integer, nullable=True, index=True)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())
    completed_at = Column(UTCDateTime, nullable=True)


class StudentBooklet(Base):
    """Libretto dello studente compilabile, legato a uno strumento.

    Piu' schede per (username, questionnaire_type): nessun vincolo di unicita'.
    Il titolo della scheda vive in `data["title"]`.
    """

    __tablename__ = "student_booklets"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False, index=True)
    session_id = Column(String, nullable=True, index=True)
    questionnaire_type = Column(String, nullable=False, index=True)
    data = Column(JSON, nullable=False, default=dict)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class PortfolioItem(Base):
    """Lavoro/elaborato dello studente nel suo portfolio personale.

    Ogni voce ha metadati (titolo, descrizione, categoria, data) ed eventuali
    immagini allegate. Le immagini sono salvate su disco (PORTFOLIO_STORAGE_DIR);
    `images` tiene solo i metadati: lista di {id, filename, content_type, path}.
    """

    __tablename__ = "portfolio_items"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String, nullable=True, index=True)
    item_date = Column(String, nullable=True)   # data del lavoro (YYYY-MM-DD), testo libero
    link = Column(String, nullable=True)         # URL opzionale al lavoro
    images = Column(JSON, nullable=False, default=list)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class FrozenSession(Base):
    """Sessione guidata congelata dallo studente.

    Una riga per (username, session_id): ricongelare aggiorna lo snapshot.
    `data` contiene lo stato visibile della chat (messaggi, step, punteggi,
    counselor, lingua) per riprendere il percorso da qualsiasi dispositivo.
    """

    __tablename__ = "frozen_sessions"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False, index=True)
    session_id = Column(String, nullable=False, index=True)
    questionnaire_type = Column(String, nullable=False, index=True)
    data = Column(JSON, nullable=False, default=dict)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class MemorySessionOwner(Base):
    """Owner of a guided session started through `/memory/event` (#89 review B4-R).

    Session memory lives in files without a username: the first successful
    event binds the session id to its caller, so another user cannot write it.
    """

    __tablename__ = "memory_session_owners"

    session_id = Column(String, primary_key=True)
    username = Column(String, nullable=False, index=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class RecommendationHistory(Base):
    """Log persistente delle raccomandazioni mostrate in sidebar.

    Una riga per (session_id, slug): lo studente accede a titoli/letture e
    strategie indipendentemente dal flusso chat, cosi' lo skills engine puo'
    escludere quelle gia' offerte e il modello smette di ripeterle.
    `payload` conserva il contesto che serve al render (titolo, autori, anno,
    ruolo per le strategie, ecc.).
    """

    __tablename__ = "recommendation_history"
    __table_args__ = (
        UniqueConstraint(
            "username", "session_id", "recommendation_type", "slug",
            name="uq_recommendation_history_owner_session_type_slug",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False, index=True)
    session_id = Column(String, nullable=False, index=True)
    recommendation_type = Column(String, nullable=False, index=True)  # "strategy" | "reading"
    slug = Column(String, nullable=False, index=True)
    turn_index = Column(Integer, nullable=True)
    payload = Column(JSON, nullable=False, default=dict)
    created_at = Column(UTCDateTime, server_default=func.now())


class OrientationToolBrief(Base):
    """Testo lungo con cui la Bussola spiega uno strumento.

    Il catalogo dava al modello una subordinata di sessanta caratteri per
    strumento, e il testo canonico piu' ricco si sbloccava solo su una domanda
    esplicita: le raccomandazioni uscivano sbrigative. Qui sta la spiegazione
    profonda, una per id del catalogo (i sei questionari, SAVICKAS, IDEA, pQBL).

    E' materiale di istruzione per il modello, quindi in **inglese**: gli LLM
    reggono il cambio di lingua e una sola stesura evita sei traduzioni da tenere
    allineate. Il seed crea solo le righe mancanti e non sovrascrive mai un testo
    modificato dall'admin.
    """

    __tablename__ = "orientation_tool_briefs"

    tool_id = Column(String, primary_key=True, index=True)
    brief = Column(Text, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class ModelPreset(Base):
    """Preset riusabile = bundle provider + modello + parametri.

    Usato dal benchmark (cosa confrontare) e dai counselor (quale modello
    risponde). Il provider deve essere uno del registry di AIService; il
    preset e' selezionabile solo se quel provider ha una chiave configurata.
    """

    __tablename__ = "model_presets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    provider = Column(String, nullable=False)  # openai|anthropic|...|deepseek|groq...
    model = Column(String, nullable=False)
    temperature = Column(Float, nullable=True)
    max_tokens = Column(Integer, nullable=True)
    disable_thinking = Column(Boolean, nullable=False, default=False)
    # Override del budget di ragionamento (token) per i modelli reasoning.
    # None = usa il default della famiglia del modello (reasoning_profiles).
    reasoning_budget = Column(Integer, nullable=True)
    # Effort provider-neutral scelto dal docente (minimal/low/medium/high/
    # xhigh/max). None = default del modello/catalogo.
    reasoning_effort = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class BenchmarkRun(Base):
    """Esecuzione di un benchmark QSA in-app su uno o piu' preset.

    Il riepilogo aggregato (per-preset: qualita', tok/s, costo, score...) sta in
    `summary`; il dettaglio per-step e' nei `logs` (action benchmark_inapp).
    """

    __tablename__ = "benchmark_runs"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String, unique=True, index=True, nullable=False)
    status = Column(String, nullable=False, default="queued")  # queued|running|done|error
    language = Column(String, nullable=False, default="it")
    created_by = Column(String, nullable=True)
    presets = Column(JSON, nullable=True)   # [{provider, model, name}]
    summary = Column(JSON, nullable=True)   # [{provider, model, quality, tok_s, ...}]
    error = Column(Text, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now())
    finished_at = Column(UTCDateTime, nullable=True)


class Counselor(Base):
    """Persona di counseling configurabile dall'admin e scelta dall'utente.

    Ha un nome, una descrizione e una `persona` (la "storia"/carattere che viene
    anteposta al system prompt), un modello (via preset_id) e l'elenco dei
    questionari che gestisce. I campi user-facing (name, description, avatar)
    sono pubblici; preset/persona restano interni.
    """

    __tablename__ = "counselors"

    id = Column(Integer, primary_key=True, index=True)
    # null: institution counselor; otherwise private to this authenticated account.
    owner_username = Column(String, nullable=True, index=True)
    slug = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)        # breve, mostrata all'utente (sorgente: italiano)
    description_i18n = Column(JSON, nullable=True)   # traduzioni {lang: testo}, generate via Ollama
    tagline_i18n = Column(JSON, nullable=True)       # frase distintiva multilingua {lang: testo}
    approach_categories = Column(JSON, nullable=False, default=list)  # categorie approccio ["filosofo", "maieutico", ...]
    avatar_url = Column(String, nullable=True)       # url/percorso dell'illustrazione o avatar
    voice_mapping = Column(JSON, nullable=True)      # mapping {lang: voice_name}
    persona = Column(Text, nullable=True)            # prefisso al system prompt
    avatar = Column(String, nullable=True)           # nome icona o url (legacy)
    preset_id = Column(Integer, nullable=True)       # -> model_presets.id (modello)
    questionnaire_types = Column(JSON, nullable=True)  # ["QSA","ZTPI",...]
    language = Column(JSON, nullable=False, default=lambda: ["*"])
    sort_order = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    show_in_assistant = Column(Boolean, nullable=False, default=False)
    assistant_audience = Column(String, nullable=True)  # null=entrambi, "studente", "docente"
    created_at = Column(UTCDateTime, server_default=func.now())


class CertifiedStrategy(Base):
    """Catalogo di strategie di apprendimento certificate, curato dall'admin.

    Distinto dalla knowledge base file-based (`strategy_memory`): qui ogni voce e'
    strutturata (nome, fattori collegati, quando raccomandarla) ed editabile via UI.
    Solo le voci con `status == "certified"` e `is_active` entrano nel contesto della
    chat, quando i `factor_codes` collegati risultano salienti nel profilo dello
    studente (gating `match_mode`). I testi sono multilingua (sorgente IT) con le
    altre lingue generabili via Ollama e poi revisionabili dall'admin.
    """

    __tablename__ = "certified_strategies"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String, unique=True, index=True, nullable=False)  # id stabile per il contesto chat
    name_it = Column(String, nullable=True)
    name_en = Column(String, nullable=True)
    name_es = Column(String, nullable=True)
    name_sv = Column(String, nullable=True)
    # In quali casi e' raccomandata
    recommended_when_it = Column(Text, nullable=True)
    recommended_when_en = Column(Text, nullable=True)
    recommended_when_es = Column(Text, nullable=True)
    recommended_when_sv = Column(Text, nullable=True)
    # La strategia: cosa fare
    description_it = Column(Text, nullable=True)
    description_en = Column(Text, nullable=True)
    description_es = Column(Text, nullable=True)
    description_sv = Column(Text, nullable=True)
    name_i18n = Column(JSON, nullable=True)
    recommended_when_i18n = Column(JSON, nullable=True)
    description_i18n = Column(JSON, nullable=True)
    factor_codes = Column(JSON, nullable=True)        # ["C6","A2",...]
    # any = saliente almeno un fattore; all = combinazione (tutti salienti insieme)
    match_mode = Column(String, nullable=False, default="any")
    questionnaire_types = Column(JSON, nullable=True)  # ["QSA",...] scope chat, derivato dai fattori
    keywords = Column(String, nullable=True)           # ranking semantico/keyword
    status = Column(String, nullable=False, default="draft")  # draft | certified
    certified_by = Column(String, nullable=True)       # provenienza certificazione
    source_reference = Column(Text, nullable=True)
    sort_order = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(UTCDateTime, server_default=func.now())



class CertifiedReading(Base):
    """Catalogo di letture, film e altri materiali certificati dall'admin.

    Parallelo a `CertifiedStrategy` ma con una chiave d'aggancio diversa: una
    strategia si lega a un codice fattore, una lettura si lega a un TEMA
    (`reading_themes.READING_THEMES`). I codici fattore restano possibili ma
    facoltativi, perche' un romanzo o un film non mappano su un costrutto.

    I testi sono in un unico campo JSON per lingua (sei lingue), non una colonna
    per lingua: il catalogo delle strategie ha colonne solo per it/en/es/sv e su
    francese e tedesco ricade sull'italiano.
    """

    __tablename__ = "certified_readings"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String, unique=True, index=True, nullable=False)
    # essay | fiction | film | documentary | series | article | podcast | video
    kind = Column(String, nullable=False, default="essay")
    title = Column(String, nullable=False)            # titolo con cui e' conosciuta in italiano
    original_title = Column(String, nullable=True)    # titolo originale, se diverso
    creators = Column(JSON, nullable=True)            # ["Autrice", "Regista", ...]
    year = Column(Integer, nullable=True)
    publisher = Column(String, nullable=True)         # editore, produzione, rivista
    identifiers = Column(JSON, nullable=True)         # {"isbn": ..., "doi": ..., "openalex": ...}

    themes = Column(JSON, nullable=True)              # ["ansia-e-prestazione", ...] chiave d'aggancio
    factor_codes = Column(JSON, nullable=True)        # opzionale: ["A1", "S1"]
    questionnaire_types = Column(JSON, nullable=True) # opzionale: limita a certi strumenti
    audience = Column(JSON, nullable=True)            # ["secondaria", "universita", "adulti"]
    available_languages = Column(JSON, nullable=True) # lingue in cui l'opera esiste

    # {lang: testo} per it/en/es/fr/de/sv
    summary_i18n = Column(JSON, nullable=True)        # cosa aiuta a capire, una frase
    why_i18n = Column(JSON, nullable=True)            # perche' e' pertinente a quel tema
    synopsis_i18n = Column(JSON, nullable=True)       # di cosa parla l'opera, non a cosa serve
    # provenienza della sinossi: {"source", "url", "retrieved_at", "license", "approved_by"}
    synopsis_source = Column(JSON, nullable=True)

    is_sensitive = Column(Boolean, nullable=False, default=False)
    content_warning = Column(Text, nullable=True)     # obbligatorio quando is_sensitive
    where_to_find = Column(Text, nullable=True)       # biblioteca, editore; mai copie pirata

    source_reference = Column(Text, nullable=True)    # da dove viene la raccomandazione
    certified_by = Column(String, nullable=True)
    # esito della verifica bibliografica: {"source": "openalex", "checked_at": ..., "match": true}
    verification = Column(JSON, nullable=True)
    status = Column(String, nullable=False, default="draft")   # draft | certified
    is_active = Column(Boolean, nullable=False, default=True)
    sort_order = Column(Integer, nullable=False, default=0)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class WebLookupCache(Base):
    """Memoria delle consultazioni esterne.

    La stessa domanda non ricompra la stessa pagina: senza cache una sinossi
    richiesta due volte sono due chiamate di rete dentro un turno di chat.
    """

    __tablename__ = "web_lookup_cache"

    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String, unique=True, index=True, nullable=False)
    query = Column(Text, nullable=False)
    language = Column(String, nullable=False, default="it")
    sources = Column(JSON, nullable=True)     # fonti interrogate, in ordine
    payload = Column(JSON, nullable=True)     # lista di LookupResult serializzati
    fetched_at = Column(UTCDateTime, server_default=func.now())


class GroupShare(Base):
    """Condivisione di una classe con altri docenti/admin.

    Permette a un docente di condividere la visibilita' della classe con
    altri docenti, che potranno vedere la classe, i suoi studenti e
    agganciarla ai propri piani di somministrazione.

    ``role``: ``co_teacher`` (full write, as before) or ``tutor`` (read-only;
    the share counts only on GET/HEAD, see ``request_context``).
    """

    __tablename__ = "group_shares"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, index=True, nullable=False)
    shared_with_username = Column(String, index=True, nullable=False)
    granted_by_username = Column(String, nullable=False)
    role = Column(String(16), nullable=False, default="co_teacher", server_default="co_teacher")
    created_at = Column(UTCDateTime, server_default=func.now())


class GroupAccessRequest(Base):
    """A teacher asks the class owner (or an admin) to join the class (#1086).

    ``status``: ``pending`` | ``approved`` | ``rejected``. Approval creates a
    ``GroupShare`` with ``role`` (co_teacher by default), reusing the same
    co-teacher share contract as email invitations (#1072). One row per
    requester/class: asking again after a rejection reopens the same row.
    """

    __tablename__ = "group_access_requests"
    __table_args__ = (
        UniqueConstraint("group_id", "requester_username", name="uq_group_access_request_user"),
    )

    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), index=True, nullable=False)
    requester_username = Column(String, index=True, nullable=False)
    status = Column(String(16), nullable=False, default="pending", server_default="pending")
    role = Column(String(16), nullable=False, default="co_teacher", server_default="co_teacher")
    requested_at = Column(UTCDateTime, server_default=func.now())
    decided_at = Column(UTCDateTime, nullable=True)
    decided_by = Column(String, nullable=True)


class ClassCouncilLink(Base):
    """Read-only link for the class council (#422): a signed-in user opens it with its password.

    Only the bcrypt hash of the password is stored; the teacher sees it once.
    """

    __tablename__ = "class_council_links"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, index=True, nullable=False)
    token = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_by = Column(String, nullable=False)
    created_at = Column(UTCDateTime, server_default=func.now())
    expires_at = Column(UTCDateTime, nullable=False)
    revoked_at = Column(UTCDateTime, nullable=True)
    failed_attempts = Column(Integer, nullable=False, default=0)
    last_failed_at = Column(UTCDateTime, nullable=True)
    last_viewed_at = Column(UTCDateTime, nullable=True)


class ClassCouncilShare(Base):
    """One conversation (or selected messages of it) the teacher shares with the class council (#1027).

    Message indexes are `None` for a whole chat and a list of positions in the
    student's conversation for extracts. Independent expiry and revocation from
    the council link; nothing is shared by default.
    """

    __tablename__ = "class_council_shares"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), index=True, nullable=False)
    student_username = Column(String, index=True, nullable=False)
    teacher_username = Column(String, nullable=False)
    result_id = Column(Integer, ForeignKey("questionnaire_results.id", ondelete="CASCADE"), index=True, nullable=False)
    session_id = Column(String, index=True, nullable=False)
    message_indexes = Column(JSON, nullable=True)  # None = whole chat; list = selected student messages
    expires_at = Column(UTCDateTime, nullable=False)
    revoked_at = Column(UTCDateTime, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class EvaluationAnswer(Base):
    """One evaluator's judgement on one case of a research evaluation task (#1140).

    Tasks and cases live in `RESEARCH_DOCS_DIR/esperimenti/*/valutazione.json`,
    not in the database: `task_id` and `case_id` are the ids written there.
    `payload` holds the action keys of the task (e.g. `drop`, `best`), the
    optional `note` and `done`. Each evaluator reads only their own rows; the
    export replaces usernames with an HMAC.
    """

    __tablename__ = "evaluation_answers"
    __table_args__ = (
        UniqueConstraint("task_id", "case_id", "username", name="uq_evaluation_answer_task_case_user"),
    )

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(String(100), index=True, nullable=False)
    case_id = Column(String(100), nullable=False)
    username = Column(String(255), index=True, nullable=False)
    payload = Column(JSON, nullable=False)
    created_at = Column(UTCDateTime, server_default=func.now(), nullable=False)
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now(), nullable=False)


class TelegramAccountLink(Base):
    """Mapping verificato telegram_user_id -> username CounselorBot."""

    __tablename__ = "telegram_account_links"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False, index=True)
    telegram_user_id = Column(BigInteger, nullable=False, unique=True, index=True)
    telegram_chat_id = Column(BigInteger, nullable=False)
    telegram_username = Column(String, nullable=True)
    # Gruppo di somministrazione (deep link g_<codice piano|codice contatto>)
    administration_plan_id = Column(Integer, index=True, nullable=True)
    research_contact_id = Column(Integer, index=True, nullable=True)
    linked_at = Column(UTCDateTime, server_default=func.now())
    revoked_at = Column(UTCDateTime, nullable=True)


class TelegramLinkCode(Base):
    """Codice temporaneo monouso generato dalla web app per /link (salvato hashato)."""

    __tablename__ = "telegram_link_codes"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False, index=True)
    code_hash = Column(String, nullable=False, index=True)
    expires_at = Column(UTCDateTime, nullable=False)
    used_at = Column(UTCDateTime, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class TelegramConversationState(Base):
    """Stato corrente della conversazione Telegram di un utente (una riga per utente)."""

    __tablename__ = "telegram_conversation_states"

    id = Column(Integer, primary_key=True, index=True)
    telegram_user_id = Column(BigInteger, nullable=False, unique=True, index=True)
    telegram_chat_id = Column(BigInteger, nullable=False)
    username = Column(String, nullable=False, index=True)
    state = Column(String, nullable=False, default="idle")  # idle|choose_instrument|enter_scores|confirm_scores|in_step|pqbl
    questionnaire_type = Column(String, nullable=True)
    session_id = Column(String, nullable=True)
    conversation_id = Column(String, nullable=True)
    scores = Column(JSON, nullable=True)
    step_id = Column(String, nullable=True)
    language = Column(String, nullable=False, default="it")
    counselor_id = Column(Integer, nullable=True)
    # Sessione pQBL in corso: {session_id, document_id, queue[], index, questions{}}.
    pqbl_state = Column(JSON, nullable=True)
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class TeacherNote(Base):
    """Nota o messaggio del docente sul profilo di uno studente del suo piano.

    kind='note': annotazione (visibile allo studente solo se visible_to_student).
    kind='message': messaggio allo studente (sempre visibile nel profilo web,
    recapitato anche via bot Telegram se collegato); la riga e' anche il log
    dell'invio.
    """

    __tablename__ = "teacher_notes"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, index=True, nullable=True)   # legacy: note create sui piani
    group_id = Column(Integer, index=True, nullable=True)  # classe di riferimento
    username = Column(String, index=True, nullable=False)  # studente
    author_username = Column(String, index=True, nullable=False)
    kind = Column(String, nullable=False, default="note")  # note | message
    text = Column(EncryptedText("teacher_notes", "text"), nullable=False)
    visible_to_student = Column(Boolean, nullable=False, default=False)
    telegram_delivered = Column(Boolean, nullable=True)  # solo kind=message
    created_at = Column(UTCDateTime, server_default=func.now())


class StudentGroup(Base):
    """Classe/gruppo di studenti, entita' autonoma del docente.

    Indipendente dalle somministrazioni: la classe esiste prima e a prescindere
    dai questionari; un piano di somministrazione puo' agganciarla (group_id).
    """

    __tablename__ = "student_groups"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, nullable=False, unique=True, index=True)  # GR-XXXXXX, per inviti
    name = Column(String, nullable=False)
    school = Column(String, nullable=True)  # nome scuola/istituto (testo libero)
    # Fascia della classe: primaria | secondaria | universita | adulti. Serve a filtrare le
    # letture certificate quando lo studente non ha compilato il taccuino.
    school_level = Column(String, nullable=True)
    # Institute membership and class permissions are independent.
    institution_id = Column(Integer, ForeignKey("institutions.id"), index=True, nullable=True)
    owner_username = Column(String, index=True, nullable=False)  # docente/ricercatore
    # Contesto classe: descrizione e metodologie scritte dal docente. Con
    # context_visible_to_students il docente condivide il blocco con gli
    # studenti iscritti, che lo ricevono accanto al proprio taccuino.
    description = Column(Text, nullable=True)
    methodologies = Column(Text, nullable=True)
    context_visible_to_students = Column(Boolean, nullable=False, default=False)
    image_url = Column(String, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class ClassSettings(Base):
    """Lazy class deny-lists; missing rows keep every tool enabled."""

    __tablename__ = "class_settings"

    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), primary_key=True)
    disabled_tool_keys = Column(JSON, nullable=False, default=list)
    disabled_counselor_ids = Column(JSON, nullable=False, default=list)
    default_counselor_id = Column(Integer, nullable=True)
    forum_students_can_open = Column(Boolean, nullable=False, default=False)
    forum_premoderation = Column(Boolean, nullable=False, default=False)
    # #217: students of the class may use their own APIs and ChatGPT.
    students_personal_ai = Column(Boolean, nullable=False, default=True, server_default=text("true"))
    # Docente: formato e lunghezza predefiniti delle risposte in classe (override delle scelte studente).
    response_format = Column(String, nullable=True)
    response_length = Column(String, nullable=True)
    response_reasoning = Column(String, nullable=True)
    allow_student_response_format = Column(Boolean, nullable=False, default=True, server_default=text("true"))
    allow_student_response_length = Column(Boolean, nullable=False, default=True, server_default=text("true"))
    allow_student_response_reasoning = Column(Boolean, nullable=False, default=True, server_default=text("true"))
    # Admin locks (#109): {key: {"enabled"|"value": bool, "locked_by", "locked_at"}}.
    locked_tool_keys = Column(JSON, nullable=False, default=dict)
    locked_counselor_ids = Column(JSON, nullable=False, default=dict)
    locked_forum_options = Column(JSON, nullable=False, default=dict)
    revision = Column(Integer, nullable=False, default=1)
    updated_by = Column(String, nullable=False)
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class ClassSettingsAuditLog(Base):
    """Append-only history of class settings changes and admin locks (#109).

    No route updates or deletes rows; they disappear only with the class.
    """

    __tablename__ = "class_settings_audit_log"

    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), index=True, nullable=False)
    actor_username = Column(String, index=True, nullable=False)
    actor_display_name = Column(String, nullable=True)
    actor_role = Column(String, nullable=False)        # admin | teacher
    action = Column(String, nullable=False)            # setting_change | lock | unlock
    target_kind = Column(String, nullable=False)       # tool | counselor | forum_option | settings_bulk
    target_id = Column(String, nullable=False)
    old_value = Column(JSON, nullable=True)
    new_value = Column(JSON, nullable=True)
    reason = Column(Text, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now(), index=True)


class GroupMembership(Base):
    """Appartenenza di uno studente a una classe (link invito o codice classe)."""

    __tablename__ = "group_memberships"
    __table_args__ = (UniqueConstraint("group_id", "username", name="uq_group_membership_user"),)

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, index=True, nullable=False)
    username = Column(String, index=True, nullable=False)
    joined_via = Column(String, nullable=False, default="web")  # web | telegram | teacher | pairing
    created_at = Column(UTCDateTime, server_default=func.now())


class GroupInvitation(Base):
    """Teacher invitation of one email to a class (#836).

    Pending until a signed-in user with that email (identity email) opens the
    class link; then a GroupMembership(joined_via="teacher") is created.

    ``kind``: ``student`` (#836, default) or ``teacher`` (co-teacher invite:
    acceptance creates a GroupShare with ``role``). Cancel deletes the row.
    No password is ever stored here.
    """

    __tablename__ = "group_invitations"
    __table_args__ = (UniqueConstraint("group_id", "email", name="uq_group_invitation_email"),)

    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), index=True, nullable=False)
    email = Column(String, index=True, nullable=False)  # lower-case
    invited_by = Column(String, nullable=False)
    kind = Column(String(16), nullable=False, default="student", server_default="student")
    role = Column(String(16), nullable=False, default="co_teacher", server_default="co_teacher")
    created_at = Column(UTCDateTime, server_default=func.now())
    sent_at = Column(UTCDateTime, nullable=True)  # last time the teacher (re)sent the link
    accepted_at = Column(UTCDateTime, nullable=True)
    accepted_username = Column(String, nullable=True)


class ClassPairingCode(Base):
    """Class pairing key of the desktop teacher app (ADR-0002 §4.1); only the key's SHA-256."""

    __tablename__ = "class_pairing_codes"
    __table_args__ = (
        CheckConstraint("uses >= 0", name="ck_class_pairing_code_uses"),
        CheckConstraint("max_uses IS NULL OR max_uses > 0", name="ck_class_pairing_code_max_uses"),
    )
    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), nullable=False, index=True)
    key_hash = Column(String(64), nullable=False, unique=True)
    created_at = Column(UTCDateTime, nullable=False)
    expires_at = Column(UTCDateTime, nullable=False)
    revoked_at = Column(UTCDateTime, nullable=True)
    uses = Column(Integer, nullable=False, default=0)
    max_uses = Column(Integer, nullable=True)
    requires_approval = Column(Boolean, nullable=False, default=False)


class LocalStudent(Base):
    """Paired student of the local provider (ADR-0002 §3.4, §4.2): pseudonym, class, personal code hash.

    `pending` identities exist but stay unauthenticated until the teacher approves them.
    """

    __tablename__ = "local_students"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'active')", name="ck_local_student_status"),
        UniqueConstraint("group_id", "pseudonym", name="uq_local_student_group_pseudonym"),
    )
    id = Column(Integer, primary_key=True)
    username = Column(String(16), nullable=False, unique=True)
    pseudonym = Column(String(64), nullable=False)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), nullable=False, index=True)
    personal_code_hash = Column(String(64), nullable=False, unique=True)
    status = Column(String(16), nullable=False, default="active")
    created_at = Column(UTCDateTime, nullable=False)
    approved_at = Column(UTCDateTime, nullable=True)


class InstituteAccount(Base):
    """Account del fornitore «institute» del server di scuola (#209).

    Ruoli: ``institute_admin`` (admin d'istituto), ``teacher`` (docente),
    ``student`` (studente). Solo l'hash Argon2 della password; il primo admin
    nasce dal comando ``python -m backend.manage create-admin``.
    """

    __tablename__ = "institute_accounts"
    __table_args__ = (
        CheckConstraint(
            "role IN ('institute_admin', 'teacher', 'student')",
            name="ck_institute_account_role",
        ),
    )
    id = Column(Integer, primary_key=True)
    username = Column(String(64), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)
    display_name = Column(String(120), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True, server_default="true")
    must_change_password = Column(Boolean, nullable=False, default=False, server_default="false")
    created_at = Column(UTCDateTime, nullable=False)
    updated_at = Column(UTCDateTime, nullable=False)


class InstitutePasswordReset(Base):
    """Link monouso di reimpostazione (#209): nel database solo lo SHA-256."""

    __tablename__ = "institute_password_resets"
    id = Column(Integer, primary_key=True)
    account_id = Column(
        Integer,
        ForeignKey("institute_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash = Column(String(64), nullable=False, unique=True)
    created_at = Column(UTCDateTime, nullable=False)
    expires_at = Column(UTCDateTime, nullable=False)
    used_at = Column(UTCDateTime, nullable=True)


class Skill(Base):
    """Unita' dichiarativa iniettabile nel prompt della chat.

    La definizione e' editabile dall'admin: condizioni di attivazione,
    istruzioni in inglese, handler Python opzionale per il materiale
    recuperato. Entra in chat solo se `status == "published"` e `is_active`,
    ed e' agganciata allo strumento/step da `GuidedStepSkill`.
    """

    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    # Letta dal router LLM: descrive quando la skill e' utile.
    description = Column(Text, nullable=True)
    instructions_i18n = Column(JSON, nullable=True)   # English-only contract: {"en": "..."}
    conditions = Column(JSON, nullable=True)          # gating dichiarativo
    handler = Column(String, nullable=True)           # nome whitelisted
    handler_params = Column(JSON, nullable=True)
    routing = Column(String, nullable=False, default="optional")  # always | optional
    slot = Column(String, nullable=False, default="knowledge")    # section | knowledge | directive_tail
    max_chars = Column(Integer, nullable=False, default=1400)
    sort_order = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    status = Column(String, nullable=False, default="draft")      # draft | published
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class GuidedStepSkill(Base):
    """Aggancio di una skill a uno step del percorso guidato.

    `step_id == "*"` vale per tutti gli step dello strumento; un aggancio
    esplicito sullo stesso step vince sul wildcard.
    """

    __tablename__ = "guided_step_skills"

    id = Column(Integer, primary_key=True, index=True)
    questionnaire_type = Column(String, nullable=False, index=True)
    step_id = Column(String, nullable=False, index=True)
    skill_id = Column(Integer, nullable=False, index=True)
    sort_order = Column(Integer, nullable=False, default=0)
    enabled = Column(Boolean, nullable=False, default=True)
    override_params = Column(JSON, nullable=True)


class IdeaMapRevision(Base):
    """Mappa della sessione Idea, append-only.

    La revisione piu' recente per `session_id` e' la mappa corrente; le
    precedenti sono lo storico del pensiero e restano leggibili. Non si
    modifica una revisione: se ne aggiunge un'altra.
    """

    __tablename__ = "idea_map_revisions"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False, index=True)
    session_id = Column(String, nullable=False, index=True)
    spec = Column(JSON, nullable=False)
    source = Column(String, nullable=False, default="turn")  # turn|manual|synthesis|focus
    step_id = Column(String, nullable=True)
    # Ramo scelto dalla persona. Vuoto = vale quello derivato (il task aperto
    # piu' profondo). Viaggia con la revisione perche' anche spostarsi fra i
    # rami e' un momento del ragionamento, e lo storico deve poterlo mostrare.
    focus_id = Column(String, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class IdeaReference(Base):
    """Un solo documento di riferimento attivo per sessione Idea e utente."""

    __tablename__ = "idea_references"
    __table_args__ = (
        UniqueConstraint("username", "session_id", name="uq_idea_reference_owner_session"),
    )

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False, index=True)
    session_id = Column(String, nullable=False, index=True)
    filename = Column(String, nullable=False)
    kind = Column(String, nullable=False)
    text = Column(EncryptedText("idea_references", "text"), nullable=False)
    truncated = Column(Boolean, nullable=False, default=False)
    created_at = Column(UTCDateTime, server_default=func.now())


class IdeaSource(Base):
    """Una fonte che lo studente ha deciso di tenere per un ramo dell'idea.

    La ricerca non salva niente: passano solo le voci scelte. Il ramo e' la
    chiave del lavoro, non la sessione: le fonti di un ramo non devono
    riempire il contesto di un altro.
    """

    __tablename__ = "idea_sources"
    __table_args__ = (
        UniqueConstraint("username", "session_id", "branch_id", "url",
                         name="uq_idea_source_owner_branch_url"),
    )

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False, index=True)
    session_id = Column(String, nullable=False, index=True)
    branch_id = Column(String, nullable=False, index=True)
    # wikipedia | treccani | openalex | europepmc
    source = Column(String, nullable=False)
    title = Column(String, nullable=False)
    url = Column(String, nullable=False)
    doi = Column(String, nullable=True)
    authors = Column(String, nullable=True)
    year = Column(String, nullable=True)
    journal = Column(String, nullable=True)
    # Abstract per un lavoro, estratto per una voce di enciclopedia.
    abstract = Column(Text, nullable=True)
    oa_status = Column(String, nullable=True)
    # Percorso del PDF ad accesso aperto scaricato, quando c'e'.
    pdf_path = Column(String, nullable=True)
    license = Column(String, nullable=True)
    retrieved_at = Column(String, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class ContentLanguageVersion(Base):
    """Stato di certificazione di un contenuto in una lingua.

    Autorita' sullo STATO, non sul contenuto: il testo resta nella sua tabella.
    Tenere separate le due cose evita che una promozione riscriva un testo o che
    una correzione di testo cambi in silenzio uno stato di certificazione.
    """

    __tablename__ = "content_language_versions"
    __table_args__ = (
        UniqueConstraint("content_type", "content_key", "locale", name="uq_content_language_version"),
    )

    id = Column(Integer, primary_key=True, index=True)
    content_type = Column(String, nullable=False, index=True)   # instrument | certified_strategy | ...
    content_key = Column(String, nullable=False, index=True)    # codice strumento, slug, ...
    locale = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False, default="draft")
    source = Column(String, nullable=True)                      # human | published:<rif> | llm:<modello>
    version_label = Column(String, nullable=True)               # aggancia le validation_responses
    approved_by = Column(String, nullable=True)
    approved_at = Column(UTCDateTime, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class Institution(Base):
    """Scuola o universita' a cui si agganciano referenti ed eventi.

    Esiste perche' l'URL della pagina di orientamento va scritto una volta
    sola, e perche' un istituto con dieci classi non va ridichiarato dieci
    volte. Il testo libero `student_groups.school` non regge il confronto fra
    «Liceo Galilei» e «L.S. Galilei».
    """

    __tablename__ = "institutions"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    kind = Column(String, nullable=False, default="school")   # school | university
    website_url = Column(String, nullable=True)
    orientation_page_url = Column(String, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_by = Column(String, nullable=True)  # Legacy administrator records have no creator.
    revision = Column(Integer, nullable=False, default=1, server_default="1")
    # Codice univoco (es. 'liceo-galilei') usato nell'URL di somministrazione
    institution_code = Column(String(50), unique=True, nullable=True, index=True)
    # Password hashed bcrypt; vuota significa istituto senza autenticazione.
    hashed_password = Column(String(255), nullable=True)
    # Copia cifrata per mostrare il codice di accesso della classe nel passo di
    # somministrazione. La verifica usa sempre solo hashed_password.
    encrypted_password = Column(Text, nullable=True)
    # Bumped on every code/password change: verification grants bind to it.
    credentials_revision = Column(Integer, nullable=False, default=1, server_default="1")
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())

    @property
    def credentials_configured(self) -> bool:
        return bool(self.institution_code and self.hashed_password)


class InstitutionVerificationGrant(Base):
    """Short-lived proof of local code/password verification for one user and plan.

    Only a SHA-256 digest of the bearer token is stored. It proves a local check
    against the institute verifier, never issuance or completion at the external site.
    """

    __tablename__ = "institution_verification_grants"

    id = Column(Integer, primary_key=True)
    token_hash = Column(String(64), nullable=False, unique=True)
    username = Column(String(255), nullable=False, index=True)
    administration_plan_id = Column(Integer, ForeignKey("administration_plans.id", ondelete="CASCADE"), nullable=False)
    institution_id = Column(Integer, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False)
    credentials_revision = Column(Integer, nullable=False)
    expires_at = Column(UTCDateTime, nullable=False, index=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class InstitutionVerificationAttempt(Base):
    """Failed verification attempts, used only to throttle guessing."""

    __tablename__ = "institution_verification_attempts"

    id = Column(Integer, primary_key=True)
    username = Column(String(255), nullable=False, index=True)
    administration_plan_id = Column(Integer, nullable=False, index=True)
    created_at = Column(UTCDateTime, server_default=func.now(), index=True)


class InstitutionTeacher(Base):
    """Explicit creator, self-join or administrator membership; never inferred."""

    __tablename__ = "institution_teachers"
    __table_args__ = (UniqueConstraint("institution_id", "username", name="uq_institution_teacher"),)

    id = Column(Integer, primary_key=True)
    institution_id = Column(Integer, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, index=True)
    username = Column(String(255), nullable=False, index=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_by = Column(String, nullable=False)
    updated_by = Column(String, nullable=False)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class InstitutionCategoryCollection(Base):
    __tablename__ = "institution_category_collections"
    institution_id = Column(Integer, ForeignKey("institutions.id", ondelete="CASCADE"), primary_key=True)
    revision = Column(Integer, nullable=False, default=0)


class InstitutionOrientationCategory(Base):
    __tablename__ = "institution_orientation_categories"
    __table_args__ = (UniqueConstraint("institution_id", "normalized_name", name="uq_institution_category_name"),)
    id = Column(String(36), primary_key=True)
    institution_id = Column(Integer, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    normalized_name = Column(String(360), nullable=False)
    description = Column(Text, nullable=False, default="")
    position = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    updated_by = Column(String, nullable=False)
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class InstitutionReferralCategory(Base):
    __tablename__ = "institution_referral_categories"
    category_id = Column(String(36), ForeignKey("institution_orientation_categories.id", ondelete="CASCADE"), primary_key=True)
    content_id = Column(Integer, ForeignKey("orientation_referrals.id", ondelete="CASCADE"), primary_key=True)
    updated_by = Column(String, nullable=False)
    updated_at = Column(UTCDateTime, server_default=func.now(), nullable=False)


class InstitutionEventCategory(Base):
    __tablename__ = "institution_event_categories"
    category_id = Column(String(36), ForeignKey("institution_orientation_categories.id", ondelete="CASCADE"), primary_key=True)
    content_id = Column(Integer, ForeignKey("orientation_events.id", ondelete="CASCADE"), primary_key=True)
    updated_by = Column(String, nullable=False)
    updated_at = Column(UTCDateTime, server_default=func.now(), nullable=False)


class OrientationReferral(Base):
    """Figura o ufficio a cui uno studente puo' rivolgersi.

    L'identita' primaria e' il RUOLO, non la persona: uno sportello sopravvive
    a chi lo tiene, e una riga che nomina qualcuno invecchia in un anno.
    `person_name` resta facoltativo, e solo per figure gia' pubbliche sul sito.

    `contact_channel` accetta il canale istituzionale — email d'ufficio,
    pagina, orari, stanza. Mai un recapito personale: queste righe raggiungono
    minorenni e finiscono nel contesto di un modello.
    """

    __tablename__ = "orientation_referrals"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String, unique=True, index=True, nullable=False)
    # NULL = riga nazionale, valida per ogni istituto.
    institution_id = Column(Integer, index=True, nullable=True)

    role_label_i18n = Column(JSON, nullable=False)     # {lang: "Sportello d'ascolto"}
    person_name = Column(String, nullable=True)

    needs = Column(JSON, nullable=True)                # chiave d'aggancio, obbligatoria
    audience = Column(JSON, nullable=True)             # ["secondaria", ...]
    questionnaire_types = Column(JSON, nullable=True)  # opzionale

    contact_channel = Column(JSON, nullable=True)      # {email, page_url, hours, location}
    what_for_i18n = Column(JSON, nullable=True)        # cosa puoi chiedere, una frase
    how_to_reach_i18n = Column(JSON, nullable=True)

    source_reference = Column(Text, nullable=True)
    certified_by = Column(String, nullable=True)
    status = Column(String, nullable=False, default="draft")   # draft | certified
    is_active = Column(Boolean, nullable=False, default=True)
    sort_order = Column(Integer, nullable=False, default=0)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class OrientationEvent(Base):
    """Appuntamento o scadenza di orientamento.

    Differenza sostanziale rispetto a letture e strategie: **scade**. Il
    retrieval filtra su `ends_at`, quindi un open day passato sparisce senza
    che nessuno lo cancelli, e il catalogo non chiede manutenzione periodica.
    """

    __tablename__ = "orientation_events"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String, unique=True, index=True, nullable=False)
    institution_id = Column(Integer, index=True, nullable=True)

    # open-day | workshop | sportello | fiera | scadenza | webinar
    kind = Column(String, nullable=False, default="open-day")
    title_i18n = Column(JSON, nullable=False)
    summary_i18n = Column(JSON, nullable=True)

    starts_at = Column(UTCDateTime, nullable=False)
    ends_at = Column(UTCDateTime, nullable=False)
    registration_deadline = Column(UTCDateTime, nullable=True)

    page_url = Column(String, nullable=True)
    location = Column(String, nullable=True)
    is_online = Column(Boolean, nullable=False, default=False)

    needs = Column(JSON, nullable=True)
    audience = Column(JSON, nullable=True)

    status = Column(String, nullable=False, default="draft")
    is_active = Column(Boolean, nullable=False, default=True)
    sort_order = Column(Integer, nullable=False, default=0)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class PromptRevision(Base):
    """Storia append-only dei testi di prompt: rollback e audit.

    Un prompt vive in tre posti diversi (`configs.value`, `guided_steps.prompt`,
    `counselors.persona`): `scope` dice quale, `target_key` la riga. `origin`
    distingue chi ha scritto — il seed di fabbrica, una migrazione d'avvio o un
    admin — ed e' il campo che permette alle migrazioni di non calpestare le
    personalizzazioni senza doverle indovinare cercando frasi dentro al testo.
    """

    __tablename__ = "prompt_revisions"

    id = Column(Integer, primary_key=True, index=True)
    scope = Column(String, nullable=False, index=True)
    target_key = Column(String, nullable=False, index=True)
    value = Column(Text, nullable=False)
    origin = Column(String, nullable=False)
    author = Column(String, nullable=True)
    note = Column(String, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now(), index=True)


class PromptHealthRun(Base):
    """Result of the static prompt health check, stored by the hash of the texts it read (#760)."""

    __tablename__ = "prompt_health_runs"

    id = Column(Integer, primary_key=True, index=True)
    texts_hash = Column(String, nullable=False, index=True)
    check_version = Column(Integer, nullable=False)
    trigger = Column(String, nullable=False)  # startup | manual | save
    findings = Column(JSON, nullable=False)
    counts = Column(JSON, nullable=False)
    created_at = Column(UTCDateTime, server_default=func.now())


class PromptHealthAck(Base):
    """A prompt health finding the owner marked as intended, with a note (#761). Excluded from the counter."""

    __tablename__ = "prompt_health_acks"

    finding_id = Column(String, primary_key=True)
    note = Column(Text, nullable=False, default="")
    author = Column(String, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now())


class PromptHealthProblem(Base):
    """History of every prompt health problem ever found, with a unique number that is never reused.

    A problem is a finding id: it reopens with the same number when it comes back.
    `resolved_at` is set when a complete check of its source no longer reports it.
    """

    __tablename__ = "prompt_health_problems"

    number = Column(Integer, primary_key=True, autoincrement=True)
    finding_id = Column(String, nullable=False, unique=True, index=True)
    source = Column(String, nullable=False)  # static | llm
    code = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    finding = Column(JSON, nullable=False)  # last snapshot: prompts, sentences, surfaces, params
    first_seen_at = Column(UTCDateTime, server_default=func.now(), nullable=False)
    last_seen_at = Column(UTCDateTime, server_default=func.now(), nullable=False)
    resolved_at = Column(UTCDateTime, nullable=True, index=True)


class PromptFactoryProposalDismissal(Base):
    """Per-instance dismissal or manual merge resolution for a factory prompt update (#776)."""

    __tablename__ = "prompt_factory_proposal_dismissals"

    scope = Column(String, primary_key=True)
    target_key = Column(String, primary_key=True)
    dismissed_factory_hash = Column(String(64), nullable=False)
    resolution = Column(String, nullable=False, default="ignored")
    author = Column(String, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now(), nullable=False)


class PromptHealthLlmResult(Base):
    """Contradictions a model found in one assembled request (#763), cached by
    the hash of check version, model, language and request text."""

    __tablename__ = "prompt_health_llm_results"

    cache_key = Column(String, primary_key=True)
    provider = Column(String, nullable=False)
    model = Column(String, nullable=False)
    surfaces = Column(JSON, nullable=False)
    contradictions = Column(JSON, nullable=False)
    created_at = Column(UTCDateTime, server_default=func.now(), index=True)


class PromptUsageTurn(Base):
    """Prompts assembled in one real chat turn and the defects found in its reply (#762).

    Only registry ids, text hashes and defect codes: never the prompt text, the
    conversation or who wrote it. Rows older than the retention are deleted.
    """

    __tablename__ = "prompt_usage_turns"

    id = Column(Integer, primary_key=True)
    created_at = Column(UTCDateTime, nullable=False, server_default=func.now(), index=True)
    surface = Column(String, nullable=False)       # guided | telegram | free_chat | assistant | bussola
    instrument = Column(String, nullable=True)
    step = Column(String, nullable=True)
    prompts = Column(JSON, nullable=False)          # [[prompt id, sha256 prefix], ...]
    defects = Column(JSON, nullable=False)          # ["too_many_questions", ...]


class PromptExperimentDecision(Base):
    """Production receipt, committed atomically with a human-approved prompt write."""

    __tablename__ = "prompt_experiment_decisions"
    id = Column(String, primary_key=True)
    decision_key = Column(String, unique=True, nullable=False)
    experiment_id = Column(String, index=True, nullable=False)
    action = Column(String, nullable=False)
    target_key = Column(String, nullable=False)
    candidate_id = Column(String, nullable=True)
    manifest_hash = Column(String, nullable=False)
    source_hash = Column(String, nullable=False)
    before_value = Column(Text, nullable=True)
    after_value = Column(Text, nullable=True)
    revision_id = Column(Integer, nullable=True)
    author = Column(String, nullable=False)
    note = Column(Text, nullable=False)
    created_at = Column(UTCDateTime, server_default=func.now())


class Tavolo(Base):
    """Il tavolo di lavoro: nasce dentro una discussione, si salva, si riprende.

    `saved_at` vuoto vuol dire bozza, ancora legata alla sessione che l'ha
    aperta. Salvarlo gli da' un nome e lo stacca: da li' vive nell'elenco della
    persona e puo' essere ripreso da un'altra sessione.
    """

    __tablename__ = "tavoli"

    id = Column(String, primary_key=True, index=True)
    username = Column(String, nullable=False, index=True)
    title = Column(String, nullable=True)
    # Da quale discussione e' nato. Resta scritto anche dopo il salvataggio:
    # un tavolo senza origine e' un disegno senza il motivo per cui fu fatto.
    origin_session_id = Column(String, nullable=True, index=True)
    origin_instrument = Column(String, nullable=True)
    saved_at = Column(UTCDateTime, nullable=True)
    # L'immagine e' catturata dal browser al salvataggio, percio' non invecchia:
    # un tavolo cambia solo quando lo si salva. La resa a parole la scrive il
    # server, e c'e' sempre, anche quando la cattura fallisce.
    capture_path = Column(String, nullable=True)
    rendition = Column(Text, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class TavoloRevision(Base):
    """Ogni mossa sul tavolo, append-only, come le revisioni della mappa Idea.

    Si conserva il grafo intero e non la patch: un tavolo sta sotto i quaranta
    nodi, e poter rileggere una revisione senza rigiocare la storia vale piu'
    dei byte risparmiati. La patch resta il modo in cui parla il modello, non
    il modo in cui si conserva.

    `index` cresce di uno e serve al controllo di conflitto: due schede aperte
    sullo stesso tavolo non devono sovrascriversi in silenzio.
    """

    __tablename__ = "tavolo_revisions"
    __table_args__ = (
        UniqueConstraint("tavolo_id", "index", name="uq_tavolo_revision_index"),
    )

    id = Column(Integer, primary_key=True, index=True)
    tavolo_id = Column(String, nullable=False, index=True)
    index = Column(Integer, nullable=False)
    graph = Column(JSON, nullable=False)
    author = Column(String, nullable=False)  # person|model
    kind = Column(String, nullable=False)  # seed|edit|proposal|accept|reject
    created_at = Column(UTCDateTime, server_default=func.now())


class TavoloImage(Base):
    """Un'immagine del catalogo del tavolo, caricata dall'amministrazione.

    Le immagini arrivano in blocco insieme al file CSV che le accompagna: una
    riga per file, con il nome e l'utilizzo. Un'immagine che il CSV non
    menziona entra lo stesso, col nome del file e l'utilizzo da completare:
    il caricamento massivo non si perde per una riga dimenticata.
    """

    __tablename__ = "tavolo_images"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    usage = Column(Text, nullable=False, default="")
    storage_path = Column(String, nullable=False)
    original_name = Column(String, nullable=False)
    content_type = Column(String, nullable=False)
    created_by = Column(String, nullable=False)
    created_at = Column(UTCDateTime, server_default=func.now())


# ==============================================================================
# Percorsi di classe (Class paths) — Issue #96 / Epic #87
# ==============================================================================


class ClassPath(Base):
    """Percorso di classe: sequenza ordinata di strumenti/attività per una classe.

    Stato: 'draft' (bozza), 'published' (pubblicato), 'archived' (archiviato).
    I passi sono autonomi; la modalità storica strict è mantenuta solo per compatibilità.
    """

    __tablename__ = "class_paths"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    mode = Column(String, nullable=False, default="recommended")  # recommended | strict
    status = Column(String, nullable=False, default="draft")  # draft | published | archived
    published_at = Column(UTCDateTime, nullable=True)
    created_by = Column(String, nullable=False)
    revision = Column(Integer, nullable=False, default=1)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())
    archived_at = Column(UTCDateTime, nullable=True)
    # Applied from a template: a copy, never changed by later template edits.
    template_id = Column(Integer, ForeignKey("path_templates.id", ondelete="SET NULL"), nullable=True, index=True)
    template_revision = Column(Integer, nullable=True)


class PathTemplate(Base):
    """Reusable path owned by a teacher; once shared it is a preset for every teacher."""

    __tablename__ = "path_templates"

    id = Column(Integer, primary_key=True, index=True)
    owner_username = Column(String, nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    mode = Column(String, nullable=False, default="recommended")
    shared_at = Column(UTCDateTime, nullable=True)
    revision = Column(Integer, nullable=False, default=1)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class PathTemplateStep(Base):
    """Abstract step: class objects (administration, assignment, discussion) are
    described in `config` and created only when an applied path is published."""

    __tablename__ = "path_template_steps"

    id = Column(Integer, primary_key=True, index=True)
    template_id = Column(Integer, ForeignKey("path_templates.id", ondelete="CASCADE"), nullable=False, index=True)
    position = Column(Integer, nullable=False)
    step_type = Column(String(40), nullable=False)
    config = Column(JSON, nullable=False, default=dict)
    title = Column(String, nullable=True)
    instructions = Column(Text, nullable=True)


STEP_TARGET_CHECK = (
    "(step_type = 'tool' AND tool_key IS NOT NULL AND administration_plan_id IS NULL AND results_step_id IS NULL "
    "AND assignment_id IS NULL AND topic_id IS NULL AND meeting_id IS NULL) OR "
    "(step_type = 'guided_chat' AND tool_key IS NOT NULL AND administration_plan_id IS NULL AND results_step_id IS NULL "
    "AND assignment_id IS NULL AND topic_id IS NULL AND meeting_id IS NULL) OR "
    "(step_type = 'questionnaire_administration' AND tool_key IS NULL AND administration_plan_id IS NOT NULL "
    "AND results_step_id IS NULL AND assignment_id IS NULL AND topic_id IS NULL AND meeting_id IS NULL) OR "
    "(step_type = 'guided_results_chat' AND administration_plan_id IS NULL "
    "AND ((results_step_id IS NOT NULL AND tool_key IS NULL) OR "
    "(results_step_id IS NULL AND tool_key IS NOT NULL AND tool_key IN ('QSA','QSAr','ZTPI','QPCS','QPCC','QAP'))) "
    "AND assignment_id IS NULL AND topic_id IS NULL AND meeting_id IS NULL) OR "
    "(step_type = 'assignment' AND tool_key IS NULL AND administration_plan_id IS NULL "
    "AND results_step_id IS NULL AND assignment_id IS NOT NULL AND topic_id IS NULL AND meeting_id IS NULL) OR "
    "(step_type = 'forum' AND tool_key IS NULL AND administration_plan_id IS NULL "
    "AND results_step_id IS NULL AND assignment_id IS NULL AND topic_id IS NOT NULL AND meeting_id IS NULL) OR "
    "(step_type = 'pending' AND tool_key IS NULL AND administration_plan_id IS NULL "
    "AND results_step_id IS NULL AND assignment_id IS NULL AND topic_id IS NULL AND meeting_id IS NULL "
    "AND pending_config IS NOT NULL) OR "
    "(step_type = 'meeting' AND tool_key IS NULL AND administration_plan_id IS NULL "
    "AND results_step_id IS NULL AND assignment_id IS NULL AND topic_id IS NULL AND meeting_id IS NOT NULL)"
)


class ClassPathStep(Base):
    """Singolo passo di un percorso di classe associato a uno strumento o attività.

    I passi eliminati mantengono `removed_at` valorizzato (soft-remove) per
    preservare la cronologia e i progressi svolti dagli studenti.
    """

    __tablename__ = "class_path_steps"

    id = Column(Integer, primary_key=True, index=True)
    path_id = Column(Integer, ForeignKey("class_paths.id", ondelete="CASCADE"), index=True, nullable=False)
    position = Column(Integer, nullable=False)  # 1-indexed
    __table_args__ = (
        CheckConstraint(STEP_TARGET_CHECK, name="class_path_step_target"),
        # Only a meeting can be the follow-up of a guided chat (#177).
        CheckConstraint("follows_step_id IS NULL OR step_type = 'meeting'", name="class_path_step_follows"),
    )
    step_type = Column(String(40), nullable=False, default="tool", server_default="tool")
    tool_key = Column(String, nullable=True)
    administration_plan_id = Column(Integer, ForeignKey("administration_plans.id", ondelete="RESTRICT"), nullable=True)
    # Deep dive: an earlier administration step of the same path (checked on save).
    results_step_id = Column(Integer, ForeignKey("class_path_steps.id"), nullable=True)
    # Assignment step: a whole-class goal assignment of the same class (checked on save).
    assignment_id = Column(Integer, ForeignKey("teacher_assignments.id", ondelete="RESTRICT"), nullable=True)
    # Forum step: a published discussion of the same class (checked on save). The
    # default NO ACTION still lets a class deletion cascade to topics and steps.
    topic_id = Column(Integer, ForeignKey("forum_topics.id"), nullable=True)
    active_from = Column(UTCDateTime, nullable=True)
    title = Column(String, nullable=True)
    instructions = Column(Text, nullable=True)
    due_date = Column(Date, nullable=True)
    # Informational planned day; it never restricts access or completion.
    scheduled_date = Column(Date, nullable=True)
    removed_at = Column(UTCDateTime, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now())
    # Applied from a template: `pending` steps keep the template config until
    # publication creates the class object they describe.
    pending_config = Column(JSON, nullable=True)
    template_step_id = Column(Integer, ForeignKey("path_template_steps.id", ondelete="SET NULL"), nullable=True)
    # The template step as last copied here: «Update from template» compares it with
    # the template, so a class object's own content (e.g. forum text) is never read.
    template_snapshot = Column(JSON, nullable=True)
    # Meeting step (#175): a class or group meeting of the same class (checked on save).
    meeting_id = Column(Integer, ForeignKey("class_meetings.id"), nullable=True)
    # Legacy follow-up metadata, ignored at runtime and cleared on plan saves.
    follows_step_id = Column(Integer, ForeignKey("class_path_steps.id", ondelete="SET NULL"), nullable=True)


class ClassMeeting(Base):
    """A class or group meeting (#175), in person (place) or online (link).

    The organiser leads it and the manager edits it. Today both are the teacher
    who creates it; a future orientator or expert role can take over either
    without migrating rows. Meetings are cancelled, never deleted, so steps and
    attendance keep their reference.
    """

    __tablename__ = "class_meetings"
    __table_args__ = (
        CheckConstraint("mode IN ('in_person', 'online')", name="class_meeting_mode"),
        CheckConstraint("status IN ('scheduled', 'cancelled')", name="class_meeting_status"),
        CheckConstraint("kind IN ('group', 'individual')", name="class_meeting_kind"),
        CheckConstraint("host_kind IN ('teacher', 'referent', 'expert')", name="class_meeting_host_kind"),
        # A group meeting has one date; an individual one has its bookable slots.
        CheckConstraint("kind = 'individual' OR starts_at IS NOT NULL", name="class_meeting_group_date"),
        CheckConstraint("host_kind <> 'expert' OR host_name IS NOT NULL", name="class_meeting_expert_name"),
        CheckConstraint("attendance_mode IN ('student', 'teacher', 'both')", name="class_meeting_attendance_mode"),
    )

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    starts_at = Column(UTCDateTime, nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    # #176: individual meetings, with the teacher, an institute referent or an
    # external expert (name and role only, no account; the teacher invites them).
    kind = Column(String(20), nullable=False, default="group", server_default="group")
    host_kind = Column(String(20), nullable=False, default="teacher", server_default="teacher")
    referral_id = Column(Integer, ForeignKey("orientation_referrals.id", ondelete="SET NULL"), nullable=True)
    host_name = Column(String(200), nullable=True)
    host_role = Column(String(200), nullable=True)
    # #189: shown on students' timelines (individual meetings: only the student's own slot).
    show_on_timeline = Column(Boolean, nullable=False, default=True, server_default="true")
    # Who confirms attendance: the student, the teacher from the register, or either.
    attendance_mode = Column(String(20), nullable=False, default="student", server_default="student")
    mode = Column(String(20), nullable=False)
    place = Column(String(300), nullable=True)
    link = Column(String(500), nullable=True)
    organizer_username = Column(String, nullable=False)
    manager_username = Column(String, nullable=False)
    status = Column(String(20), nullable=False, default="scheduled", server_default="scheduled")
    cancelled_at = Column(UTCDateTime, nullable=True)
    revision = Column(Integer, nullable=False, default=1)
    created_at = Column(UTCDateTime, server_default=func.now())
    updated_at = Column(UTCDateTime, server_default=func.now(), onupdate=func.now())


class ClassMeetingGroup(Base):
    """Another class or group a meeting is for (#190); `ClassMeeting.group_id` stays its home class."""

    __tablename__ = "class_meeting_groups"

    meeting_id = Column(Integer, ForeignKey("class_meetings.id", ondelete="CASCADE"), primary_key=True)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), primary_key=True, index=True)


class ClassMeetingSlot(Base):
    """A bookable time of an individual meeting (#176); one student per slot."""

    __tablename__ = "class_meeting_slots"
    __table_args__ = (CheckConstraint("status IN ('open', 'cancelled')", name="class_meeting_slot_status"),)

    id = Column(Integer, primary_key=True)
    meeting_id = Column(Integer, ForeignKey("class_meetings.id", ondelete="CASCADE"), nullable=False, index=True)
    starts_at = Column(UTCDateTime, nullable=False)
    duration_minutes = Column(Integer, nullable=True)
    status = Column(String(20), nullable=False, default="open", server_default="open")
    revision = Column(Integer, nullable=False, default=1)
    created_at = Column(UTCDateTime, server_default=func.now())


class ClassMeetingBooking(Base):
    """A student's booking of one slot (#176).

    Active bookings are unique per slot and per student and meeting, enforced by
    partial unique indexes, so two concurrent bookings of a slot cannot both win.
    A booking the teacher cancels stays, so the student sees why it disappeared.
    """

    __tablename__ = "class_meeting_bookings"
    __table_args__ = (
        CheckConstraint("status IN ('active', 'cancelled_by_teacher')", name="class_meeting_booking_status"),
        Index("uq_class_meeting_booking_slot", "slot_id", unique=True, postgresql_where=text("status = 'active'"),
              sqlite_where=text("status = 'active'")),
        Index("uq_class_meeting_booking_student", "meeting_id", "username", unique=True,
              postgresql_where=text("status = 'active'"), sqlite_where=text("status = 'active'")),
    )

    id = Column(Integer, primary_key=True)
    meeting_id = Column(Integer, ForeignKey("class_meetings.id", ondelete="CASCADE"), nullable=False, index=True)
    slot_id = Column(Integer, ForeignKey("class_meeting_slots.id", ondelete="CASCADE"), nullable=False, index=True)
    username = Column(String, nullable=False, index=True)
    status = Column(String(20), nullable=False, default="active", server_default="active")
    booked_at = Column(UTCDateTime, server_default=func.now(), nullable=False)
    changed_at = Column(UTCDateTime, nullable=True)


class ClassMeetingAttendance(Base):
    """An attendance mark (#175): the student's own, or the teacher's from the register."""

    __tablename__ = "class_meeting_attendance"
    __table_args__ = (UniqueConstraint("meeting_id", "username", name="uq_class_meeting_attendance"),)

    id = Column(Integer, primary_key=True)
    meeting_id = Column(Integer, ForeignKey("class_meetings.id", ondelete="CASCADE"), nullable=False, index=True)
    username = Column(String, nullable=False, index=True)
    marked_at = Column(UTCDateTime, server_default=func.now(), nullable=False)
    # The teacher who marked it from the register; empty when the student did.
    marked_by = Column(String, nullable=True)


class ClassPathProgress(Base):
    """Explicit progress mark for a student on a class path step.

    Resolution per (step, student): teacher mark > student mark > automatic evidence > not done.
    Only explicit marks are stored (plan §4.2).
    """

    __tablename__ = "class_path_progress"
    __table_args__ = (
        UniqueConstraint("step_id", "username", "source", name="uq_class_path_progress"),
    )

    id = Column(Integer, primary_key=True, index=True)
    step_id = Column(Integer, ForeignKey("class_path_steps.id", ondelete="CASCADE"), index=True, nullable=False)
    username = Column(String, index=True, nullable=False)
    state = Column(String, nullable=False)  # 'done' | 'not_done'
    source = Column(String, nullable=False)  # 'student' | 'teacher'
    actor_username = Column(String, nullable=False)
    reason = Column(Text, nullable=True)  # optional note on a teacher override
    created_at = Column(UTCDateTime, server_default=func.now(), nullable=False)



# --- Class forum (#102): separate from sessions, profiles and AI context ---
class ForumTopic(Base):
    __tablename__ = "forum_topics"
    __table_args__ = (
        CheckConstraint("length(title) BETWEEN 1 AND 160", name="forum_topic_title_length"),
        CheckConstraint("length(body) BETWEEN 1 AND 4000", name="forum_topic_body_length"),
        CheckConstraint("status IN ('published', 'pending')", name="forum_topic_status"),
    )

    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    body = Column(Text, nullable=False)
    author_username = Column(String, nullable=False, index=True)
    author_display_name = Column(String, nullable=False)
    status = Column(String, nullable=False, default="published")
    pinned = Column(Boolean, nullable=False, default=False)
    locked = Column(Boolean, nullable=False, default=False)
    hidden_at = Column(UTCDateTime, nullable=True)
    hidden_by = Column(String, nullable=True)
    hidden_reason = Column(Text, nullable=True)
    link_kind = Column(String, nullable=True)
    link_id = Column(Integer, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now(), nullable=False)
    edited_at = Column(UTCDateTime, nullable=True)
    last_post_at = Column(UTCDateTime, server_default=func.now(), nullable=False)


class ForumPost(Base):
    __tablename__ = "forum_posts"
    __table_args__ = (
        CheckConstraint("length(body) BETWEEN 1 AND 4000", name="forum_post_body_length"),
        CheckConstraint("status IN ('published', 'pending')", name="forum_post_status"),
    )

    id = Column(Integer, primary_key=True)
    topic_id = Column(Integer, ForeignKey("forum_topics.id", ondelete="CASCADE"), nullable=False, index=True)
    author_username = Column(String, nullable=False, index=True)
    author_display_name = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    status = Column(String, nullable=False, default="published")
    hidden_at = Column(UTCDateTime, nullable=True)
    hidden_by = Column(String, nullable=True)
    hidden_reason = Column(Text, nullable=True)
    deleted_at = Column(UTCDateTime, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now(), nullable=False)
    edited_at = Column(UTCDateTime, nullable=True)


class ForumMute(Base):
    """A moderator's mute of one student in one class (F3, #104).

    Active while `lifted_at` is null and `until` is null or in the future; rows
    are never deleted, so the mute history stays next to the moderation log.
    """
    __tablename__ = "forum_mutes"

    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), nullable=False, index=True)
    username = Column(String, nullable=False, index=True)
    muted_by = Column(String, nullable=False)
    reason = Column(Text, nullable=False)
    until = Column(UTCDateTime, nullable=True)
    lifted_at = Column(UTCDateTime, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now(), nullable=False)


class ForumRead(Base):
    __tablename__ = "forum_reads"

    topic_id = Column(Integer, ForeignKey("forum_topics.id", ondelete="CASCADE"), primary_key=True)
    username = Column(String, primary_key=True)
    last_read_at = Column(UTCDateTime, nullable=False, server_default=func.now())


# --- Class forum moderation log (#103): append-only, ids and reasons only ---
class ForumModerationLog(Base):
    """One row per moderation action; never updated or deleted by any route.

    Rows record who did what to which target and the moderator's reason, never
    the moderated message body. The action list covers the later F3 slice too,
    because `create_all` cannot widen a check constraint on an existing table.
    """
    __tablename__ = "forum_moderation_log"
    __table_args__ = (
        CheckConstraint(
            "action IN ('hide', 'restore', 'lock', 'unlock', 'pin', 'unpin', 'mute', 'unmute',"
            " 'approve', 'reject', 'settings_change')",
            name="forum_moderation_action",
        ),
        CheckConstraint("target_kind IN ('topic', 'post', 'user', 'settings')", name="forum_moderation_target_kind"),
    )

    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_username = Column(String, nullable=False)
    action = Column(String, nullable=False)
    target_kind = Column(String, nullable=False)
    target_id = Column(Integer, nullable=True)
    reason = Column(Text, nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now(), nullable=False)


class QuestionnaireGuidedEntry(Base):
    """Durable student acceptance; no historical entries are synthesized."""
    __tablename__ = "questionnaire_guided_entries"
    __table_args__ = (UniqueConstraint("username", "request_id", name="uq_guided_entry_request"),
                     UniqueConstraint("username", "session_id", name="uq_guided_entry_session"),)
    id = Column(Integer, primary_key=True)
    result_id = Column(Integer, ForeignKey("questionnaire_results.id", ondelete="CASCADE"), nullable=False)
    username = Column(String, nullable=False, index=True)
    session_id = Column(String, nullable=False)
    request_id = Column(String(64), nullable=False)
    step_id = Column(Integer, ForeignKey("class_path_steps.id", ondelete="CASCADE"), nullable=True)
    accepted_at = Column(UTCDateTime, nullable=False, server_default=func.now())


class QuestionnaireImportConfirmation(Base):
    """Completion contract for future teacher imports; no public writer in TF3.

    The future importer must create this with the result and step evidence in the
    same committed transaction after teacher/student matching and authorization.
    A source label or upload/preview is never a confirmation.
    """
    __tablename__ = "questionnaire_import_confirmations"
    __table_args__ = (UniqueConstraint("result_id", name="uq_import_confirmation_result"),)
    id = Column(Integer, primary_key=True)
    result_id = Column(Integer, ForeignKey("questionnaire_results.id", ondelete="CASCADE"), nullable=False)
    administration_plan_id = Column(Integer, ForeignKey("administration_plans.id", ondelete="RESTRICT"), nullable=False)
    username = Column(String, nullable=False)
    batch_id = Column(String, nullable=False)
    confirmed_by = Column(String, nullable=False)
    confirmed_at = Column(UTCDateTime, nullable=False)
    invalidated_at = Column(UTCDateTime, nullable=True)


class ClassPathActivityAttempt(Base):
    """An immediately persisted plan attempt, including an unsubmitted questionnaire.

    Older analyses and administrations retain their immutable bindings; the
    activity resolver presents those and these attempts through one contract.
    """
    __tablename__ = "class_path_activity_attempts"
    id = Column(Integer, primary_key=True)
    step_id = Column(Integer, ForeignKey("class_path_steps.id", ondelete="CASCADE"), nullable=False, index=True)
    username = Column(String, nullable=False, index=True)
    session_id = Column(String(64), nullable=False, unique=True)
    started_at = Column(UTCDateTime, nullable=False, server_default=func.now())
    draft = Column(JSON, nullable=True)
    revision = Column(Integer, nullable=False, default=0)


class ClassPathCountedAttempt(Base):
    """The student's choice of which completed attempt counts for a plan step.

    Without a row the most recent completed attempt counts; create_all adds the
    table on existing installations as well as fresh ones.
    """
    __tablename__ = "class_path_counted_attempts"
    __table_args__ = (UniqueConstraint("step_id", "username", name="uq_class_path_counted_attempt"),)
    id = Column(Integer, primary_key=True)
    step_id = Column(Integer, ForeignKey("class_path_steps.id", ondelete="CASCADE"), nullable=False, index=True)
    username = Column(String, nullable=False)
    session_id = Column(String(64), nullable=False)
    chosen_at = Column(UTCDateTime, nullable=False, server_default=func.now())


class TeacherNoticingArtifact(Base):
    """Append-only teacher noticing caches (student and class), outside log exports.

    create_all adds this table on existing installations as well as fresh ones.
    Operational log retention and log exports never see these rows.
    """
    __tablename__ = 'teacher_noticing_artifacts'
    __table_args__ = (Index('ix_teacher_noticing_scope', 'scope_key', 'kind', 'language', 'id'),)
    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey('student_groups.id', ondelete='CASCADE'), nullable=False, index=True)
    student_username = Column(String, nullable=True, index=True)
    scope_key = Column(String, nullable=False)
    kind = Column(String, nullable=False)
    language = Column(String(2), nullable=False)
    author_username = Column(String, nullable=True)
    payload = Column(JSON, nullable=False)
    created_at = Column(UTCDateTime, server_default=func.now(), nullable=False)


class ClassPathDeepDiveSession(Base):
    """Server-issued guided session bound to one student, deep-dive step and result.

    Completion is resolved on read from the final guided-turn marker of this
    exact session; no marker is synthesized and the session is never reused.
    """
    __tablename__ = "class_path_deep_dive_sessions"
    __table_args__ = (UniqueConstraint("session_id", name="uq_deep_dive_session"),)
    id = Column(Integer, primary_key=True)
    step_id = Column(Integer, ForeignKey("class_path_steps.id", ondelete="CASCADE"), nullable=False, index=True)
    username = Column(String, nullable=False, index=True)
    result_id = Column(Integer, ForeignKey("questionnaire_results.id", ondelete="CASCADE"), nullable=False)
    session_id = Column(String(64), nullable=False)
    started_at = Column(UTCDateTime, nullable=False)


class ClassPathStepEvidence(Base):
    """Exact automatic linkage, independent of explicit teacher/student marks."""
    __tablename__ = "class_path_step_evidence"
    __table_args__ = (
        UniqueConstraint("step_id", "username", "result_id", "kind", name="uq_path_result_evidence"),
        CheckConstraint("(kind = 'guided_entry' AND guided_entry_id IS NOT NULL AND import_confirmation_id IS NULL) OR "
                        "(kind = 'confirmed_import' AND import_confirmation_id IS NOT NULL AND guided_entry_id IS NULL)",
                        name="path_evidence_kind"),)
    id = Column(Integer, primary_key=True)
    step_id = Column(Integer, ForeignKey("class_path_steps.id", ondelete="CASCADE"), nullable=False, index=True)
    username = Column(String, nullable=False, index=True)
    kind = Column(String(32), nullable=False)
    result_id = Column(Integer, ForeignKey("questionnaire_results.id", ondelete="CASCADE"), nullable=False)
    guided_entry_id = Column(Integer, ForeignKey("questionnaire_guided_entries.id", ondelete="CASCADE"), nullable=True)
    import_confirmation_id = Column(Integer, ForeignKey("questionnaire_import_confirmations.id", ondelete="CASCADE"), nullable=True)
    recorded_at = Column(UTCDateTime, nullable=False, server_default=func.now())
    invalidated_at = Column(UTCDateTime, nullable=True)


class PrivacyKey(Base):
    """Data keys of the Privacy Layer (P5), only wrapped by the KEK: the KEK never reaches the database.

    `content`/`mapping`/`credentials`/`research` are the per-purpose DEKs (02 §4.2); `pid` and `index`
    are the HMAC roots of `subject_pid` and blind indexes (02 §4.4), never rotated.
    P12 separates credentials into `cred_api`, `cred_chatgpt`, `cred_institute`.
    """
    __tablename__ = "privacy_keys"
    __table_args__ = (
        CheckConstraint("purpose IN ('content', 'mapping', 'credentials', 'research', 'pid', 'index', "
                        "'cred_api', 'cred_chatgpt', 'cred_institute')",
                        name="ck_privacy_key_purpose"),
    )
    key_id = Column(String(64), primary_key=True)
    purpose = Column(String(16), nullable=False, index=True)
    wrapped_key = Column(Text, nullable=False)
    created_at = Column(UTCDateTime, nullable=False)
    retired_at = Column(UTCDateTime, nullable=True)


class PrivacyPseudonymMap(Base):
    """Persistent pseudonym maps of the Privacy Layer (P8, 02 §3.3): one row per placeholder of a scope.

    The original value is sealed with the `mapping` DEK and bound by AAD to its row id and `subject_pid`;
    `scope_id` is the conversation, so the map lives and is deleted with it. No clear PII in any column.
    """
    __tablename__ = "privacy_pseudonym_maps"
    __table_args__ = (
        UniqueConstraint("scope_id", "placeholder", name="uq_privacy_pseudonym_map_placeholder"),
    )
    id = Column(Integer, primary_key=True, autoincrement=True)
    scope_id = Column(String(255), nullable=False, index=True)
    subject_pid = Column(String(32), nullable=False, index=True)
    placeholder = Column(String(64), nullable=False)
    original_value_encrypted = Column(Text, nullable=False)
    category = Column(String(32), nullable=False)
    locale = Column(String(16), nullable=False)
    mapping_ref = Column(String(64), nullable=False)
    created_at = Column(UTCDateTime, nullable=False)


@event.listens_for(Log, "before_insert")
@event.listens_for(Log, "before_update")
def _index_log_email(mapper, connection, log):
    """P11: with encryption on, the sealed email is searchable only through its blind index."""
    from .privacy import field_crypto
    if log.email and field_crypto.enabled():
        log.email_idx = field_crypto.blind_index("logs.email", log.email)


class TeacherStudentGrant(Base):
    """Teacher authorization to access student data in a class (P7, docs/privacy/02-progettazione.md §5.1).

    Replaces the legacy inference 'class member => everything visible' (G5).
    Scoped by group and enrollment period; categories define accessible data kinds.
    """
    __tablename__ = "teacher_student_grants"
    __table_args__ = (
        CheckConstraint(
            "basis IN ('institutional_assignment', 'organizational_authorization', 'consent', 'student_share')",
            name="ck_teacher_student_grant_basis",
        ),
        Index("ix_teacher_student_grants_lookup", "teacher_username", "student_username", "group_id"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    teacher_username = Column(String(255), nullable=False, index=True)
    student_username = Column(String(255), nullable=False, index=True)
    group_id = Column(Integer, ForeignKey("student_groups.id", ondelete="CASCADE"), nullable=False, index=True)
    basis = Column(String(64), nullable=False)
    categories = Column(JSON, nullable=False, default=lambda: ["result", "conversation"])
    purposes = Column(JSON, nullable=False, default=lambda: ["teaching", "orientation"])
    valid_from = Column(UTCDateTime, nullable=False)
    valid_until = Column(UTCDateTime, nullable=True)
    revoked_at = Column(UTCDateTime, nullable=True)
    revoked_by = Column(String(255), nullable=True)
    consent_event_id = Column(String(64), nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now(), nullable=False)


class PrivacyBreakGlass(Base):
    """Emergency break-glass access for technical administrator on L1 (P7, 02 §5.3).

    Grants temporary, audited read_clear access to a specific resource or subject.
    Must always be accompanied by a recorded privacy event (event_type='break_glass').
    """
    __tablename__ = "privacy_break_glass"
    __table_args__ = (
        Index("ix_privacy_break_glass_active", "admin_username", "subject_username", "resource_kind"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    admin_username = Column(String(255), nullable=False, index=True)
    resource_kind = Column(String(32), nullable=False)
    resource_id = Column(String(128), nullable=False)
    subject_username = Column(String(255), nullable=False, index=True)
    reason = Column(Text, nullable=False)
    valid_from = Column(UTCDateTime, nullable=False)
    valid_until = Column(UTCDateTime, nullable=False)
    revoked_at = Column(UTCDateTime, nullable=True)
    revoked_by = Column(String(255), nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now(), nullable=False)


class PrivacyEventRecord(Base):
    """Audit log of privacy-relevant operations (P8 / P7 break-glass, 02 §7.1).

    Stores actor and subject pseudonyms (subject_pid), event types, purposes and metadata.
    Contains no cleartext PII, free text, or unpseudonymized usernames.
    """
    __tablename__ = "privacy_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('notice_viewed', 'consent_given', 'consent_refused', 'consent_withdrawn', "
            "'grant_created', 'grant_revoked', 'data_accessed', 'ai_transmission', 'break_glass', 'export', 'erasure')",
            name="ck_privacy_event_type",
        ),
        Index("ix_privacy_events_subject", "subject_pid", "event_type"),
    )

    id = Column(String(36), primary_key=True)
    subject_pid = Column(String(32), nullable=False, index=True)
    actor_pid = Column(String(32), nullable=False, index=True)
    actor_role = Column(String(32), nullable=False)
    event_type = Column(String(32), nullable=False, index=True)
    document_kind = Column(String(64), nullable=True)
    document_version = Column(String(32), nullable=True)
    document_locale = Column(String(16), nullable=True)
    purpose = Column(String(64), nullable=False)
    choice = Column(String(32), nullable=True)
    target = Column(String(128), nullable=True)
    categories_count = Column(JSON, nullable=True)
    valid_until = Column(UTCDateTime, nullable=True)
    device_ref = Column(String(64), nullable=True)
    created_at = Column(UTCDateTime, server_default=func.now(), nullable=False)


class PrivacyDocument(Base):
    """Versioned notice metadata; publication is append-only (P9)."""
    __tablename__ = "privacy_documents"
    __table_args__ = (
        UniqueConstraint("kind", "version", "locale", name="uq_privacy_document_version"),
        CheckConstraint(
            "kind IN ('notice_student', 'notice_teacher', 'notice_ai', 'terms', 'consent_sharing', 'consent_research')",
            name="ck_privacy_document_kind",
        ),
    )
    id = Column(Integer, primary_key=True, autoincrement=True)
    kind = Column(String(64), nullable=False)
    version = Column(String(32), nullable=False)
    locale = Column(String(16), nullable=False)
    content_hash = Column(String(64), nullable=False)
    body_ref = Column(Text, nullable=False)
    published_at = Column(UTCDateTime, nullable=False)
    requires_new_consent = Column(Boolean, nullable=False, default=False)


class PrivacyPurpose(Base):
    """Controller-managed purposes, disabled until their basis is defined (P9)."""
    __tablename__ = "privacy_purposes"
    __table_args__ = (
        CheckConstraint(
            "legal_basis IN ('undefined', 'consent', 'legal_obligation', 'public_task', 'contract', 'vital_interests', 'legitimate_interests')",
            name="ck_privacy_purpose_basis",
        ),
    )
    key = Column(String(64), primary_key=True)
    description_i18n = Column(JSON, nullable=False)
    legal_basis = Column(String(32), nullable=False, default="undefined")
    requires_consent = Column(Boolean, nullable=False, default=True)
    active = Column(Boolean, nullable=False, default=False)
    retention_policy_key = Column(String(64), nullable=True)
    document_kind = Column(String(64), nullable=True)


class FuturoNotice(Base):
    """Append-only descriptive reading of a student's FUTURO conversation.

    One row per analysed chunk, like the whole-journey noticing: the GET merges
    the rows and rechecks every quote against the current sources. Kept out of
    the operational logs and their retention.
    """
    __tablename__ = 'futuro_notices'
    __table_args__ = (Index('ix_futuro_notice_scope', 'scope_key', 'language', 'id'),)
    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey('student_groups.id', ondelete='CASCADE'), nullable=False, index=True)
    student_username = Column(String, nullable=False, index=True)
    scope_key = Column(String, nullable=False)
    language = Column(String(2), nullable=False)
    chunk = Column(String, nullable=False)
    author_username = Column(String, nullable=True)
    payload = Column(JSON, nullable=False)
    created_at = Column(UTCDateTime, server_default=func.now(), nullable=False)


class FuturoNoticeNote(Base):
    """Append-only note on a FUTURO notice, by the student or a teacher of the class.

    Rows are never updated or deleted through the API: the author, role and text
    of every contribution stay readable as written.
    """
    __tablename__ = 'futuro_notice_notes'
    __table_args__ = (Index('ix_futuro_notice_notes_scope', 'group_id', 'student_username', 'id'),)
    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey('student_groups.id', ondelete='CASCADE'), nullable=False, index=True)
    student_username = Column(String, nullable=False, index=True)
    author_username = Column(String, nullable=False)
    author_role = Column(String(16), nullable=False)
    text = Column(Text, nullable=False)
    created_at = Column(UTCDateTime, server_default=func.now(), nullable=False)
