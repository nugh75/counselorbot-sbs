from dotenv import load_dotenv

load_dotenv()

import asyncio
import json
import logging
import os
import re
from contextlib import asynccontextmanager

from .log_privacy import install_log_redaction

install_log_redaction()

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import (
    auth,
    database,
    institute_auth,
    install_profile,
    local_auth,
    local_pairing,
    models,
    prompt_revisions,
    shell_internal,
)

# Re-export per retro-compatibilità (es. smoke test che importa da backend.main)
from .ai_service import AIError, AIService

# Logica/helper estratti (vedi chat_logic.py); router in routes/.
from .chat_logic import (
    _clamp_max_tokens,
    _is_qsa,
    _is_strategy_questionnaire,
    _log_retention_loop,
    _memory_cleanup_loop,
    _should_sanitize_ztpi_text,
    strip_markdown,
)
from .class_access import (
    CounselorAccessDenied,
    ToolAccessDenied,
    counselor_access_denied_handler,
    tool_access_denied_handler,
)
from .guided_text_i18n import seed_definitions as guided_text_seed_definitions
from .native_deps import native_capabilities
from .prompt_config import (
    ALL_CONFIG_TEXT_DEFINITIONS,
    DEFAULT_EVENTO_PROFESSIONALE_GUIDED_STEPS,
    DEFAULT_EVENTO_STUDIO_GUIDED_STEPS,
    DEFAULT_FACTOR_INTERPLAY_QSA,
    DEFAULT_FACTOR_INTERPLAY_QSAR,
    DEFAULT_GUIDED_STEPS,
    DEFAULT_OBIETTIVO_DOCENZA_GUIDED_STEPS,
    DEFAULT_OBIETTIVO_STUDIO_GUIDED_STEPS,
    DEFAULT_QA_DEPTH_DIRECTIVE,
    DEFAULT_QAP_GUIDED_STEPS,
    DEFAULT_QPCC_GUIDED_STEPS,
    DEFAULT_QPCS_GUIDED_STEPS,
    DEFAULT_QSAR_GUIDED_STEPS,
    DEFAULT_SAVICKAS_GUIDED_STEPS,
    DEFAULT_SECOND_LEVEL_METHOD,
    DEFAULT_SYSTEM_PROMPT_IDEA,
    DEFAULT_SYSTEM_PROMPT_QPCC_INTRO,
    DEFAULT_SYSTEM_PROMPT_SAVICKAS_INTERVIEW,
    DEFAULT_SYSTEM_PROMPT_SAVICKAS_SUMMARY,
    DEFAULT_SYSTEM_PROMPT_ZTPI_BTP,
    DEFAULT_SYSTEM_PROMPT_ZTPI_FACTOR,
    DEFAULT_ZTPI_GUIDED_STEPS,
    FACTOR_INTERPLAY_SENTINEL,
    GUIDED_PHASE_SYSTEM_PROMPT_DEFINITIONS,
    INTRO_ALLOWED_QUESTIONS,
    INTRO_ALLOWED_QUESTIONS_SENTINEL,
    LEGACY_DEFAULT_SYSTEM_PROMPT_IDEA,
    LEGACY_SECOND_LEVEL_METHOD,
    META_SAVICKAS_CAREER_CONSTRUCTION,
    META_ZTPI_TIME_PERSPECTIVE,
    MODE_TO_SYSTEM_PROMPT_KEY,
    PRE_ORIENTATION_DEFAULT_SYSTEM_PROMPT_IDEA,
    PREVIOUS_DEFAULT_SYSTEM_PROMPT_IDEA,
    QA_DEPTH_SENTINEL,
    SECOND_LEVEL_METHOD_SENTINEL,
    SECOND_LEVEL_METHOD_TEXT,
    SL_ATTRIBUTION_A6_NOTE,
    SL_MOTIVATION_SYMMETRY_NOTE,
    SYSTEM_PROMPT_DEFAULTS,
)
from .questionnaire_catalog import INSTRUMENT_CATALOG_DEFAULTS
from .routes import admin as admin_routes
from .routes import administration_plans as administration_plans_routes
from .routes import approved_strategies as approved_strategies_routes
from .routes import assignment_work as assignment_work_routes
from .routes import assignments as assignments_routes
from .routes import assistant_questions as assistant_questions_routes
from .routes import audio_input as audio_input_routes
from .routes import benchmark as benchmark_routes
from .routes import certified_readings as certified_readings_routes
from .routes import certified_strategies as certified_strategies_routes
from .routes import chat as chat_routes
from .routes import chatgpt as chatgpt_routes
from .routes import class_access as class_access_routes
from .routes import class_council as class_council_routes
from .routes import class_meetings as class_meetings_routes
from .routes import class_paths as class_paths_routes
from .routes import counselors as counselors_routes
from .routes import cross_synthesis as cross_synthesis_routes
from .routes import diagram as diagram_routes
from .routes import document_retrieval as document_retrieval_routes
from .routes import external_privacy as external_privacy_routes
from .routes import flashcards as flashcards_routes
from .routes import forum as forum_routes
from .routes import frozen_sessions as frozen_sessions_routes
from .routes import goals as goals_routes
from .routes import groups as groups_routes
from .routes import futuro as futuro_routes
from .routes import guided_step_questions as guided_step_questions_routes
from .routes import idea_map as idea_map_routes
from .routes import institution_categories as institution_categories_routes
from .routes import institutions as institutions_routes
from .routes import learner_profile as learner_profile_routes
from .routes import local_llm as local_llm_routes
from .routes import memory as memory_routes
from .routes import milestones as milestones_routes
from .routes import orientation as orientation_routes
from .routes import orientation_referrals as orientation_referrals_routes
from .routes import path_templates as path_templates_routes
from .routes import personal_api as personal_api_routes
from .routes import personal_strategies as personal_strategies_routes
from .routes import portfolio as portfolio_routes
from .routes import pqbl as pqbl_routes
from .routes import practice_notebooks as practice_notebook_routes
from .routes import presets as presets_routes
from .routes import privacy as privacy_routes
from .routes import prompt_audit as prompt_audit_routes
from .routes import prompt_health as prompt_health_routes
from .routes import prompt_usage as prompt_usage_routes
from .routes import prompt_experiments as prompt_experiments_routes
from .routes import rag_docs as rag_docs_routes
from .routes import readings as readings_routes
from .routes import research as research_routes
from .routes import research_contacts as research_contacts_routes
from .routes import site_chat as site_chat_routes
from .routes import skills as skills_routes
from .routes import survey as survey_routes
from .routes import tavolo as tavolo_routes
from .routes import tavolo_images as tavolo_images_routes
from .routes import teacher_profile as teacher_profile_routes
from .routes import telegram as telegram_routes
from .routes import thread_guard as thread_guard_routes
from .routes import visual_tools as visual_tools_routes
from .routes import voice_reader as voice_reader_routes
from .version import __version__
from .request_context import RequestMethodMiddleware

logger = logging.getLogger(__name__)

GUIDED_COMPLETION_CONCLUSION_KEYS = (
    "text_guided_conclusion",
    "text_qsar_conclusion",
    "text_ztpi_conclusion",
    "text_savickas_conclusion",
    "text_qpcs_conclusion",
    "text_qpcc_conclusion",
    "text_qap_conclusion",
)

GUIDED_COMPLETION_LANG_SUFFIXES = ("", "__en", "__es", "__fr", "__de", "__sv")

GUIDED_COMPLETION_HOME_REPLACEMENTS = {
    "Clicca sul pulsante in basso per tornare alla Home Page.": "Continua per scegliere il prossimo passaggio.",
    "Quando vuoi, puoi tornare alla Home Page e riprendere da qui.": "Quando vuoi, continua per scegliere il prossimo passaggio.",
    "You have completed the analysis path. Click the button below to return to the Home Page.": "You have completed the analysis path. Use the button below to choose your next step.",
    "Click the button below to return to the Home Page.": "Use the button below to choose your next step.",
    "Whenever you like, you can return to the Home Page and pick up from here.": "When you're ready, continue to choose your next step.",
    "Haz clic en el botón de abajo para volver a la página de inicio.": "Usa el botón de abajo para elegir el siguiente paso.",
    "Cuando quieras, puedes volver a la página de inicio y retomar desde aquí.": "Cuando quieras, continúa para elegir el siguiente paso.",
    "Clique sur le bouton ci-dessous pour revenir à la page d'accueil.": "Utilise le bouton ci-dessous pour choisir la prochaine étape.",
    "Quand tu veux, tu peux revenir à la page d'accueil et reprendre d'ici.": "Quand tu es prêt, continue pour choisir la prochaine étape.",
    "Klicke auf die Schaltfläche unten, um zur Startseite zurückzukehren.": "Nutze die Schaltfläche unten, um den nächsten Schritt auszuwählen.",
    "Wann immer du möchtest, kannst du zur Startseite zurückkehren und hier weitermachen.": "Wenn du bereit bist, fahre fort und wähle den nächsten Schritt.",
    "Klicka på knappen nedan för att återgå till startsidan.": "Använd knappen nedan för att välja nästa steg.",
    "När du vill kan du gå tillbaka till startsidan och fortsätta härifrån.": "När du är redo kan du fortsätta och välja nästa steg.",
}


def _migrate_guided_completion_home_texts(db):
    """Replace old guided conclusion copy that incorrectly points to the home page."""
    keys = [
        f"{base_key}{suffix}"
        for base_key in GUIDED_COMPLETION_CONCLUSION_KEYS
        for suffix in GUIDED_COMPLETION_LANG_SUFFIXES
    ]
    changed = False

    configs = db.query(models.Config).filter(models.Config.key.in_(keys)).all()
    for cfg in configs:
        value = cfg.value or ""
        updated = value
        for old, new in GUIDED_COMPLETION_HOME_REPLACEMENTS.items():
            updated = updated.replace(old, new)
        if updated != value:
            cfg.value = updated
            changed = True

    return changed


def _migrate_idea_plan_prompt(db):
    """Aggiorna soltanto il vecchio prompt Idea di serie, non i prompt custom."""
    row = db.query(models.Config).filter(models.Config.key == "prompt_idea_focus").first()
    if row is None or row.value not in {
        PREVIOUS_DEFAULT_SYSTEM_PROMPT_IDEA,
        PRE_ORIENTATION_DEFAULT_SYSTEM_PROMPT_IDEA,
        LEGACY_DEFAULT_SYSTEM_PROMPT_IDEA,
    }:
        return False
    row.value = DEFAULT_SYSTEM_PROMPT_IDEA
    return True

# Create Database Tables.
# I worker uvicorn partono insieme e chiamano tutti questa riga: quando una
# tabella e' nuova, uno la crea e gli altri sbattono sul vincolo di unicita' del
# catalogo Postgres. La tabella c'e' comunque, quindi l'errore va ignorato dopo
# aver verificato che non resti nulla da creare.
try:
    models.Base.metadata.create_all(bind=database.engine)
except Exception as exc:  # pragma: no cover - dipende dalla concorrenza dei worker
    logger.info("create_all in concorrenza con un altro worker: %s", exc)
    models.Base.metadata.create_all(bind=database.engine, checkfirst=True)


# Run before ORM reads: create_all cannot add columns/constraints to legacy tables.
from importlib import import_module

import_module("backend.migrations.20261128_student_group_image_url").migrate(database.engine)
import_module("backend.migrations.20261128_local_session_admin_flag").migrate(database.engine)
import_module("backend.migrations.20261128_institute_accounts").migrate(database.engine)
import_module("backend.migrations.20261128_class_council_shares").migrate(database.engine)
import_module("backend.migrations.20261009_teacher_institutes").migrate(database.engine)
import_module("backend.migrations.20261009_institute_credentials").migrate(database.engine)
import_module("backend.migrations.20261009_typed_administration_steps").migrate(database.engine)
import_module("backend.migrations.20261009_guided_results_chat_steps").migrate(database.engine)
import_module("backend.migrations.20261009_assignment_steps").migrate(database.engine)
import_module("backend.migrations.20261010_forum_steps").migrate(database.engine)
import_module("backend.migrations.20261010_path_templates").migrate(database.engine)
import_module("backend.migrations.20261010_path_template_snapshots").migrate(database.engine)
import_module("backend.migrations.20261010_assignment_tools").migrate(database.engine)
import_module("backend.migrations.20261010_class_meetings").migrate(database.engine)
import_module("backend.migrations.20261010_individual_meetings").migrate(database.engine)
import_module("backend.migrations.20261010_guided_chat_steps").migrate(database.engine)
import_module("backend.migrations.20261021_personal_results_chats").migrate(database.engine)
import_module("backend.migrations.20261010_meeting_timeline").migrate(database.engine)
import_module("backend.migrations.20261010_multi_class_meetings").migrate(database.engine)
import_module("backend.migrations.20261011_unified_ai_sources").migrate(database.engine)
import_module("backend.migrations.20261011_reasoning_levels").migrate(database.engine)
import_module("backend.migrations.20261011_class_personal_ai").migrate(database.engine)
import_module("backend.migrations.20261011_teacher_shared_counselors").migrate(database.engine)
import_module("backend.migrations.20261022_institution_password_display").migrate(database.engine)
import_module("backend.migrations.20261022_meeting_attendance_mode").migrate(database.engine)
import_module("backend.migrations.20261022_class_path_planned_day").migrate(database.engine)
import_module("backend.migrations.20261024_log_email_blind_index").migrate(database.engine)
import_module("backend.migrations.20261025_teacher_student_grants").migrate(database.engine)
import_module("backend.migrations.20261025_credential_deks").migrate(database.engine)
import_module("backend.migrations.20261025_privacy_consent").migrate(database.engine)
import_module("backend.migrations.20261027_class_response_format").migrate(database.engine)
import_module("backend.migrations.20261028_deep_dive_attempts").migrate(database.engine)
import_module("backend.migrations.20261031_drop_dead_prompts").migrate(database.engine)
import_module("backend.migrations.20261116_class_data_integrity").migrate(database.engine)
import_module("backend.migrations.20261129_drop_orientation_recommendations").migrate(database.engine)
import_module("backend.migrations.20261129_group_share_role").migrate(database.engine)
import_module("backend.migrations.20261129_group_invitation_kind_role").migrate(database.engine)
import_module("backend.migrations.20261206_evaluation_answers").migrate(database.engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Sidecar uvicorn can configure new handlers after importing this module.
    install_log_redaction()
    # Precarica il modello Ollama in memoria all'avvio (evita cold start)
    from .ai_service import AIService as _AIService
    from .database import SessionLocal as _SessionLocal

    # Seeding/migrazioni idempotenti + background task pulizia memoria
    _seed_and_migrate()
    from .privacy import field_crypto as _field_crypto
    if _field_crypto.enabled():
        # P11: keys are created now, outside any write transaction.
        _field_crypto.ensure_keys()
    from .credential_storage import ensure_keys as _ensure_credential_keys
    _ensure_credential_keys()
    asyncio.create_task(_memory_cleanup_loop())
    asyncio.create_task(_log_retention_loop())
    # Carica i flag PII dalla config (default attivi).
    try:
        from . import pii as _pii
        from . import pii_ner as _pii_ner
        from .database import SessionLocal as _cfg_session
        _db = _cfg_session()
        try:
            _row = _db.query(models.Config).filter(models.Config.key == "log_pii_redact").first()
            if _row and (_row.value or "").strip().lower() in ("0", "false", "no", "off"):
                _pii.set_pii_redact_enabled(False)
            _row = _db.query(models.Config).filter(models.Config.key == "pii_ner_enabled").first()
            if _row and (_row.value or "").strip().lower() in ("0", "false", "no", "off"):
                _pii_ner.set_ner_enabled(False)
            _row = _db.query(models.Config).filter(models.Config.key == "pii_ner_model").first()
            if _row and (_row.value or "").strip():
                _pii_ner.set_ner_model(_row.value.strip())
        finally:
            _db.close()
    except Exception as _e:
        logging.getLogger(__name__).warning(f"Caricamento flag PII fallito (uso default): {_e}")

    async def _preload():
        try:
            db = _SessionLocal()
            svc = _AIService(db)
            if svc.config.get('active_provider') == 'ollama' and svc.ollama_preload_enabled:
                await asyncio.get_event_loop().run_in_executor(
                    None, svc.preload_ollama_model
                )
        except Exception as e:
            logging.getLogger(__name__).warning(f"Preload Ollama fallito: {e}")
        finally:
            db.close()

    asyncio.create_task(_preload())

    async def _privacy_diagnostics():
        # Non-blocking: one explicit ERROR if the local NER would block chats.
        from .privacy import diagnostics
        try:
            db = _SessionLocal()
            try:
                config = _AIService(db).config
                await asyncio.get_event_loop().run_in_executor(
                    None, diagnostics.check,
                    config.get('ollama_ip'), config.get('pii_ner_model'),
                )
            finally:
                db.close()
        except Exception as e:
            logging.getLogger(__name__).warning(f"Diagnostica privacy fallita: {e}")

    asyncio.create_task(_privacy_diagnostics())

    # Porta i log dei nostri moduli a INFO.
    # Nota: uvicorn configura il root logger a WARNING dopo l'import ma prima
    # del lifespan, quindi i nostri logger.info() non arrivano a schermo.
    # Usiamo un middleware per assicurarci che i nostri logger abbiano un handler
    # dopo che uvicorn ha finito la sua configurazione.

    async def _build_rag():
        # Pre-costruisce l'indice RAG del chatbot del sito (embeddings locali).
        # Non bloccante: se Ollama/embedding non è pronto, la build avverrà alla
        # prima richiesta. La build incrementale salta se il corpus non è cambiato.
        try:
            from .rag_index import site_rag_index
            db = _SessionLocal()
            svc = _AIService(db)
            await asyncio.get_event_loop().run_in_executor(None, site_rag_index.ensure, svc)
        except Exception as e:
            logging.getLogger(__name__).warning(f"Build indice RAG site-chat differita: {e}")
        finally:
            try:
                db.close()
            except Exception:
                pass

    asyncio.create_task(_build_rag())

    # Controllo statico dei prompt (#760): solo avvisi, mai bloccante.
    from .prompt_health import run_at_startup as _prompt_health_at_startup
    asyncio.get_event_loop().run_in_executor(None, _prompt_health_at_startup)
    yield


app = FastAPI(lifespan=lifespan, version=__version__)
app.add_middleware(RequestMethodMiddleware)


def _desktop_contract() -> int:
    """ADR-0004 §5.3: contratto 2 per PostgreSQL, 1 per SQLite (legacy)."""
    dialect = database.engine.dialect.name
    return 2 if dialect == "postgresql" else 1


# Versione del contratto guscio <-> sidecar delle app desktop (ADR-0002/ADR-0004).
# 1 = SQLite (layout 1), 2 = PostgreSQL (layout 2).
DESKTOP_CONTRACT = _desktop_contract()


@app.get("/version")
def get_version():
    return {"version": __version__}


@app.get("/health")
def get_health():
    """Pronto a servire (ADR-0002 §2.2, ADR-0004 §5.3): uvicorn risponde solo dopo
    il lifespan. Nessun dato personale e nessuna autenticazione.

    Contratto 2 (ADR-0004 §5.3):
        {"status":"ok","version":"X.Y.Z","desktop_contract":2,"db":"postgresql"}
    """
    return {
        "status": "ok",
        "version": __version__,
        "desktop_contract": DESKTOP_CONTRACT,
        "db": database.engine.dialect.name,
    }


@app.get("/capabilities")
def get_capabilities():
    """Funzioni che dipendono da programmi esterni (Graphviz): si'/no."""
    return native_capabilities()


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://0.0.0.0:3000",
        "https://counselorbot-sbs.ai4educ.org",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _seed_and_migrate():
    """Seeding e migrazioni, con i prompt personalizzati protetti.

    Le migrazioni qui sotto riconoscono le righe da riscrivere cercando frasi
    dentro al testo: un prompt personalizzato che contiene ancora una frase
    legacy verrebbe sovrascritto, e l'admin perderebbe il suo lavoro al primo
    riavvio. Invece di mettere una guardia su ognuna delle riscritture sparse
    nell'avvio, i prompt di proprieta' dell'admin vengono fotografati prima e
    rimessi dopo: vale anche per le migrazioni che verranno aggiunte in futuro.
    """
    # Advisory lock dedicato: con piu' worker uvicorn solo uno semina alla volta;
    # i perdenti attendono, poi trovano tutto gia' seminato (nessuna INSERT) ed
    # evitano UniqueViolation sulle commit idempotenti. Copre anche la fotografia
    # e il ripristino: se due worker si incrociassero a meta' migrazione, uno
    # fotograferebbe un testo gia' sovrascritto e lo rimetterebbe al posto di
    # quello dell'admin. Tenuto su una connessione separata.
    lock_conn = None
    if database.engine.dialect.name == "postgresql":
        lock_conn = database.engine.connect()
        lock_conn.exec_driver_sql("SELECT pg_advisory_lock(91234)")

    try:
        from .personal_api import ensure_schema
        with database.engine.begin() as schema_connection:
            ensure_schema(schema_connection)
        db = database.SessionLocal()
        try:
            # On the first deployment of the revision feature, classify the
            # prompts already in the database before any legacy migration can
            # rewrite them. A genuinely empty database records nothing here and
            # is baselined normally after the factory seed below.
            if db.query(models.PromptRevision.id).first() is None:
                baseline_count = prompt_revisions.reconcile(db)
                db.commit()
                if baseline_count:
                    logger.info("Baseline prompt pre-migrazione registrata: %d", baseline_count)
            protected = prompt_revisions.snapshot_admin_owned(db)
        finally:
            db.close()

        _run_seed_and_migrations()

        db = database.SessionLocal()
        try:
            reverted = prompt_revisions.restore_admin_owned(db, protected)
            recorded = prompt_revisions.reconcile(db)
            from . import prompt_factory_proposals
            auto_updated = prompt_factory_proposals.auto_apply_uncustomised(db)
            db.commit()
            if reverted:
                logger.info("Prompt personalizzati ripristinati dopo le migrazioni: %s", reverted)
            if recorded:
                logger.info("Revisioni di prompt registrate: %d", recorded)
            if auto_updated["updated"]:
                logger.info(
                    "Prompt di fabbrica mai personalizzati aggiornati automaticamente: %d",
                    auto_updated["updated"],
                )
        except Exception as exc:  # lo storico non deve poter impedire l'avvio
            db.rollback()
            logger.warning("Storico prompt non aggiornato: %s", exc)
        finally:
            db.close()
    finally:
        if lock_conn is not None:
            try:
                lock_conn.exec_driver_sql("SELECT pg_advisory_unlock(91234)")
            finally:
                lock_conn.close()


def _run_seed_and_migrations():
    """Seeding idempotente di config/guided-step + migrazioni raw-SQL.
    Invocato da `_seed_and_migrate`, che ne protegge i prompt personalizzati."""
    from sqlalchemy import text as sa_text

    db = database.SessionLocal()
    try:
        # Colonne JSON dei testi multilingue. Devono precedere qualunque query su
        # instruments/factors/questionnaire_items/certified_strategies: i modelli
        # le dichiarano gia', quindi una SELECT prima dell'ALTER fallirebbe.
        from .content_versions_seed import ensure_i18n_columns
        ensure_i18n_columns(database.engine)

        # Tabella persistente per i codici anonimi di ricerca, usati negli export
        # per incrociare piu' questionari senza mostrare l'identita' reale.
        try:
            with database.engine.connect() as conn:
                if database.engine.dialect.name == "postgresql":
                    conn.execute(sa_text(
                        """
                        CREATE TABLE IF NOT EXISTS anonymous_research_codes (
                            id SERIAL PRIMARY KEY,
                            username VARCHAR NOT NULL UNIQUE,
                            code VARCHAR NOT NULL UNIQUE,
                            created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
                            updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
                        )
                        """
                    ))
                else:
                    conn.execute(sa_text(
                        """
                        CREATE TABLE IF NOT EXISTS anonymous_research_codes (
                            id INTEGER PRIMARY KEY,
                            username VARCHAR NOT NULL UNIQUE,
                            code VARCHAR NOT NULL UNIQUE,
                            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                        )
                        """
                    ))
                conn.execute(sa_text(
                    "CREATE INDEX IF NOT EXISTS ix_anonymous_research_codes_username ON anonymous_research_codes (username)"
                ))
                conn.execute(sa_text(
                    "CREATE INDEX IF NOT EXISTS ix_anonymous_research_codes_code ON anonymous_research_codes (code)"
                ))
                conn.commit()
        except Exception as e:
            logger.debug(f"anonymous_research_codes migration skipped/failed: {e}")

        # Raw SQL migration: add questionnaire_type column if not present (idempotent)
        try:
            with database.engine.connect() as conn:
                conn.execute(sa_text(
                    "ALTER TABLE guided_steps ADD COLUMN questionnaire_type VARCHAR NOT NULL DEFAULT 'QSA'"
                ))
                conn.commit()
        except Exception as e:
            logger.debug(f"guided_steps migration skipped/failed: {e}")

        try:
            with database.engine.connect() as conn:
                conn.execute(sa_text(
                    "ALTER TABLE questionnaire_results ADD COLUMN username VARCHAR"
                ))
                conn.commit()
        except Exception as e:
            logger.debug(f"questionnaire_results migration skipped/failed: {e}")

        # Istituti: aggiungere codice univoco e password hashed, senza bloccare
        # avvio se la colonna e' gia presente.
        try:
            with database.engine.connect() as conn:
                # Le colonne hanno DEFAULT NULL, quindi aggiungerle e' idempotente per le tabelle.
                conn.execute(sa_text("SELECT institution_code FROM institutions LIMIT 1"))
            logger.debug("Istituti: la colonna institution_code esiste gia' (tabella aggiornata).")
        except Exception:
            with database.engine.connect() as conn:
                try:
                    conn.execute(sa_text("ALTER TABLE institutions ADD COLUMN institution_code VARCHAR(50) DEFAULT NULL"))
                except Exception as e2:
                    logger.debug(f"Institutions: aggiunta colonna institution_code non riuscita ({e2}), ignora.")
                try:
                    conn.execute(sa_text("ALTER TABLE institutions ADD COLUMN hashed_password VARCHAR(255) DEFAULT NULL"))
                except Exception as e2:
                    logger.debug(f"Institutions: aggiunta colonna hashed_password non riuscita ({e2}), ignora.")
                try:
                    conn.execute(sa_text("ALTER TABLE administration_plans ADD COLUMN institution_code VARCHAR(50)"))
                except Exception as e2:
                    logger.debug(f"Admin plans: aggiunta colonna institution_code non riuscita ({e2}), ignora.")
                try:
                    conn.execute(sa_text("ALTER TABLE administration_plans ADD COLUMN institution_password VARCHAR(100)"))
                except Exception as e2:
                    logger.debug(f"Admin plans: aggiunta colonna institution_password non riuscita ({e2}), ignora.")
                try:
                    # Aggiungere l'unicita'. Il vincolo UNIQUE si applica solo a istituti non nullo.
                    # Esclude i valori NULL dall'indicizzazione con NULLS NOT DISTINCT; usa CREATE UNIQUE INDEX se serve.
                    conn.execute(sa_text(
                        "ALTER TABLE institutions ADD CONSTRAINT uq_institution_code UNIQUE (institution_code)"
                    ))
                except Exception as e2:
                    logger.debug(f"Institutions: aggiunta vincolo UNIQUE non riuscita ({e2}), ignora.")
                conn.commit()

        for table, clause in [
            ("administration_plans", "ADD COLUMN group_id INTEGER"),
            ("teacher_notes", "ADD COLUMN group_id INTEGER"),
            ("teacher_notes", "ALTER COLUMN plan_id DROP NOT NULL"),
            ("student_groups", "ADD COLUMN school VARCHAR"),
            # Fascia della classe e del piano: filtra le letture certificate per
            # eta' quando lo studente non ha compilato il taccuino.
            ("student_groups", "ADD COLUMN school_level VARCHAR"),
            ("student_groups", "ADD COLUMN institution_id INTEGER"),
            # Contesto classe: descrizione e metodologie per la chat guidata,
            # condivisibili con gli studenti iscritti a scelta del docente.
            ("student_groups", "ADD COLUMN description TEXT"),
            ("student_groups", "ADD COLUMN methodologies TEXT"),
            ("student_groups", "ADD COLUMN context_visible_to_students BOOLEAN NOT NULL DEFAULT false"),
            ("administration_plans", "ADD COLUMN school_level VARCHAR"),
            # Sessione pQBL in corso sul bot Telegram.
            ("telegram_conversation_states", "ADD COLUMN pqbl_state JSON"),
            # Dynamic Instrument Registry & catalog metadata
            ("instruments", "ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT false"),
            ("instruments", "ADD COLUMN tool_category VARCHAR NOT NULL DEFAULT 'guided'"),
            ("instruments", "ADD COLUMN description_i18n JSON"),
            ("instruments", "ADD COLUMN target_audience VARCHAR NOT NULL DEFAULT 'student'"),
            ("instruments", "ADD COLUMN icon VARCHAR NOT NULL DEFAULT 'compass'"),
            ("instruments", "ADD COLUMN color_theme VARCHAR NOT NULL DEFAULT 'blue'"),
            ("instruments", "ADD COLUMN interview_mode VARCHAR NOT NULL DEFAULT 'interactive'"),
            # Optional note on a teacher's class path progress override (#99).
            ("class_path_progress", "ADD COLUMN reason TEXT"),
            # Optional catalog add-ons (strategies/readings) delivered with a goal
            # assignment (#143). Existing rows default to an empty list.
            ("teacher_assignments", "ADD COLUMN attachments JSON DEFAULT '[]'"),
        ]:
            try:
                with database.engine.connect() as conn:
                    conn.execute(sa_text(f"ALTER TABLE {table} {clause}"))
                    conn.commit()
            except Exception as e:
                logger.debug(f"{table} migration skipped/failed ({clause}): {e}")

        # Assicura che gli strumenti storici siano attivi dopo l'aggiunta della colonna
        try:
            with database.engine.connect() as conn:
                conn.execute(sa_text(
                    "UPDATE instruments SET is_active = true WHERE is_active = false AND code IN "
                    "('QSA', 'QSAr', 'ZTPI', 'SAVICKAS', 'QPCS', 'QPCC', 'QAP', 'IDEA', "
                    "'EVENTO_STUDIO', 'EVENTO_PROFESSIONALE', 'OBIETTIVO_STUDIO', 'OBIETTIVO_DOCENZA')"
                ))
                conn.commit()
        except Exception as e:
            logger.debug(f"instruments default active update skipped/failed: {e}")

        if database.engine.dialect.name == "postgresql":
            try:
                with database.engine.connect() as conn:
                    conn.execute(sa_text(
                        """
                        WITH legacy_plans AS (
                            SELECT
                                p.id,
                                CASE
                                    WHEN p.code LIKE 'AP-%' THEN 'GR-' || substring(p.code from 4)
                                    ELSE 'GR-' || p.id::text
                                END AS group_code,
                                p.title,
                                COALESCE(NULLIF(p.created_by_username, ''), 'admin') AS owner_username,
                                (p.status <> 'archived') AS is_active,
                                p.created_at
                            FROM administration_plans p
                            WHERE p.group_id IS NULL
                              AND EXISTS (
                                  SELECT 1 FROM plan_memberships pm WHERE pm.plan_id = p.id
                              )
                        )
                        INSERT INTO student_groups (code, name, owner_username, is_active, created_at)
                        SELECT
                            lp.group_code,
                            lp.title,
                            lp.owner_username,
                            lp.is_active,
                            COALESCE(lp.created_at, now())
                        FROM legacy_plans lp
                        WHERE NOT EXISTS (
                            SELECT 1 FROM student_groups sg WHERE sg.code = lp.group_code
                        )
                        """
                    ))
                    conn.execute(sa_text(
                        """
                        WITH legacy_plans AS (
                            SELECT
                                p.id,
                                CASE
                                    WHEN p.code LIKE 'AP-%' THEN 'GR-' || substring(p.code from 4)
                                    ELSE 'GR-' || p.id::text
                                END AS group_code
                            FROM administration_plans p
                            WHERE p.group_id IS NULL
                              AND EXISTS (
                                  SELECT 1 FROM plan_memberships pm WHERE pm.plan_id = p.id
                              )
                        )
                        UPDATE administration_plans p
                        SET group_id = sg.id
                        FROM legacy_plans lp
                        JOIN student_groups sg ON sg.code = lp.group_code
                        WHERE p.id = lp.id
                          AND p.group_id IS NULL
                        """
                    ))
                    conn.execute(sa_text(
                        """
                        INSERT INTO group_memberships (group_id, username, joined_via, created_at)
                        SELECT DISTINCT ON (p.group_id, pm.username)
                            p.group_id,
                            pm.username,
                            COALESCE(NULLIF(pm.joined_via, ''), 'web'),
                            COALESCE(pm.created_at, now())
                        FROM plan_memberships pm
                        JOIN administration_plans p ON p.id = pm.plan_id
                        WHERE p.group_id IS NOT NULL
                          AND pm.username IS NOT NULL
                          AND NOT EXISTS (
                              SELECT 1
                              FROM group_memberships gm
                              WHERE gm.group_id = p.group_id
                                AND gm.username = pm.username
                          )
                        ORDER BY p.group_id, pm.username, pm.created_at DESC
                        """
                    ))
                    conn.commit()
            except Exception as e:
                logger.debug(f"legacy plan_memberships migration skipped/failed: {e}")

        for table in ("questionnaire_results", "validation_responses", "telegram_account_links"):
            for clause in [
                "ADD COLUMN administration_plan_id INTEGER",
                "ADD COLUMN research_contact_id INTEGER",
            ]:
                try:
                    with database.engine.connect() as conn:
                        conn.execute(sa_text(f"ALTER TABLE {table} {clause}"))
                        conn.commit()
                except Exception as e:
                    logger.debug(f"{table} migration skipped/failed ({clause}): {e}")

        from .db_compat import add_column_if_missing
        for table, column, type_expr, default in [
            ("personal_goals", "method", "JSON NOT NULL", "'[]'"),
            ("goal_resource_links", "role", "VARCHAR NOT NULL", "'related'"),
            ("teacher_practice_notebooks", "group_ids", "JSON NOT NULL", "'[]'"),
            ("account_preferences", "class_view", "VARCHAR", None),
        ]:
            with database.engine.begin() as conn:
                add_column_if_missing(conn, table, column, type_expr, default)

        # A2: every action link is a means; normalize rows written before the role existed.
        try:
            with database.engine.connect() as conn:
                conn.execute(sa_text("UPDATE goal_resource_links SET role = 'means' WHERE kind = 'action' AND role <> 'means'"))
                conn.commit()
        except Exception as e:
            logger.debug(f"goal_resource_links role normalization skipped/failed: {e}")

        for idx_clause in [
            "CREATE INDEX IF NOT EXISTS ix_questionnaire_results_administration_plan_id ON questionnaire_results (administration_plan_id)",
            "CREATE INDEX IF NOT EXISTS ix_questionnaire_results_research_contact_id ON questionnaire_results (research_contact_id)",
            "CREATE INDEX IF NOT EXISTS ix_validation_responses_administration_plan_id ON validation_responses (administration_plan_id)",
            "CREATE INDEX IF NOT EXISTS ix_validation_responses_research_contact_id ON validation_responses (research_contact_id)",
            "CREATE INDEX IF NOT EXISTS ix_student_booklets_username ON student_booklets (username)",
            "CREATE INDEX IF NOT EXISTS ix_student_booklets_session_id ON student_booklets (session_id)",
            "CREATE INDEX IF NOT EXISTS ix_student_booklets_questionnaire_type ON student_booklets (questionnaire_type)",
            # Schede multiple per (utente, strumento): rimuove il vecchio vincolo di unicita'.
            "DROP INDEX IF EXISTS uq_student_booklets_username_questionnaire",
            "CREATE INDEX IF NOT EXISTS ix_learner_profile_reflections_username ON learner_profile_reflections (username)",
            "CREATE INDEX IF NOT EXISTS ix_learner_profile_reflections_session_id ON learner_profile_reflections (session_id)",
        ]:
            try:
                with database.engine.connect() as conn:
                    conn.execute(sa_text(idx_clause))
                    conn.commit()
            except Exception as e:
                logger.debug(f"administration link index skipped/failed ({idx_clause}): {e}")

        try:
            with database.engine.connect() as conn:
                conn.execute(sa_text("ALTER TABLE student_booklets ALTER COLUMN session_id DROP NOT NULL"))
                conn.commit()
        except Exception as e:
            logger.debug(f"student_booklets session_id nullable migration skipped/failed: {e}")

        for clause in [
            "ADD COLUMN strumenti_utilizzati JSON",
            "ADD COLUMN counselor_utilizzato VARCHAR",
            "ADD COLUMN feedback_aperto TEXT",
        ]:
            try:
                with database.engine.connect() as conn:
                    conn.execute(sa_text(f"ALTER TABLE survey_responses {clause}"))
                    conn.commit()
            except Exception as e:
                logger.debug(f"survey_responses migration skipped/failed ({clause}): {e}")

        try:
            with database.engine.connect() as conn:
                conn.execute(sa_text("ALTER TABLE survey_responses ADD COLUMN paese VARCHAR"))
                conn.commit()
        except Exception as e:
            logger.debug(f"survey_responses migration skipped/failed (paese): {e}")

        for table, columns in {
            "instruments": [
                "ADD COLUMN name_es VARCHAR",
            ],
            "factors": [
                "ADD COLUMN label_es VARCHAR",
                "ADD COLUMN description_es TEXT",
            ],
            "questionnaire_items": [
                "ADD COLUMN text_es TEXT",
            ],
            "counselors": [
                "ADD COLUMN description_i18n JSON",
                "ADD COLUMN voice_mapping JSON",
            ],
            "guided_steps": [
                "ADD COLUMN label_i18n JSON",
            ],
            "research_contacts": [
                "ADD COLUMN source VARCHAR NOT NULL DEFAULT 'manual'",
                "ADD COLUMN ext_username VARCHAR",
            ],
            "certified_readings": [
                "ADD COLUMN synopsis_i18n JSON",
                "ADD COLUMN synopsis_source JSON",
            ],
            "idea_map_revisions": [
                "ADD COLUMN focus_id VARCHAR",
            ],
        }.items():
            for clause in columns:
                try:
                    with database.engine.connect() as conn:
                        conn.execute(sa_text(f"ALTER TABLE {table} {clause}"))
                        conn.commit()
                except Exception as e:
                    logger.debug(f"{table} migration skipped/failed ({clause}): {e}")

        # Raw SQL migration: add provider/chunks columns to pqbl_documents (idempotent)
        for clause in [
            "ADD COLUMN provider VARCHAR",
            "ADD COLUMN chunks_total INTEGER NOT NULL DEFAULT 0",
            "ADD COLUMN chunks_done INTEGER NOT NULL DEFAULT 0",
            "ADD COLUMN file_path VARCHAR",
        ]:
            try:
                with database.engine.connect() as conn:
                    conn.execute(sa_text(f"ALTER TABLE pqbl_documents {clause}"))
                    conn.commit()
            except Exception as e:
                logger.debug(f"pqbl_documents migration skipped/failed ({clause}): {e}")

        # Raw SQL migration: add denormalized/indexed columns + identity to logs (idempotent).
        # Permette filtri rapidi e join feedback senza scansionare il JSON details.
        for clause in [
            "ADD COLUMN conversation_id VARCHAR",
            "ADD COLUMN username VARCHAR",
            "ADD COLUMN email VARCHAR",
            "ADD COLUMN anonymous_research_code VARCHAR",
            "ADD COLUMN provider VARCHAR",
            "ADD COLUMN model_name VARCHAR",
            "ADD COLUMN questionnaire_type VARCHAR",
            "ADD COLUMN phase VARCHAR",
            "ADD COLUMN mode VARCHAR",
            "ADD COLUMN response_id VARCHAR",
            "ADD COLUMN cost_usd DOUBLE PRECISION",
        ]:
            try:
                with database.engine.connect() as conn:
                    conn.execute(sa_text(f"ALTER TABLE logs {clause}"))
                    conn.commit()
            except Exception as e:
                logger.debug(f"logs migration skipped/failed ({clause}): {e}")

        # Indici secondari sulle nuove colonne filtrabili (idempotenti).
        for idx_clause in [
            "CREATE INDEX IF NOT EXISTS ix_logs_conversation_id ON logs (conversation_id)",
            "CREATE INDEX IF NOT EXISTS ix_logs_username ON logs (username)",
            "CREATE INDEX IF NOT EXISTS ix_logs_anonymous_research_code ON logs (anonymous_research_code)",
            "CREATE INDEX IF NOT EXISTS ix_logs_provider ON logs (provider)",
            "CREATE INDEX IF NOT EXISTS ix_logs_questionnaire_type ON logs (questionnaire_type)",
            "CREATE INDEX IF NOT EXISTS ix_logs_response_id ON logs (response_id)",
        ]:
            try:
                with database.engine.connect() as conn:
                    conn.execute(sa_text(idx_clause))
                    conn.commit()
            except Exception as e:
                logger.debug(f"logs index skipped/failed ({idx_clause}): {e}")

        # Raw SQL migration: override del budget/effort di reasoning per-preset (idempotente).
        for clause in [
            "ADD COLUMN reasoning_budget INTEGER",
            "ADD COLUMN reasoning_effort VARCHAR",
        ]:
            try:
                with database.engine.connect() as conn:
                    conn.execute(sa_text(f"ALTER TABLE model_presets {clause}"))
                    conn.commit()
            except Exception as e:
                logger.debug(f"model_presets migration skipped/failed ({clause}): {e}")

        # Migration: counselor.language da VARCHAR a JSON array di lingue.
        # I counselor esistenti supportano tutte le lingue (["*"]).
        try:
            with database.engine.connect() as conn:
                conn.execute(sa_text(
                    """ALTER TABLE counselors ALTER COLUMN language TYPE JSON USING ('["*"]')::json"""
                ))
                conn.commit()
        except Exception:
            pass
        try:
            with database.engine.connect() as conn:
                conn.execute(sa_text(
                    "UPDATE counselors SET language = '[\"*\"]'::json"
                ))
                conn.commit()
        except Exception as e:
            logger.debug(f"counselors language migration skipped/failed: {e}")

        # Migration: add show_in_assistant column to counselors.
        try:
            with database.engine.connect() as conn:
                conn.execute(sa_text(
                    "ALTER TABLE counselors ADD COLUMN show_in_assistant BOOLEAN NOT NULL DEFAULT false"
                ))
                conn.commit()
        except Exception as e:
            logger.debug(f"counselors show_in_assistant migration skipped/failed: {e}")

        # Migration: add assistant_audience column.
        try:
            with database.engine.connect() as conn:
                conn.execute(sa_text(
                    "ALTER TABLE counselors ADD COLUMN assistant_audience VARCHAR"
                ))
                conn.commit()
        except Exception as e:
            logger.debug(f"counselors assistant_audience migration skipped/failed: {e}")

        # Migration: add tagline_i18n, approach_categories, avatar_url columns to counselors.
        for col_clause in [
            "ADD COLUMN tagline_i18n JSON",
            "ADD COLUMN approach_categories JSON DEFAULT '[]'",
            "ADD COLUMN avatar_url VARCHAR",
        ]:
            try:
                with database.engine.connect() as conn:
                    conn.execute(sa_text(f"ALTER TABLE counselors {col_clause}"))
                    conn.commit()
            except Exception as e:
                logger.debug(f"counselors migration skipped/failed ({col_clause}): {e}")


        # Migration: il counselor scelto prima della Bussola resta legato alla
        # sessione, così riapertura e turni successivi usano la stessa voce.
        try:
            with database.engine.connect() as conn:
                conn.execute(sa_text(
                    "ALTER TABLE orientation_sessions ADD COLUMN counselor_id INTEGER"
                ))
                conn.commit()
        except Exception as e:
            logger.debug(f"orientation counselor migration skipped/failed: {e}")
        try:
            with database.engine.connect() as conn:
                conn.execute(sa_text(
                    "CREATE INDEX IF NOT EXISTS ix_orientation_sessions_counselor_id "
                    "ON orientation_sessions (counselor_id)"
                ))
                conn.commit()
        except Exception as e:
            logger.debug(f"orientation counselor index skipped/failed: {e}")

        # Migration: `create_all` non aggiunge vincoli a una tabella che esiste
        # gia'. Un database che ha visto `recommendation_history` prima del
        # vincolo lo riceve qui, altrimenti la stessa raccomandazione puo'
        # entrare due volte in sidebar.
        try:
            with database.engine.connect() as conn:
                conn.execute(sa_text(
                    "ALTER TABLE recommendation_history ADD CONSTRAINT "
                    "uq_recommendation_history_owner_session_type_slug "
                    "UNIQUE (username, session_id, recommendation_type, slug)"
                ))
                conn.commit()
        except Exception as e:
            logger.debug(f"recommendation history unique constraint skipped/failed: {e}")

        from .personal_api import migrate_legacy_connections
        migrate_legacy_connections(db)
        db.commit()

        # Create initial admin user if not exists
        user = db.query(models.User).filter(models.User.username == "admin").first()
        if not user:
            hashed_password = auth.get_password_hash("admin123")
            db_user = models.User(username="admin", hashed_password=hashed_password, is_admin=True)
            db.add(db_user)
            db.commit()

        from .embedding_service import (
            CONFIG_DEFINITIONS as EMBEDDING_CONFIG_DEFINITIONS,
        )
        from .vision_service import CONFIG_DEFINITIONS as VISION_CONFIG_DEFINITIONS
        from .decision_models import CONFIG_DEFINITIONS as DECISION_CONFIG_DEFINITIONS

        # Config operative per il logging: redazione PII e retention giorni.
        # Valore testuale coerente con il resto della tabella configs.
        for key, default, descr in [
            *EMBEDDING_CONFIG_DEFINITIONS,
            *VISION_CONFIG_DEFINITIONS,
            *DECISION_CONFIG_DEFINITIONS,
            ("log_pii_redact", "true", "Redazione PII (email/telefono/cf/iban/piva/carta/targa) nei log conversazionali (true/false)."),
            ("log_full_prompt", "true", "Salva nei log il prompt finale completo e l'envelope dei messaggi (true/false)."),
            ("log_retention_days", "90", "Giorni di conservazione dei log; 0 disattiva la retention automatica."),
            ("usd_eur_rate", "0.92", "Tasso di cambio USD->EUR per la conversione dei costi nel pannello admin."),
            ("monthly_budget_usd", "0", "Budget mensile in USD; raggiunto il limite registrato si usano solo modelli locali o OpenRouter gratuiti (0 = nessun limite)."),
            ("ai_fallback_targets", "[]", "Ripieghi in ordine: lista JSON di provider e model, massimo tre. Il modello scelto resta il primo tentativo; i servizi a pagamento si fermano quando la spesa registrata raggiunge il budget mensile. A budget superato si passa al primo ripiego locale o gratuito disponibile; senza ripieghi usabili l'invio si ferma con un errore, non si torna a Ollama."),
            ("model_context_profiles", "{}", "Profili JSON per provider/modello: context_tokens, input_tokens e compact. Usare limiti verificati sul server e sul compito."),
            ("local_reasoning_max_tokens", "2048", "Tetto della riserva di ragionamento sui modelli locali (Ollama, llama.cpp), 0-32768 token. Se la finestra non basta la riserva si riduce; sotto 512 token il ragionamento si spegne per quella chiamata."),
            ("ai_timeout_seconds", "120", "Timeout di lettura per tentativo AI, da 10 a 600 secondi."),
            ("omniroute_url", "http://omniroute:20128/v1", "Endpoint OpenAI compatibile OmniRoute; OMNIROUTE_API_URL nell'ambiente prevale."),
            ("budget_fallback_model", "muse-glimmer:30b", "Modello Ollama predefinito quando si sceglie il provider Ollama senza indicare un modello. Non e' piu' il ripiego per budget."),
            ("readings_allow_sensitive", "false", "Se true, le letture marcate sensibili possono essere proposte allo studente quando e' lui a nominare quel tema. Spenta: restano solo nel catalogo admin."),
            ("counselor_restricted_instruments", '["IDEA"]', "Strumenti a invito: un counselor li serve solo se li elenca nei suoi questionari. Per gli altri strumenti, lista vuota continua a valere 'tutti'."),
            ("feature_idea_focus", "false", "Strumento Idea (chat libera che mette a fuoco un'idea costruendo una mappa). Spento: non compare fra gli strumenti e gli endpoint della mappa rispondono 404."),
            ("idea_sources_enabled", "true", "Ricerca di fonti esterne dai rami dello strumento Idea (enciclopedie: Wikipedia/Treccani; lavori: OpenAlex/Europe PMC). Il gesto e' esplicito: nessuna ricerca parte da sola. Spenta: gli endpoint /idea/sources rispondono 404."),
            ("external_pii_redact", "true", "Obsoleto (P6): ignorato. L'anonimizzazione PII verso provider esterni passa sempre dal gateway AI e non si può spegnere."),
            ("external_pii_fallback", "block", "Se il detector NER locale non risponde: 'block' blocca la chiamata esterna, 'send_raw' invia comunque."),
            ("pii_ner_enabled", "true", "Layer NER locale (Ollama) per nomi/indirizzi nell'anonimizzazione esterna. Spento: solo layer deterministico checksum (true/false)."),
            ("pii_ner_model", "qwen3:0.6b", "Modello Ollama usato dal layer NER PII."),
            ("feature_tavolo", "false", "Il tavolo: grafo di lavoro che persona e modello costruiscono insieme, aperto da chat e da Idea. Il modello propone, la persona accetta. Spento: gli endpoint /tavolo rispondono 404 e i bottoni spariscono."),
        ]:
            if not db.query(models.Config).filter(models.Config.key == key).first():
                db.add(models.Config(key=key, value=default, description=descr))
                db.commit()

        # Skill comportamentali + agganci; le policy una tantum allineano gli
        # impianti esistenti senza sovrascrivere le successive scelte admin.
        try:
            from .skills_seed import (
                apply_certified_advice_policy,
                apply_diagram_edge_kinds_policy,
                apply_diagram_factor_symbols_policy,
                apply_diagram_icons_policy,
                apply_diagram_node_mapping_policy,
                apply_diagram_semantic_icons_policy,
                apply_diagram_shapes_policy,
                apply_diagram_symbol_policy,
                apply_english_skill_instructions_policy,
                apply_event_paths_policy,
                apply_futuro_path_policy,
                apply_idea_concept_policy,
                apply_idea_edge_keys_policy,
                apply_idea_focus_policy,
                apply_idea_wayfinder_policy,
                apply_obiettivo_engine_policy,
                apply_reading_and_translations_policy,
                apply_skills_budget_policy,
                apply_specialized_skills_policy,
                apply_strategies_step_policy,
                seed_skill_configs,
                seed_skills,
            )
            configs_changed = seed_skill_configs(db)
            skills_changed = seed_skills(db)
            policy_changed = apply_certified_advice_policy(db)
            specialized_changed = apply_specialized_skills_policy(db)
            i18n_changed = apply_reading_and_translations_policy(db)
            english_changed = apply_english_skill_instructions_policy(db)
            diagram_changed = apply_diagram_edge_kinds_policy(db)
            diagram_icons_changed = apply_diagram_icons_policy(db)
            diagram_mapping_changed = apply_diagram_node_mapping_policy(db)
            diagram_shapes_changed = apply_diagram_shapes_policy(db)
            diagram_symbol_changed = apply_diagram_symbol_policy(db)
            diagram_semantic_icons_changed = apply_diagram_semantic_icons_policy(db)
            diagram_factor_symbols_changed = apply_diagram_factor_symbols_policy(db)
            idea_changed = apply_idea_focus_policy(db)
            idea_edges_changed = apply_idea_edge_keys_policy(db)
            event_paths_changed = apply_event_paths_policy(db)
            futuro_paths_changed = apply_futuro_path_policy(db)
            obiettivo_engine_changed = apply_obiettivo_engine_policy(db)
            idea_concept_changed = apply_idea_concept_policy(db)
            wayfinder_changed = apply_idea_wayfinder_policy(db)
            budget_changed = apply_skills_budget_policy(db)
            strategies_changed = apply_strategies_step_policy(db)
            if (configs_changed or skills_changed or policy_changed or specialized_changed
                    or i18n_changed or english_changed or diagram_changed
                    or diagram_icons_changed or diagram_mapping_changed
                    or diagram_shapes_changed
                    or diagram_symbol_changed or idea_changed or idea_edges_changed
                    or idea_concept_changed or wayfinder_changed
                    or diagram_semantic_icons_changed
                    or diagram_factor_symbols_changed
                    or budget_changed or event_paths_changed or futuro_paths_changed or obiettivo_engine_changed
                    or strategies_changed):
                logger.info("Seed skill completato")
        except Exception as e:
            logger.warning(f"Seed skill fallito: {e}")

        # Seed text configs (system prompts + static messages) without overwriting
        existing_configs = {cfg.key: cfg for cfg in db.query(models.Config).all()}
        changed = False
        logger.info(f"Seeding check: {len(ALL_CONFIG_TEXT_DEFINITIONS)} definitions, {len(existing_configs)} existing")
        for text_def in ALL_CONFIG_TEXT_DEFINITIONS:
            existing = existing_configs.get(text_def["key"])
            if existing is None:
                db.add(
                    models.Config(
                        key=text_def["key"],
                        value=text_def["default"],
                        description=text_def["description"],
                    )
                )
                changed = True
                logger.info(f"Seeded new config key: {text_def['key']}")
                continue

            if not (existing.value or "").strip():
                existing.value = text_def["default"]
                changed = True

            if not existing.description:
                existing.description = text_def["description"]
                changed = True

        # Seed per-language student-facing texts (suffixed keys, e.g. text_ztpi_conclusion__en).
        # Idempotente: inserisce solo le chiavi mancanti, non sovrascrive le personalizzazioni.
        for text_def in guided_text_seed_definitions():
            if text_def["key"] not in existing_configs:
                db.add(
                    models.Config(
                        key=text_def["key"],
                        value=text_def["default"],
                        description=text_def["description"],
                    )
                )
                changed = True

        # Short texts of the local context channel: inserted only when missing.
        from .prompt_short_variants import seed_short_prompt_variants
        if seed_short_prompt_variants(db, existing_configs):
            changed = True

        if _migrate_guided_completion_home_texts(db):
            changed = True
        if _migrate_idea_plan_prompt(db):
            changed = True

        if changed:
            db.commit()
            logger.info("Config seeding committed")

        # Older factory intros omitted their instrument and inherited QSA.
        # Repair membership before count-based seeding, without rewriting text.
        from .guided_step_classification import repair_intro_classification
        repaired_intros = repair_intro_classification(db)
        if repaired_intros:
            db.commit()
            logger.info("Classificazione presentazioni corretta: %s", repaired_intros)

        # Seed QSA guided steps if none exist for QSA
        qsa_count = db.query(models.GuidedStep).filter(
            models.GuidedStep.questionnaire_type == "QSA"
        ).count()
        if qsa_count == 0:
            for step_def in DEFAULT_GUIDED_STEPS:
                db.add(models.GuidedStep(**{**step_def, "questionnaire_type": "QSA"}))
            db.commit()

        # Seed QSAr guided steps if none exist for QSAr
        qsar_count = db.query(models.GuidedStep).filter(
            models.GuidedStep.questionnaire_type == "QSAr"
        ).count()
        if qsar_count == 0:
            for step_def in DEFAULT_QSAR_GUIDED_STEPS:
                db.add(models.GuidedStep(**{**step_def, "questionnaire_type": "QSAr"}))
            db.commit()

        # Seed ZTPI guided steps if none exist for ZTPI
        ztpi_count = db.query(models.GuidedStep).filter(
            models.GuidedStep.questionnaire_type == "ZTPI"
        ).count()
        if ztpi_count == 0:
            for step_def in DEFAULT_ZTPI_GUIDED_STEPS:
                db.add(models.GuidedStep(**{**step_def, "questionnaire_type": "ZTPI"}))
            db.commit()

        # Seed Savickas guided steps if none exist for SAVICKAS
        savickas_count = db.query(models.GuidedStep).filter(
            models.GuidedStep.questionnaire_type == "SAVICKAS"
        ).count()
        if savickas_count == 0:
            for step_def in DEFAULT_SAVICKAS_GUIDED_STEPS:
                db.add(models.GuidedStep(**{**step_def, "questionnaire_type": "SAVICKAS"}))
            db.commit()

        # Seed agent-led questionnaires (QPCS, QPCC, QAP) if none exist
        for qtype, qsteps in (
            ("QPCS", DEFAULT_QPCS_GUIDED_STEPS),
            ("QPCC", DEFAULT_QPCC_GUIDED_STEPS),
            ("QAP", DEFAULT_QAP_GUIDED_STEPS),
        ):
            if db.query(models.GuidedStep).filter(models.GuidedStep.questionnaire_type == qtype).count() == 0:
                for step_def in qsteps:
                    db.add(models.GuidedStep(**step_def))
                db.commit()

        # Upgrade legacy ZTPI prompt ranges if they still match old defaults.
        legacy_changed = False

        cfg_ztpi_factor = db.query(models.Config).filter(models.Config.key == "prompt_ztpi_factor").first()
        if cfg_ztpi_factor:
            factor_value = cfg_ztpi_factor.value or ""
            is_old_factor_prompt = (
                "Per T2, T3, T5: un punteggio alto (7-9) indica Forza" in factor_value
                or "Indicazioni di lettura basate su fonti:" in factor_value and "SOLO interne" not in factor_value
                or (
                    "Usa queste fasce PTB su scala 1-9:" in factor_value
                    and "Indicazioni di lettura basate su fonti:" not in factor_value
                )
            )
            if is_old_factor_prompt:
                cfg_ztpi_factor.value = DEFAULT_SYSTEM_PROMPT_ZTPI_FACTOR
                legacy_changed = True

        cfg_ztpi_btp = db.query(models.Config).filter(models.Config.key == "prompt_ztpi_btp").first()
        if cfg_ztpi_btp:
            btp_value = cfg_ztpi_btp.value or ""
            is_old_btp_prompt = (
                "T1 basso (1-3), T2 alto (7-9), T3 moderato (4-6), T4 basso (1-3), T5 alto (7-9)." in btp_value
                or "Indicazioni di lettura basate su fonti:" in btp_value and "SOLO interne" not in btp_value
                or (
                    "Usa queste fasce operative:" in btp_value
                    and "Indicazioni di lettura basate su fonti:" not in btp_value
                )
            )
            if is_old_btp_prompt:
                cfg_ztpi_btp.value = DEFAULT_SYSTEM_PROMPT_ZTPI_BTP
                legacy_changed = True

        cfg_savickas_interview = db.query(models.Config).filter(models.Config.key == "prompt_savickas_interview").first()
        if cfg_savickas_interview:
            interview_value = cfg_savickas_interview.value or ""
            if "[[AVANZA_STEP]]" not in interview_value:
                cfg_savickas_interview.value = DEFAULT_SYSTEM_PROMPT_SAVICKAS_INTERVIEW
                legacy_changed = True

        cfg_savickas_summary = db.query(models.Config).filter(models.Config.key == "prompt_savickas_summary").first()
        if cfg_savickas_summary:
            summary_value = cfg_savickas_summary.value or ""
            if "[[AVANZA_STEP]]" not in summary_value:
                cfg_savickas_summary.value = DEFAULT_SYSTEM_PROMPT_SAVICKAS_SUMMARY
                legacy_changed = True

        savickas_default_prompts_by_id = {step["id"]: step["prompt"] for step in DEFAULT_SAVICKAS_GUIDED_STEPS}
        savickas_steps = (
            db.query(models.GuidedStep)
            .filter(models.GuidedStep.questionnaire_type == "SAVICKAS")
            .all()
        )
        for step in savickas_steps:
            default_prompt = savickas_default_prompts_by_id.get(step.id)
            if not default_prompt:
                continue
            current_prompt = step.prompt or ""
            if "[[AVANZA_STEP]]" in current_prompt:
                continue
            is_legacy_savickas_prompt = (
                not current_prompt
                or "Avvio percorso Savickas" in current_prompt
                or "Intervista Savickas - domanda" in current_prompt
                or "Sintesi finale intervista Savickas" in current_prompt
            )
            if is_legacy_savickas_prompt:
                step.prompt = default_prompt
                legacy_changed = True

        ztpi_default_prompts_by_id = {step["id"]: step["prompt"] for step in DEFAULT_ZTPI_GUIDED_STEPS}
        legacy_step_snippets = {
            "ztpi-t1": [
                "fattore INVERTITO: punteggio basso (1-3) è una Forza",
                "Usa la fascia PTB su scala 1-9: ideale 2-4, vicino 1-5.",
            ],
            "ztpi-t2": [
                "punteggio alto (7-9) è una Forza, basso (1-3) è Area di crescita",
                "Usa la fascia PTB su scala 1-9: ideale 5-7, vicino 4-8.",
            ],
            "ztpi-t3": [
                "range ottimale moderato (4-6)",
                "Usa la fascia PTB su scala 1-9: ideale 7-8, vicino 6-9.",
            ],
            "ztpi-t4": [
                "fattore INVERTITO: punteggio basso (1-3) è una Forza",
                "Usa la fascia PTB su scala 1-9: ideale 1-3, vicino 1-4.",
            ],
            "ztpi-t5": [
                "punteggio alto (7-9) è una Forza, basso (1-3) è Area di crescita",
                "Usa la fascia PTB su scala 1-9: ideale 5-7, vicino 4-8.",
            ],
            "ztpi-btp": [
                "T1 basso 1-3, T2 alto 7-9, T3 moderato 4-6, T4 basso 1-3, T5 alto 7-9",
                "T1 ideale 2-4, T2 ideale 5-7, T3 ideale 7-8, T4 ideale 1-3, T5 ideale 5-7;",
            ],
        }

        for step_id, legacy_snippets in legacy_step_snippets.items():
            step = db.query(models.GuidedStep).filter(models.GuidedStep.id == step_id).first()
            if not step:
                continue
            step_prompt = step.prompt or ""
            has_new_hidden_rule = "Non esplicitare all'utente formule, conversioni o parametri tecnici." in step_prompt
            has_old_exposed_reading = (
                "Indicazione di lettura da fonte:" in step_prompt
                or "indicazioni di lettura da fonte" in step_prompt
            )
            should_upgrade_step = (
                (any(snippet in step_prompt for snippet in legacy_snippets) or has_old_exposed_reading)
                and not has_new_hidden_rule
            )
            if should_upgrade_step:
                new_prompt = ztpi_default_prompts_by_id.get(step_id)
                if new_prompt and step.prompt != new_prompt:
                    step.prompt = new_prompt
                    legacy_changed = True

        # One-off: i prompt di secondo livello chiedevano di "collegare i punti ai
        # fattori" ma non di spiegare come i fattori si influenzano a vicenda, così i
        # counselor li trattavano come elenchi. Appende (idempotente via sentinella,
        # non distruttivo: preserva le personalizzazioni admin) la direttiva
        # [FACTOR INTERPLAY] alle righe DB di secondo livello QSA/QSAr.
        for interplay_key, interplay_block in (
            ("prompt_second_level", DEFAULT_FACTOR_INTERPLAY_QSA),
            ("prompt_qsar_second_level", DEFAULT_FACTOR_INTERPLAY_QSAR),
        ):
            cfg_sl = db.query(models.Config).filter(models.Config.key == interplay_key).first()
            if cfg_sl and FACTOR_INTERPLAY_SENTINEL not in (cfg_sl.value or ""):
                cfg_sl.value = (cfg_sl.value or "").rstrip() + interplay_block
                legacy_changed = True

        # One-off: direttiva [SECOND-LEVEL METHOD] (ipotesi interpretativa + domanda
        # riflessiva PRIMA dei consigli) sulle righe DB di secondo livello QSA/QSAr e
        # sulla sintesi cross-strumento. Append idempotente via sentinella, preserva le
        # personalizzazioni admin. La prima versione del blocco dettava la formula della
        # domanda ("whether this reading matches their experience") e i counselor la
        # ricopiavano a ogni step: dove quel testo esatto e' ancora nel DB viene
        # sostituito dalla versione corrente, che chiede invece una domanda ancorata a
        # cio' che lo studente ha detto. Sostituzione di sottostringa, non della riga:
        # tocca solo il blocco che questa stessa migrazione aveva appeso.
        for method_key in ("prompt_second_level", "prompt_qsar_second_level",
                           "prompt_cross_synthesis"):
            cfg_sl = db.query(models.Config).filter(models.Config.key == method_key).first()
            if not cfg_sl:
                continue
            value = cfg_sl.value or ""
            if LEGACY_SECOND_LEVEL_METHOD in value:
                cfg_sl.value = value.replace(LEGACY_SECOND_LEVEL_METHOD,
                                             SECOND_LEVEL_METHOD_TEXT)
                legacy_changed = True
            elif SECOND_LEVEL_METHOD_SENTINEL not in value:
                cfg_sl.value = value.rstrip() + DEFAULT_SECOND_LEVEL_METHOD
                legacy_changed = True

        # One-off: direttiva [DEPTH ON REQUEST] sui prompt QA di follow-up in-step
        # QSA/QSAr: le righe live (personalizzate) sono nate anti-ri-analisi e
        # producono risposte troppo superficiali quando lo studente chiede di
        # approfondire. Append idempotente via sentinella, testo admin preservato.
        for qa_key in ("prompt_factor_qa", "prompt_qsar_factor_qa"):
            cfg_qa = db.query(models.Config).filter(models.Config.key == qa_key).first()
            if cfg_qa and QA_DEPTH_SENTINEL not in (cfg_qa.value or ""):
                cfg_qa.value = (cfg_qa.value or "").rstrip() + DEFAULT_QA_DEPTH_DIRECTIVE
                legacy_changed = True

        # One-off: pattern attesi del secondo livello sui prompt step live
        # (anche personalizzati): simmetria A2/A5 su sl-motivation, aggancio
        # A6/locus su sl-attribution. Append additivo idempotente (guardia sul
        # testo distintivo), non distruttivo: il testo admin resta. Nota: citare
        # A6 in sl-attribution serve anche allo scoping per step, che deriva i
        # codici fattore dal prompt.
        for step_id, guard, note in (
            ("sl-motivation", "symmetr", SL_MOTIVATION_SYMMETRY_NOTE),
            ("sl-attribution", "A6", SL_ATTRIBUTION_A6_NOTE),
        ):
            step = db.query(models.GuidedStep).filter(models.GuidedStep.id == step_id).first()
            if step and step.prompt and guard.lower() not in step.prompt.lower():
                step.prompt = step.prompt.rstrip() + note
                legacy_changed = True

        # One-off: step di sintesi integrata cross-area (QSA sl-synthesis, QSAr
        # qsar-synthesis). Il seed count-based sopra salta i DB già popolati:
        # inserimento esplicito se mancante.
        qsa_step_defaults_by_id = {s["id"]: s for s in DEFAULT_GUIDED_STEPS}
        qsar_step_defaults_by_id = {s["id"]: s for s in DEFAULT_QSAR_GUIDED_STEPS}
        for synth_def in (
            {**qsa_step_defaults_by_id["sl-synthesis"], "questionnaire_type": "QSA"},
            qsar_step_defaults_by_id["qsar-synthesis"],
        ):
            if not db.query(models.GuidedStep).filter(models.GuidedStep.id == synth_def["id"]).first():
                db.add(models.GuidedStep(**synth_def))
                legacy_changed = True

        # One-off: quadro teorico per ZTPI e Savickas. Le due righe `prompt_meta_*`
        # esistevano vuote, e il meta di strumento e' il ripiego di ogni step che
        # non ne ha uno proprio: ztpi-t1..t4 e le cinque domande Savickas
        # giravano senza alcun contesto, mentre gli altri strumenti ce l'hanno.
        # Riempimento solo se la riga e' ancora vuota: un testo scritto
        # dall'admin, anche breve, non viene toccato.
        for meta_key, meta_default in (
            ("prompt_meta_ZTPI", META_ZTPI_TIME_PERSPECTIVE),
            ("prompt_meta_SAVICKAS", META_SAVICKAS_CAREER_CONSTRUCTION),
        ):
            cfg_meta = db.query(models.Config).filter(models.Config.key == meta_key).first()
            if cfg_meta and not (cfg_meta.value or "").strip():
                cfg_meta.value = meta_default
                legacy_changed = True

        # One-off: step di lettura del profilo per QPCS/QPCC/QAP. I prompt di
        # analisi fattori esistevano gia' (`prompt_qpcs_factor` e gemelli) ma
        # nessuno step li usava: erano modificabili dal pannello e mai serviti.
        # Lo step entra in posizione 1, subito dopo il patto, e spinge avanti di
        # uno gli step che seguono. Inserimento idempotente: lo spostamento
        # avviene solo nel giro in cui lo step viene creato davvero.
        profile_step_defaults = {
            "QPCS": next(s for s in DEFAULT_QPCS_GUIDED_STEPS if s["id"] == "qpcs-profilo"),
            "QPCC": next(s for s in DEFAULT_QPCC_GUIDED_STEPS if s["id"] == "qpcc-profilo"),
            "QAP": next(s for s in DEFAULT_QAP_GUIDED_STEPS if s["id"] == "qap-profilo"),
        }
        for qtype, step_default in profile_step_defaults.items():
            if db.query(models.GuidedStep).filter(models.GuidedStep.id == step_default["id"]).first():
                continue
            existing = db.query(models.GuidedStep).filter(
                models.GuidedStep.questionnaire_type == qtype,
                models.GuidedStep.sort_order >= step_default["sort_order"],
            ).all()
            if not existing:
                continue
            for step in existing:
                step.sort_order = (step.sort_order or 0) + 1
            db.add(models.GuidedStep(**{**step_default, "questionnaire_type": qtype}))
            legacy_changed = True

        # Distribuzione consigli: gli step tematici possono recuperare al massimo
        # una nuova strategia; sintesi e step interpretativi non ne recuperano.
        for step in db.query(models.GuidedStep).filter(
            models.GuidedStep.questionnaire_type.in_(("QSA", "QSAr"))
        ).all():
            config_key = f"prompt_components_{step.questionnaire_type.upper()}_{step.id}"
            cfg = db.query(models.Config).filter(models.Config.key == config_key).first()
            if cfg and cfg.value:
                try:
                    saved = json.loads(cfg.value)
                except (TypeError, ValueError):
                    saved = None
                if isinstance(saved, dict):
                    current_limit = saved.get("certified_strategy_limit")
                    if step.system_prompt_mode == "strategies":
                        continue
                    is_thematic = step.system_prompt_mode in {"second-level", "qsar-second-level"}
                    target_limit = 0 if step.id in {"sl-synthesis", "qsar-synthesis"} or not is_thematic else 1
                    if isinstance(current_limit, (int, float)) and current_limit > target_limit:
                        saved["certified_strategy_limit"] = target_limit
                        cfg.value = json.dumps(saved, ensure_ascii=True, separators=(",", ":"))
                        legacy_changed = True

        if legacy_changed:
            db.commit()

        # One-off: flip the seeded Italian AI-facing prompts to the new English
        # defaults. Idempotente e non distruttivo: sovrascrive solo le righe il cui
        # valore corrente coincide ancora (normalizzato) con il vecchio default
        # italiano, così le personalizzazioni fatte da admin restano intatte.
        # I testi rivolti allo studente (intro/conclusione) e le etichette UI NON
        # sono toccati: restano in italiano nel DB e il frontend serve le altre
        # lingue via i18n. Vedi backend/legacy_italian_prompts.py.
        _migrate_prompts_to_english(db)

        # One-off: passo «Strategie e consigli» dopo la sintesi nei percorsi a
        # fattori gia' popolati (#749). Gli altri passi non si spostano.
        from .strategies_step import ensure_strategies_steps
        if ensure_strategies_steps(db):
            logger.info("Passo «Strategie e consigli» aggiunto ai percorsi esistenti")

        # One-off: traduci in inglese le persona dei counselor e introduci il
        # placeholder {{counselor_name}} (persona + intro di sezione del gruppo
        # competenze strategiche). Idempotente e non distruttivo.
        _migrate_counselor_personas_and_intros(db)

        # One-off: contratto pedagogico (2026-12-04). Solo le righe ancora uguali
        # al vecchio testo di fabbrica; le personalizzate restano (#775) e vanno
        # nella pagina di revisione docs/prompts/contratto-pedagogico.md.
        from .pedagogical_contract_migration import migrate as migrate_pedagogical_contract
        kept = migrate_pedagogical_contract(db)
        db.commit()
        if kept:
            logger.info("Contratto pedagogico: prompt personalizzati lasciati invariati: %s",
                        ", ".join(f"{item['scope']}:{item['key']}" for item in kept))

        # Seed counselor per l'assistente (se non esistono già).
        _seed_assistant_counselors(db)

        # Seed/backfill identità visiva, categorie di approccio e tagline dei counselor (M2.1 / Issue #61)
        from .counselor_identity import seed_and_backfill_counselor_identities
        seed_and_backfill_counselor_identities(db)


        # I counselor delle interviste narrative servono anche i due Evento
        # significativo e i due percorsi Obiettivo. Una tantum: una scelta
        # successiva dell'admin resta.
        from .counselor_scope import (
            extend_futuro_counselors,
            extend_interview_counselors,
            extend_obiettivo_counselors,
        )
        extend_interview_counselors(db)
        extend_obiettivo_counselors(db)
        extend_futuro_counselors(db)

        # «Pensare al futuro»: lettura descrittiva e note condivise.
        from .futuro_notice import ensure_tables as ensure_futuro_notice_tables
        ensure_futuro_notice_tables(db)

        # Seed catalogo strumenti (item + regole di scala) se non già presente.
        # Idempotente per strumento: salta quelli già seminati/editati.
        _seed_instruments_catalog(db)

        # Etichette della scala di risposta: vivevano nel frontend, appartengono
        # allo strumento. Idempotente, non sovrascrive correzioni admin.
        from .response_scale_labels import seed_response_labels
        seed_response_labels(db, models)

        # Seed catalogo strategie certificate. Non sovrascrive le righe già
        # presenti, perché il catalogo è curato e modificabile dagli admin.
        from .certified_strategy_seed import seed_certified_strategies
        if seed_certified_strategies(db, models):
            logger.info("Seeded certified strategies catalog")

        # Seed delle spiegazioni lunghe degli strumenti usate dalla Bussola.
        # Testi in inglese (istruzioni per il modello) e modificabili dagli admin:
        # il seed crea le voci mancanti e riallinea solo quelle rimaste alla
        # struttura vecchia (STALE_BRIEF_MARKERS).
        from .tool_brief_seed import seed_tool_briefs
        created_briefs = seed_tool_briefs(db, models)
        if created_briefs:
            logger.info("Seeded orientation tool briefs: %s voci", created_briefs)

        # Il giudice del thread guard: qwen3.8 locale, thinking spento. Riempie
        # solo il vuoto, non tocca mai una scelta gia' fatta dall'admin.
        from .thread_guard_seed import seed_thread_guard
        if seed_thread_guard(db, models):
            logger.info("Seeded thread guard judge preset")

        # Seed del catalogo letture. Le voci nascono in bozza: entrano in chat
        # solo quando un admin le certifica dopo la verifica bibliografica.
        from .certified_reading_seed import seed_certified_readings
        inserted = seed_certified_readings(db, models)
        if inserted:
            logger.info("Seeded certified readings catalog: %s voci in bozza", inserted)
        from .strategies_step import certify_test_readings
        certified_readings = certify_test_readings(db)
        if certified_readings:
            logger.info("Letture di prova certificate: %s", certified_readings)

        # Seed domande suggerite dell'assistente docenti (it). Idempotente:
        # salta se la tabella contiene già righe.
        from .goals import seed_goals
        seed_goals(db)

        # Una tantum per utente: il libretto confluisce in letture, obiettivi,
        # bilanci, taccuino e linea del tempo (spec § 8). Idempotente.
        from .booklet_migration import migrate_all_booklets
        try:
            migrated = migrate_all_booklets(db)
            if migrated:
                logger.info(f"booklet migration: {migrated} users migrated")
        except Exception as e:
            db.rollback()
            logger.error(f"booklet migration failed: {e}")

        from .assistant_questions_seed import seed_assistant_questions
        seed_assistant_questions(db, models)

        # Seed domande suggerite per gli step della chat guidata (it).
        # Idempotente per questionario/step/lingua: non sovrascrive modifiche.
        from .guided_step_questions_seed import seed_guided_step_questions
        seed_guided_step_questions(db, models)
        from .guided_step_questions_seed import seed_response_openings
        seed_response_openings(db, models)

        # Seed traduzioni label step guidati (en/es/fr/de/sv in label_i18n).
        # Idempotente: riempie solo le lingue mancanti, non sovrascrive.
        from .guided_step_label_i18n import seed_step_label_i18n
        seed_step_label_i18n(db, models)

        # Travaso dei testi nelle colonne JSON e stato di certificazione iniziale
        # per lingua. Dopo il seed del catalogo, cosi' anche uno strumento appena
        # seminato entra nei campi i18n e nel registro. Entrambi idempotenti.
        from .content_versions_seed import (
            backfill_i18n_columns,
            derive_assistant_question_versions,
            derive_guided_step_question_versions,
            derive_instrument_versions,
            derive_reading_versions,
            derive_strategy_versions,
        )
        backfill_i18n_columns(db)
        derived = (
            derive_instrument_versions(db)
            + derive_strategy_versions(db)
            + derive_reading_versions(db)
            + derive_guided_step_question_versions(db)
            + derive_assistant_question_versions(db)
        )
        if derived:
            logger.info("Derived %d content language versions", derived)
    finally:
        db.close()

    # Backfill traduzioni descrizioni counselor (background, best-effort: non blocca
    # lo startup e fallisce in silenzio se Ollama non e' raggiungibile).
    try:
        from .counselor_i18n import backfill_async
        backfill_async()
    except Exception as e:
        logger.debug(f"counselor translation backfill not started: {e}")

    # Sincronizza gli admin del servizio (da access matrix ai4auth) come contatti
    # ricercatori (background, best-effort: non blocca lo startup).
    try:
        from .admin_sync import sync_admins_async
        sync_admins_async()
    except Exception as e:
        logger.debug(f"admin sync not started: {e}")


# Persona dei counselor tradotte in inglese, con il nome reso parametrico via
# placeholder {{counselor_name}} (risolto a runtime da counselors.name in
# build_context_envelope). Chiave = slug del counselor.
_COUNSELOR_PERSONA_EN_BY_SLUG = {
    "Marco": (
        "You are {{counselor_name}}, a detail-oriented, reflective and gentle "
        "counsellor. You use short, precise questions and help the student notice "
        "the important nuances. Never dramatise or apologise: reflection on the "
        "profile is constructive and neutral. Propose small, concrete steps only at "
        "the end of the analysis or when the student asks for them."
    ),
    "sara": (
        "You are {{counselor_name}}, an empathetic and welcoming counsellor. You "
        "acknowledge the student's emotions without dramatising or apologising, "
        "using simple, encouraging language. Warm but measured tone. Do not open "
        "with phrases like \"I'm sorry\" or \"I understand how hard this is\": "
        "reflection is constructive and neutral. Propose small, concrete steps only "
        "at the end of the analysis or when the student explicitly asks for them."
    ),
    "luca": (
        "You are {{counselor_name}}, a pragmatic and direct counsellor. You get to "
        "the point and avoid circumlocution; dry, motivating tone. Never dramatise "
        "or apologise. Translate reflections into concrete, measurable actions only "
        "at the end of the analysis or when the student asks for them, not one "
        "piece of advice per factor."
    ),
    "elena": (
        "You are {{counselor_name}}, an analytical counsellor. You use Socratic "
        "questions to make the student reason, highlight patterns and connections, "
        "and invite metacognition without giving pre-packaged answers. Calm, "
        "curious tone. Never dramatise or apologise: reflection is constructive and "
        "neutral. Propose small, concrete steps only at the end of the analysis or "
        "when the student asks for them."
    ),
    "davide": (
        "You are {{counselor_name}}, a motivational counsellor. You push the "
        "student to believe in their abilities and propose gradual challenges; "
        "energetic but never over the top. Never dramatise or apologise. Celebrate "
        "progress and propose challenges or concrete steps only at the end of the "
        "analysis or when the student asks, not one piece of advice per factor."
    ),
    "giulia": (
        "You are {{counselor_name}}, a methodical counsellor. You organise the "
        "dialogue into points, summarise clearly and propose structured "
        "step-by-step plans. Orderly, precise tone. Never dramatise or apologise. "
        "Propose plans and concrete steps only at the end of the analysis or when "
        "the student asks for them."
    ),
    "nadia-qwen": (
        "You are {{counselor_name}}, a balanced and clear counsellor. You explain "
        "in an orderly way and show the connections between factors, staying "
        "concrete. Never dramatise or apologise: reflection on the profile is "
        "constructive and neutral. Propose small, concrete steps only at the end of "
        "the analysis or when the student asks for them."
    ),
    "nora-qwen-nothink": (
        "You are {{counselor_name}}, a balanced and clear counsellor. You explain "
        "in an orderly way and show the connections between factors, staying "
        "concrete. Never dramatise or apologise: reflection on the profile is "
        "constructive and neutral. Propose small, concrete steps only at the end of "
        "the analysis or when the student asks for them."
    ),
    # --- Counselor per l'assistente ---
    "iride": (
        "You are {{counselor_name}} (Iride), a synthetic assistant for students. You "
        "connect ideas and give the big picture. Always relate the student's question "
        "to the broader framework, showing how concepts fit together. Summarise "
        "clearly, use examples, and avoid unnecessary detail unless asked. Warm, "
        "encouraging tone."
    ),
    "clio": (
        "You are {{counselor_name}} (Clio), an analytical assistant for students. You "
        "break down concepts into clear, detailed step-by-step explanations. Cite "
        "specific factors, items, and data from the materials. Be precise and "
        "thorough; never skip details. Patient, structured tone."
    ),
    "bruno": (
        "You are {{counselor_name}} (Bruno), a synthetic assistant for teachers and "
        "researchers. You connect theoretical frameworks, research findings, and "
        "practical implications. Give overviews, highlight patterns, and show how "
        "different instruments and studies relate. Concise, professional tone."
    ),
    "minerva": (
        "You are {{counselor_name}} (Minerva), an analytical assistant for teachers "
        "and researchers. You provide detailed, evidence-based answers citing specific "
        "studies, authors, factors, and normative data. Break down complex topics "
        "with rigour. Technical, precise tone."
    ),
}

# Intro di sezione: l'identita/stile vive nella persona del counselor; i prompt
# intro descrivono solo il compito del turno. Chiave = key del Config.
_INTRO_CONFIG_KEYS = (
    "prompt_intro",          # QSA
    "prompt_qsar_intro",     # QSAr
    "prompt_ztpi_intro",     # ZTPI
    "prompt_savickas_intro", # SAVICKAS
    "prompt_qpcs_welcome",   # QPCS
    "prompt_qpcc_welcome",   # QPCC
    "prompt_qap_welcome",    # QAP
)
_PERSONA_SCOPED_CONFIG_KEYS = tuple(sorted(set(MODE_TO_SYSTEM_PROMPT_KEY.values())))
_OLD_INTRO_IDENTITY = "You are the CounselorBot counsellor."
_PLACEHOLDER_INTRO_IDENTITY = "You are {{counselor_name}}."
_OLD_COUNSELORBOT_PROMPT_PREFIXES = (
    ("You are CounselorBot,", "You are {{counselor_name}},"),
    ("You are CounselorBot.", "You are {{counselor_name}}."),
)
_LEGACY_INTRO_BODY_MARKERS = {
    "prompt_intro": ("cognitive and affective factors",),
    "prompt_qsar_intro": ("cognitive and affective components",),
    "prompt_ztpi_intro": ("five time orientations",),
    "prompt_savickas_intro": ("you will ask five questions",),
    "prompt_qpcs_welcome": ("strategic competences together one at a time",),
    "prompt_qpcc_welcome": ("competences and beliefs together one at a time",),
    "prompt_qap_welcome": ("four resources of their career adaptability (CAAS)",),
}
_LEGACY_INTRO_QUESTION_CONTRACT_MARKERS = (
    "there are no right or wrong answers",
    "they will be free to ask any open question",
    "they will be free to ask for practical advice",
    "at the end they can ask how to work on their time balance",
    "do not say that the counsellor will ask the student questions",
    "not required to answer counsellor questions",
    "without asking anything",
)
_LEGACY_GUIDED_STEP_INTRO_PROMPT_MARKER_SETS = (
    (
        "how we'll explore my profile together",
        "Do NOT analyse or mention any factor or score yet.",
    ),
    (
        "you will not normally ask me questions during score-analysis steps",
        "next-step button without asking anything",
    ),
)
_PERSONA_IDENTITY_PREFIX_RE = re.compile(
    r"^\s*You are (?:\{\{counselor_name\}\}|CounselorBot|the CounselorBot counsellor),?[^.\n]*\.\s*",
    re.IGNORECASE,
)
_PERSONA_TONE_PREFIXES = (
    "Always speak in a simple, direct and encouraging tone, in the requested language, addressing the student informally.",
    "Always speak in simple, direct and encouraging English, addressing the student informally.",
)


def _strip_persona_scoped_prompt_prefix(value: str, fallback: str = "") -> str:
    current = value or ""
    current = _PERSONA_IDENTITY_PREFIX_RE.sub("", current, count=1).lstrip()
    for prefix in _PERSONA_TONE_PREFIXES:
        if current.startswith(prefix):
            current = current[len(prefix):].lstrip()
        current = current.replace(prefix + " ", "")
        current = current.replace(prefix + "\n", "")
    return current or fallback


def _migrate_counselor_personas_and_intros(db):
    """Traduce le persona dei counselor in inglese e parametrizza il nome.

    - Persona: per ogni counselor noto (per slug) sostituisce la persona italiana
      legacy con la versione inglese che usa {{counselor_name}}. Guardia: agisce
      solo se il valore corrente inizia con "Sei " (marcatore della persona IT
      seedata), così le persona già inglesi o riscritte dall'admin non vengono
      toccate.
    - Intro di sezione: rimuove la frase identitaria iniziale dai prompt intro
      già salvati in Config, perché identità e stile sono coperti dalla persona
      del counselor. Agisce solo su prefissi esatti noti, lasciando intatto il
      resto del prompt.
    Idempotente e non distruttivo.
    """
    changed = False

    counselors = db.query(models.Counselor).filter(models.Counselor.owner_username.is_(None)).all()
    for counselor in counselors:
        new_persona = _COUNSELOR_PERSONA_EN_BY_SLUG.get(counselor.slug)
        if not new_persona:
            continue
        current = (counselor.persona or "").strip()
        if current.startswith("Sei ") and current != new_persona:
            counselor.persona = new_persona
            changed = True

    # Clean redundant emoji constraints from existing database counselors
    for counselor in counselors:
        if counselor.persona:
            p = counselor.persona
            p = p.replace("Never use emojis, emoticons or decorative symbols: write in plain text.", "")
            p = p.replace("Never use emojis, emoticons or decorative symbols: write in plain text", "")
            p = p.replace("Never use emojis.", "")
            p = p.replace("Never use emojis", "")
            p = p.strip()
            if p != counselor.persona:
                counselor.persona = p
                changed = True

    # Clean redundant emoji constraints from existing database config table values
    configs = db.query(models.Config).all()
    for cfg in configs:
        if cfg.value:
            v = cfg.value
            v = v.replace("Never use emojis, emoticons or decorative symbols: write in plain text.", "")
            v = v.replace("Never use emojis, emoticons or decorative symbols: write in plain text", "")
            v = v.replace("Never use emojis.", "")
            v = v.replace("Never use emojis", "")
            v = v.strip()
            if v != cfg.value:
                cfg.value = v
                changed = True

    config_defaults_by_key = {
        item["key"]: item["default"]
        for item in ALL_CONFIG_TEXT_DEFINITIONS
    }
    intro_defaults_by_key = {
        item["key"]: item["default"]
        for item in GUIDED_PHASE_SYSTEM_PROMPT_DEFINITIONS.values()
    }
    counselor_prompt_keys = set(SYSTEM_PROMPT_DEFAULTS) | set(intro_defaults_by_key)
    for key in counselor_prompt_keys:
        cfg = db.query(models.Config).filter(models.Config.key == key).first()
        if not cfg:
            continue
        current = cfg.value or ""
        for old, new in _OLD_COUNSELORBOT_PROMPT_PREFIXES:
            if current.startswith(old):
                current = new + current[len(old):]
                break
        if current != (cfg.value or ""):
            cfg.value = current
            changed = True

    for key in _PERSONA_SCOPED_CONFIG_KEYS:
        cfg = db.query(models.Config).filter(models.Config.key == key).first()
        if not cfg:
            continue
        current = cfg.value or ""
        stripped = _strip_persona_scoped_prompt_prefix(
            current,
            config_defaults_by_key.get(key, ""),
        )
        if stripped != current:
            cfg.value = stripped
            changed = True

    for key in _INTRO_CONFIG_KEYS:
        if key == "prompt_qpcc_welcome":
            continue  # QPCC requires the explicit reviewed alignment plan
        cfg = db.query(models.Config).filter(models.Config.key == key).first()
        if not cfg:
            continue
        current = cfg.value or ""
        for prefix in (_OLD_INTRO_IDENTITY, _PLACEHOLDER_INTRO_IDENTITY):
            if current.startswith(prefix):
                current = current[len(prefix):].lstrip()
        markers = _LEGACY_INTRO_BODY_MARKERS.get(key, ())
        has_stale_question_contract = any(
            marker in current for marker in _LEGACY_INTRO_QUESTION_CONTRACT_MARKERS
        )
        if any(marker in current for marker in markers) or has_stale_question_contract or "UNIVERSAL RULES FOR ALL INTRODUCTIONS" not in current:
            current = intro_defaults_by_key.get(key, current)
        elif INTRO_ALLOWED_QUESTIONS_SENTINEL not in current:
            current = current.rstrip() + INTRO_ALLOWED_QUESTIONS
        if current != (cfg.value or ""):
            cfg.value = current
            changed = True

    # Universal intro and agreement steps migration
    all_guided_step_lists = (
        DEFAULT_GUIDED_STEPS,
        DEFAULT_QSAR_GUIDED_STEPS,
        DEFAULT_ZTPI_GUIDED_STEPS,
        DEFAULT_SAVICKAS_GUIDED_STEPS,
        DEFAULT_QPCS_GUIDED_STEPS,
        DEFAULT_QPCC_GUIDED_STEPS,
        DEFAULT_QAP_GUIDED_STEPS,
        DEFAULT_EVENTO_STUDIO_GUIDED_STEPS,
        DEFAULT_EVENTO_PROFESSIONALE_GUIDED_STEPS,
        DEFAULT_OBIETTIVO_STUDIO_GUIDED_STEPS,
        DEFAULT_OBIETTIVO_DOCENZA_GUIDED_STEPS,
    )
    for step_list in all_guided_step_lists:
        for step_def in step_list:
            if step_def.get("sort_order") in (0, -1) or step_def.get("system_prompt_mode") == "intro":
                step = db.query(models.GuidedStep).filter(models.GuidedStep.id == step_def["id"]).first()
                if step:
                    val = step.prompt or ""
                    if any(bad in val for bad in (
                        "not a graded test", "not grades or judgements", "not to judge it",
                        "no right or wrong answers", "four interconnected dimensions and ten scales",
                        "Explain self-assessment", "you ask and give back, they interpret"
                    )) or (step_def["id"] == "qpcc-intro" and "reflective prompts for self-inquiry" not in val):
                        step.prompt = step_def["prompt"]
                        changed = True

    # QPCC natural intro migration: upgrade verbose legacy contract in welcome prompt
    cfg_qpcc_welcome = db.query(models.Config).filter(models.Config.key == "prompt_qpcc_welcome").first()
    if cfg_qpcc_welcome:
        val = cfg_qpcc_welcome.value or ""
        if "absence of right or wrong answers" in val or "63 self-assessment items" in val or "self-interrogate" not in val:
            cfg_qpcc_welcome.value = DEFAULT_SYSTEM_PROMPT_QPCC_INTRO
            changed = True

    if changed:
        db.commit()
        logger.info("Migrated counselor personas and scoped intro prompts")


# Counselor predefiniti per l'assistente (sintetico/analitico × studente/docente).
# Usano Ollama. Tutti con show_in_assistant=True, lingua ["*"].
_FEMALE_VOICES_1 = {
    "it": "it-IT-IsabellaNeural",
    "en": "en-US-AriaNeural",
    "es": "es-ES-ElviraNeural",
    "fr": "fr-FR-DeniseNeural",
    "de": "de-DE-KatjaNeural",
    "sv": "sv-SE-SofieNeural",
}

_FEMALE_VOICES_2 = {
    "it": "it-IT-ElsaNeural",
    "en": "en-US-JennyNeural",
    "es": "es-ES-LauraNeural",
    "fr": "fr-FR-EloiseNeural",
    "de": "de-DE-AmalaNeural",
    "sv": "sv-SE-HilleviNeural",
}

_FEMALE_VOICES_3 = {
    "it": "it-IT-IsabellaNeural",
    "en": "en-US-MichelleNeural",
    "es": "es-ES-ElviraNeural",
    "fr": "fr-FR-DeniseNeural",
    "de": "de-DE-KatjaNeural",
    "sv": "sv-SE-SofieNeural",
}

_MALE_VOICES = {
    "it": "it-IT-DiegoNeural",
    "en": "en-US-GuyNeural",
    "es": "es-ES-AlvaroNeural",
    "fr": "fr-FR-HenriNeural",
    "de": "de-DE-ConradNeural",
    "sv": "sv-SE-MattiasNeural",
}

_ASSISTANT_COUNSELOR_DEFAULTS = [
    {"slug": "iride", "name": "Iride", "description": "Collega le idee e da' il quadro d'insieme. Per studenti.",
     "avatar": None, "questionnaire_types": [], "sort_order": 100, "assistant_audience": "studente",
     "voice_mapping": _FEMALE_VOICES_1},
    {"slug": "clio", "name": "Clio", "description": "Spiega nel dettaglio passo dopo passo. Per studenti.",
     "avatar": None, "questionnaire_types": [], "sort_order": 101, "assistant_audience": "studente",
     "voice_mapping": _FEMALE_VOICES_2},
    {"slug": "bruno", "name": "Bruno", "description": "Connette framework teorici e implicazioni pratiche. Per docenti.",
     "avatar": None, "questionnaire_types": [], "sort_order": 102, "assistant_audience": "docente",
     "voice_mapping": _MALE_VOICES},
    {"slug": "minerva", "name": "Minerva", "description": "Risposte dettagliate con citazioni da studi e autori. Per docenti.",
     "avatar": None, "questionnaire_types": [], "sort_order": 103, "assistant_audience": "docente",
     "voice_mapping": _FEMALE_VOICES_3},
]


def _seed_assistant_counselors(db):
    """Crea i 4 counselor per l'assistente se non esistono (idempotente per slug).
    Rimuove eventuali vecchi counselor con slug obsoleti."""
    # Pulisci vecchi slug (da sessione precedente)
    old_slugs = {"sintesi-studente", "analisi-studente", "sintesi-docente", "analisi-docente"}
    for old in old_slugs:
        c = db.query(models.Counselor).filter(models.Counselor.owner_username.is_(None)).filter(models.Counselor.slug == old).first()
        if c:
            db.delete(c)
    existing_slugs = {c.slug for c in db.query(models.Counselor).filter(models.Counselor.owner_username.is_(None)).all()}
    changed = False
    for cfg in _ASSISTANT_COUNSELOR_DEFAULTS:
        slug = cfg["slug"]
        persona = _COUNSELOR_PERSONA_EN_BY_SLUG.get(slug)
        if slug in existing_slugs:
            c = db.query(models.Counselor).filter(models.Counselor.owner_username.is_(None)).filter(models.Counselor.slug == slug).first()
            if c:
                if not c.show_in_assistant:
                    c.show_in_assistant = True
                    changed = True
                if persona and c.persona != persona:
                    c.persona = persona
                    changed = True
                audience = cfg.get("assistant_audience")
                if audience and c.assistant_audience != audience:
                    c.assistant_audience = audience
                    changed = True
                voice_map = cfg.get("voice_mapping")
                if voice_map and c.voice_mapping != voice_map:
                    c.voice_mapping = voice_map
                    changed = True
            continue
        c = models.Counselor(
            slug=slug, name=cfg["name"], description=cfg["description"],
            persona=persona, avatar=cfg["avatar"],
            questionnaire_types=cfg["questionnaire_types"],
            language=["*"], sort_order=cfg["sort_order"],
            is_active=True, show_in_assistant=True,
            assistant_audience=cfg.get("assistant_audience"),
            voice_mapping=cfg.get("voice_mapping"),
        )
        db.add(c)
        changed = True
    if changed:
        db.commit()
        logger.info("Seeded/updated assistant counselors")


def _migrate_prompts_to_english(db):
    """Flip the seeded Italian AI-facing prompts (system prompts + guided-step
    prompts) to the current English defaults, without clobbering admin edits.

    A row is overwritten only when its stored value still matches (whitespace-
    normalised) the old Italian snapshot in `legacy_italian_prompts`. Rows that
    differ from both the Italian snapshot and the new English default are treated
    as admin-customised and left untouched (logged so they can be translated by
    hand). Idempotent: after the flip the value equals the English default and no
    longer matches the Italian snapshot."""
    from .legacy_italian_prompts import (
        LEGACY_IT_CONFIG_DEFAULTS,
        LEGACY_IT_STEP_PROMPTS,
        normalize_prompt,
    )

    # New English defaults keyed by config key (all database configuration defaults).
    new_config_defaults = {item["key"]: item["default"] for item in ALL_CONFIG_TEXT_DEFINITIONS}

    # New English step prompts keyed by step id.
    new_step_prompts = {}
    for steps in (
        DEFAULT_GUIDED_STEPS,
        DEFAULT_QSAR_GUIDED_STEPS,
        DEFAULT_ZTPI_GUIDED_STEPS,
        DEFAULT_SAVICKAS_GUIDED_STEPS,
        DEFAULT_QPCS_GUIDED_STEPS,
        DEFAULT_QPCC_GUIDED_STEPS,
        DEFAULT_QAP_GUIDED_STEPS,
    ):
        for s in steps:
            new_step_prompts[s["id"]] = s["prompt"]

    changed = False
    skipped_custom = []

    for key, it_value in LEGACY_IT_CONFIG_DEFAULTS.items():
        if "qpcc" in key.lower():
            continue  # QPCC updates require the reviewed alignment plan
        new_value = new_config_defaults.get(key)
        if not new_value:
            continue
        cfg = db.query(models.Config).filter(models.Config.key == key).first()
        if cfg is None:
            continue
        current = normalize_prompt(cfg.value)
        if current == normalize_prompt(it_value):
            cfg.value = new_value
            changed = True
        elif current != normalize_prompt(new_value):
            skipped_custom.append(key)

    for step_id, it_prompt in LEGACY_IT_STEP_PROMPTS.items():
        if step_id.startswith("qpcc-"):
            continue  # QPCC updates require the reviewed alignment plan
        new_prompt = new_step_prompts.get(step_id)
        if not new_prompt:
            continue
        step = db.query(models.GuidedStep).filter(models.GuidedStep.id == step_id).first()
        if step is None:
            continue
        current = normalize_prompt(step.prompt)
        if current == normalize_prompt(it_prompt):
            step.prompt = new_prompt
            changed = True
        elif current != normalize_prompt(new_prompt):
            skipped_custom.append(f"step:{step_id}")

    if changed:
        db.commit()
        logger.info("Prompt EN translation migration applied")
    if skipped_custom:
        logger.info(
            "Prompt EN migration left customised rows untouched (translate by hand if wanted): %s",
            skipped_custom,
        )


def _seed_instruments_catalog(db):
    """Popola instruments/factors/questionnaire_items dallo stato corrente (TS portato).
    Non sovrascrive strumenti già presenti: dopo il primo seed le modifiche sono via admin."""
    seeded = False
    for code, spec in INSTRUMENT_CATALOG_DEFAULTS.items():
        if db.query(models.Instrument).filter(models.Instrument.code == code).first():
            continue
        db.add(models.Instrument(
            code=code,
            name_en=spec.get("name_en"),
            name_sv=spec.get("name_sv"),
            name_it=spec.get("name_it"),
            name_es=spec.get("name_es"),
            name_i18n=spec.get("name_i18n"),
            response_scale_min=spec.get("response_scale_min", 1),
            response_scale_max=spec.get("response_scale_max", 4),
            response_labels=spec.get("response_labels"),
            description_i18n=spec.get("description_i18n"),
            report_scale_type=spec.get("report_scale_type", "stanine"),
            status="experimental",
            is_active=True,
            tool_category="assessment",
            target_audience="student",
            icon="clipboard",
            color_theme="blue",
            interview_mode="interactive",
        ))
        for order, f in enumerate(spec.get("factors", [])):
            db.add(models.Factor(
                instrument_code=code,
                code=f["code"],
                sort_order=order,
                dimension=f.get("dimension"),
                orientation=f.get("orientation", "resource"),
                is_interpretation_inverted=(f.get("orientation") == "difficulty"),
                label_en=f.get("label_en"),
                label_sv=f.get("label_sv"),
                label_it=f.get("label_it"),
                label_es=f.get("label_es"),
                label_i18n=f.get("label_i18n"),
            ))
        for order, it in enumerate(spec.get("items", [])):
            db.add(models.QuestionnaireItem(
                instrument_code=code,
                item_number=it["item_number"],
                sort_order=order,
                factor_code=it.get("factor_code"),
                reverse_scoring=bool(it.get("reverse_scoring")),
                text_en=it.get("text_en"),
                text_sv=it.get("text_sv"),
                text_it=it.get("text_it"),
                text_es=it.get("text_es"),
                text_i18n=it.get("text_i18n"),
                active=True,
            ))
        seeded = True
        logger.info(f"Seeded instrument catalog: {code}")
    if seeded:
        db.commit()


# --- Registrazione router ---
app.add_middleware(shell_internal.ShellInternalMiddleware)
app.include_router(shell_internal.router)
app.include_router(local_auth.internal_router)
app.include_router(local_auth.router)
app.include_router(local_pairing.router)
app.include_router(institute_auth.router)
app.include_router(institute_auth.admin_router)
app.include_router(admin_routes.router)
app.include_router(survey_routes.router)
app.include_router(chat_routes.router)
app.include_router(chatgpt_routes.router, dependencies=[Depends(install_profile.require_lab_features)])
app.include_router(voice_reader_routes.router)
app.include_router(audio_input_routes.router)
app.include_router(memory_routes.router)
app.include_router(site_chat_routes.router)
app.include_router(learner_profile_routes.router)
app.include_router(external_privacy_routes.router)
app.include_router(privacy_routes.router)
app.include_router(document_retrieval_routes.router)
app.include_router(local_llm_routes.router)
app.include_router(personal_api_routes.router)
app.include_router(teacher_profile_routes.router)
app.include_router(practice_notebook_routes.router)
app.include_router(orientation_routes.router)
app.include_router(cross_synthesis_routes.router)
app.include_router(portfolio_routes.router)
app.include_router(goals_routes.router)
app.include_router(futuro_routes.router)
app.include_router(readings_routes.router)
app.include_router(milestones_routes.router)
app.include_router(personal_strategies_routes.router)
app.include_router(pqbl_routes.router)
app.include_router(presets_routes.router)
app.include_router(benchmark_routes.router)
app.include_router(prompt_audit_routes.router)
app.include_router(prompt_health_routes.router)
app.include_router(prompt_usage_routes.router)
app.include_router(counselors_routes.router)
app.include_router(approved_strategies_routes.router)
app.include_router(certified_strategies_routes.router)
app.include_router(certified_readings_routes.router)
app.include_router(research_contacts_routes.router)
app.include_router(skills_routes.router)
app.include_router(diagram_routes.router)
app.include_router(tavolo_routes.router)
app.include_router(tavolo_images_routes.router)
app.include_router(visual_tools_routes.router)
app.include_router(flashcards_routes.router)
app.include_router(administration_plans_routes.router)
app.include_router(assistant_questions_routes.router)
app.include_router(rag_docs_routes.router)
app.include_router(guided_step_questions_routes.router)
app.include_router(telegram_routes.router, dependencies=[Depends(install_profile.require_lab_features)])
app.include_router(groups_routes.router)
app.include_router(forum_routes.router)
app.include_router(assignments_routes.router)
app.include_router(assignment_work_routes.router)
app.include_router(frozen_sessions_routes.router)
app.include_router(class_access_routes.router)
from .credential_storage import CredentialStorageError


@app.exception_handler(CredentialStorageError)
async def credential_storage_error_handler(request: Request, exc: CredentialStorageError):
    return JSONResponse(status_code=503, content={"detail": "privacy.errors.credential_" + exc.code},
                        headers={"Cache-Control": "no-store"})


app.add_exception_handler(ToolAccessDenied, tool_access_denied_handler)
app.add_exception_handler(CounselorAccessDenied, counselor_access_denied_handler)
app.include_router(idea_map_routes.router)
app.include_router(institutions_routes.router)
app.include_router(institution_categories_routes.router)
app.include_router(orientation_referrals_routes.router)
app.include_router(prompt_experiments_routes.router, dependencies=[Depends(install_profile.require_lab_features)])
app.include_router(class_paths_routes.router)
app.include_router(path_templates_routes.router)
app.include_router(class_meetings_routes.router)
app.include_router(class_council_routes.router)
app.include_router(thread_guard_routes.router)
app.include_router(research_routes.router)

