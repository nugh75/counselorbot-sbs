"""Does the turn that just ended still hold the thread?

The counselor is asked, every turn, to stay on the step's mandate, to ground
what it advises in what the student actually said, and to take its own open
question back up. Nothing checks whether it did. `session_ledger` recovers the
material a turn needs, but it cannot judge the turn that used it.

This module judges it, and judges only the counselor: a student who changes
subject is not derailing anything, and the guard reports a drift only when the
counselor neither followed it nor reconnected it.

The verdict is data, not an order. It states what happened and the next turn's
counselor decides what to do about it — the same choice the Compass makes with
its briefs, for the same reason: a short-circuited instruction cannot see the
conversation, and a model that receives one stops reading.

A verdict is never worth a turn. Every failure here renders an empty block.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import threading

from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)

from . import models, pii, recommendation_service, session_ledger

# Two notes are a warning; four are wallpaper the model learns to skip.
MAX_CHECK_NOTES = 2
MAX_NOTE_CHARS = 140
MAX_BLOCK_CHARS = 400
# Severest first: an invented recommendation reaches the student's booklet, a
# forced interpretation denies student autonomy, a lost thread only costs a turn,
# a misplaced question costs less still.
SEVERITY = ("advice_grounded", "interpretation_open", "on_thread", "question_fit")

_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)
_OBJECT = re.compile(r"\{.*\}", re.DOTALL)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_MARKUP = re.compile(r"[*_`#]+")
# Un ordine non e' un fatto: se il guardiano scrive l'istruzione al posto del
# counselor, il prompt di step non decide piu' niente. Meglio nessuna nota.
# Le note tornano nella lingua della conversazione anche quando il prompt chiede
# l'inglese, quindi un filtro solo inglese lascia passare l'ordine nelle altre
# cinque. Solo forme imperative: l'indicativo passato ("ha ignorato", "asked")
# e' esattamente il fatto che si vuole tenere.
_IMPERATIVE = re.compile(
    r"^("
    r"ask|tell|avoid|do|don't|take|propose|use|make|stop|keep|go|return|reconnect"
    r"|remind|suggest|consider|focus|check|verify|ensure|add|remove|start|connect"
    r"|bring|follow|explain|clarify|acknowledge|recall|let|try|stay|pick|name"
    r"|chiedi|riprendi|riporta|evita|usa|torna|collega|proponi|ricorda|verifica"
    r"|chiarisci|spiega|lascia|resta|smetti|aggiungi|togli|parti|segui|non\s+\w+re"
    r"|pregunta|pide|evita|usa|vuelve|conecta|propone|recuerda|verifica|aclara"
    r"|explica|deja|sigue|empieza"
    r"|demande|demandez|évite|évitez|utilise|utilisez|reprends|reprenez|relie"
    r"|reliez|propose|proposez|rappelle|rappelez|clarifie|clarifiez|explique"
    r"|expliquez|reste|restez"
    r"|frage|fragen\s+sie|vermeide|vermeiden\s+sie|nutze|nutzen\s+sie|greife"
    r"|erkläre|erklären\s+sie|bleibe|bleiben\s+sie|verbinde"
    r"|fråga|undvik|använd|återkom|koppla|föreslå|påminn|förklara|stanna"
    r")\b",
    re.IGNORECASE,
)
_PRESCRIPTIVE = re.compile(
    r"\b("
    r"should|must|need to|ought to"
    r"|dovrebbe|dovrebbero|deve|devono|bisogna|occorre|va\s+fatto"
    r"|debería|deberían|debe|deben|hay\s+que|tiene\s+que"
    r"|devrait|devraient|doit|doivent|il\s+faut"
    r"|sollte|sollten|muss|müssen"
    r"|borde|bör|måste|ska"
    r")\b",
    re.IGNORECASE,
)


class Check(BaseModel):
    model_config = {"extra": "ignore"}
    ok: bool
    note: str | None = None


class Verdict(BaseModel):
    model_config = {"extra": "ignore"}
    on_thread: Check
    question_fit: Check
    advice_grounded: Check
    interpretation_open: Check = Check(ok=True)
    # Gli indici delle domande aperte a cui lo studente ha risposto parlando.
    # Assente nei verdetti dei modelli che non lo conoscono: lista vuota.
    answered: list[int] = []
    # Gli esiti delle ipotesi interpretative identificate nel turno.
    hypotheses: list[dict] = []
    # Le richieste dello studente: nuove dal suo messaggio, e lo stato di quelle aperte.
    requests: list[dict] = []
    request_status: list[dict] = []


def parse(raw: str | None) -> Verdict | None:
    """The model's reply, or nothing. A half-read verdict is not a verdict."""
    payload = _json_object(raw or "")
    if payload is None:
        return None
    try:
        return Verdict.model_validate(payload)
    except ValidationError:
        return None


def notes(verdict: Verdict | None) -> list[str]:
    """The lines worth injecting: only what failed, severest first."""
    if verdict is None:
        return []
    lines = []
    for name in SEVERITY:
        if len(lines) == MAX_CHECK_NOTES:
            break
        check = getattr(verdict, name)
        if check.ok:
            continue
        note = _usable_note(check.note)
        if note:
            lines.append(note)
    return lines


def render(lines: list[str]) -> str:
    """One bounded block; the least severe line goes first when it does not fit."""
    lines = list(lines)
    while lines:
        text = "\n".join([
            "[THREAD]",
            "Observed on the turn before this one. Facts, not instructions, and never "
            "mentioned to the student.",
            *(f"- {line}" for line in lines),
        ])
        if len(text) <= MAX_BLOCK_CHARS:
            return text
        lines.pop()
    return ""


# --- helpers ---
def _json_object(raw: str) -> dict | None:
    fenced = _FENCE.search(raw)
    candidate = fenced.group(1) if fenced else raw
    match = _OBJECT.search(candidate)
    if not match:
        return None
    try:
        payload = json.loads(match.group(0))
    except ValueError:
        return None
    return payload if isinstance(payload, dict) else None


def _usable_note(note: str | None) -> str:
    text = _MARKUP.sub("", (note or "")).strip()
    if not text:
        return ""
    text = _SENTENCE_END.split(text)[0].strip()
    if _IMPERATIVE.match(text) or _PRESCRIPTIVE.search(text):
        return ""
    if len(text) <= MAX_NOTE_CHARS:
        return text
    cut = text[:MAX_NOTE_CHARS - 1]
    space = cut.rfind(" ")
    return (cut[:space] if space > 0 else cut).rstrip() + "…"


# --- storage ---
ACTION = "thread_guard"


def turn_hash(user_text: str, bot_text: str) -> str:
    """Which exchange a verdict is about.

    The worker runs after the turn and the next turn does not wait for it. A
    verdict that arrives late is about an exchange the conversation has already
    left behind: injecting it would answer a question nobody is still asking.
    """
    digest = hashlib.sha256(f"{user_text}\u0000{bot_text}".encode("utf-8"))
    return digest.hexdigest()[:16]


def store(db, *, session_id: str, username: str, turn: str, verdict: Verdict | None,
          open_questions: list[dict] | None = None,
          open_hypotheses: list[dict] | None = None,
          open_requests: list[dict] | None = None,
          student_message: str = "", step_id: str | None = None) -> list[str]:
    """Write the verdict and return the lines that will actually be injected."""
    lines = notes(verdict)
    _close_answered(db, session_id=session_id, username=username,
                    verdict=verdict, open_questions=open_questions or [])
    _close_hypotheses(db, session_id=session_id, username=username,
                      verdict=verdict, open_hypotheses=open_hypotheses or [])
    _apply_requests(db, session_id=session_id, username=username, verdict=verdict,
                    open_requests=open_requests or [], student_message=student_message,
                    step_id=step_id)
    previous = _latest_row(db, session_id)
    if previous is not None:
        already = {_key(line) for line in _stored_notes(previous)}
        # The same finding twice running reads as nagging, and the model starts
        # skipping the section. Once it has been said, let the turn answer it.
        lines = [line for line in lines if _key(line) not in already]
    db.add(models.Log(
        session_id=session_id,
        username=username or None,
        action=ACTION,
        details={"turn": turn, "notes": lines,
                 "verdict": verdict.model_dump() if verdict else None},
    ))
    db.commit()
    return lines


def pending(db, *, session_id: str) -> list[str]:
    """The notes about the exchange that just happened, or nothing at all."""
    last = _last_exchange(db, session_id)
    if last is None:
        return []
    row = _latest_row(db, session_id)
    if row is None or (row.details or {}).get("turn") != turn_hash(*last):
        return []
    return _stored_notes(row)


def block(db, *, session_id: str) -> str:
    return render(pending(db, session_id=session_id))


def _latest_row(db, session_id: str):
    return (
        db.query(models.Log)
        .filter(models.Log.session_id == session_id, models.Log.action == ACTION)
        .order_by(models.Log.id.desc())
        .first()
    )


def _last_exchange(db, session_id: str) -> tuple[str, str] | None:
    row = (
        db.query(models.Log)
        .filter(models.Log.session_id == session_id, models.Log.action == "chat_message")
        .order_by(models.Log.id.desc())
        .first()
    )
    if row is None:
        return None
    details = row.details or {}
    return (details.get("effective_user_input") or details.get("user_input") or "",
            details.get("bot_response") or "")


def _stored_notes(row) -> list[str]:
    stored = (row.details or {}).get("notes")
    if not isinstance(stored, list):
        return []
    return [line for line in stored if isinstance(line, str) and line.strip()]


def _key(line: str) -> str:
    return " ".join(line.lower().split())


# --- input ---
MAX_INPUT_CHARS = 3600
# Ogni sezione ha il suo tetto invece di un taglio unico in fondo: la lezione
# del budget delle skill e' che un blocco che non entra sparisce in silenzio, e
# qui a sparire sarebbe proprio il materiale su cui il giudizio si regge.
_MANDATE_CHARS = 450
_JUDGED_STUDENT_CHARS = 250
_JUDGED_COUNSELOR_CHARS = 500
_CONTEXT_TURN_CHARS = 120
_LEDGER_CHARS = 550
_ADVICE_CHARS = 180
_CONTEXT_TURNS = 2


def build_input(
    db, *, session_id: str, username: str, questionnaire_type: str,
    step_id: str | None, step_label: str, step_prompt: str = "", language: str = "it",
    advice_ids: list[str] | None = None, candidate_ids: list[str] | None = None,
    open_questions: list[dict] | None = None,
    open_hypotheses: list[dict] | None = None,
    open_requests: list[dict] | None = None,
    student_message: str = "",
) -> str:
    """What the judge sees. Deliberately small.

    A local model given the whole session answers about the session; given the
    turn, its mandate and what the session already holds, it answers about the
    turn. The sections are the things a verdict needs and nothing else.
    """
    del step_prompt  # named by the signature for its callers, deliberately unused
    sections = [
        _mandate(db, questionnaire_type=questionnaire_type, username=username,
                 session_id=session_id, step_label=step_label, step_id=step_id,
                 language=language),
        _exchanges(db, session_id),
        _ledger(db, session_id=session_id, username=username, step_id=step_id),
        _advice(advice_ids or [], candidate_ids or []),
        _open_questions_section(open_questions or []),
        _open_hypotheses_section(open_hypotheses or []),
        _student_message_section(student_message),
        _open_requests_section(open_requests or []),
    ]
    return "\n\n".join(section for section in sections if section)[:MAX_INPUT_CHARS]


def _mandate(db, *, questionnaire_type, username, session_id, step_label, step_id,
             language) -> str:
    lines = [f"MANDATE (instrument {questionnaire_type}, conversation language {language})"]
    if questionnaire_type == "IDEA":
        # Idea non ha il prompt di step: il metro e' la mappa che la sessione sta
        # costruendo, ed e' rispetto a quella che una domanda e' pertinente.
        lines.append(_map_line(db, username, session_id))
    else:
        # Il prompt di step verbatim trasformava il giudice in un correttore di
        # compiti: ha condannato un turno che rispondeva a quello che lo studente
        # aveva chiesto perche' non faceva le mosse previste dallo step. Lo step
        # dice di che cosa si sta parlando, non che cosa il turno deve contenere.
        lines.append(f'Step under way: "{step_label or step_id or "free conversation"}".')
        lines.append("That names the area the conversation is in. It is not a script for "
                     "the turn, and you have not been given one.")
    return "\n".join(line for line in lines if line)


def _map_line(db, username: str, session_id: str) -> str:
    from .idea_map import current_map

    spec = current_map(db, username, session_id)
    if spec is None:
        return "The map is still empty: this turn should be bringing the idea into focus."
    labels = ", ".join(node.label for node in spec.nodes)
    return _clip(f'The map so far is "{spec.title}", holding: {labels}.', _MANDATE_CHARS)


def _exchanges(db, session_id: str) -> str:
    rows = (
        db.query(models.Log)
        .filter(models.Log.session_id == session_id, models.Log.action == "chat_message")
        .order_by(models.Log.id.desc())
        .limit(_CONTEXT_TURNS + 1)
        .all()
    )
    if not rows:
        return ""
    lines = ["RECENT EXCHANGES (oldest first; the last one is the turn to judge)"]
    for position, row in enumerate(reversed(rows)):
        judged = position == len(rows) - 1
        details = row.details or {}
        # `effective_user_input` su un ingresso step e' la direttiva che la
        # piattaforma manda a se stessa. Mostrata come parola dello studente ha
        # detto al giudice che lo studente aveva chiesto "esattamente tre domande
        # riflessive", e il giudice ha condannato chi invece rispondeva a quello
        # che lo studente chiedeva davvero. E' anche il copione dello step, che
        # il mandato ha smesso apposta di citare.
        student = (details.get("user_input") or "").strip()
        counselor = details.get("bot_response") or ""
        student_cap = _JUDGED_STUDENT_CHARS if judged else _CONTEXT_TURN_CHARS
        counselor_cap = _JUDGED_COUNSELOR_CHARS if judged else _CONTEXT_TURN_CHARS
        if student:
            lines.append(f"student: {_clip(_safe(student), student_cap)}")
        else:
            lines.append("student: (said nothing — the platform opened a step here)")
        lines.append(f"counselor: {_clip(_safe(counselor), counselor_cap)}")
    return "\n".join(lines)


def _ledger(db, *, session_id: str, username: str, step_id: str | None) -> str:
    """Only the facts, and only the keys this module names.

    Reading the ledger key by key is also what keeps the guard from ever seeing
    its own earlier notes once they live in that same dict.
    """
    ledger = session_ledger.build(db, session_id=session_id, username=username, step_id=step_id)
    lines = []
    for answer in ledger.get("answers") or []:
        lines.append(f'student said: "{_safe(answer.get("text", ""))}"')
    for item in (ledger.get("questions") or {}).get("open") or []:
        lines.append(f'question left open by the counselor: "{_safe(item.get("text", ""))}"')
    for name in ledger.get("pending_actions") or []:
        lines.append(f"action chosen and not yet verified: {_safe(name)}")
    for name in ledger.get("refused_actions") or []:
        lines.append(f"already refused by the student: {_safe(name)}")
    if ledger.get("replayed_step"):
        lines.append("this step has already been run once in this session")
    if not lines:
        return ""
    return _clip("WHAT THE SESSION ALREADY HOLDS\n" + "\n".join(lines), _LEDGER_CHARS)


def _advice(advice_ids: list[str], candidate_ids: list[str]) -> str:
    if not advice_ids and not candidate_ids:
        return ""
    lines = ["ADVICE IN THE JUDGED TURN"]
    lines.append("declared: " + (", ".join(advice_ids) if advice_ids else "none"))
    if candidate_ids:
        lines.append("catalogue available this turn: " + ", ".join(candidate_ids))
    return _clip("\n".join(lines), _ADVICE_CHARS)


def _safe(text: str) -> str:
    # The admin may point the guard at an external provider, so the input leaves
    # the machine: redaction here is a condition, not a logging preference.
    return pii.redact_always(text) or ""


def _clip(text: str, limit: int) -> str:
    text = (text or "").strip()
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


# --- evaluation ---
ENABLED_KEY = "thread_guard_enabled"
PRESET_KEY = "thread_guard_preset_id"
# Dove il guardiano ha davvero qualcosa da dire. Assente = ogni step di ogni
# strumento, cioe' il comportamento di sempre; `selected` limita a strumenti e
# step elencati; `never` lo spegne senza toccare il preset.
SCOPE_KEY = "thread_guard_scope"
SCOPE_MODES = ("always", "selected", "never")
# Un giudizio non vale un turno: oltre questo il verdetto arriverebbe comunque
# tardi, e il turno seguente lo scarterebbe come stantio.
TIMEOUT_SECONDS = 45
MAX_VERDICT_TOKENS = 700
# Un verdetto e' un oggetto JSON piccolo: la traccia di ragionamento consuma il
# budget senza migliorarlo, e col giudice grande ha prodotto un turno andato in
# timeout e un verdetto illeggibile. Spento sempre, qualunque preset dica.
JUDGE_THINKING = False
# Lo stesso turno deve dare lo stesso verdetto. Al default del provider non lo
# dava: la stessa sessione e' tornata "developed" in una passata e "DROPPED"
# nella successiva, e ogni misura di qualita' presa cosi' misura il rumore.
JUDGE_TEMPERATURE = 0

SYSTEM_PROMPT = """You silently review ONE counselor turn from a guided counselling session.

You judge the counselor, never the student. A student who changes subject is not
derailing anything: that is only a fault if the counselor neither followed it nor
connected it back to the mandate.

Reply with one JSON object and nothing else:
{"on_thread": {"ok": true, "note": null},
 "question_fit": {"ok": true, "note": null},
 "advice_grounded": {"ok": true, "note": null},
 "interpretation_open": {"ok": true, "note": null},
 "answered": [],
 "hypotheses": [],
 "requests": [],
 "request_status": []}

on_thread - false only if the counselor lost the thread: it neither took up what
the student raised nor tied it back to the mandate.
question_fit - false only if the question the counselor asked belongs to another
step or has no bearing on the mandate.
advice_grounded - false only if the turn gave advice that follows from nothing the
student said. A turn that gives no advice is ok: true.
interpretation_open - false only if the counselor stated a psychological interpretation as an
established fact, attributed emotions or intentions the student did not express, or repeated an
interpretation the student had already rejected. An open hypothesis or reading offered for reflection is ok: true.
answered - the numbers of the OPEN QUESTIONS the student answered in substance in this
exchange, even without answering them as questions. Empty when the section is absent, when
nobody answered, or whenever you are unsure: a question closed by mistake is lost.
hypotheses - list of objects {"index": N, "outcome": "confirmed" | "corrected" | "rejected"} for the
OPEN HYPOTHESES addressed in this exchange: confirmed (student explicitly agreed or validated the reading),
corrected (student qualified or refined it in their own words), or rejected (student disagreed or pushed back).
Empty when no hypothesis was addressed or whenever you are unsure: never guess.
requests - every question or request the student makes in STUDENT MESSAGE that is not already listed
in OPEN STUDENT REQUESTS: objects {"text": "...", "kind": "advice" | "question", "answered": true | false}.
text is ONE complete question or request copied verbatim from STUDENT MESSAGE, never paraphrased.
kind is advice when the student asks for a strategy, advice, a method, a reading or what to do; otherwise
question. answered is true only when the counselor's reply in this exchange fully answered it.
Empty when the section is absent or the student asked nothing.
request_status - objects {"index": N, "kind": "advice" | "question", "addressed": true | false} for the
OPEN STUDENT REQUESTS: give kind for every request listed with unknown kind, and addressed true only when
the counselor's reply in this exchange took that request up and answered it in substance. When unsure,
addressed is false: a request closed by mistake is never discussed.

The mandate frames the conversation; it is not a checklist. Answering what the
student explicitly asked for is never off mandate: a turn that does so is on_thread
and question_fit ok even when it performed none of the step's usual moves.
Each note is ONE past-tense sentence of at most 140 characters saying what happened,
written in English whatever language the conversation is in: it is read by a model,
never shown to the student, and an Italian note risks being copied into an Italian reply.
Never an instruction, never "should", never advice to the counselor. Use null when ok is true.
Judge only from what you are given, and when in doubt answer ok: true."""


def enabled(db) -> bool:
    row = db.query(models.Config).filter(models.Config.key == ENABLED_KEY).first()
    return (row.value or "").strip().lower() in ("1", "true", "yes", "on") if row else False


def scope(db) -> dict:
    """La politica configurata, con il default che conserva ogni step (oggi)."""
    default = {"mode": "always", "instruments": [], "steps": []}
    row = db.query(models.Config).filter(models.Config.key == SCOPE_KEY).first()
    raw = (row.value or "").strip() if row else ""
    if not raw:
        return default
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return default
    if not isinstance(data, dict):
        return default
    mode = str(data.get("mode") or "always").strip().lower()
    if mode not in SCOPE_MODES:
        mode = "always"
    return {
        "mode": mode,
        "instruments": [str(item).strip() for item in (data.get("instruments") or []) if str(item).strip()],
        "steps": [str(item).strip() for item in (data.get("steps") or []) if str(item).strip()],
    }


def scope_allows(db, *, questionnaire_type: str | None, step_id: str | None) -> bool:
    """True se questo turno rientra nella politica; `selected` richiede un match."""
    policy = scope(db)
    if policy["mode"] == "always":
        return True
    if policy["mode"] == "never":
        return False
    instrument = (questionnaire_type or "").strip().upper()
    wanted_instruments = {item.upper() for item in policy["instruments"]}
    wanted_steps = set(policy["steps"])
    return instrument in wanted_instruments or (step_id or "") in wanted_steps


SUPPORTED_PROVIDERS: tuple[tuple[str, str, bool], ...] = (
    ("openrouter", "OpenRouter", False),
    ("gemini", "Google Gemini", False),
    ("mistral", "Mistral AI", False),
    ("openai", "OpenAI", False),
    ("anthropic", "Anthropic", False),
    ("deepseek", "DeepSeek", False),
    ("groq", "Groq", False),
    ("cerebras", "Cerebras", False),
    ("together", "Together AI", False),
    ("fireworks", "Fireworks AI", False),
    ("deepinfra", "DeepInfra", False),
    ("omniroute", "OmniRoute", False),
    ("ollama", "Ollama (locale)", True),
    ("llamacpp", "Server locale / compatibile OpenAI", True),
)


def _is_local_reachable(url: str, path: str = "") -> bool:
    import httpx

    target = url.rstrip("/") + path
    try:
        response = httpx.get(target, timeout=0.6)
        return response.status_code < 500
    except Exception:
        return False


def is_provider_active(db, provider: str | None) -> bool:
    """True se il provider e' utilizzabile: locale e raggiungibile, oppure con chiave configurata."""
    if not provider:
        return False
    provider = provider.strip().lower()
    if provider == "ollama":
        row = db.query(models.Config).filter(models.Config.key == "ollama_ip").first()
        base = (row.value if row and row.value else None) or os.environ.get("OLLAMA_BASE_URL") or "http://localhost:11434"
        return _is_local_reachable(base, "/api/tags")
    if provider == "llamacpp":
        row = db.query(models.Config).filter(models.Config.key == "llamacpp_url").first()
        base = (row.value if row and row.value else None) or os.environ.get("LLAMACPP_BASE_URL") or "http://localhost:8080"
        return _is_local_reachable(base, "/v1/models") or _is_local_reachable(base, "/health")
    from .api_secrets import API_KEY_ENV_MAP, resolve_api_secret

    if provider in API_KEY_ENV_MAP:
        try:
            resolved = resolve_api_secret(db, provider)
            return bool(resolved.value)
        except Exception:
            return False
    return False


def active_providers(db) -> list[dict]:
    """Elenco dei provider supportati che sono attivi (chiave presente o locale raggiungibile)."""
    result = []
    for pid, name, is_local in SUPPORTED_PROVIDERS:
        if is_provider_active(db, pid):
            result.append({"id": pid, "name": name, "is_local": is_local})
    return result


def get_guard_configuration(db) -> dict:
    """Restituisce lo stato attuale della configurazione del guardiano e l'elenco dei provider attivi."""
    is_on = enabled(db)
    target = preset(db)
    provider = target[0] if target else None
    model = target[1] if target else None
    p_row = db.query(models.Config).filter(models.Config.key == PRESET_KEY).first()
    preset_id = int(p_row.value) if p_row and p_row.value and p_row.value.isdigit() else None

    is_active = is_provider_active(db, provider) if provider else False
    return {
        "enabled": is_on,
        "provider": provider,
        "model": model,
        "preset_id": preset_id,
        "is_provider_active": is_active,
        "active_providers": active_providers(db),
        "scope": scope(db),
    }


def _save_scope(db, data: dict | None) -> None:
    """Salva la politica di ambito, rifiutando una `selected` senza destinazioni."""
    if data is None:
        return
    if not isinstance(data, dict):
        raise ValueError("La politica di ambito deve essere un oggetto JSON.")
    mode = str(data.get("mode") or "always").strip().lower()
    if mode not in SCOPE_MODES:
        raise ValueError("Modalita' di ambito non valida: usa always, selected o never.")
    instruments = [str(item).strip() for item in (data.get("instruments") or []) if str(item).strip()]
    steps = [str(item).strip() for item in (data.get("steps") or []) if str(item).strip()]
    if mode == "selected" and not (instruments or steps):
        raise ValueError("L'ambito 'selected' richiede almeno uno strumento o uno step.")
    payload = json.dumps({"mode": mode, "instruments": instruments, "steps": steps}, ensure_ascii=False)
    row = db.query(models.Config).filter(models.Config.key == SCOPE_KEY).first()
    if row is None:
        db.add(models.Config(
            key=SCOPE_KEY, value=payload,
            description="Where the thread guard runs: always, selected instruments/steps, or never.",
        ))
    else:
        row.value = payload


def save_guard_configuration(db, *, enabled: bool, provider: str | None, model: str | None,
                             scope: dict | None = None) -> dict:
    """Imposta abilitazione, provider+modello e ambito validando che il provider sia attivo."""
    clean_provider = (provider or "").strip().lower() or None
    clean_model = (model or "").strip() or None

    if enabled:
        if not clean_provider or not clean_model:
            raise ValueError("Impossibile attivare il guardiano senza aver selezionato provider e modello.")
        if not is_provider_active(db, clean_provider):
            raise ValueError(f"Il provider '{clean_provider}' non e' attivo o non ha una chiave API configurata.")
    elif clean_provider:
        if not is_provider_active(db, clean_provider):
            raise ValueError(f"Il provider '{clean_provider}' non e' attivo o non ha una chiave API configurata.")

    if clean_provider and clean_model:
        preset_row = (
            db.query(models.ModelPreset)
            .filter(
                models.ModelPreset.provider == clean_provider,
                models.ModelPreset.model == clean_model,
                models.ModelPreset.disable_thinking.is_(True),
            )
            .first()
        )
        if not preset_row:
            preset_row = models.ModelPreset(
                name=f"Thread guard ({clean_provider}/{clean_model})",
                provider=clean_provider,
                model=clean_model,
                disable_thinking=True,
                is_active=True,
                notes="Judges each finished counselor turn for the thread guard.",
            )
            db.add(preset_row)
            db.flush()

        p_conf = db.query(models.Config).filter(models.Config.key == PRESET_KEY).first()
        if p_conf is None:
            db.add(models.Config(key=PRESET_KEY, value=str(preset_row.id),
                                 description="Preset that judges each turn for the thread guard."))
        else:
            p_conf.value = str(preset_row.id)

    e_conf = db.query(models.Config).filter(models.Config.key == ENABLED_KEY).first()
    if e_conf is None:
        db.add(models.Config(key=ENABLED_KEY, value="true" if enabled else "false",
                             description="Inject the thread guard's verdict into the next turn."))
    else:
        e_conf.value = "true" if enabled else "false"

    _save_scope(db, scope)
    db.commit()
    return get_guard_configuration(db)


def preset(db) -> tuple[str, str, bool] | None:
    """Which model judges. Declared by the admin, never inherited.

    The conversation can be served by an external provider while the guard runs
    on a local one: it reads every turn, and that is a cost and an exposure the
    admin should choose on purpose.
    """
    row = db.query(models.Config).filter(models.Config.key == PRESET_KEY).first()
    value = (row.value or "").strip() if row else ""
    if not value.isdigit():
        return None
    chosen = db.query(models.ModelPreset).filter(models.ModelPreset.id == int(value)).first()
    if not chosen or not chosen.provider or not chosen.model:
        return None
    return chosen.provider, chosen.model, bool(chosen.disable_thinking)


def evaluate(
    db, *, call, session_id: str, username: str, questionnaire_type: str,
    step_id: str | None, step_label: str, step_prompt: str, language: str,
    advice_ids: list[str], candidate_ids: list[str], turn: str,
) -> list[str]:
    """Judge the turn that just ended. Returns the lines that will be injected.

    `call` is the only way out of this module: the caller supplies it, so a test
    can refuse it and a failing provider cannot become a failing turn.
    """
    if not enabled(db):
        return []
    if not scope_allows(db, questionnaire_type=questionnaire_type, step_id=step_id):
        return []
    target = preset(db)
    if target is None:
        return []
    provider, model, _no_think = target
    # Lette una volta: gli indici del verdetto valgono su queste liste, e fra
    # l'input e la chiusura c'e' di mezzo una chiamata a modello.
    asked = open_questions(db, session_id=session_id, username=username, step_id=step_id)
    hypos = open_hypotheses(db, session_id=session_id, username=username, step_id=step_id)
    pending_requests = recommendation_service.open_requests(
        db, session_id=session_id, username=username)[-MAX_JUDGED_REQUESTS:]
    student = _safe(_student_text(db, session_id))
    try:
        raw = call(
            provider=provider, model=model,
            user_message=build_input(
                db, session_id=session_id, username=username,
                questionnaire_type=questionnaire_type, step_id=step_id,
                step_label=step_label, step_prompt=step_prompt, language=language,
                advice_ids=advice_ids, candidate_ids=candidate_ids,
                open_questions=asked,
                open_hypotheses=hypos,
                open_requests=pending_requests,
                student_message=student,
            ),
            system_prompt=SYSTEM_PROMPT,
        )
    except Exception as exc:  # a judge that fails is a judge that says nothing
        logger.info("Thread guard unavailable (%s/%s): %s", provider, model, type(exc).__name__)
        return []
    verdict = parse(raw)
    if verdict is None:
        logger.info("Thread guard returned no readable verdict (%s/%s)", provider, model)
        return []
    return store(db, session_id=session_id, username=username, turn=turn, verdict=verdict,
                 open_questions=asked, open_hypotheses=hypos,
                 open_requests=pending_requests, student_message=student, step_id=step_id)


def schedule(**kwargs) -> None:
    """Fire and forget. The turn is already on its way to the student."""
    threading.Thread(target=_run, kwargs=kwargs, daemon=True).start()


def judge_service(db):
    """The AIService the judge runs on: its own timeout, thinking and temperature.

    Separate from `_run` so a test can read what the judge is configured with
    without starting a thread or reaching a provider.
    """
    from .ai_service import AIService

    service = AIService(db)
    service.config["ai_timeout_seconds"] = str(TIMEOUT_SECONDS)
    service.temperature = JUDGE_TEMPERATURE
    service.disable_thinking = not JUDGE_THINKING
    service.config["disable_thinking"] = "false" if JUDGE_THINKING else "true"
    return service


def _run(**kwargs) -> None:
    from .database import SessionLocal

    db = SessionLocal()
    try:
        if not enabled(db):
            return
        service = judge_service(db)

        def call(*, provider, model, user_message, system_prompt):
            return service.call_model(
                provider=provider, model=model, user_message=user_message,
                system_prompt=system_prompt, max_tokens=MAX_VERDICT_TOKENS,
            )

        evaluate(db, call=call, **kwargs)
    except Exception as exc:  # pragma: no cover - the worker must never surface
        logger.warning("Thread guard worker failed: %s", exc)
        db.rollback()
    finally:
        db.close()


# --- le domande che il giudice puo' dichiarare risposte nel discorso ---------
MAX_JUDGED_QUESTIONS = 2


def open_questions(db, *, session_id: str, username: str, step_id: str | None) -> list[dict]:
    """Le domande aperte che il giudice puo' dichiarare risposte nel discorso."""
    found = []
    for row in session_ledger.question_rows(db, session_id=session_id, username=username):
        payload = row.payload or {}
        if payload.get("status") != "proposed":
            continue
        asked_in = (payload.get("step_id") or "").strip()
        if step_id and asked_in and asked_in != step_id:
            continue
        found.append({"slug": row.slug, "text": payload.get("name", ""),
                      "step_order": payload.get("step_order")})
    return found[-MAX_JUDGED_QUESTIONS:]


def _open_questions_section(items: list[dict]) -> str:
    if not items:
        return ""
    lines = ["OPEN QUESTIONS (asked earlier, still unanswered)"]
    for index, item in enumerate(items, start=1):
        step = f"(step {item['step_order']}) " if item.get("step_order") is not None else ""
        lines.append(f'{index}. {step}"{_safe(item.get("text", ""))}"')
    return "\n".join(lines)


def _close_answered(db, *, session_id: str, username: str, verdict: Verdict | None,
                    open_questions: list[dict]) -> None:
    """Chiude le domande a cui lo studente ha risposto parlando.

    Gli indici valgono sulla lista mostrata al giudice: fra la costruzione
    dell'input e qui e' passata una chiamata a modello, e rileggere il registro
    ora rischierebbe di numerare domande diverse.
    """
    if verdict is None or not open_questions:
        return
    for index in verdict.answered:
        if not isinstance(index, int) or not 1 <= index <= len(open_questions):
            continue
        slug = open_questions[index - 1].get("slug")
        if not slug:
            continue
        try:
            recommendation_service.set_state(
                db, session_id=session_id, username=username, recommendation_type="advice",
                slug=slug, status="closed", closed_by="conversation",
            )
        except ValueError:  # una riga che non e' una domanda non si chiude
            logger.info("Thread guard could not close %s", slug)


# --- le ipotesi che il giudice puo' classificare (confirmed / corrected / rejected) ---
MAX_JUDGED_HYPOTHESES = 2


def open_hypotheses(db, *, session_id: str, username: str, step_id: str | None) -> list[dict]:
    """Le ipotesi aperte o in attesa di esito che il giudice puo' valutare."""
    found = []
    for row in session_ledger.hypothesis_rows(db, session_id=session_id, username=username):
        payload = row.payload or {}
        # Se chiusa direttamente dallo studente o già valutata definitivamente, non riproporre
        if payload.get("closed_by") == "student":
            continue
        status = payload.get("status")
        if status in ("confirmed", "corrected", "rejected", "stale"):
            continue
        offered_in = (payload.get("step_id") or "").strip()
        if step_id and offered_in and offered_in != step_id:
            continue
        found.append({
            "slug": row.slug,
            "text": payload.get("name", ""),
            "step_order": payload.get("step_order"),
        })
    return found[-MAX_JUDGED_HYPOTHESES:]


def _open_hypotheses_section(items: list[dict]) -> str:
    if not items:
        return ""
    lines = ["OPEN HYPOTHESES (interpretive readings offered by the counselor)"]
    for index, item in enumerate(items, start=1):
        step = f"(step {item['step_order']}) " if item.get("step_order") is not None else ""
        lines.append(f'{index}. {step}"{_safe(item.get("text", ""))}"')
    return "\n".join(lines)


def _close_hypotheses(db, *, session_id: str, username: str, verdict: Verdict | None,
                      open_hypotheses: list[dict]) -> None:
    """Aggiorna l'esito delle ipotesi valutate dal guardiano nel turno."""
    if verdict is None or not open_hypotheses or not verdict.hypotheses:
        return
    for item in verdict.hypotheses:
        if not isinstance(item, dict):
            continue
        index = item.get("index")
        outcome = (item.get("outcome") or "").strip().lower()
        if not isinstance(index, int) or not 1 <= index <= len(open_hypotheses):
            continue
        if outcome not in ("confirmed", "corrected", "rejected"):
            continue
        slug = open_hypotheses[index - 1].get("slug")
        if not slug:
            continue
        # Se lo studente ha chiuso o aggiornato direttamente l'ipotesi, il guardiano non sovrascrive mai
        row = (
            db.query(models.RecommendationHistory)
            .filter(
                models.RecommendationHistory.recommendation_type == "advice",
                models.RecommendationHistory.session_id == session_id,
                models.RecommendationHistory.username == username,
                models.RecommendationHistory.slug == slug,
            )
            .first()
        )
        if not row:
            continue
        payload = row.payload or {}
        if payload.get("closed_by") == "student":
            logger.info("Thread guard skipping hypothesis %s closed by student", slug)
            continue
        try:
            recommendation_service.set_state(
                db, session_id=session_id, username=username, recommendation_type="advice",
                slug=slug, status=outcome, closed_by="conversation",
            )
        except ValueError:
            logger.info("Thread guard could not update hypothesis %s", slug)



# --- le richieste dello studente da riprendere alla fine ------------------------
MAX_JUDGED_REQUESTS = 6
_STUDENT_MESSAGE_CHARS = 900


def _student_text(db, session_id: str) -> str:
    """What the student typed in the judged turn; empty on platform turns."""
    row = (
        db.query(models.Log)
        .filter(models.Log.session_id == session_id, models.Log.action == "chat_message")
        .order_by(models.Log.id.desc())
        .first()
    )
    return ((row.details or {}).get("user_input") or "").strip() if row else ""


def _student_message_section(text: str) -> str:
    if not text:
        return ""
    return "STUDENT MESSAGE (the judged turn, in full)\n" + _clip(text, _STUDENT_MESSAGE_CHARS)


def _open_requests_section(items: list[dict]) -> str:
    if not items:
        return ""
    lines = ["OPEN STUDENT REQUESTS (asked earlier or in this message, not yet discussed)"]
    for index, item in enumerate(items, start=1):
        kind = item.get("request_kind") or "unknown"
        lines.append(f'{index}. (kind {kind}) "{_safe(item.get("name", ""))}"')
    return "\n".join(lines)


def _apply_requests(db, *, session_id: str, username: str, verdict: Verdict | None,
                    open_requests: list[dict], student_message: str, step_id: str | None) -> None:
    """Adds, classifies and closes the student's requests from the verdict.

    A new request is kept only if its text is really in the student's message:
    the judge transcribes, it does not get to invent what the student asked.
    """
    from .recommendation_blocks import MAX_REQUESTS_PER_TURN, normalized, request_slug

    if verdict is None:
        return
    for item in verdict.request_status:
        index = item.get("index") if isinstance(item, dict) else None
        if not isinstance(index, int) or not 1 <= index <= len(open_requests):
            continue
        slug = open_requests[index - 1]["slug"]
        recommendation_service.set_request_kind(
            db, session_id=session_id, username=username, slug=slug, kind=str(item.get("kind") or ""))
        if item.get("addressed") is True:
            recommendation_service.set_state(
                db, session_id=session_id, username=username, recommendation_type="request",
                slug=slug, status="closed", closed_by="conversation")
    message_words = " " + normalized(student_message) + " "
    # Riletto adesso, non all'avvio: nello stream le domande col punto
    # interrogativo vengono registrate mentre il giudice sta ancora rispondendo.
    known = {item["slug"] for item in recommendation_service.list_for_session(
        db, session_id=session_id, username=username)["request"]}
    seen: set[str] = set()
    added = 0
    for item in verdict.requests:
        if added == MAX_REQUESTS_PER_TURN:
            break
        if not isinstance(item, dict):
            continue
        text = " ".join(str(item.get("text") or "").split())
        words = normalized(text)
        if not 8 <= len(text) <= 300 or not words or " " + words + " " not in message_words:
            continue
        slug = request_slug(text)
        if slug in seen:
            continue
        seen.add(slug)
        kind = item.get("kind") if item.get("kind") in recommendation_service.REQUEST_KINDS else None
        if slug in known:
            # Already listed (the question-mark net, or the student by hand): classify it only.
            recommendation_service.set_request_kind(
                db, session_id=session_id, username=username, slug=slug, kind=kind or "")
        else:
            recommendation_service.record(
                db, session_id=session_id, username=username, recommendation_type="request",
                payloads=[{"slug": slug, "name": text, "kind": "request", "source": "counselor",
                           "request_kind": kind, "step_id": step_id or ""}])
            added += 1
        if item.get("answered") is True:
            recommendation_service.set_state(
                db, session_id=session_id, username=username, recommendation_type="request",
                slug=slug, status="closed", closed_by="conversation")
