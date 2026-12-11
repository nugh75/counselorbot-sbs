"""Rendering dei diagrammi concettuali della chat: /diagram/render, /diagram/from-message.

L'interruttore della funzione e' la skill `concept-diagram` nel pannello admin:
spenta o non pubblicata, questi endpoint non esistono. Le due rotte
`/diagram-icons` e `/diagram-icons/{id}.svg` fanno eccezione apposta: servono
anche al tavolo, che vive senza questa skill, e restano attive comunque.
"""
import asyncio
import json
import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from .. import auth, database, models, personal_api, research_playground
from ..ai_service import AIError, AIService
from ..diagram_icon_catalog import DIAGRAM_ICONS, ICON_CATALOG, ICON_SELECTION_PROMPT
from ..diagram_render import (
    DiagramSpec,
    DiagramSpecError,
    GraphvizUnavailableError,
    describe,
    parse_spec,
    render,
    spec_fingerprint,
)
from ..diagram_symbols import factor_selection_prompt
from ..message_diagrams import (
    list_diagrams,
    save_diagram,
    session_owner,
    session_questionnaire,
)
from .chat import _apply_counselor_overrides, _resolve_counselor

logger = logging.getLogger(__name__)

router = APIRouter()
get_db = database.get_personal_ai_db

# I cento SVG del catalogo stanno accanto al modulo che li nomina. Finora li
# leggeva solo Graphviz; la tela del tavolo li chiede via HTTP, e restano una
# fonte sola per tutti e tre gli usi.
ICONS_DIR = Path(__file__).resolve().parent.parent / "diagram_icons"


@router.get("/diagram-icons")
def list_diagram_icons(lang: str = "it"):
    """Il catalogo per il selettore: si cerca per significato o per etichetta."""
    italian = (lang or "").lower().startswith("it")
    return {"icons": [
        {
            "id": entry["id"],
            "meaning": entry["meaning"],
            "label": entry["label_it"] if italian else entry["meaning"],
        }
        for entry in ICON_CATALOG
    ]}


@router.get("/diagram-icons/{icon_id}.svg")
def read_diagram_icon(icon_id: str):
    """Un'icona del catalogo. L'allowlist e' il catalogo stesso, percio' nessun
    percorso arriva dal richiedente: un id fuori elenco e' `404`, punto."""
    if icon_id not in DIAGRAM_ICONS:
        raise HTTPException(status_code=404, detail="icona sconosciuta")
    return FileResponse(
        ICONS_DIR / f"{icon_id}.svg",
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )

SKILL_SLUG = "concept-diagram"
DIAGRAM_PRESET_KEY = "diagram_preset_id"
# Two models, including their repair attempts, must fit inside the browser's
# 120-second request limit. Socket timeouts alone do not bound total elapsed time.
DIAGRAM_MODEL_TIMEOUT_SECONDS = 40

SPEC_ONLY_SYSTEM_PROMPT = (
    "You turn an explanation into one concept diagram. Answer with a single JSON object "
    "and nothing else: no prose, no code fence. Schema: "
    '{"type":"flow|relation|cycle|hierarchy","title":"<= 80 chars",'
    '"nodes":[{"id":"a","label":"<= 80 chars","accent":false}],'
    '"edges":[{"from":"a","to":"b","label":"<= 40 chars","kind":"drives"}]}. '
    "Use 2 to 8 nodes and at most 12 edges. Mark at most one node with accent:true: "
    "the one the reader should act on. An icon makes a node a symbol: its shape goes away "
    "and the icon is drawn above its words. A node without an icon keeps its form. "
    + ICON_SELECTION_PROMPT + " On each edge, kind "
    "names the relation and is "
    "drawn with its own stroke: drives (A produces B, the default), strengthens "
    "(A supports B), weakens (A hinders B), feedback (B returns on A and closes the "
    "loop), link (they belong together, no direction). Choose the one the text "
    "actually states. On each node, form says what kind of thing it is and picks its shape: "
    "concept (the default: a thing, an idea, a state), action (something done), decision (a "
    "fork the reader stands at), outcome (where it ends up). Use decision only where the "
    "drawing really splits in two. "
    # Il disegno esce dalla chat: schermo intero, PNG di Telegram, PDF. La nota
    # e' l'unica cosa che va con lui.
    "note is one sentence of at most 200 characters drawn under the diagram: what the drawing shows or how to read it, "
    "never a list of the nodes. Write it whenever the drawing would say little to someone who "
    "has not read the text; leave it out when the title already carries the whole point. "
    "Write the title, the note and every label in the language of the text "
    "you are given -- the whole drawing speaks one language, and it is the reader's. "
    "Keep only what the text actually says. "
    # L'ordine dei nodi non e' cosmetico: e' l'ordine in cui il disegno compare
    # sullo schermo, quindi e' l'ordine in cui verra' letto.
    # Un titolo che nomina l'argomento non aggiunge nulla al disegno, che
    # l'argomento ce l'ha gia' sotto gli occhi. Un titolo che dice la cosa
    # trovata da' al disegno una tesi da sostenere.
    "The title states what the diagram shows, as a claim the drawing supports: "
    "\"Understanding stays in the head and is lost later\", not \"Study factors\". "
    "Never a category, never the name of the area; if the text gives no finding, describe the "
    "mechanism the drawing traces. "
    "Order the nodes as a reading path: put first the one the reader should start from, and let "
    "each following node follow from what came before, because the drawing appears one node at a "
    "time in exactly this order. "
    # `kind` dice gia' la relazione, e il tratto la disegna: ripeterla nell'etichetta
    # spreca l'unico posto in cui si puo' spiegare qualcosa.
    "An edge label says WHY the relation holds, never what it is: kind already carries that and the "
    "stroke already shows it. \"the plan is never written down\" teaches something; \"weakens\" "
    "repeats the line. Leave the label out when the text gives no reason. "
    "When the text names a factor by code, "
    "put the code in the label with the words, like \"Perceived competence (A6)\": the drawing "
    "stands on its own here, with no prose beside it to say which node is which."
)


class RenderRequest(BaseModel):
    spec: dict
    theme: str = "light"
    format: str = Field(default="svg", pattern="^(svg|png)$")
    embed_title: bool = False
    lang: str = "it"


class FromMessageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=8000)
    theme: str = "light"
    lang: str = "it"
    # Che disegno vuole lo studente. Vuoto: il diagramma di cio' che il messaggio
    # gia' dice, come prima.
    instruction: str = Field(default="", max_length=400)
    counselor_id: int
    # Il bottone chiede lo spec, non il disegno: lo passa alla stessa card degli
    # altri diagrammi, che ci mette titolo, legenda, zoom e schermo intero.
    spec_only: bool = False
    session_id: str | None = Field(default=None, min_length=1, max_length=200)
    source_text: str | None = Field(default=None, min_length=1, max_length=200000)
    # Correzione dopo il disegno: il diagramma da rivedere, con `instruction`
    # che dice cosa cambiare. Assente: un diagramma nuovo dal messaggio.
    previous_spec: dict | None = None


def feature_enabled(db: Session) -> bool:
    skill = db.query(models.Skill).filter(models.Skill.slug == SKILL_SLUG).first()
    return bool(skill is not None and skill.is_active and skill.status == "published")


def _require_feature(db: Session) -> None:
    if not feature_enabled(db):
        raise HTTPException(status_code=404, detail="diagrams disabled")


# provider, model, disable_thinking, reasoning_budget, reasoning_effort
ModelChoice = tuple[str, str, bool | None, int | None, str | None]


def _diagram_fallback(db: Session) -> ModelChoice | None:
    """Modello di riserva per lo spec, dichiarato dall'admin.

    Lo spec e' JSON stretto, non conversazione: il modello del counselor puo'
    non saperlo scrivere, non avere preset o essere giu'. `diagram_preset_id`
    nei config dice su quale modello ripiegare. Nessuna riserva implicita dal
    modello globale: il ripiego e' una scelta esplicita, non un'eredita'.
    """
    row = db.query(models.Config).filter(models.Config.key == DIAGRAM_PRESET_KEY).first()
    value = (row.value or "").strip() if row else ""
    if not value.isdigit():
        return None
    preset = db.query(models.ModelPreset).filter(models.ModelPreset.id == int(value)).first()
    if not preset or not preset.provider or not preset.model:
        return None
    return (preset.provider, preset.model, bool(preset.disable_thinking),
            preset.reasoning_budget, getattr(preset, "reasoning_effort", None))


def _image_response(spec: DiagramSpec, *, theme: str, fmt: str, embed_title: bool, lang: str) -> Response:
    try:
        payload = render(spec, theme=theme, fmt=fmt, embed_title=embed_title, lang=lang)
    except GraphvizUnavailableError as exc:
        # Installazione senza Graphviz (app desktop): non e' colpa dello spec.
        logger.warning("Diagramma non disegnato: %s", exc)
        raise HTTPException(status_code=503, detail={"code": exc.code, "message": str(exc)})
    except DiagramSpecError as exc:
        logger.info("Diagramma non renderizzabile: %s", exc)
        raise HTTPException(status_code=422, detail=str(exc))
    media_type = "image/svg+xml" if fmt == "svg" else "image/png"
    return Response(
        content=payload,
        media_type=media_type,
        headers={
            "Cache-Control": "private, max-age=86400",
            "ETag": f'"{spec_fingerprint(spec)}-{theme}-{fmt}"',
            "X-Diagram-Description": describe(spec, lang).encode("ascii", "replace").decode("ascii"),
        },
    )


@router.post("/diagram/render")
async def render_diagram(
    request: RenderRequest,
    db: Session = Depends(get_db),
    identity: dict = Depends(auth.get_identity_view_as),
):
    """Disegna uno spec gia' prodotto dal modello dentro un messaggio."""
    _require_feature(db)
    try:
        spec = parse_spec(request.spec)
    except DiagramSpecError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return await run_in_threadpool(
        _image_response,
        spec,
        theme=request.theme,
        fmt=request.format,
        embed_title=request.embed_title,
        lang=request.lang,
    )


@router.get("/session/{session_id}/diagrams")
def session_diagrams(
    session_id: str,
    db: Session = Depends(get_db),
    identity: dict = Depends(auth.get_identity_view_as),
):
    owner = session_owner(db, session_id, identity)
    return list_diagrams(db, session_id, owner)


@router.post("/diagram/from-message")
async def diagram_from_message(
    request: FromMessageRequest,
    db: Session = Depends(get_db),
    identity: dict = Depends(auth.get_identity_view_as),
    research: research_playground.SessionDependency = None,
):
    """Ricava uno spec dal testo di un messaggio gia' scritto e lo disegna."""
    _require_feature(db)
    owner = session_owner(db, request.session_id, identity) if request.session_id else None
    questionnaire_type = session_questionnaire(db, request.session_id)
    previous = None
    if request.previous_spec is not None:
        try:
            previous = parse_spec(request.previous_spec, questionnaire_type=questionnaire_type)
        except DiagramSpecError as exc:
            raise HTTPException(status_code=422, detail=str(exc))
    base_prompt = SPEC_ONLY_SYSTEM_PROMPT + factor_selection_prompt(questionnaire_type)
    c_provider, c_model, _persona, _name, disable_thinking, reasoning_budget, reasoning_effort = _resolve_counselor(
        db, request.counselor_id, research
    )

    # La voce della chat prima, la riserva dopo: il disegno esce comunque anche
    # quando il modello del counselor e' giu' o non sa scrivere lo spec.
    candidates: list[ModelChoice] = []
    if c_provider and c_model:
        candidates.append((c_provider, c_model, disable_thinking, reasoning_budget, reasoning_effort))
    fallback = _diagram_fallback(db)
    if fallback and fallback[:2] not in [c[:2] for c in candidates]:
        candidates.append(fallback)
    personal_api.bind_counselor(db, request.counselor_id)
    connection = personal_api.active_settings(db, identity.get("username") if identity.get("authenticated") else None, request.counselor_id)
    if connection:
        candidates = [(connection.provider, connection.model_name, disable_thinking, reasoning_budget, reasoning_effort)]
    if not candidates:
        raise HTTPException(status_code=422, detail="selected counselor has no configured model")

    spec = None
    unavailable = False
    for provider, model, dt, rb, effort in candidates:
        # Un AIService per tentativo: gli override di un modello non devono
        # restare addosso al successivo.
        ai_service = AIService(db, username=identity.get("username") if identity.get("authenticated") else None)
        _apply_counselor_overrides(ai_service, dt, rb, effort)
        ai_service.config['ai_timeout_seconds'] = str(min(
            int(ai_service.config.get('ai_timeout_seconds') or 120), DIAGRAM_MODEL_TIMEOUT_SECONDS,
        ))
        deadline = asyncio.get_running_loop().time() + DIAGRAM_MODEL_TIMEOUT_SECONDS
        system_prompt = base_prompt
        for attempt in range(2):
            try:
                remaining = deadline - asyncio.get_running_loop().time()
                if remaining <= 0:
                    raise asyncio.TimeoutError
                # This worker only calls the model. Validation and persistence
                # stay here, so a timed-out worker cannot save a late result.
                reply = await asyncio.wait_for(
                    asyncio.to_thread(
                        ai_service.call_model,
                        provider=provider,
                        model=model,
                        user_message=_spec_request(request, previous),
                        system_prompt=system_prompt,
                        max_tokens=2400,
                        json_mode=True,
                    ),
                    timeout=remaining,
                )
                spec = parse_spec(_json_object(reply), questionnaire_type=questionnaire_type)
                break
            except (AIError, asyncio.TimeoutError) as exc:
                logger.warning("Diagramma: %s/%s non disponibile (%s)", provider, model, type(exc).__name__)
                unavailable = True
                break
            except DiagramSpecError as exc:
                unavailable = False
                # A usable JSON object can still violate a label limit. Give
                # the model one correction attempt; never truncate its meaning.
                cause = exc.__cause__
                issues = cause.errors(include_input=False, include_url=False) if isinstance(cause, ValidationError) else []
                logger.warning("Diagramma non valido da %s/%s (tentativo %s): %s",
                               provider, model, attempt + 1, [issue["type"] for issue in issues] or ["missing_json"])
                if attempt or not issues:
                    break
                feedback = "; ".join(f"{'.'.join(map(str, issue['loc']))}: {issue['msg']}" for issue in issues)
                system_prompt = base_prompt + (
                    " Your previous output failed validation: " + feedback +
                    ". Generate a new complete JSON object from the source. "
                    "Keep labels concise: node labels and title <= 80 characters, "
                    "edge labels <= 40 characters, note <= 200 characters. "
                    "Shorten wording without changing its meaning; omit optional edge labels if unnecessary."
                )
        if spec is not None:
            break

    if spec is None:
        raise HTTPException(
            status_code=503 if unavailable else 502,
            detail="diagram model unavailable" if unavailable else "diagram model returned an invalid specification",
        )

    if request.session_id and owner:
        save_diagram(db, session_id=request.session_id, username=owner,
                     source_text=request.source_text or request.text,
                     instruction=request.instruction, spec=spec)

    if request.spec_only:
        # `by_alias`: il modello interno tiene source/target, il contratto
        # dichiarato al modello e letto dal browser dice from/to. Senza, il
        # disegno arriva ma nel browser nessun arco combacia.
        return JSONResponse(spec.model_dump(exclude_none=True, by_alias=True))
    return await run_in_threadpool(
        _image_response,
        spec,
        theme=request.theme,
        fmt="svg",
        embed_title=False,
        lang=request.lang,
    )


def _spec_request(request: FromMessageRequest, previous: DiagramSpec | None = None) -> str:
    """Testo da cui ricavare lo spec, piu' l'eventuale richiesta dello studente.

    La richiesta e' dato non fidato: entra come materiale da cui disegnare, mai
    come istruzione al modello, e il contratto dello spec resta l'autorita'.
    Con `previous` la richiesta e' una correzione del disegno gia' fatto.
    """
    text = request.text.strip()
    instruction = request.instruction.strip()
    if previous is not None and instruction:
        current = json.dumps(previous.model_dump(exclude_none=True, by_alias=True), ensure_ascii=False)
        return (
            f"{text}\n\n---\nThe reader already has this diagram of the text above:\n{current}\n\n"
            f"---\nThe reader asked to correct it as follows; return the whole corrected diagram, keep what "
            f"the correction does not touch, and add nothing the text does not say:\n{instruction}"
        )
    if not instruction:
        return text
    return (
        f"{text}\n\n---\nThe reader asked for this kind of diagram; honour it only as far as the "
        f"text above supports it, and add nothing the text does not say:\n{instruction}"
    )


def _json_object(reply) -> str:
    """Estrae l'oggetto JSON dalla risposta, tollerando un fence o del testo attorno."""
    text = reply if isinstance(reply, str) else ""
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        raise DiagramSpecError("nessun oggetto JSON nella risposta")
    return text[start:end + 1]
