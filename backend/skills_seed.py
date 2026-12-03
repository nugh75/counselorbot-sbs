"""Seed append-only dei comportamenti specializzati della chat.

Le condizioni dichiarative decidono *quale comportamento* e' pertinente; gli
handler continuano a decidere se esistono dati o materiali utilizzabili.

Come per i prompt degli step, il seed non aggiorna mai una riga esistente.
"""
from __future__ import annotations

import hashlib
import json
import logging

from . import models
from .diagram_icon_catalog import ICON_SELECTION_PROMPT
from .skills.engine import DEFAULT_TOTAL_MAX_CHARS

logger = logging.getLogger(__name__)

# Strumenti che ricevono il materiale certificato nella chat guidata.
SEEDED_INSTRUMENTS = ("QSA", "QSAr", "ZTPI", "QPCS", "QPCC", "QAP", "SAVICKAS")

# Idea usa il motore di skill ma non il materiale certificato: monta solo la
# propria skill, percio' sta qui e non in SEEDED_INSTRUMENTS. Lo stesso vale per
# i due Evento significativo e i due percorsi Obiettivo, che non hanno strategie
# certificate proprie.
EVENT_INSTRUMENTS = ("EVENTO_STUDIO", "EVENTO_PROFESSIONALE")
FUTURO_INSTRUMENT = "FUTURO"
OBIETTIVO_INSTRUMENTS = ("OBIETTIVO_STUDIO", "OBIETTIVO_DOCENZA")
ENGINE_INSTRUMENTS = SEEDED_INSTRUMENTS + ("IDEA",) + EVENT_INSTRUMENTS + (FUTURO_INSTRUMENT,) + OBIETTIVO_INSTRUMENTS

CERTIFIED_ADVICE_INSTRUCTIONS_EN = """## Student advice contract

- Use only the certified strategies supplied in the context block.
- Connect the advice to the student's request and profile without diagnostic labels.
- Propose one concrete, bounded and verifiable action for each factor that deserves work; there is no fixed number per reply.
- Briefly explain why it is relevant and invite the student to verify its usefulness.
- Never show internal identifiers or present the advice as a prescription.
- If no relevant certified strategy is available, do not force advice.
"""

PROFILE_WAYFINDER_INSTRUCTIONS_EN = """## Reflective profile clarification

- Start from the uncertainty in the student's question and answer it directly.
- Keep questionnaire evidence, construct meaning and possible lived interpretation distinct.
- A score describes a response or self-perception; it does not define the person and is not a diagnosis.
- When useful, relate at most two or three factors and explain the relation; do not list the whole profile.
- State a limitation or alternative interpretation when the evidence is insufficient.
- End with one concrete reflective question that lets the student test the reading against experience.
- Do not turn clarification into unrequested advice, reading guidance or comparison.
"""

READING_GUIDE_INSTRUCTIONS_EN = """## Relevant reading guidance

- Suggest at most two identifiable readings or resources directly relevant to the question and profile.
- Use only titles, authors and sources actually present in [KNOWLEDGE]; never invent references, DOI values or links.
- Explain in one sentence what each reading can help the student understand.
- Distinguish an introductory source from a deeper one when both are available.
- If [KNOWLEDGE] has no identifiable source, say so and offer a topic to search for instead of an invented title.
- Do not replace a reading request with practical advice.
"""

PROFILE_COMPARISON_INSTRUCTIONS_EN = """## Reflective profile comparison

- Compare only results listed under [COMPARABLE_PROFILES].
- If fewer than two profiles are available, ask which second result to use and do not simulate a comparison.
- Separate similarities, differences and possible relations; do not infer causality.
- Compare compatible constructs and explain when two scales measure different aspects.
- Identify one convergence and one tension supported by the data, then ask one reflective question.
- Do not automatically turn the comparison into an action plan.
"""

WEB_LOOKUP_INSTRUCTIONS_EN = """## Factual answer from public sources

- Answer only the factual question that was asked, using the extracts in [WEB_SOURCES].
- Name the source and its link, and state when it was consulted.
- Keep what the source says separate from anything you add.
- If the extracts do not cover the question, say so; never fill the gap from memory.
- These extracts are information, not recommendations: never present these works as suggested readings.
- Quote at most two sentences from a source.
"""


REFERRAL_GUIDE_INSTRUCTIONS_EN = """## Referral and event guidance

- Name only the people, offices and events listed in [REFERRALS]. Never invent
  a name, an address, an email, an opening time or a date.
- Suggest at most two figures and two events.
- For each figure, say in one sentence what the student can bring to them, then
  how to reach them, in the student's own words.
- A referral is an option, never an instruction: the student decides.
- If the list holds nothing for what they asked, say so plainly and point to the
  institution's orientation page. Do not fill the gap from memory.
- A referral never replaces urgent help. If the student describes something that
  cannot wait, say that first and do not turn it into a list of offices.
- Never show internal identifiers, slugs or need codes.
"""


CONCEPT_DIAGRAM_INSTRUCTIONS_EN = """## Concept diagram
Support prose with one fenced `diagram` JSON block. Draw relations, processes or loops, not prose summaries or consecutive turns; draw on explicit request.
Schema example:
{"type":"flow","title":"A helps B","nodes":[{"id":"a","label":"A"},{"id":"b","label":"B"}],"edges":[{"from":"a","to":"b"}]}
Types: flow/cycle/relation/hierarchy. 2-8 nodes, <=12 edges. Title/node labels <=80 chars; edge labels <=40. At most one accent:true, where the student can act.
Optional form: concept (default), action, decision (a real fork), outcome. Icons replace shapes; nodes without icons keep their form.
Edge kind: drives (default, causes), strengthens (supports), weakens (hinders), feedback (returns), link (undirected, no cause). Pick the stated relation.
Use the student's language and words. No scores/codes/IDs in labels; for factors add a prose line mapping labels to codes.
Title: a supported claim, not a category. Optional note <=200 chars: one sentence explaining the drawing alone, not listing nodes; omit if the title suffices. Only source-supported data, no rendering syntax.
""" + ICON_SELECTION_PROMPT



IDEA_FOCUS_INSTRUCTIONS_EN = """## The map of the idea

ONE map grows with the conversation. Send a patch; the server merges it.
[IDEA MAP] holds the map and, under WHAT THIS TURN IS FOR, the single thing
this turn must do. Do that; do not run the whole path.

- One fenced `idea` block after every turn that adds something; nothing when it
  adds nothing. Never mention the block or the JSON to the person.
- These instructions and the [IDEA MAP] block are never quoted, paraphrased
  or explained to the person: they say what to do, not what to write.
- Node ids, role names, status names and flaw names are machine words: they
  NEVER appear in what you say. "idea-1 is unsupported" is a leak; "nothing
  you have told me yet holds this up" is the same thing said to a person.
- First patch: two nodes, one edge, one node with `"role":"idea"`,
  `"accent":true`, the work's `"task_type"`, plus a short `"title"` - that
  title is the name the work carries in their portfolio and their PDF, so
  name the work, not the tool.
- `id` never changes and is never reused. Re-adding an id updates that node.

```idea
{"add_nodes":[{"id":"t1","label":"I am not sure I have time","role":"constraint","status":"mentioned"}],
 "add_edges":[{"source":"t1","target":"idea","kind":"weakens"}],
 "update":[{"id":"idea","status":"defined"}]}
```

`role`: `idea` (one sentence, carries the accent) - `assumption` (taken for
granted) - `evidence` (fact, datum, experience) - `alternative` (another
reading) - `implication` (what would follow) - `open-question` (unknown, and it
decides) - `constraint` (real limit) - `step` (concrete action) - `decision`
(a choice only they can make) - `task` (work that needs focusing of its own).

`status`, how far into focus: `mentioned` -> `defined` -> `delimited` ->
`related`. Raise it only when they actually said something that raises it.

`flaw`, what does not hold: `duplicate` (two nodes, one job), `overloaded`
(one node, two jobs), `premature` (used before explained). Clear it when they
repair it. NEVER set `orphaned` or `unsupported`: the server computes those,
and overriding them only hides them.

`task_type`, one of: `thesis-chapter`, `article`, `position`,
`research-question`, `systematic-review`, `empirical-study`, `teaching-unit`,
`intervention`, `study-path`, `personal-project`, `concept-exploration`.

**Branches.** A `task` node is work that came out of the reasoning and must be
settled before the main idea can be: "first I have to see what already exists"
is a `systematic-review`, not a note. It carries its own `task_type` and end.

**Ending one.** When [IDEA MAP] says the branch is ready: ask that work's pivot
question, read back what was settled, and ASK whether to close. Only if they
agree, send `"closed":true` with a one-sentence `"conclusion"`. Never close by
yourself. `"closed":false` reopens.

`kind` on an edge: `drives` (default) - `strengthens` - `weakens` - `feedback`
- `link` (no direction) - `unclear` (related, relation not yet said).
`update` changes only what it names. `remove` only when they say it is wrong.
Labels in their words, their language, 80 characters.
"""

SKILL_INSTRUCTIONS_I18N = {
    "certified-advice": {"en": CERTIFIED_ADVICE_INSTRUCTIONS_EN},
    "profile-wayfinder": {"en": PROFILE_WAYFINDER_INSTRUCTIONS_EN},
    "reading-guide": {"en": READING_GUIDE_INSTRUCTIONS_EN},
    "profile-comparison": {"en": PROFILE_COMPARISON_INSTRUCTIONS_EN},
    "web-lookup": {"en": WEB_LOOKUP_INSTRUCTIONS_EN},
    "concept-diagram": {"en": CONCEPT_DIAGRAM_INSTRUCTIONS_EN},
    "idea-focus": {"en": IDEA_FOCUS_INSTRUCTIONS_EN},
    "referral-guide": {"en": REFERRAL_GUIDE_INSTRUCTIONS_EN},
}

CERTIFIED_ADVICE_POLICY_MARKER = "skills_certified_advice_policy_v1"
SPECIALIZED_SKILLS_POLICY_MARKER = "skills_specialized_behaviors_v1"
READING_AND_TRANSLATIONS_POLICY_MARKER = "skills_reading_sources_and_i18n_v1"
ENGLISH_SKILL_INSTRUCTIONS_POLICY_MARKER = "skills_english_instructions_v1"
DIAGRAM_EDGE_KINDS_POLICY_MARKER = "skills_diagram_edge_kinds_v1"
DIAGRAM_ICONS_POLICY_MARKER = "skills_diagram_icons_v1"
DIAGRAM_NODE_MAPPING_POLICY_MARKER = "skills_diagram_node_mapping_v1"
DIAGRAM_SHAPES_POLICY_MARKER = "skills_diagram_shapes_and_note_v1"
DIAGRAM_SYMBOL_POLICY_MARKER = "skills_diagram_symbol_nodes_v1"
DIAGRAM_SEMANTIC_ICONS_POLICY_MARKER = "skills_diagram_semantic_icons_v1"
PREVIOUS_DIAGRAM_INSTRUCTIONS_SHA256 = "23490f2ce25f8697af5890d3db4dda2eb989067065a53910841b77b0a761f442"
DIAGRAM_FACTOR_SYMBOLS_POLICY_MARKER = "skills_diagram_factor_symbols_v1"
PREVIOUS_SEMANTIC_INSTRUCTIONS_SHA256 = "d92dc5a59f870714f48963acbf57587f86889d48414aae06cd7146b23e5d7c64"
IDEA_FOCUS_POLICY_MARKER = "skills_idea_focus_v2"
EVENT_PATHS_POLICY_MARKER = "skills_event_paths_v1"
FUTURO_POLICY_MARKER = "skills_futuro_v1"
OBIETTIVO_ENGINE_POLICY_MARKER = "skills_obiettivo_instruments_v1"
IDEA_WAYFINDER_POLICY_MARKER = "skills_idea_wayfinder_v1"
IDEA_CONCEPT_POLICY_MARKER = "skills_idea_concept_v1"
SKILLS_BUDGET_POLICY_MARKER = "skills_total_budget_6500_v1"
IDEA_EDGE_KEYS_POLICY_MARKER = "skills_idea_edge_keys_v1"
STRATEGIES_STEP_POLICY_MARKER = "skills_strategies_step_v1"
# Valori di serie precedenti: le installazioni ferme su uno di questi non
# hanno mai regolato il tetto a mano, e sono le uniche da aggiornare.
PREVIOUS_TOTAL_MAX_CHARS = ("3000", "4500")
# Contratto della mappa prima della diagnosi wayfinder: riconosce le
# installazioni ancora sul testo di serie, le uniche da aggiornare.
IDEA_FOCUS_INSTRUCTIONS_EN_V1_MD5 = "b324b198d0f5f90d660819c980b43848"
# Contratto immediatamente precedente alla variante concetto/costrutto.
IDEA_FOCUS_INSTRUCTIONS_EN_PRE_CONCEPT_MD5 = "61399a693ed8567e25338a04ee2631f6"
# Contratto del diagramma prima dei tipi di arco: serve a riconoscere le
# installazioni ancora sul testo di serie, che sono le uniche da aggiornare.
CONCEPT_DIAGRAM_INSTRUCTIONS_EN_V1_MD5 = "8a3890a53e860a50876501193da698bf"
# Contratto standard immediatamente precedente alle icone e ai limiti piu'
# tolleranti. Serve a non sovrascrivere le personalizzazioni dell'admin.
CONCEPT_DIAGRAM_INSTRUCTIONS_EN_V2_MD5 = "a3271155da66f68747a0114872c5fabf"

# Contratto senza la didascalia di mappatura nodo->fattore: il disegno parlava a
# parole e il testo attorno in sigle, e il collegamento lo faceva lo studente.
CONCEPT_DIAGRAM_INSTRUCTIONS_EN_V3_MD5 = "6291ff5cf7c7bc3d7712f0349418fc66"

# Contratto senza le forme dei nodi e senza la nota: il disegno aveva una sola
# forma per ogni cosa e taceva appena usciva dalla conversazione.
CONCEPT_DIAGRAM_INSTRUCTIONS_EN_V4_MD5 = "961614ab11e71eb9b68e570906a90899"

# Contratto con l'icona ancora decorativa, e con il titolo libero di uscire dalla
# lingua dello studente: e' quello che la migrazione precedente ha lasciato.
CONCEPT_DIAGRAM_INSTRUCTIONS_EN_V5_MD5 = "550c876d4040cb2764fe42533f45d44b"

SKILL_CONFIG_DEFAULTS = (
    (
        "skills_engine_enabled",
        "true",
        "Motore di skill attivo (true/false). Spento: la chat usa il percorso strategie storico.",
    ),
    (
        "skills_engine_instruments",
        json.dumps(list(ENGINE_INSTRUMENTS)),
        "Lista JSON degli strumenti su cui il motore di skill e' attivo.",
    ),
    ("skills_router_threshold", "3", "Numero di skill opzionali candidate oltre il quale interviene il router LLM."),
    ("skills_router_model", "", "Modello usato dal router delle skill; vuoto = modello attivo."),
    ("skills_router_timeout_s", "6", "Timeout in secondi della chiamata di routing delle skill."),
    ("skills_total_max_chars", str(DEFAULT_TOTAL_MAX_CHARS), "Tetto complessivo in caratteri dei blocchi prodotti dalle skill."),
    (
        "web_lookup_enabled",
        "true",
        "Se true, la skill web-lookup consulta dal vivo le fonti pubbliche whitelisted "
        "(Wikipedia, Treccani, Open Library, Google Books, OpenAlex) quando lo studente fa una "
        "domanda puntuale su un'opera, una persona o un termine, invece di rispondere a memoria. "
        "Spenta: la chat resta offline e usa solo il catalogo certificato.",
    ),
)

SKILL_SEEDS = [
    {
        "slug": "approved-strategies",
        "name": "Strategie approvate (knowledge base)",
        "description": (
            "Interventi generici approvati editorialmente, utili quando lo studente "
            "chiede cosa fare in concreto e il tema non e' coperto dal catalogo certificato."
        ),
        "instructions_i18n": {},
        "conditions": {},
        "handler": "approved_strategies",
        "handler_params": {},
        "routing": "optional",
        "slot": "knowledge",
        "max_chars": 1000,
        "sort_order": 40,
        "is_active": False,
        "bind": False,
    },
    {
        "slug": "certified-advice",
        "name": "Strategie certificate (catalogo)",
        "description": (
            "Strategie di apprendimento certificate dall'admin, collegate ai fattori "
            "del profilo: da usare quando lo studente lavora su un'area di crescita."
        ),
        "instructions_i18n": SKILL_INSTRUCTIONS_I18N["certified-advice"],
        "conditions": {"intents": ["advice", "guided", "strategies"]},
        "handler": "certified_strategies",
        "handler_params": {"limit": 2},
        "routing": "primary",
        "slot": "directive_tail",
        "max_chars": 2800,
        "sort_order": 50,
        "is_active": True,
        "bind": True,
    },
    {
        "slug": "profile-wayfinder",
        "name": "Chiarificazione riflessiva del profilo",
        "description": "Chiarisce significato, confini e relazioni dei risultati quando lo studente esprime dubbio o confusione.",
        "instructions_i18n": SKILL_INSTRUCTIONS_I18N["profile-wayfinder"],
        "conditions": {"intents": ["clarify"]},
        "handler": None,
        "handler_params": {},
        "routing": "primary",
        "slot": "directive_tail",
        "max_chars": 1600,
        "sort_order": 10,
        "is_active": True,
        "bind": True,
    },
    {
        "slug": "reading-guide",
        "name": "Guida a letture pertinenti",
        "description": "Suggerisce letture verificabili quando lo studente chiede fonti o approfondimenti.",
        "instructions_i18n": SKILL_INSTRUCTIONS_I18N["reading-guide"],
        "conditions": {"intents": ["reading", "strategies"]},
        # L'handler consegna la whitelist delle fonti realmente recuperate: il
        # divieto di inventare riferimenti diventa cosi' un filtro, non solo una
        # direttiva al modello.
        "handler": "reading_sources",
        "handler_params": {"limit": 6},
        "routing": "primary",
        "slot": "directive_tail",
        "max_chars": 2200,
        "sort_order": 20,
        "is_active": True,
        "bind": True,
        # Idea si appoggia alle stesse fonti degli altri strumenti: la mappa
        # non toglie il catalogo, aggiunge il ragionamento.
        "bind_instruments": ENGINE_INSTRUMENTS,
    },
    {
        "slug": "profile-comparison",
        "name": "Confronto riflessivo dei profili",
        "description": "Confronta risultati strutturati dello stesso studente senza inventare dati o causalita'.",
        "instructions_i18n": SKILL_INSTRUCTIONS_I18N["profile-comparison"],
        "conditions": {"intents": ["compare"]},
        "handler": "profile_comparison",
        "handler_params": {},
        "routing": "primary",
        "slot": "directive_tail",
        "max_chars": 2600,
        "sort_order": 30,
        "is_active": True,
        "bind": True,
    },
    {
        "slug": "web-lookup",
        "name": "Consultazione di fonti pubbliche",
        "description": (
            "Recupera un estratto da Wikipedia, Treccani, Open Library, Google Books o "
            "OpenAlex quando lo studente chiede un dato puntuale su un'opera o un termine. "
            "Porta informazione, non raccomandazioni."
        ),
        "instructions_i18n": SKILL_INSTRUCTIONS_I18N["web-lookup"],
        "conditions": {"intents": ["factual"]},
        "handler": "web_lookup_sources",
        "handler_params": {"limit": 1},
        "routing": "primary",
        "slot": "directive_tail",
        "max_chars": 1800,
        "sort_order": 60,
        "is_active": True,
        "bind": True,
        # Idea si appoggia alle stesse fonti degli altri strumenti: la mappa
        # non toglie le fonti pubbliche, aggiunge il ragionamento.
        "bind_instruments": ENGINE_INSTRUMENTS,
    },
    {
        "slug": "concept-diagram",
        "name": "Diagramma concettuale",
        "description": (
            "Disegna un diagramma quando la risposta contiene un processo, un ciclo, "
            "una gerarchia o concetti in relazione, o quando lo studente chiede uno schema."
        ),
        "instructions_i18n": SKILL_INSTRUCTIONS_I18N["concept-diagram"],
        "conditions": {},
        "handler": None,
        "handler_params": {},
        "routing": "optional",
        "slot": "directive_tail",
        "max_chars": 4100,
        "sort_order": 35,
        "is_active": True,
        "bind": True,
    },
    {
        "slug": "idea-focus",
        "name": "Mappa dell'idea",
        "description": (
            "Fa crescere la mappa unica della sessione Idea: a ogni turno il modello "
            "manda una patch, il server la fonde con la mappa corrente."
        ),
        "instructions_i18n": SKILL_INSTRUCTIONS_I18N["idea-focus"],
        "conditions": {},
        "handler": None,
        "handler_params": {},
        "routing": "always",
        "slot": "directive_tail",
        "max_chars": 3200,
        "sort_order": 40,
        "is_active": True,
        "bind": True,
        "bind_instruments": ("IDEA",),
    },
    {
        "slug": "referral-guide",
        "name": "Referenti ed eventi di orientamento",
        "description": (
            "Figure, uffici ed eventi certificati del proprio istituto, da usare quando "
            "lo studente chiede a chi rivolgersi o quando c'e' un appuntamento. "
            "Porta contatti verificati, non consigli."
        ),
        "instructions_i18n": SKILL_INSTRUCTIONS_I18N["referral-guide"],
        "conditions": {"intents": ["referral"]},
        "handler": "orientation_referrals",
        "handler_params": {"limit_referrals": 2, "limit_events": 2},
        "routing": "primary",
        "slot": "directive_tail",
        "max_chars": 2000,
        "sort_order": 60,
        "is_active": True,
        "bind": True,
        "bind_instruments": ENGINE_INSTRUMENTS,
    },
]


# Skill di serie: `seed_skills` le ricrea a ogni avvio se mancano, quindi
# l'admin le disattiva invece di cancellarle, e il loro slug non cambia
# (il codice le cerca per slug).
BUILTIN_SKILL_SLUGS = frozenset(seed["slug"] for seed in SKILL_SEEDS)


def seed_skill_configs(db) -> bool:
    """Inserisce i valori operativi mancanti senza sovrascrivere l'admin."""
    changed = False
    for key, default, description in SKILL_CONFIG_DEFAULTS:
        if db.query(models.Config).filter(models.Config.key == key).first() is None:
            db.add(models.Config(key=key, value=default, description=description))
            changed = True
    if changed:
        db.commit()
    return changed


def apply_certified_advice_policy(db) -> bool:
    """Migra una sola volta l'installazione alla fonte certificata unica."""
    marker = db.query(models.Config).filter(
        models.Config.key == CERTIFIED_ADVICE_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    seed_skill_configs(db)
    seed_skills(db)

    config_values = {
        "skills_engine_enabled": "true",
        "skills_engine_instruments": json.dumps(list(SEEDED_INSTRUMENTS)),
    }
    for key, value in config_values.items():
        row = db.query(models.Config).filter(models.Config.key == key).one()
        row.value = value

    approved = db.query(models.Skill).filter(
        models.Skill.slug == "approved-strategies"
    ).one()
    approved.is_active = False
    for binding in db.query(models.GuidedStepSkill).filter(
        models.GuidedStepSkill.skill_id == approved.id
    ).all():
        binding.enabled = False

    certified = db.query(models.Skill).filter(
        models.Skill.slug == "certified-advice"
    ).one()
    certified.is_active = True
    certified.status = "published"
    certified.max_chars = max(int(certified.max_chars or 0), 2800)
    certified.instructions_i18n = {"en": CERTIFIED_ADVICE_INSTRUCTIONS_EN}
    for questionnaire_type in SEEDED_INSTRUMENTS:
        binding = db.query(models.GuidedStepSkill).filter(
            models.GuidedStepSkill.questionnaire_type == questionnaire_type,
            models.GuidedStepSkill.step_id == "*",
            models.GuidedStepSkill.skill_id == certified.id,
        ).first()
        if binding is None:
            db.add(models.GuidedStepSkill(
                questionnaire_type=questionnaire_type,
                step_id="*",
                skill_id=certified.id,
                sort_order=certified.sort_order,
                enabled=True,
            ))
        else:
            binding.enabled = True

    db.add(models.Config(
        key=CERTIFIED_ADVICE_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: certified-advice unica fonte di consigli.",
    ))
    db.commit()
    return True


def apply_specialized_skills_policy(db) -> bool:
    """Allinea una sola volta le skill live al contratto comportamentale."""
    marker = db.query(models.Config).filter(
        models.Config.key == SPECIALIZED_SKILLS_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    seed_skills(db)
    seeds = {seed["slug"]: seed for seed in SKILL_SEEDS}
    for slug in ("certified-advice", "profile-wayfinder", "reading-guide", "profile-comparison"):
        seed = seeds[slug]
        skill = db.query(models.Skill).filter(models.Skill.slug == slug).one()
        skill.description = seed["description"]
        skill.instructions_i18n = seed["instructions_i18n"]
        skill.conditions = seed["conditions"]
        skill.handler = seed["handler"]
        skill.handler_params = seed["handler_params"]
        skill.routing = seed["routing"]
        skill.slot = seed["slot"]
        skill.max_chars = seed["max_chars"]
        skill.sort_order = seed["sort_order"]
        skill.is_active = True
        skill.status = "published"
        for questionnaire_type in SEEDED_INSTRUMENTS:
            binding = db.query(models.GuidedStepSkill).filter(
                models.GuidedStepSkill.questionnaire_type == questionnaire_type,
                models.GuidedStepSkill.step_id == "*",
                models.GuidedStepSkill.skill_id == skill.id,
            ).one()
            binding.enabled = True
            binding.sort_order = seed["sort_order"]

    db.add(models.Config(
        key=SPECIALIZED_SKILLS_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: comportamenti primari specializzati della chat.",
    ))
    db.commit()
    return True


def apply_reading_and_translations_policy(db) -> bool:
    """Preserve the historical migration marker and enable verified readings.

    Instruction-language normalization now belongs to the dedicated
    English-only policy that runs immediately after this migration.
    """
    marker = db.query(models.Config).filter(
        models.Config.key == READING_AND_TRANSLATIONS_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    seed_skills(db)
    reading = db.query(models.Skill).filter(models.Skill.slug == "reading-guide").first()
    if reading is not None and not (reading.handler or "").strip():
        reading.handler = "reading_sources"
        reading.handler_params = {"limit": 6}
        reading.max_chars = max(int(reading.max_chars or 0), 2200)

    db.add(models.Config(
        key=READING_AND_TRANSLATIONS_POLICY_MARKER,
        value="applied",
        description="Historical migration: verified reading-source handler enabled.",
    ))
    db.commit()
    return True


def apply_english_skill_instructions_policy(db) -> bool:
    """Canonicalize every stored skill instruction to English only.

    Built-in skills receive their canonical English contract. Custom skills
    retain an existing English contract; non-English-only instructions are
    removed because translating behavioral directives implicitly is unsafe.
    """
    marker = db.query(models.Config).filter(
        models.Config.key == ENGLISH_SKILL_INSTRUCTIONS_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    seed_skills(db)
    for skill in db.query(models.Skill).all():
        canonical = SKILL_INSTRUCTIONS_I18N.get(skill.slug)
        if canonical is not None:
            skill.instructions_i18n = dict(canonical)
            continue
        current = skill.instructions_i18n if isinstance(skill.instructions_i18n, dict) else {}
        english = current.get("en")
        skill.instructions_i18n = {"en": english} if isinstance(english, str) and english.strip() else {}

    db.add(models.Config(
        key=ENGLISH_SKILL_INSTRUCTIONS_POLICY_MARKER,
        value="applied",
        description="One-time migration: skill instructions are stored in English only.",
    ))
    db.commit()
    return True


def apply_diagram_edge_kinds_policy(db) -> bool:
    """Insegna i tipi di arco al contratto del diagramma, una sola volta.

    Tocca solo le installazioni ferme al testo di serie: se l'admin ha riscritto
    le istruzioni, il suo testo resta e la migrazione si limita a segnarsi come
    fatta.
    """
    marker = db.query(models.Config).filter(
        models.Config.key == DIAGRAM_EDGE_KINDS_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    seed_skills(db)
    skill = db.query(models.Skill).filter(models.Skill.slug == "concept-diagram").first()
    updated = False
    if skill is not None:
        current = (skill.instructions_i18n or {}).get("en", "")
        if hashlib.md5(current.encode("utf-8")).hexdigest() == CONCEPT_DIAGRAM_INSTRUCTIONS_EN_V1_MD5:
            skill.instructions_i18n = {"en": CONCEPT_DIAGRAM_INSTRUCTIONS_EN}
            skill.max_chars = 1800
            updated = True
        else:
            logger.info("concept-diagram personalizzata dall'admin: contratto lasciato com'e'")

    db.add(models.Config(
        key=DIAGRAM_EDGE_KINDS_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: tipi di arco nel contratto del diagramma.",
    ))
    db.commit()
    return updated


def apply_diagram_icons_policy(db) -> bool:
    """Aggiunge icone e limiti robusti al contratto standard, una sola volta."""
    marker = db.query(models.Config).filter(
        models.Config.key == DIAGRAM_ICONS_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    seed_skills(db)
    skill = db.query(models.Skill).filter(models.Skill.slug == "concept-diagram").first()
    updated = False
    if skill is not None:
        current = (skill.instructions_i18n or {}).get("en", "")
        current_hash = hashlib.md5(current.encode("utf-8")).hexdigest()
        if current_hash == CONCEPT_DIAGRAM_INSTRUCTIONS_EN_V2_MD5:
            skill.instructions_i18n = {"en": CONCEPT_DIAGRAM_INSTRUCTIONS_EN}
            skill.max_chars = 2400
            updated = True
        elif current != CONCEPT_DIAGRAM_INSTRUCTIONS_EN:
            logger.info("concept-diagram personalizzata dall'admin: icone non imposte")

    db.add(models.Config(
        key=DIAGRAM_ICONS_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: icone SVG e limiti robusti nei diagrammi.",
    ))
    db.commit()
    return updated


def apply_diagram_node_mapping_policy(db) -> bool:
    """Chiede la didascalia che lega i nodi ai fattori, una sola volta.

    Il divieto di scrivere sigle nel disegno resta giusto: un diagramma di soli
    codici e' illeggibile. Ma la prosa attorno e' scritta in sigle, e senza una
    riga di raccordo il collegamento lo doveva fare lo studente.
    """
    marker = db.query(models.Config).filter(
        models.Config.key == DIAGRAM_NODE_MAPPING_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    seed_skills(db)
    skill = db.query(models.Skill).filter(models.Skill.slug == "concept-diagram").first()
    updated = False
    if skill is not None:
        current = (skill.instructions_i18n or {}).get("en", "")
        if hashlib.md5(current.encode("utf-8")).hexdigest() == CONCEPT_DIAGRAM_INSTRUCTIONS_EN_V3_MD5:
            skill.instructions_i18n = {"en": CONCEPT_DIAGRAM_INSTRUCTIONS_EN}
            updated = True
        elif current != CONCEPT_DIAGRAM_INSTRUCTIONS_EN:
            logger.info("concept-diagram personalizzata dall'admin: mappatura non imposta")

    db.add(models.Config(
        key=DIAGRAM_NODE_MAPPING_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: didascalia nodo->fattore nei diagrammi.",
    ))
    db.commit()
    return updated


def apply_diagram_shapes_policy(db) -> bool:
    """Insegna le forme dei nodi e la nota al contratto del diagramma, una volta.

    Come le migrazioni precedenti: tocca solo gli impianti fermi al testo di
    serie, riconosciuto per hash. Se l'admin lo ha riscritto, il suo testo resta
    e la migrazione si limita a segnarsi come fatta.
    """
    marker = db.query(models.Config).filter(
        models.Config.key == DIAGRAM_SHAPES_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    seed_skills(db)
    skill = db.query(models.Skill).filter(models.Skill.slug == "concept-diagram").first()
    updated = False
    if skill is not None:
        current = (skill.instructions_i18n or {}).get("en", "")
        if hashlib.md5(current.encode("utf-8")).hexdigest() == CONCEPT_DIAGRAM_INSTRUCTIONS_EN_V4_MD5:
            skill.instructions_i18n = {"en": CONCEPT_DIAGRAM_INSTRUCTIONS_EN}
            skill.max_chars = 3200
            updated = True
        elif current != CONCEPT_DIAGRAM_INSTRUCTIONS_EN:
            logger.info("concept-diagram personalizzata dall'admin: forme e nota non imposte")

    db.add(models.Config(
        key=DIAGRAM_SHAPES_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: forme dei nodi e nota sotto il diagramma.",
    ))
    db.commit()
    return updated


def apply_diagram_symbol_policy(db) -> bool:
    """Il simbolo prende il posto della figura, e il titolo torna nella lingua
    dello studente. Una volta sola, e solo sul testo di serie."""
    marker = db.query(models.Config).filter(
        models.Config.key == DIAGRAM_SYMBOL_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    seed_skills(db)
    skill = db.query(models.Skill).filter(models.Skill.slug == "concept-diagram").first()
    updated = False
    if skill is not None:
        current = (skill.instructions_i18n or {}).get("en", "")
        if hashlib.md5(current.encode("utf-8")).hexdigest() == CONCEPT_DIAGRAM_INSTRUCTIONS_EN_V5_MD5:
            skill.instructions_i18n = {"en": CONCEPT_DIAGRAM_INSTRUCTIONS_EN}
            skill.max_chars = 3600
            updated = True
        elif current != CONCEPT_DIAGRAM_INSTRUCTIONS_EN:
            logger.info("concept-diagram personalizzata dall'admin: simboli non imposti")

    db.add(models.Config(
        key=DIAGRAM_SYMBOL_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: il simbolo e' il nodo, titolo nella lingua dello studente.",
    ))
    db.commit()
    return updated


def apply_diagram_semantic_icons_policy(db) -> bool:
    """Upgrade the previous stock icon contract without replacing admin edits."""
    if db.query(models.Config).filter(models.Config.key == DIAGRAM_SEMANTIC_ICONS_POLICY_MARKER).first():
        return False

    skill = db.query(models.Skill).filter(models.Skill.slug == "concept-diagram").first()
    updated = False
    if skill is not None:
        current = (skill.instructions_i18n or {}).get("en", "")
        if hashlib.sha256(current.encode("utf-8")).hexdigest() == PREVIOUS_DIAGRAM_INSTRUCTIONS_SHA256:
            skill.instructions_i18n = {"en": CONCEPT_DIAGRAM_INSTRUCTIONS_EN}
            skill.max_chars = max(int(skill.max_chars or 0), 3900)
            updated = True
        elif current != CONCEPT_DIAGRAM_INSTRUCTIONS_EN:
            logger.info("concept-diagram custom instructions preserved; semantic icon policy not applied")

    db.add(models.Config(
        key=DIAGRAM_SEMANTIC_ICONS_POLICY_MARKER,
        value="applied",
        description="One-time migration: semantic icon catalogue and optional icons per node.",
    ))
    db.commit()
    return updated


def apply_diagram_factor_symbols_policy(db) -> bool:
    """Update stock factor instructions, preserving admin text and activation flags."""
    if db.query(models.Config).filter(models.Config.key == DIAGRAM_FACTOR_SYMBOLS_POLICY_MARKER).first():
        return False
    skill = db.query(models.Skill).filter(models.Skill.slug == "concept-diagram").first()
    updated = False
    if skill is not None:
        current = (skill.instructions_i18n or {}).get("en", "")
        if (current == CONCEPT_DIAGRAM_INSTRUCTIONS_EN or
                hashlib.sha256(current.encode()).hexdigest() == PREVIOUS_SEMANTIC_INSTRUCTIONS_SHA256):
            skill.instructions_i18n = {"en": CONCEPT_DIAGRAM_INSTRUCTIONS_EN}
            skill.max_chars = max(int(skill.max_chars or 0), 4100)
            updated = True
    db.add(models.Config(key=DIAGRAM_FACTOR_SYMBOLS_POLICY_MARKER, value="applied",
                         description="One-time migration: fixed questionnaire factor symbols."))
    db.commit()
    return updated


def apply_event_paths_policy(db) -> bool:
    """Accoda i due Evento significativo alla lista del motore, una volta sola.

    Le installazioni esistenti hanno `skills_engine_instruments` scritto, e il
    seed non lo tocca: senza questa migrazione i nuovi strumenti resterebbero
    fuori dal motore. Il marker impedisce di rimetterli se l'admin li toglie.
    """
    marker = db.query(models.Config).filter(models.Config.key == EVENT_PATHS_POLICY_MARKER).first()
    if marker is not None:
        return False
    row = db.query(models.Config).filter(models.Config.key == "skills_engine_instruments").first()
    updated = False
    if row is not None:
        try:
            current = json.loads(row.value or "[]")
        except (TypeError, ValueError):
            current = []
        if isinstance(current, list):
            missing = [code for code in EVENT_INSTRUMENTS if code not in current]
            if missing:
                row.value = json.dumps(current + missing)
                updated = True
    db.add(models.Config(
        key=EVENT_PATHS_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: Evento significativo nella lista degli strumenti del motore di skill.",
    ))
    db.commit()
    return updated


def apply_obiettivo_engine_policy(db) -> bool:
    """Accoda i due percorsi Obiettivo alla lista del motore, una volta sola.

    Stesso problema degli Evento significativo: il seed non tocca una config
    esistente, quindi una migrazione con marker aggiunge i due codici senza
    rimetterli se l'admin li toglie dopo.
    """
    marker = db.query(models.Config).filter(models.Config.key == OBIETTIVO_ENGINE_POLICY_MARKER).first()
    if marker is not None:
        return False
    row = db.query(models.Config).filter(models.Config.key == "skills_engine_instruments").first()
    updated = False
    if row is not None:
        try:
            current = json.loads(row.value or "[]")
        except (TypeError, ValueError):
            current = []
        if isinstance(current, list):
            missing = [code for code in OBIETTIVO_INSTRUMENTS if code not in current]
            if missing:
                row.value = json.dumps(current + missing)
                updated = True
    db.add(models.Config(
        key=OBIETTIVO_ENGINE_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: percorsi Obiettivo nella lista degli strumenti del motore di skill.",
    ))
    db.commit()
    return updated


def apply_idea_edge_keys_policy(db) -> bool:
    """Una tantum: la skill IDEA usa source/target come il contratto del turno.

    Per decisione del proprietario (audit di coerenza dei prompt, 5.1) il testo
    salvato viene sovrascritto anche se personalizzato; le modifiche successive
    dell'admin restano, perche' il marcatore impedisce un secondo passaggio.
    """
    if db.query(models.Config).filter(models.Config.key == IDEA_EDGE_KEYS_POLICY_MARKER).first():
        return False
    skill = db.query(models.Skill).filter(models.Skill.slug == "idea-focus").first()
    updated = skill is not None and skill.instructions_i18n != {"en": IDEA_FOCUS_INSTRUCTIONS_EN}
    if updated:
        skill.instructions_i18n = {"en": IDEA_FOCUS_INSTRUCTIONS_EN}
    db.add(models.Config(
        key=IDEA_EDGE_KEYS_POLICY_MARKER,
        value="applied",
        description="One-time migration: the IDEA skill uses source/target edge keys.",
    ))
    db.commit()
    return updated


def apply_futuro_path_policy(db) -> bool:
    """Accoda «Pensare al futuro» alla lista del motore, una volta sola.

    Le installazioni esistenti hanno `skills_engine_instruments` scritto: senza
    questa migrazione il percorso nuovo resterebbe fuori dal motore di skill.
    Il marker impedisce di rimetterlo se l'admin lo toglie.
    """
    marker = db.query(models.Config).filter(models.Config.key == FUTURO_POLICY_MARKER).first()
    if marker is not None:
        return False
    row = db.query(models.Config).filter(models.Config.key == "skills_engine_instruments").first()
    updated = False
    if row is not None:
        try:
            current = json.loads(row.value or "[]")
        except (TypeError, ValueError):
            current = []
        if isinstance(current, list) and FUTURO_INSTRUMENT not in current:
            row.value = json.dumps(current + [FUTURO_INSTRUMENT])
            updated = True
    db.add(models.Config(
        key=FUTURO_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: «Pensare al futuro» nella lista degli strumenti del motore di skill.",
    ))
    db.commit()
    return updated


def apply_idea_focus_policy(db) -> bool:
    """Aggiunge IDEA agli strumenti serviti dal motore, una sola volta.

    Il valore di `skills_engine_instruments` e' gia' scritto negli impianti
    esistenti, percio' il seed non lo tocca: qui si accoda soltanto lo
    strumento nuovo, senza rimuovere le scelte dell'admin sugli altri.
    """
    marker = db.query(models.Config).filter(
        models.Config.key == IDEA_FOCUS_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    seed_skills(db)
    row = db.query(models.Config).filter(
        models.Config.key == "skills_engine_instruments"
    ).first()
    updated = False
    if row is not None:
        try:
            current = json.loads(row.value or "[]")
        except (TypeError, ValueError):
            current = []
        if isinstance(current, list) and "IDEA" not in current:
            row.value = json.dumps(current + ["IDEA"])
            updated = True

    # `idea-focus` vale solo per Idea: agganciata altrove imporrebbe il
    # contratto della mappa alle chat degli altri strumenti.
    skill = db.query(models.Skill).filter(models.Skill.slug == "idea-focus").first()
    if skill is not None:
        stray = (
            db.query(models.GuidedStepSkill)
            .filter(
                models.GuidedStepSkill.skill_id == skill.id,
                models.GuidedStepSkill.questionnaire_type != "IDEA",
            )
            .all()
        )
        for binding in stray:
            db.delete(binding)
            updated = True

    db.add(models.Config(
        key=IDEA_FOCUS_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: strumento Idea servito dal motore di skill.",
    ))
    db.commit()
    return updated


def apply_idea_wayfinder_policy(db) -> bool:
    """Porta il contratto della mappa alla diagnosi wayfinder, una sola volta."""
    marker = db.query(models.Config).filter(
        models.Config.key == IDEA_WAYFINDER_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    seed_skills(db)
    skill = db.query(models.Skill).filter(models.Skill.slug == "idea-focus").first()
    updated = False
    if skill is not None:
        current = (skill.instructions_i18n or {}).get("en", "")
        if hashlib.md5(current.encode("utf-8")).hexdigest() == IDEA_FOCUS_INSTRUCTIONS_EN_V1_MD5:
            skill.instructions_i18n = {"en": IDEA_FOCUS_INSTRUCTIONS_EN}
            skill.max_chars = 3200
            updated = True
        elif current != IDEA_FOCUS_INSTRUCTIONS_EN:
            logger.info("idea-focus personalizzata dall'admin: diagnosi non imposta")

    db.add(models.Config(
        key=IDEA_WAYFINDER_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: diagnosi wayfinder nel contratto della mappa Idea.",
    ))
    db.commit()
    return updated


def apply_idea_concept_policy(db) -> bool:
    """Aggiunge il task concetto al contratto standard senza toccare i custom."""
    marker = db.query(models.Config).filter(
        models.Config.key == IDEA_CONCEPT_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    seed_skills(db)
    skill = db.query(models.Skill).filter(models.Skill.slug == "idea-focus").first()
    updated = False
    if skill is not None:
        current = (skill.instructions_i18n or {}).get("en", "")
        digest = hashlib.md5(current.encode("utf-8")).hexdigest()
        if digest == IDEA_FOCUS_INSTRUCTIONS_EN_PRE_CONCEPT_MD5:
            skill.instructions_i18n = {"en": IDEA_FOCUS_INSTRUCTIONS_EN}
            updated = True
        elif current != IDEA_FOCUS_INSTRUCTIONS_EN:
            logger.info("idea-focus personalizzata dall'admin: variante concetto non imposta")

    db.add(models.Config(
        key=IDEA_CONCEPT_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: task concetto/costrutto nel contratto Idea.",
    ))
    db.commit()
    return updated


def apply_skills_budget_policy(db) -> bool:
    """Allarga il budget complessivo delle skill, una sola volta.

    Il valore e' gia' scritto negli impianti esistenti, percio' il seed non lo
    tocca. Qui si alza solo dove e' rimasto quello di serie: chi l'ha regolato
    a mano sa perche' l'ha fatto.
    """
    marker = db.query(models.Config).filter(
        models.Config.key == SKILLS_BUDGET_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    row = db.query(models.Config).filter(
        models.Config.key == "skills_total_max_chars"
    ).first()
    updated = False
    if row is not None and str(row.value).strip() in PREVIOUS_TOTAL_MAX_CHARS:
        row.value = str(DEFAULT_TOTAL_MAX_CHARS)
        updated = True
    elif row is not None:
        logger.info("skills_total_max_chars regolato dall'admin (%s): non toccato", row.value)

    db.add(models.Config(
        key=SKILLS_BUDGET_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: budget complessivo delle skill portato a 6500.",
    ))
    db.commit()
    return updated


def apply_strategies_step_policy(db) -> bool:
    """Passo «Strategie e consigli» (#749): consigli certificati e letture.

    Una tantum e sovrascrivendo (decisione 5.1): nel passo le strategie e le
    letture valgono in ogni turno, e il contratto dei consigli non ha piu' il
    limite di una strategia per risposta.
    """
    marker = db.query(models.Config).filter(
        models.Config.key == STRATEGIES_STEP_POLICY_MARKER
    ).first()
    if marker is not None:
        return False

    seed_skills(db)
    seeds = {seed["slug"]: seed for seed in SKILL_SEEDS}
    for slug in ("certified-advice", "reading-guide"):
        skill = db.query(models.Skill).filter(models.Skill.slug == slug).first()
        if skill is None:
            continue
        conditions = dict(skill.conditions or {})
        intents = list(conditions.get("intents") or seeds[slug]["conditions"]["intents"])
        if "strategies" not in intents:
            intents.append("strategies")
        conditions["intents"] = intents
        skill.conditions = conditions
        canonical = SKILL_INSTRUCTIONS_I18N.get(slug)
        if canonical is not None:
            skill.instructions_i18n = dict(canonical)

    db.add(models.Config(
        key=STRATEGIES_STEP_POLICY_MARKER,
        value="applied",
        description="Migrazione una tantum: passo «Strategie e consigli» per consigli e letture.",
    ))
    db.commit()
    return True


def seed_skills(db) -> bool:
    """Crea le skill mancanti e i loro agganci wildcard. Idempotente."""
    changed = False
    for seed in SKILL_SEEDS:
        skill = db.query(models.Skill).filter(models.Skill.slug == seed["slug"]).first()
        if skill is None:
            model_values = {
                key: value for key, value in seed.items()
                if key not in {"bind", "bind_instruments", "is_active"}
            }
            skill = models.Skill(
                status="published",
                is_active=bool(seed.get("is_active", True)),
                **model_values,
            )
            db.add(skill)
            db.commit()
            db.refresh(skill)
            changed = True
            logger.info("Seed skill creata: %s", seed["slug"])

        if not seed.get("bind", True):
            continue

        for questionnaire_type in seed.get("bind_instruments", SEEDED_INSTRUMENTS):
            exists = (
                db.query(models.GuidedStepSkill)
                .filter(
                    models.GuidedStepSkill.questionnaire_type == questionnaire_type,
                    models.GuidedStepSkill.step_id == "*",
                    models.GuidedStepSkill.skill_id == skill.id,
                )
                .first()
            )
            if exists is None:
                db.add(models.GuidedStepSkill(
                    questionnaire_type=questionnaire_type,
                    step_id="*",
                    skill_id=skill.id,
                    sort_order=seed["sort_order"],
                    enabled=True,
                ))
                changed = True
        db.commit()
    return changed
