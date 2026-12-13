import json
import re
from datetime import date, datetime
from uuid import UUID
from typing import Annotated, Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field, StrictBool, StrictInt, model_validator, validator

from .chat_preferences import ResponseFormat
from .dynamic_registry import HISTORIC_INSTRUMENT_CODES, DynamicInstrumentSet
from .guided_explorations import Exploration


# Token
class PathActivityStart(BaseModel):
    attempt_id: Optional[UUID] = None
    new_attempt: bool = False


class PathCountedAttempt(BaseModel):
    session_id: str = Field(min_length=1, max_length=64)


class PathActivityDraft(BaseModel):
    revision: int = Field(ge=0)
    scores: Dict[str, float] = Field(default_factory=dict, max_length=200)
    answers: Dict[str, int] = Field(default_factory=dict, max_length=500)


class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

# User
class UserBase(BaseModel):
    username: str

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    is_admin: bool

    class Config:
        from_attributes = True

# Config
class ConfigBase(BaseModel):
    key: str
    value: str
    description: Optional[str] = None

class ConfigCreate(ConfigBase):
    pass

class ConfigResponse(ConfigBase):
    class Config:
        from_attributes = True

# Prompt revisions
class PromptFactoryAlignmentChange(BaseModel):
    scope: Literal["config", "guided_step"]
    key: str
    before: str
    after: str
    expected_hash: str
    status: Literal["factory_update"] = "factory_update"


class PromptFactoryAlignmentPreserved(BaseModel):
    scope: Literal["config", "guided_step"]
    key: str
    reason: Literal["personalised", "different_instrument"]
    before: Optional[str] = None
    after: Optional[str] = None
    expected_hash: Optional[str] = None
    status: Optional[Literal["customised"]] = None


class PromptFactoryAlignmentPreview(BaseModel):
    version: Literal[1]
    changes: List[PromptFactoryAlignmentChange]
    preserved: List[PromptFactoryAlignmentPreserved]
    review_hash: str


class PromptFactoryAlignmentSelection(BaseModel):
    scope: Literal["config", "guided_step"]
    key: str = Field(..., min_length=1, max_length=255)
    model_config = {"extra": "forbid"}


class PromptFactoryAlignmentApply(BaseModel):
    review_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    selected: Optional[List[PromptFactoryAlignmentSelection]] = None
    model_config = {"extra": "forbid"}


class PromptFactoryAlignmentResult(BaseModel):
    updated: int
    config_values: Dict[str, str]
    step_prompts: Dict[str, str]


class PromptRevisionResponse(BaseModel):
    id: int
    scope: str
    target_key: str
    value: str
    origin: str
    author: Optional[str] = None
    note: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True

# Log
class LogBase(BaseModel):
    session_id: str
    conversation_id: Optional[str] = None
    action: str
    details: Dict[str, Any]

class LogCreate(LogBase):
    pass

class LogResponse(LogBase):
    id: int
    timestamp: datetime
    user_id: Optional[int]
    username: Optional[str] = None
    email: Optional[str] = None
    anonymous_research_code: Optional[str] = None
    provider: Optional[str] = None
    model_name: Optional[str] = None
    questionnaire_type: Optional[str] = None
    phase: Optional[str] = None
    mode: Optional[str] = None
    response_id: Optional[str] = None
    cost_usd: Optional[float] = None
    helpful: Optional[bool] = None
    details: Optional[Union[Dict[str, Any], str]] = None

    @validator('details', pre=True)
    def parse_details(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except (ValueError, TypeError):
                return {"raw_content": v}
        return v

    class Config:
        from_attributes = True


class PromptAuditRequest(BaseModel):
    model_preset_id: Optional[int] = Field(default=None, gt=0)
    config_overrides: Optional[Dict[str, str]] = None
    step_mode_override: Optional[str] = None
    questionnaire_type: Optional[str] = None
    language: Optional[str] = "it"
    phase: Optional[str] = None
    mode: str = "generic"
    use_phase_prompt: bool = False
    message: str = ""
    scores_context: str = ""
    session_id: Optional[str] = None
    counselor_id: Optional[int] = None
    max_tokens: Optional[int] = None
    response_length: Optional[Literal["short", "medium", "long"]] = None
    response_format: ResponseFormat = "standard"
    guided_path: Literal["complete", "essential"] = "complete"
    supports_explorations: bool = False
    exploration: Optional[Exploration] = None
    conversation_id: Optional[str] = None
    idea_variant: Optional[str] = None
    idea_budget: Optional[int] = None
    retrieval_context: Optional[Dict[str, Any]] = None
    journey_context: Optional[str] = None
    include_knowledge: bool = True
    include_history: bool = False
    component_flags: Optional[Dict[str, Any]] = None


class PromptAuditMatrixRequest(BaseModel):
    questionnaire_type: str = "QSA"
    language: Optional[str] = "it"
    counselor_ids: Optional[List[int]] = None
    scores_context: str = ""
    include_knowledge: bool = False
    max_tokens: Optional[int] = 700

# Survey
# GuidedStep
class GuidedStepBase(BaseModel):
    id: str
    sort_order: int
    label: str
    label_i18n: Optional[Dict[str, str]] = None
    prompt: str
    system_prompt_mode: str = "generic"
    color_theme: str = "blue"
    questionnaire_type: str = "QSA"

class GuidedStepCreate(GuidedStepBase):
    pass

class GuidedStepUpdate(BaseModel):
    label: Optional[str] = None
    label_i18n: Optional[Dict[str, str]] = None
    prompt: Optional[str] = None
    system_prompt_mode: Optional[str] = None
    color_theme: Optional[str] = None

class GuidedStepResponse(GuidedStepBase):
    component_defaults: Optional[Dict[str, Any]] = None
    # Chiave del prompt di sistema risolta come a runtime (chat_logic.guided_step_system_prompt_key).
    system_prompt_key: Optional[str] = None

    class Config:
        from_attributes = True

class GuidedStepModeResponse(BaseModel):
    mode: str
    system_prompt_key: Optional[str] = None

class ReorderItem(BaseModel):
    id: str
    sort_order: int

# Survey
class SurveyCreate(BaseModel):
    eta: Optional[str] = None
    sesso: Optional[str] = None
    istruzione: Optional[str] = None
    tipo_istituto: Optional[str] = None
    provenienza: Optional[str] = None
    area_studio: Optional[str] = None
    paese: Optional[str] = None
    
    q_utile: Optional[int] = None
    q_pertinente: Optional[int] = None
    q_chiaro: Optional[int] = None
    q_dettaglio: Optional[int] = None
    q_facile: Optional[int] = None
    q_veloce: Optional[int] = None
    q_fiducia: Optional[int] = None
    q_riflettere: Optional[int] = None
    q_coinvolgente: Optional[int] = None
    q_consiglierei: Optional[int] = None

    strumenti_utilizzati: Optional[List[str]] = None
    counselor_utilizzato: Optional[str] = None
    feedback_aperto: Optional[str] = None

class SurveyResponseSchema(SurveyCreate):
    id: int
    submitted_at: datetime
    
    class Config:
        from_attributes = True


class StrategyFeedbackCreate(BaseModel):
    strategy_ids: List[str] = Field(default_factory=list)
    response_id: Optional[str] = None
    questionnaire_type: Optional[str] = None
    phase: Optional[str] = None
    language: Optional[str] = None
    helpful: bool


# Provenance describes how data reached CounselorBot and is assigned by the server.
RESULT_PROVENANCE_FIELDS = ("source", "capture_method", "source_system", "source_record_id")


class ServerAssignedProvenance(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def reject_client_provenance(cls, data):
        if isinstance(data, dict) and any(key in data for key in RESULT_PROVENANCE_FIELDS):
            raise ValueError("Result provenance is assigned by the server")
        return data


# QuestionnaireResult
class QuestionnaireResultCreate(ServerAssignedProvenance):
    session_id: str
    questionnaire_type: str
    scores: Optional[Dict[str, Any]] = None
    username: Optional[str] = None
    administration_plan_id: Optional[int] = None
    research_contact_id: Optional[int] = None
    # Local institution verification grant; validated, never stored.
    institution_grant: Optional[str] = None

    @model_validator(mode='before')
    @classmethod
    def canonical_profile(cls, data):
        if isinstance(data, dict):
            code = str(data.get('questionnaire_type', '')).upper()
            if code in ('QPCS', 'QPCC'):
                from . import qpcs, qpcc
                (qpcs if code == 'QPCS' else qpcc).validate_scores(data.get('scores'))
        return data


class QuestionnaireResultResponse(BaseModel):
    source: str = "in-app"
    capture_method: str = "legacy_unknown"
    source_system: Optional[str] = None
    source_record_id: Optional[str] = None
    locale: Optional[str] = None
    id: int
    session_id: str
    questionnaire_type: str
    scores: Optional[Union[Dict[str, Any], str]] = None
    username: Optional[str] = None
    administration_plan_id: Optional[int] = None
    research_contact_id: Optional[int] = None
    submitted_at: datetime

    @validator('scores', pre=True)
    def parse_scores(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except (ValueError, TypeError):
                return {"raw": v}
        return v

    class Config:
        from_attributes = True


class ValidationResponseResponse(BaseModel):
    id: int
    session_id: str
    instrument_code: str
    locale: str
    version_label: str
    answers: Optional[Union[Dict[str, Any], str]] = None
    factor_scores: Optional[Union[Dict[str, Any], str]] = None
    response_metadata: Optional[Union[Dict[str, Any], str]] = None
    username: Optional[str] = None
    administration_plan_id: Optional[int] = None
    research_contact_id: Optional[int] = None
    duration_seconds: Optional[int] = None
    submitted_at: datetime

    @validator('answers', 'factor_scores', 'response_metadata', pre=True)
    def parse_json_fields(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except (ValueError, TypeError):
                return {"raw": v}
        return v

    class Config:
        from_attributes = True


class ValidationSummaryResponse(BaseModel):
    total: int
    by_locale: Dict[str, int]
    by_version: Dict[str, int]
    latest_submitted_at: Optional[datetime] = None


class TrainingExampleBase(BaseModel):
    instrument_code: str = "QSA"
    locale: str = "it"
    phase: str
    step_label: Optional[str] = None
    scores: Optional[Dict[str, Any]] = None
    scores_context: str
    student_message: str
    assistant_answer: str
    status: str = "pending"
    review_notes: Optional[str] = None
    auto_score: Optional[Dict[str, Any]] = None
    source: str = "manual"


class TrainingExampleCreate(TrainingExampleBase):
    pass


class TrainingExampleUpdate(BaseModel):
    assistant_answer: Optional[str] = None
    status: Optional[str] = None
    review_notes: Optional[str] = None


class TrainingGenerateRequest(BaseModel):
    instrument_code: str = "QSA"
    locale: str = "it"
    phase: str
    count: int = Field(default=5, ge=1, le=50)


class TrainingSummaryResponse(BaseModel):
    total: int
    by_status: Dict[str, int]
    by_locale: Dict[str, int]
    by_phase: Dict[str, int]


class TrainingExampleResponse(TrainingExampleBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    @validator('scores', 'auto_score', pre=True)
    def parse_training_json_fields(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except (ValueError, TypeError):
                return {"raw": v}
        return v

    class Config:
        from_attributes = True


class ResearchContactBase(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    institution: Optional[str] = None
    role: Optional[str] = None
    notes: Optional[str] = None
    is_active: bool = True


class ResearchContactCreate(ResearchContactBase):
    code: Optional[str] = None


class ResearchContactUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    institution: Optional[str] = None
    role: Optional[str] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class ResearchContactResponse(ResearchContactBase):
    id: int
    code: str
    source: str = "manual"
    ext_username: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AdministrationPlanResearcherInput(BaseModel):
    research_contact_id: Optional[int] = None
    external_name: Optional[str] = None


class AdministrationPlanResearcherResponse(BaseModel):
    id: int
    research_contact_id: Optional[int] = None
    external_name: Optional[str] = None
    name: str
    email: Optional[str] = None
    institution: Optional[str] = None


class AdministrationPlanBase(BaseModel):
    title: str
    instrument_code: str = "QSA"
    group_id: Optional[int] = None
    locale: str = "en"
    school_level: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    location: Optional[str] = None
    notes: Optional[str] = None
    status: str = "planned"
    researchers: List[AdministrationPlanResearcherInput] = Field(default_factory=list)
    institution_id: Optional[int] = None
    # Legacy credential fields are accepted only to be rejected without echo:
    # the institute is the single credential source.
    institution_code: Any = None
    institution_password: Any = None


class AdministrationPlanCreate(AdministrationPlanBase):
    code: Optional[str] = None


class AdministrationPlanUpdate(BaseModel):
    title: Optional[str] = None
    school_level: Optional[str] = None
    instrument_code: Optional[str] = None
    group_id: Optional[int] = None
    locale: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    location: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None
    researchers: Optional[List[AdministrationPlanResearcherInput]] = None
    institution_id: Optional[int] = None
    revision: int = Field(ge=1)
    institution_code: Any = None
    institution_password: Any = None


class AdministrationPlanReplace(BaseModel):
    revision: int = Field(ge=1)
    replacement: AdministrationPlanCreate


class AdministrationPlanResponse(BaseModel):
    id: int
    code: str
    title: str
    instrument_code: str
    group_id: Optional[int] = None
    group_name: Optional[str] = None
    locale: str
    school_level: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    location: Optional[str] = None
    notes: Optional[str] = None
    status: str
    institution_id: Optional[int] = None
    institution_name: Optional[str] = None
    institution_code: Optional[str] = None
    delivery_mode: str = "in_app"
    institution_credentials_configured: bool = False
    institution_link_state: str = "unlinked"
    reconciliation_reason: Optional[str] = None
    legacy_institution_code: Optional[str] = None
    revision: int = 1
    created_by_username: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    researchers: List[AdministrationPlanResearcherResponse] = Field(default_factory=list)
    responses_count: int = 0


class AdministrationPlanResponsesResponse(BaseModel):
    plan: AdministrationPlanResponse
    questionnaire_results: List[QuestionnaireResultResponse]
    validation_responses: List[ValidationResponseResponse]


# --- Domande suggerite dell'assistente docenti ---

class AssistantQuestionBase(BaseModel):
    topic: str
    language: str = "it"
    text: str
    sort_order: int = 0
    is_active: bool = True


class AssistantQuestionCreate(AssistantQuestionBase):
    pass


class AssistantQuestionUpdate(BaseModel):
    topic: Optional[str] = None
    language: Optional[str] = None
    text: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None


class AssistantQuestionResponse(AssistantQuestionBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# --- Catalogo strumenti (item + regole di scala) ---

class InstrumentBase(BaseModel):
    code: str
    name_it: Optional[str] = None
    name_en: Optional[str] = None
    name_es: Optional[str] = None
    name_sv: Optional[str] = None
    name_i18n: Optional[Dict[str, Any]] = None
    response_scale_min: int = 1
    response_scale_max: int = 4
    response_labels: Optional[Dict[str, Any]] = None
    report_scale_type: str = "stanine"
    status: str = "experimental"
    is_active: bool = False
    tool_category: str = "guided"
    description_i18n: Optional[Dict[str, Any]] = None
    target_audience: str = "student"
    icon: str = "compass"
    color_theme: str = "blue"
    interview_mode: str = "interactive"


class InstrumentCreate(InstrumentBase):
    pass


class InstrumentUpdate(BaseModel):
    name_it: Optional[str] = None
    name_en: Optional[str] = None
    name_es: Optional[str] = None
    name_sv: Optional[str] = None
    name_i18n: Optional[Dict[str, Any]] = None
    response_scale_min: Optional[int] = None
    response_scale_max: Optional[int] = None
    response_labels: Optional[Dict[str, Any]] = None
    report_scale_type: Optional[str] = None
    status: Optional[str] = None
    is_active: Optional[bool] = None
    tool_category: Optional[str] = None
    description_i18n: Optional[Dict[str, Any]] = None
    target_audience: Optional[str] = None
    icon: Optional[str] = None
    color_theme: Optional[str] = None
    interview_mode: Optional[str] = None


class InstrumentResponse(InstrumentBase):
    class Config:
        from_attributes = True


class FactorBase(BaseModel):
    instrument_code: str
    code: str
    sort_order: int = 0
    dimension: Optional[str] = None
    orientation: str = "resource"
    is_interpretation_inverted: bool = False
    label_it: Optional[str] = None
    label_en: Optional[str] = None
    label_es: Optional[str] = None
    label_sv: Optional[str] = None
    description_it: Optional[str] = None
    description_en: Optional[str] = None
    description_es: Optional[str] = None
    description_sv: Optional[str] = None
    label_i18n: Optional[Dict[str, Any]] = None
    description_i18n: Optional[Dict[str, Any]] = None


class FactorCreate(FactorBase):
    pass


class FactorUpdate(BaseModel):
    code: Optional[str] = None
    sort_order: Optional[int] = None
    dimension: Optional[str] = None
    orientation: Optional[str] = None
    is_interpretation_inverted: Optional[bool] = None
    label_it: Optional[str] = None
    label_en: Optional[str] = None
    label_es: Optional[str] = None
    label_sv: Optional[str] = None
    description_it: Optional[str] = None
    description_en: Optional[str] = None
    description_es: Optional[str] = None
    description_sv: Optional[str] = None
    label_i18n: Optional[Dict[str, Any]] = None
    description_i18n: Optional[Dict[str, Any]] = None


class FactorResponse(FactorBase):
    id: int

    class Config:
        from_attributes = True


class ItemBase(BaseModel):
    instrument_code: str
    item_number: int
    sort_order: int = 0
    factor_code: Optional[str] = None
    reverse_scoring: bool = False
    text_it: Optional[str] = None
    text_en: Optional[str] = None
    text_es: Optional[str] = None
    text_sv: Optional[str] = None
    text_i18n: Optional[Dict[str, Any]] = None
    active: bool = True


class ItemCreate(ItemBase):
    pass


class ItemUpdate(BaseModel):
    item_number: Optional[int] = None
    sort_order: Optional[int] = None
    factor_code: Optional[str] = None
    reverse_scoring: Optional[bool] = None
    text_it: Optional[str] = None
    text_en: Optional[str] = None
    text_es: Optional[str] = None
    text_sv: Optional[str] = None
    text_i18n: Optional[Dict[str, Any]] = None
    active: Optional[bool] = None


class ItemResponse(ItemBase):
    id: int

    class Config:
        from_attributes = True


class NormThresholdBase(BaseModel):
    instrument_code: str
    locale: str = "en"
    factor_code: str
    raw_min: int
    raw_max: int
    stanine: int
    norm_set_label: Optional[str] = None
    status: str = "provisional"


class NormThresholdCreate(NormThresholdBase):
    pass


class NormThresholdResponse(NormThresholdBase):
    id: int

    class Config:
        from_attributes = True


class ContentLanguageVersionResponse(BaseModel):
    """Stato di certificazione di un contenuto in una lingua."""

    id: int
    content_type: str
    content_key: str
    locale: str
    status: str
    source: Optional[str] = None
    version_label: Optional[str] = None
    approved_by: Optional[str] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True


class ContentVersionPromoteRequest(BaseModel):
    target_status: str


class ScoreRequest(ServerAssignedProvenance):
    session_id: str
    locale: str
    answers: Dict[int, int]
    save: bool = True
    save_validation: bool = False
    version_label: Optional[str] = "draft"
    response_metadata: Optional[Dict[str, Any]] = None
    duration_seconds: Optional[int] = None
    # Local institution verification grant; validated, never stored.
    institution_grant: Optional[str] = None


# --- Learner profile (modello del discente auto-dichiarato) ---

LEARNER_PROFILE_FIELDS = ("context", "goal", "main_difficulty", "strengths", "weaknesses", "notes", "values", "gender", "age", "school_class", "school_year", "institution_slug")
LEARNER_PROFILE_MAX_FIELD_CHARS = 600


class LearnerProfileSave(BaseModel):
    """Bozza automatica o revisione esplicita, con soli campi noti e limitati."""
    context: Optional[str] = None
    goal: Optional[str] = None
    main_difficulty: Optional[str] = None
    strengths: Optional[str] = None
    weaknesses: Optional[str] = None
    notes: Optional[str] = None
    # «Cosa conta per me» (lotto C2): ponte verso gli Obiettivi, non entra nel
    # prompt della Bussola (fuori da LEARNER_PROFILE_LABELS, come institution_slug).
    values: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[str] = None
    school_class: Optional[str] = None
    school_year: Optional[str] = None
    # Scelto da un elenco chiuso, non digitato: e' la chiave con cui la
    # directory trova i referenti. Resta fuori da LEARNER_PROFILE_LABELS,
    # quindi non entra mai nel prompt.
    institution_slug: Optional[str] = None
    source: str = "manual"  # intake|session_start|session_end|orientation|manual
    session_id: Optional[str] = None
    save_mode: Literal["autosave", "manual"] = "manual"

    @validator("context", "goal", "main_difficulty", "strengths", "weaknesses", "notes", "values", "gender", "age", "school_class", "school_year", "institution_slug", pre=True)
    def _trim_and_cap(cls, v):
        if v is None:
            return None
        return str(v).strip()[:LEARNER_PROFILE_MAX_FIELD_CHARS]

    @validator("source")
    def _valid_source(cls, v):
        allowed = {"intake", "session_start", "session_end", "orientation", "manual"}
        return v if v in allowed else "manual"


class LearnerProfileResponse(BaseModel):
    id: int
    data: Dict[str, Any]
    source: str
    session_id: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# --- Taccuino del docente (auto-descrizione del ruolo) ---

TEACHER_PROFILE_FIELDS = (
    "subjects", "experience", "methodologies", "classes_overview",
    "formation_interests", "notes",
)
TEACHER_PROFILE_MAX_FIELD_CHARS = 600


class TeacherProfileSave(BaseModel):
    """Taccuino del docente: soli campi noti e limitati.

    Semplificato rispetto a LearnerProfileSave: nessun autosalvataggio, il
    salvataggio e' sempre esplicito e append-only."""
    subjects: Optional[str] = None          # discipline insegnate
    experience: Optional[str] = None        # anni di esperienza, percorsi
    methodologies: Optional[str] = None     # metodologie d'aula abituali
    classes_overview: Optional[str] = None  # classi e istituti di riferimento
    formation_interests: Optional[str] = None
    notes: Optional[str] = None

    @validator("subjects", "experience", "methodologies", "classes_overview", "formation_interests", "notes", pre=True)
    def _trim_and_cap(cls, v):
        if v is None:
            return None
        return str(v).strip()[:TEACHER_PROFILE_MAX_FIELD_CHARS]


# Profili studenti di prova del docente: stessi campi che il taccuino reale
# porta nel prompt (LEARNER_PROFILE_LABELS), stesso limite per campo.
PRACTICE_NOTEBOOK_FIELDS = (
    "age", "gender", "school_class", "school_year", "context", "goal",
    "main_difficulty", "strengths", "weaknesses", "notes",
)
PRACTICE_NOTEBOOK_TITLE_MAX_CHARS = 120


def _practice_notebook_data(value: Any) -> Dict[str, str]:
    """Solo campi noti, testo ripulito e limitato, vuoti scartati."""
    if not isinstance(value, dict):
        return {}
    data = {}
    for key in PRACTICE_NOTEBOOK_FIELDS:
        text = str(value.get(key) or "").strip()[:LEARNER_PROFILE_MAX_FIELD_CHARS]
        if text:
            data[key] = text
    return data


def normalize_practice_group_ids(value: Any) -> List[int]:
    """Id interi positivi, senza duplicati, nell'ordine dato."""
    ids: List[int] = []
    for item in value if isinstance(value, list) else []:
        try:
            group_id = int(item)
        except (TypeError, ValueError):
            continue
        if group_id > 0 and group_id not in ids:
            ids.append(group_id)
    return ids


class GoalTargetStudent(BaseModel):
    """Uno studente di una classe del docente, destinatario di un obiettivo docenza."""
    group_id: int = Field(gt=0)
    username: str = Field(min_length=1, max_length=255)


class PracticeNotebookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=PRACTICE_NOTEBOOK_TITLE_MAX_CHARS)
    data: Dict[str, str] = Field(default_factory=dict)
    group_ids: List[int] = Field(default_factory=list)

    @validator("group_ids", pre=True)
    def _clean_group_ids(cls, v):
        return normalize_practice_group_ids(v)

    @validator("title", pre=True)
    def _trim_title(cls, v):
        return str(v or "").strip()[:PRACTICE_NOTEBOOK_TITLE_MAX_CHARS]

    @validator("data", pre=True)
    def _known_fields(cls, v):
        return _practice_notebook_data(v)


class PracticeNotebookUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=PRACTICE_NOTEBOOK_TITLE_MAX_CHARS)
    data: Optional[Dict[str, str]] = None
    group_ids: Optional[List[int]] = None
    archived: Optional[bool] = None

    @validator("group_ids", pre=True)
    def _clean_group_ids(cls, v):
        return None if v is None else normalize_practice_group_ids(v)

    @validator("title", pre=True)
    def _trim_title(cls, v):
        return None if v is None else str(v).strip()[:PRACTICE_NOTEBOOK_TITLE_MAX_CHARS]

    @validator("data", pre=True)
    def _known_fields(cls, v):
        return None if v is None else _practice_notebook_data(v)


class PracticeNotebookClassUpdate(BaseModel):
    linked: bool


# Strumenti con punteggi per fattore (scala 1-9): gli unici con un profilo.
PRACTICE_RESULT_TYPES = {"QSA", "QSAr", "ZTPI", "QPCS", "QPCC", "QAP"}
PRACTICE_RESULT_MAX_FACTORS = 60


class PracticeResultCreate(BaseModel):
    questionnaire_type: str
    scores: Dict[str, float]
    source: Literal["manual", "generated", "chat"] = "manual"
    session_id: Optional[str] = Field(default=None, max_length=100)

    @validator("questionnaire_type")
    def _known_type(cls, v):
        if v not in PRACTICE_RESULT_TYPES:
            raise ValueError("unsupported questionnaire_type")
        return v

    @validator("scores")
    def _valid_scores(cls, v):
        if not v or len(v) > PRACTICE_RESULT_MAX_FACTORS:
            raise ValueError("scores required")
        clean = {}
        for code, value in v.items():
            code = str(code).strip()
            if not code or len(code) > 12 or not (1 <= float(value) <= 9):
                raise ValueError("invalid score")
            clean[code] = float(value)
        return clean

    @model_validator(mode='before')
    @classmethod
    def canonical_profile(cls, data):
        if isinstance(data, dict) and data.get('questionnaire_type') in ('QPCS', 'QPCC'):
            from . import qpcs, qpcc
            (qpcs if data['questionnaire_type'] == 'QPCS' else qpcc).validate_scores(data.get('scores'))
        return data


class PracticeResultUpdate(BaseModel):
    # Lo strumento e la provenienza restano quelli del profilo originale.
    scores: Dict[str, Annotated[float, Field(strict=True)]]

    _valid_scores = validator("scores", allow_reuse=True)(PracticeResultCreate._valid_scores.__func__)


class PracticeChatSummary(BaseModel):
    """Chat guidata in prova di un taccuino, aperta o conclusa (dai log dei turni)."""
    session_id: str
    questionnaire_type: Optional[str] = None
    started_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    turns: int = 0


class PracticeResultResponse(BaseModel):
    id: int
    notebook_id: int
    questionnaire_type: str
    scores: Dict[str, float]
    session_id: str
    source: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ClassPracticeNotebookResponse(BaseModel):
    id: int
    title: str
    data: Dict[str, str]

    @validator("data", pre=True)
    def _known_fields(cls, v):
        return _practice_notebook_data(v)

    class Config:
        from_attributes = True


class PracticeNotebookResponse(BaseModel):
    id: int
    title: str
    data: Dict[str, Any]
    group_ids: List[int] = Field(default_factory=list)
    archived_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @validator("group_ids", pre=True)
    def _stored_group_ids(cls, v):
        return normalize_practice_group_ids(v)

    class Config:
        from_attributes = True


class TeacherProfileResponse(BaseModel):
    id: int
    data: Dict[str, Any]
    source: str
    created_at: datetime

    class Config:
        from_attributes = True


LEARNER_REFLECTION_MAX_CHARS = 2000
BOOKLET_MAX_FIELD_CHARS = 2000


def _cap_json_strings(value: Any, limit: int = BOOKLET_MAX_FIELD_CHARS) -> Any:
    if isinstance(value, str):
        return value.strip()[:limit]
    if isinstance(value, list):
        return [_cap_json_strings(item, limit) for item in value]
    if isinstance(value, dict):
        return {str(key)[:120]: _cap_json_strings(item, limit) for key, item in value.items()}
    return value


class LearnerProfileReflectionCreate(BaseModel):
    note: str
    current_revision_id: Optional[int] = None
    previous_revision_id: Optional[int] = None
    session_id: Optional[str] = None

    @validator("note", pre=True)
    def _trim_note(cls, v):
        text = str(v or "").strip()[:LEARNER_REFLECTION_MAX_CHARS]
        if not text:
            raise ValueError("note is required")
        return text

    @validator("session_id", pre=True)
    def _trim_session_id(cls, v):
        if v is None:
            return None
        return str(v).strip()[:160] or None


class LearnerProfileReflectionResponse(BaseModel):
    id: int
    note: str
    current_revision_id: Optional[int] = None
    previous_revision_id: Optional[int] = None
    session_id: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class StudentBookletSave(BaseModel):
    data: Dict[str, Any] = Field(default_factory=dict)

    @validator("data", pre=True)
    def _trim_booklet_data(cls, v):
        if not isinstance(v, dict):
            return {}
        return _cap_json_strings(v)


class StudentBookletResponse(BaseModel):
    id: int
    username: str
    session_id: Optional[str] = None
    questionnaire_type: str
    data: Dict[str, Any]
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


PORTFOLIO_MAX_TITLE_CHARS = 200
PORTFOLIO_MAX_TEXT_CHARS = 4000
PORTFOLIO_MAX_SHORT_CHARS = 200


def _trim(value: Any, limit: int) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()[:limit]
    return text or None


class PortfolioItemCreate(BaseModel):
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    item_date: Optional[str] = None
    link: Optional[str] = None

    @validator("title", pre=True)
    def _trim_title(cls, v):
        text = str(v or "").strip()[:PORTFOLIO_MAX_TITLE_CHARS]
        if not text:
            raise ValueError("title is required")
        return text

    @validator("description", pre=True)
    def _trim_description(cls, v):
        return _trim(v, PORTFOLIO_MAX_TEXT_CHARS)

    @validator("category", "item_date", "link", pre=True)
    def _trim_short(cls, v):
        return _trim(v, PORTFOLIO_MAX_SHORT_CHARS)


class PortfolioItemUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    item_date: Optional[str] = None
    link: Optional[str] = None

    @validator("title", pre=True)
    def _trim_title(cls, v):
        return _trim(v, PORTFOLIO_MAX_TITLE_CHARS)

    @validator("description", pre=True)
    def _trim_description(cls, v):
        return _trim(v, PORTFOLIO_MAX_TEXT_CHARS)

    @validator("category", "item_date", "link", pre=True)
    def _trim_short(cls, v):
        return _trim(v, PORTFOLIO_MAX_SHORT_CHARS)


class PortfolioImage(BaseModel):
    id: str
    filename: Optional[str] = None


class PortfolioItemResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    item_date: Optional[str] = None
    link: Optional[str] = None
    images: List[PortfolioImage] = Field(default_factory=list)
    created_at: datetime
    updated_at: Optional[datetime] = None


# --- Sessioni guidate congelate ---

FROZEN_SESSION_TYPES = DynamicInstrumentSet(HISTORIC_INSTRUMENT_CODES)
FROZEN_SESSION_MAX_MESSAGES = 400
FROZEN_SESSION_MAX_CONTENT_CHARS = 20000
# Token del PDF del profilo salvato negli snapshot delle sessioni congelate
# prima della rimozione del workspace OpenCode: ancora accettato in lettura.
FROZEN_SESSION_PDF_TOKEN_RE = re.compile(r"^[a-f0-9]{32}$")


class GuidedCheckpoint(BaseModel):
    draft: str = Field(default="", max_length=20000)
    scroll_top: float = Field(default=0, ge=0)
    user_messages: int = Field(default=0, ge=0)
    advance_suggestion: bool = False


class FrozenExploration(BaseModel):
    origin_label: Optional[str] = Field(default=None, max_length=200)
    id: str = Field(min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9_-]+$")
    title: str = Field(min_length=1, max_length=200)
    origin_phase: str = Field(min_length=1, max_length=200)
    checkpoint: GuidedCheckpoint = Field(default_factory=GuidedCheckpoint)


class GuidedNavigation(BaseModel):
    visited: List[str] = Field(default_factory=list, max_length=200)
    completed: List[str] = Field(default_factory=list, max_length=200)
    agreement_accepted: bool = False
    active_exploration_id: Optional[str] = Field(default=None, max_length=100)
    explorations: List[FrozenExploration] = Field(default_factory=list, max_length=100)
    checkpoints: Dict[str, GuidedCheckpoint] = Field(default_factory=dict, max_length=200)


class FrozenSessionMessage(BaseModel):
    explorationId: Optional[str] = Field(default=None, max_length=100)
    phaseId: Optional[str] = Field(default=None, max_length=200)
    role: str
    content: str
    reasoning: Optional[str] = None
    strategyIds: Optional[List[str]] = None
    responseId: Optional[str] = None
    feedbackPhase: Optional[str] = None
    feedback: Optional[bool] = None

    @validator("content", pre=True)
    def _cap_content(cls, v):
        return str(v or "")[:FROZEN_SESSION_MAX_CONTENT_CHARS]

    @validator("reasoning", pre=True)
    def _cap_reasoning(cls, v):
        if v is None:
            return None
        return str(v)[:FROZEN_SESSION_MAX_CONTENT_CHARS]


class FrozenSessionCreate(BaseModel):
    guided_navigation: Optional[GuidedNavigation] = None
    session_id: str
    path_id: Optional[int] = Field(default=None, gt=0)
    path_step_id: Optional[int] = Field(default=None, gt=0)
    questionnaire_type: str
    messages: List[FrozenSessionMessage] = Field(default_factory=list)
    current_phase: str = Field(default="", max_length=200)
    scores: Dict[str, float] = Field(default_factory=dict)
    counselor_id: Optional[int] = None
    experience: Optional[str] = None
    locale: Optional[str] = Field(default=None, max_length=16)
    response_length: Optional[str] = None
    response_format: ResponseFormat = "standard"
    guided_path: Literal["complete", "essential"] = "complete"
    conversation_id: Optional[str] = None
    reasoning_effort: Optional[str] = None
    notebook_context: Optional[str] = None  # taccuino nel contesto: studente|docente|prova|nessuno
    practice_notebook_id: Optional[int] = None  # taccuino di prova scelto (solo con "practice")
    # Chat docenza: classi scelte per questa sessione. Solo id, mai un
    # permesso: il server li riverifica a ogni turno.
    group_ids: List[int] = Field(default_factory=list)
    # Chat docenza: per chi e' l'obiettivo, scelto prima della chat (#903).
    # Studenti delle classi del docente e suoi studenti di prova; il salvataggio
    # (dopo ogni turno) tiene solo quelli che il docente puo' ancora vedere.
    target_students: List[GoalTargetStudent] = Field(default_factory=list, max_length=200)
    target_practice_notebook_ids: List[int] = Field(default_factory=list)
    label: Optional[str] = Field(default=None, max_length=200)
    pdf_token: Optional[str] = None

    @validator("pdf_token", pre=True)
    def _known_pdf_token(cls, v):
        if v is None or v == "":
            return None
        text = str(v).strip()
        if not FROZEN_SESSION_PDF_TOKEN_RE.match(text):
            raise ValueError("unsupported pdf_token")
        return text

    @validator("session_id", pre=True)
    def _require_session_id(cls, v):
        text = str(v or "").strip()
        if not text:
            raise ValueError("session_id is required")
        return text

    @validator("notebook_context", pre=True)
    def _known_notebook_context(cls, v):
        return v if v in ("student", "teacher", "practice", "none") else None

    @validator("group_ids", "target_practice_notebook_ids", pre=True)
    def _clean_group_ids(cls, v):
        return normalize_practice_group_ids(v)

    @validator("questionnaire_type", pre=True)
    def _known_questionnaire(cls, v):
        text = str(v or "").strip()
        if text not in FROZEN_SESSION_TYPES:
            raise ValueError("unsupported questionnaire_type")
        return text

    @validator("messages")
    def _cap_messages(cls, v):
        if len(v) > FROZEN_SESSION_MAX_MESSAGES:
            raise ValueError("too many messages")
        return v


class FrozenSessionSummary(BaseModel):
    session_id: str
    path_id: Optional[int] = None
    path_step_id: Optional[int] = None
    questionnaire_type: str
    label: Optional[str] = None
    current_phase: str = ""
    experience: Optional[str] = None
    updated_at: Optional[datetime] = None
    # Taccuino di prova della sessione (solo in prova): l'area docente elenca
    # le chat di ciascuno studente simulato.
    practice_notebook_id: Optional[int] = None


class FrozenSessionDetail(FrozenSessionSummary):
    guided_navigation: Optional[GuidedNavigation] = None
    messages: List[FrozenSessionMessage] = Field(default_factory=list)
    scores: Dict[str, float] = Field(default_factory=dict)
    counselor_id: Optional[int] = None
    locale: Optional[str] = None
    response_length: Optional[str] = None
    response_format: ResponseFormat = "standard"
    guided_path: Literal["complete", "essential"] = "complete"
    conversation_id: Optional[str] = None
    reasoning_effort: Optional[str] = None
    notebook_context: Optional[str] = None
    group_ids: List[int] = Field(default_factory=list)
    target_students: List[GoalTargetStudent] = Field(default_factory=list)
    target_practice_notebook_ids: List[int] = Field(default_factory=list)
    pdf_token: Optional[str] = None


# --- Model presets (provider + modello + parametri riusabili) ---
class ModelPresetBase(BaseModel):
    name: str
    provider: str
    model: str
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    disable_thinking: bool = False
    reasoning_budget: Optional[int] = None
    reasoning_effort: Optional[Literal["minimal", "low", "medium", "high", "xhigh", "max"]] = None
    notes: Optional[str] = None
    is_active: bool = True


class ModelPresetCreate(ModelPresetBase):
    pass


class ModelPresetUpdate(BaseModel):
    name: Optional[str] = None
    provider: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    disable_thinking: Optional[bool] = None
    reasoning_budget: Optional[int] = None
    reasoning_effort: Optional[Literal["minimal", "low", "medium", "high", "xhigh", "max"]] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class ModelPresetResponse(ModelPresetBase):
    id: int
    created_at: datetime
    provider_configured: bool = False  # True se il provider ha una chiave attiva
    reasoning_mandatory: bool = False   # Il modello non accetta reasoning disattivato

    class Config:
        from_attributes = True


# --- Benchmark in-app ---
class BenchmarkStartRequest(BaseModel):
    preset_ids: List[int] = Field(default_factory=list)
    language: str = "it"


class BenchmarkRunResponse(BaseModel):
    id: int
    run_id: str
    status: str
    language: str
    created_by: Optional[str] = None
    presets: Optional[List[Dict[str, Any]]] = None
    summary: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None
    created_at: datetime
    finished_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# --- Counselor (persona configurabile) ---
class CounselorBase(BaseModel):
    slug: str
    name: str
    description: Optional[str] = None
    description_i18n: Optional[dict] = None
    tagline_i18n: Optional[dict] = None
    approach_categories: List[str] = Field(default_factory=list)
    avatar_url: Optional[str] = None
    voice_mapping: Optional[dict] = None
    persona: Optional[str] = None
    avatar: Optional[str] = None
    preset_id: Optional[int] = None
    questionnaire_types: Optional[List[str]] = None
    language: List[str] = ["*"]
    sort_order: int = 0
    is_active: bool = True
    show_in_assistant: bool = False
    assistant_audience: Optional[str] = None


class CounselorCreate(CounselorBase):
    pass


class CounselorUpdate(BaseModel):
    slug: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    description_i18n: Optional[dict] = None
    tagline_i18n: Optional[dict] = None
    approach_categories: Optional[List[str]] = None
    avatar_url: Optional[str] = None
    voice_mapping: Optional[dict] = None
    persona: Optional[str] = None
    avatar: Optional[str] = None
    preset_id: Optional[int] = None
    questionnaire_types: Optional[List[str]] = None
    language: Optional[List[str]] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None
    show_in_assistant: Optional[bool] = None
    assistant_audience: Optional[str] = None


class CounselorResponse(CounselorBase):
    id: int
    created_at: datetime
    # info derivata dal preset (comodita' per la UI admin)
    provider: Optional[str] = None
    model: Optional[str] = None

    class Config:
        from_attributes = True


class CounselorPublic(BaseModel):
    """Vista pubblica lato utente: modello visibile, nessun preset/persona."""
    id: int
    slug: str
    name: str
    description: Optional[str] = None
    tagline: Optional[str] = None
    tagline_i18n: Optional[dict] = None
    approach_categories: List[str] = Field(default_factory=list)
    avatar_url: Optional[str] = None
    approach_summary: Optional[str] = None
    voice_mapping: Optional[dict] = None
    avatar: Optional[str] = None
    questionnaire_types: Optional[List[str]] = None
    language: List[str] = ["*"]
    is_active: bool = True
    is_personal: bool = False
    show_in_assistant: bool = False
    assistant_audience: Optional[str] = None
    # "local" (Ollama/llama.cpp) | "external" (API a pagamento). Derivato dal preset.
    model_origin: Optional[str] = None
    # Nome del modello effettivamente usato: preset del counselor oppure
    # configurazione globale quando il counselor non ha un preset.
    model: Optional[str] = None
    # Adatto allo strumento chiesto in `?questionnaire_type=`. Senza quel
    # parametro sono adatti tutti. I non adatti non vengono nascosti: servono a
    # spiegare perche' quello scelto non va e quali si possono usare.
    suitable: bool = True
    # Il modello puo' ragionare: falso solo per le famiglie note come
    # non-reasoning. Serve a nascondere il selettore dove non farebbe nulla.
    reasoning_capable: bool = True
    # Il modello non permette di spegnere il reasoning (es. o-series su
    # OpenRouter): la UI lo dichiara e non offre «Nessuno» come se funzionasse.
    reasoning_mandatory: bool = False

    class Config:
        from_attributes = True


class CounselorRecommendationRequest(BaseModel):
    query: str = Field(..., description="Richiesta libera dell'utente sullo stile o approccio cercato")
    language: Optional[str] = Field(None, description="Lingua di preferenza (es. it, en)")
    questionnaire_type: Optional[str] = Field(None, description="Filtro/adattabilità strumento (es. QSA, ZTPI)")
    audience: Optional[str] = Field(None, description="Filtro audience: studente o docente")


class CounselorRecommendationResponse(BaseModel):
    counselor: Optional[CounselorPublic] = None
    confidence: float = 0.0
    explanation: str = ""
    matched_categories: List[str] = Field(default_factory=list)
    match_reasons: List[str] = Field(default_factory=list)
    alternatives: List[CounselorPublic] = Field(default_factory=list)


# --- Strategie RAG approvate (admin, override DB del Markdown versionato) ---
class ApprovedStrategyBase(BaseModel):
    id: str
    status: str = "draft"
    questionnaires: List[str] = Field(default_factory=list)
    keywords: Optional[str] = None
    texts: Dict[str, str] = Field(default_factory=dict)


class ApprovedStrategyCreate(ApprovedStrategyBase):
    pass


class ApprovedStrategyUpdate(BaseModel):
    id: Optional[str] = None
    status: Optional[str] = None
    questionnaires: Optional[List[str]] = None
    keywords: Optional[str] = None
    texts: Optional[Dict[str, str]] = None


class ApprovedStrategiesList(BaseModel):
    source: str
    strategies: List[ApprovedStrategyBase]


# --- Catalogo strategie certificate (admin) ---
class CertifiedStrategyBase(BaseModel):
    slug: str
    name_it: Optional[str] = None
    name_en: Optional[str] = None
    name_es: Optional[str] = None
    name_sv: Optional[str] = None
    recommended_when_it: Optional[str] = None
    recommended_when_en: Optional[str] = None
    recommended_when_es: Optional[str] = None
    recommended_when_sv: Optional[str] = None
    description_it: Optional[str] = None
    description_en: Optional[str] = None
    description_es: Optional[str] = None
    description_sv: Optional[str] = None
    name_i18n: Optional[Dict[str, str]] = None
    recommended_when_i18n: Optional[Dict[str, str]] = None
    description_i18n: Optional[Dict[str, str]] = None
    factor_codes: Optional[List[str]] = None
    match_mode: str = "any"  # any | all
    questionnaire_types: Optional[List[str]] = None
    keywords: Optional[str] = None
    status: str = "draft"  # draft | certified
    certified_by: Optional[str] = None
    source_reference: Optional[str] = None
    sort_order: int = 0
    is_active: bool = True



# --- Catalogo letture certificate ---------------------------------------------

class CertifiedReadingBase(BaseModel):
    slug: str
    kind: str = "essay"
    title: str
    original_title: Optional[str] = None
    creators: Optional[List[str]] = None
    year: Optional[int] = None
    publisher: Optional[str] = None
    identifiers: Optional[Dict[str, Any]] = None
    themes: Optional[List[str]] = None
    factor_codes: Optional[List[str]] = None
    questionnaire_types: Optional[List[str]] = None
    audience: Optional[List[str]] = None
    available_languages: Optional[List[str]] = None
    summary_i18n: Optional[Dict[str, str]] = None
    why_i18n: Optional[Dict[str, str]] = None
    synopsis_i18n: Optional[Dict[str, str]] = None
    synopsis_source: Optional[Dict[str, Any]] = None
    is_sensitive: bool = False
    content_warning: Optional[str] = None
    where_to_find: Optional[str] = None
    source_reference: Optional[str] = None
    certified_by: Optional[str] = None
    status: str = "draft"
    is_active: bool = True
    sort_order: int = 0


class CertifiedReadingCreate(CertifiedReadingBase):
    pass


class CertifiedReadingUpdate(BaseModel):
    kind: Optional[str] = None
    title: Optional[str] = None
    original_title: Optional[str] = None
    creators: Optional[List[str]] = None
    year: Optional[int] = None
    publisher: Optional[str] = None
    identifiers: Optional[Dict[str, Any]] = None
    themes: Optional[List[str]] = None
    factor_codes: Optional[List[str]] = None
    questionnaire_types: Optional[List[str]] = None
    audience: Optional[List[str]] = None
    available_languages: Optional[List[str]] = None
    summary_i18n: Optional[Dict[str, str]] = None
    why_i18n: Optional[Dict[str, str]] = None
    synopsis_i18n: Optional[Dict[str, str]] = None
    synopsis_source: Optional[Dict[str, Any]] = None
    is_sensitive: Optional[bool] = None
    content_warning: Optional[str] = None
    where_to_find: Optional[str] = None
    source_reference: Optional[str] = None
    certified_by: Optional[str] = None
    status: Optional[str] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None


class CertifiedReadingResponse(CertifiedReadingBase):
    id: int
    verification: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True

class CertifiedStrategyCreate(CertifiedStrategyBase):
    pass


class CertifiedStrategyUpdate(BaseModel):
    slug: Optional[str] = None
    name_it: Optional[str] = None
    name_en: Optional[str] = None
    name_es: Optional[str] = None
    name_sv: Optional[str] = None
    recommended_when_it: Optional[str] = None
    recommended_when_en: Optional[str] = None
    recommended_when_es: Optional[str] = None
    recommended_when_sv: Optional[str] = None
    description_it: Optional[str] = None
    description_en: Optional[str] = None
    description_es: Optional[str] = None
    description_sv: Optional[str] = None
    name_i18n: Optional[Dict[str, str]] = None
    recommended_when_i18n: Optional[Dict[str, str]] = None
    description_i18n: Optional[Dict[str, str]] = None
    factor_codes: Optional[List[str]] = None
    match_mode: Optional[str] = None
    questionnaire_types: Optional[List[str]] = None
    keywords: Optional[str] = None
    status: Optional[str] = None
    certified_by: Optional[str] = None
    source_reference: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None


class CertifiedStrategyResponse(CertifiedStrategyBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# --- Domande suggerite per gli step della chat guidata (admin) ---
class GuidedStepQuestionBase(BaseModel):
    questionnaire_type: str
    step_id: str
    language: str = "it"
    text: str
    sort_order: int = 0
    is_active: bool = True


class GuidedStepQuestionCreate(GuidedStepQuestionBase):
    pass


class GuidedStepQuestionUpdate(BaseModel):
    questionnaire_type: Optional[str] = None
    step_id: Optional[str] = None
    language: Optional[str] = None
    text: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None


class GuidedStepQuestionResponse(GuidedStepQuestionBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TeacherNoteCreate(BaseModel):
    """Nota o messaggio del docente per uno studente del piano."""
    username: str
    text: str
    visible_to_student: bool = False


class GroupJoinRequest(BaseModel):
    """Codice del gruppo (piano) dall'invito del docente."""
    code: str


class GroupInvitationCreate(BaseModel):
    """Email of the student the teacher invites to the class (#836)."""
    email: str


class TeacherInvitationCreate(BaseModel):
    """Email and role of the colleague invited to the class (co_teacher | tutor)."""
    email: str
    role: str = "co_teacher"


class GroupAccessRequestCreate(BaseModel):
    """Class code used by a teacher to ask the owner for access (#1086)."""
    code: str


class GroupAccessRequestDecision(BaseModel):
    """Role granted on approval; defaults to co_teacher like email invitations."""
    role: str = "co_teacher"


class ClassForumOptions(BaseModel):
    """Both forum options are sent together (F3, #104)."""
    model_config = {"extra": "forbid"}

    students_can_open: StrictBool
    premoderation: StrictBool


class ClassSettingsReason(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=500)

    @validator("reason")
    def validate_settings_reason(cls, value):
        if value and re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", value):
            raise ValueError("Control characters are not allowed")
        return value


class ClassSettingsUpdate(ClassSettingsReason):
    """Tool/counselor choices and, from F3, forum options; admin locks (#109) win."""
    model_config = {"extra": "forbid"}

    revision: int = Field(ge=1, strict=True)
    disabled_tool_keys: List[str]
    disabled_counselor_ids: Optional[List[StrictInt]] = None
    default_counselor_id: Optional[int] = Field(default=None, strict=True)
    forum: Optional[ClassForumOptions] = None
    students_personal_ai: Optional[StrictBool] = None  # #217
    # Docente: formato e lunghezza predefiniti delle risposte in classe (#docente-format).
    response_format: Optional[ResponseFormat] = None
    response_length: Optional[Literal["short", "medium", "long"]] = None
    response_reasoning: Optional[Literal["off", "standard", "deep"]] = None
    allow_student_response_format: Optional[StrictBool] = None
    allow_student_response_length: Optional[StrictBool] = None
    allow_student_response_reasoning: Optional[StrictBool] = None


class ClassSettingsLockTarget(ClassSettingsReason):
    """Admin lock/unlock target (#109)."""
    model_config = {"extra": "forbid"}

    target_kind: Literal["tool", "counselor", "forum_option"]
    target_id: str = Field(min_length=1, max_length=100)


class ClassSettingsLock(ClassSettingsLockTarget):
    state: bool = Field(strict=True)


class StudentGroupCreate(BaseModel):
    """Classe/gruppo di studenti del docente."""
    name: str
    code: Optional[str] = None
    school: Optional[str] = None
    school_level: Optional[str] = None
    institution_id: Optional[int] = None
    # Contesto classe per la chat guidata (vedi StudentGroup nel modello).
    description: Optional[str] = None
    methodologies: Optional[str] = None
    context_visible_to_students: Optional[bool] = None
    image_url: Optional[str] = None


class StudentGroupUpdate(BaseModel):
    name: Optional[str] = None
    is_active: Optional[bool] = None
    school: Optional[str] = None
    school_level: Optional[str] = None
    institution_id: Optional[int] = None
    description: Optional[str] = None
    methodologies: Optional[str] = None
    context_visible_to_students: Optional[bool] = None
    image_url: Optional[str] = None


class GroupShareCreate(BaseModel):
    """Condivisione di una classe con un altro utente."""
    shared_with_username: str
    role: str = "co_teacher"


class GroupShareRoleUpdate(BaseModel):
    """Cambio del ruolo di una condivisione esistente (proprietario/admin)."""
    role: str


class GroupShareResponse(BaseModel):
    id: int
    group_id: int
    shared_with_username: str
    granted_by_username: str
    role: str = "co_teacher"
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# --- Skill della chat (admin) ---
class SkillBase(BaseModel):
    slug: str
    name: str
    description: Optional[str] = None
    instructions_i18n: Optional[dict] = None
    conditions: Optional[dict] = None
    handler: Optional[str] = None
    handler_params: Optional[dict] = None
    routing: str = "optional"
    slot: str = "knowledge"
    max_chars: int = 1400
    sort_order: int = 0
    is_active: bool = True
    status: str = "draft"


class SkillCreate(SkillBase):
    pass


class SkillUpdate(BaseModel):
    slug: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    instructions_i18n: Optional[dict] = None
    conditions: Optional[dict] = None
    handler: Optional[str] = None
    handler_params: Optional[dict] = None
    routing: Optional[str] = None
    slot: Optional[str] = None
    max_chars: Optional[int] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None
    status: Optional[str] = None


class SkillResponse(SkillBase):
    id: int
    # Skill di serie: si disattiva, non si cancella, e lo slug non cambia.
    builtin: bool = False

    class Config:
        from_attributes = True


class StepSkillEntry(BaseModel):
    questionnaire_type: str
    step_id: str
    skill_id: int
    sort_order: int = 0
    enabled: bool = True
    override_params: Optional[dict] = None


class StepSkillMap(BaseModel):
    questionnaire_type: str
    entries: List[StepSkillEntry]


class SkillPreviewRequest(BaseModel):
    questionnaire_type: str
    step_id: Optional[str] = None
    language: str = "it"
    scores_context: str = ""
    message: str = ""
    # Skill da provare anche se in bozza, spenta o non agganciata.
    include_skill_id: Optional[int] = None
    # Versione non salvata (wizard): con `include_skill_id` sostituisce quella salvata.
    draft: Optional[SkillBase] = None


class SkillPreviewResponse(BaseModel):
    engine_enabled: bool
    intent: str = ""
    blocks: dict
    ids: dict
    trace: List[dict]
    # Flag dei componenti del prompt con cui la chat prepara questo turno.
    component_flags: dict = {}
    # Per ogni skill resa: slot e se il testo arriva davvero nel prompt finale.
    delivery: List[dict] = []


# --- Istituti, referenti ed eventi di orientamento ---

class InstitutionBase(BaseModel):
    slug: str
    name: str
    kind: str = "school"          # school | university
    website_url: Optional[str] = None
    orientation_page_url: Optional[str] = None
    is_active: bool = True
    institution_code: Optional[str] = Field(default=None, max_length=50, pattern=r"^[A-Za-z0-9-]+$")
    # hashed_password never enters payloads or responses.


class InstitutionCreate(InstitutionBase):
    pass


class InstitutionUpdate(BaseModel):
    name: Optional[str] = None
    kind: Optional[str] = None
    website_url: Optional[str] = None
    orientation_page_url: Optional[str] = None
    is_active: Optional[bool] = None
    institution_code: Optional[str] = Field(default=None, max_length=50, pattern=r"^[A-Za-z0-9-]+")


class InstitutionResponse(InstitutionBase):
    needs_admin_review: bool = False
    id: int
    # Readiness only: neither the password nor its hash is ever serialized.
    credentials_configured: bool = False

    class Config:
        from_attributes = True


class InstitutionPublic(BaseModel):
    """Quel che uno studente puo' vedere per scegliere il proprio istituto."""
    id: int
    slug: str
    name: str
    kind: str
    website_url: Optional[str] = None
    orientation_page_url: Optional[str] = None

    class Config:
        from_attributes = True


class OrientationReferralBase(BaseModel):
    slug: str
    institution_id: Optional[int] = None
    role_label_i18n: Dict[str, str]
    person_name: Optional[str] = None
    needs: Optional[List[str]] = None
    audience: Optional[List[str]] = None
    questionnaire_types: Optional[List[str]] = None
    contact_channel: Optional[Dict[str, Any]] = None
    what_for_i18n: Optional[Dict[str, str]] = None
    how_to_reach_i18n: Optional[Dict[str, str]] = None
    source_reference: Optional[str] = None
    certified_by: Optional[str] = None
    status: str = "draft"
    is_active: bool = True
    sort_order: int = 0


class OrientationReferralCreate(OrientationReferralBase):
    pass


class OrientationReferralUpdate(BaseModel):
    institution_id: Optional[int] = None
    role_label_i18n: Optional[Dict[str, str]] = None
    person_name: Optional[str] = None
    needs: Optional[List[str]] = None
    audience: Optional[List[str]] = None
    questionnaire_types: Optional[List[str]] = None
    contact_channel: Optional[Dict[str, Any]] = None
    what_for_i18n: Optional[Dict[str, str]] = None
    how_to_reach_i18n: Optional[Dict[str, str]] = None
    source_reference: Optional[str] = None
    certified_by: Optional[str] = None
    status: Optional[str] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None


class OrientationReferralResponse(OrientationReferralBase):
    id: int

    class Config:
        from_attributes = True


class OrientationEventBase(BaseModel):
    slug: str
    institution_id: Optional[int] = None
    kind: str = "open-day"
    title_i18n: Dict[str, str]
    summary_i18n: Optional[Dict[str, str]] = None
    starts_at: datetime
    ends_at: datetime
    registration_deadline: Optional[datetime] = None
    page_url: Optional[str] = None
    location: Optional[str] = None
    is_online: bool = False
    needs: Optional[List[str]] = None
    audience: Optional[List[str]] = None
    status: str = "draft"
    is_active: bool = True
    sort_order: int = 0


class OrientationEventCreate(OrientationEventBase):
    pass


class OrientationEventUpdate(BaseModel):
    institution_id: Optional[int] = None
    kind: Optional[str] = None
    title_i18n: Optional[Dict[str, str]] = None
    summary_i18n: Optional[Dict[str, str]] = None
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None
    registration_deadline: Optional[datetime] = None
    page_url: Optional[str] = None
    location: Optional[str] = None
    is_online: Optional[bool] = None
    needs: Optional[List[str]] = None
    audience: Optional[List[str]] = None
    status: Optional[str] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None


class OrientationEventResponse(OrientationEventBase):
    id: int

    class Config:
        from_attributes = True


class OrientationInstitutionDirectory(BaseModel):
    institution: InstitutionPublic
    categories: List[Dict[str, Any]] = Field(default_factory=list)
    referrals: List[Dict[str, Any]] = Field(default_factory=list)
    events: List[Dict[str, Any]] = Field(default_factory=list)


class OrientationDirectoryResponse(BaseModel):
    """Quel che la pagina dell'area personale mostra allo studente."""
    institution_groups: List[OrientationInstitutionDirectory] = Field(default_factory=list)
    institution: Optional[InstitutionPublic] = None
    referrals: List[Dict[str, Any]] = Field(default_factory=list)
    events: List[Dict[str, Any]] = Field(default_factory=list)


# ==============================================================================
# Percorsi di classe (Class paths) — Issue #96 / Epic #87
# ==============================================================================


class PathStepFields(BaseModel):
    model_config = {"extra": "forbid"}
    id: Optional[int] = Field(default=None, gt=0)
    title: Optional[str] = None
    instructions: Optional[str] = None
    due_date: Optional[date] = None
    # Informational only; coexists with due_date and never limits access.
    scheduled_date: Optional[date] = None


class ClassPathStepInput(PathStepFields):
    step_type: Literal["tool"] = "tool"
    tool_key: str = Field(min_length=1)


class GuidedChatPathStepInput(PathStepFields):
    """A standalone guided chat (#177), e.g. SAVICKAS; questionnaires go through an administration."""
    step_type: Literal["guided_chat"]
    tool_key: str = Field(min_length=1)


class AdministrationPathStepInput(PathStepFields):
    step_type: Literal["questionnaire_administration"]
    administration_plan_id: int = Field(gt=0)
    # Explicit replacement archives the omitted source administration on save.
    replaces_step_id: Optional[int] = Field(default=None, gt=0)


class GuidedResultsChatStepInput(PathStepFields):
    step_type: Literal["guided_results_chat"]
    results_step_id: Optional[int] = Field(default=None, gt=0)
    # A questionnaire data source in this save; position does not impose execution order.
    results_from: Optional[int] = Field(default=None, ge=0)
    # Without a plan questionnaire: the student explicitly chooses their result.
    tool_key: Optional[Literal["QSA", "QSAr", "ZTPI", "QPCS", "QPCC", "QAP"]] = None

    @model_validator(mode="after")
    def one_results_source(self):
        if sum(value is not None for value in (self.results_step_id, self.results_from, self.tool_key)) != 1:
            raise ValueError("Choose exactly one results source")
        return self


class ResultsChatStartInput(BaseModel):
    model_config = {"extra": "forbid"}
    result_id: Optional[int] = Field(default=None, gt=0)
    attempt_id: Optional[UUID] = None


class AssignmentPathStepInput(PathStepFields):
    step_type: Literal["assignment"]
    assignment_id: int = Field(gt=0)


class ForumPathStepInput(PathStepFields):
    step_type: Literal["forum"]
    topic_id: int = Field(gt=0)


class MeetingPathStepInput(PathStepFields):
    """A class or group meeting of the same class (#175)."""
    step_type: Literal["meeting"]
    meeting_id: int = Field(gt=0)


class PendingPathStepInput(PathStepFields):
    """A step applied from a template, kept as is until publication creates its target."""
    step_type: Literal["pending"]
    id: int = Field(gt=0)


TypedPathStepInput = Annotated[
    Union[ClassPathStepInput, AdministrationPathStepInput, GuidedResultsChatStepInput, AssignmentPathStepInput,
          ForumPathStepInput, PendingPathStepInput, MeetingPathStepInput, GuidedChatPathStepInput],
    Field(discriminator="step_type"),
]


class ClassPathStepResponse(BaseModel):
    id: int
    path_id: int
    position: int
    tool_key: Optional[str] = None
    step_type: str = "tool"
    administration_plan_id: Optional[int] = None
    results_step_id: Optional[int] = None
    assignment_id: Optional[int] = None
    topic_id: Optional[int] = None
    meeting_id: Optional[int] = None
    follows_step_id: Optional[int] = None
    active_from: Optional[datetime] = None
    target_summary: Optional[dict] = None
    availability_reason: Optional[str] = None
    completion_kind: Optional[str] = None
    completion_at: Optional[datetime] = None
    title: Optional[str] = None
    instructions: Optional[str] = None
    due_date: Optional[date] = None
    scheduled_date: Optional[date] = None
    auto_detect: bool = False
    can_self_mark: bool = True

    class Config:
        from_attributes = True


class ClassPathCreate(BaseModel):
    model_config = {"extra": "forbid"}

    title: str
    description: Optional[str] = None
    mode: str = "recommended"  # strict accepted for compatibility, normalized to recommended


class ClassPathLifecycle(BaseModel):
    """Publish, archive and restore: the revision the teacher last saw."""
    model_config = {"extra": "forbid"}

    revision: Optional[int] = Field(default=None, ge=1, strict=True)


class ClassPathUpdate(BaseModel):
    model_config = {"extra": "forbid"}

    revision: int = Field(ge=1, strict=True)
    title: str
    description: Optional[str] = None
    mode: str = "recommended"
    steps: List[TypedPathStepInput] = Field(default_factory=list)

    @validator("steps", pre=True)
    def legacy_step_type(cls, value):
        return [{"step_type": "tool", **row} if isinstance(row, dict) else row for row in value]


class ClassPathResponse(BaseModel):
    id: int
    group_id: int
    title: str
    description: Optional[str] = None
    mode: str
    status: str
    published_at: Optional[datetime] = None
    created_by: str
    revision: int
    steps: List[ClassPathStepResponse] = Field(default_factory=list)
    steps_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    archived_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ClassPathSummary(BaseModel):
    id: int
    group_id: int
    title: str
    description: Optional[str] = None
    mode: str
    status: str
    published_at: Optional[datetime] = None
    created_by: str
    revision: int
    steps_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    archived_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class StudentClassPathStep(BaseModel):
    attempt_state: Optional[Literal["in_progress", "completed"]] = None
    activity: Optional[Dict[str, Any]] = None
    id: int
    tool_key: Optional[str] = None
    step_type: str = "tool"
    administration_plan_id: Optional[int] = None
    results_step_id: Optional[int] = None
    assignment_id: Optional[int] = None
    topic_id: Optional[int] = None
    meeting_id: Optional[int] = None
    follows_step_id: Optional[int] = None
    active_from: Optional[datetime] = None
    target_summary: Optional[dict] = None
    availability_reason: Optional[str] = None
    completion_kind: Optional[str] = None
    completion_at: Optional[datetime] = None
    title: Optional[str] = None
    instructions: Optional[str] = None
    due_date: Optional[date] = None
    scheduled_date: Optional[date] = None
    state: str = "not_done"  # 'done' | 'not_done' | 'locked' | 'unavailable'
    source: Optional[str] = None  # 'student' | 'teacher' | 'automatic' | None
    start_href: Optional[str] = None
    can_self_mark: bool = True
    # Forum steps only: what the student can do now, as booleans (no forum text).
    forum_state: Optional[Dict[str, bool]] = None

    class Config:
        from_attributes = True


class StudentClassPath(BaseModel):
    id: int
    group_id: int
    group_name: str
    title: str
    description: Optional[str] = None
    mode: str
    steps: List[StudentClassPathStep] = Field(default_factory=list)
    next_step_id: Optional[int] = None
    done: int = 0
    total: int = 0

    class Config:
        from_attributes = True


class ClassPathProgressOverride(BaseModel):
    model_config = {"extra": "forbid"}

    state: Literal["done", "not_done", "clear"]
    reason: Optional[str] = Field(default=None, max_length=500)


class ClassPathProgressResponse(BaseModel):
    ok: bool = True
    step_id: int
    state: str
    source: Optional[str] = None




class AdministrationRunnerInput(BaseModel):
    """In-app item answers for one administration step; provenance is server-assigned."""
    model_config = {"extra": "forbid"}
    session_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9-]+$")
    answers: Dict[int, StrictInt] = Field(min_length=1)
    institution_grant: str = Field(min_length=1, max_length=256)


class AdministrationGuidedEntryInput(BaseModel):
    model_config = {"extra": "forbid"}
    request_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9-]+$")
    session_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9-]+$")
    scores: Optional[Dict[str, StrictInt]] = None
    result_id: Optional[int] = Field(default=None, gt=0)
    institution_grant: str = Field(min_length=1, max_length=256)


class BreakGlassRequest(BaseModel):
    model_config = {"extra": "forbid"}
    subject_username: str = Field(min_length=1, max_length=255)
    resource_kind: str = Field(default="*", max_length=32)
    resource_id: str = Field(default="*", max_length=128)
    reason: str = Field(min_length=10, max_length=1000)
    duration_hours: float = Field(default=1.0, ge=0.1, le=24.0)


class BreakGlassResponse(BaseModel):
    ok: bool = True
    break_glass_id: int
    admin_username: str
    subject_username: str
    resource_kind: str
    resource_id: str
    valid_from: str
    valid_until: str

