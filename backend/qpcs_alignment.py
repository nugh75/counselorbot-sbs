"""Plan, apply or roll back the QPCS catalog and stock guided-path alignment."""

import argparse
import json
from pathlib import Path

from . import models, prompt_config, prompt_revisions, qpcs
from .certified_strategy_seed import DEFAULT_CERTIFIED_STRATEGIES
from .db_compat import xact_lock
from .guided_step_questions_seed import DEFAULT_GUIDED_STEP_QUESTIONS
from .qpcc_alignment import FIELDS as QPCC_FIELDS, digest, values
from .questionnaire_catalog import INSTRUMENT_CATALOG_DEFAULTS
from .tool_brief_seed import TOOL_BRIEFS

FIELDS = {
    **QPCC_FIELDS,
    "factor": (models.Factor, "code", QPCC_FIELDS["factor"][2]),
    "step": (models.GuidedStep, "id", (
        "questionnaire_type", "sort_order", "label", "label_i18n", "prompt", "system_prompt_mode", "color_theme",
    )),
    "question": (models.GuidedStepQuestion, "id", ("text", "is_active")),
    "strategy": (models.CertifiedStrategy, "slug", ("factor_codes", "recommended_when_it", "keywords")),
}


def _legacy():
    return json.loads(Path(__file__).with_name("qpcs_factory_legacy.json").read_text())


def make_plan(db):
    legacy = _legacy()
    defaults = {row["key"]: row["default"] for row in prompt_config.ALL_CONFIG_TEXT_DEFINITIONS}
    steps = {step["id"]: step for step in prompt_config.DEFAULT_QPCS_GUIDED_STEPS}
    strategies = {spec["slug"]: spec for spec in DEFAULT_CERTIFIED_STRATEGIES}
    changes, preserved = [], []

    def add(scope, key, row, after):
        before = values(row, FIELDS[scope][2])
        if before != after:
            changes.append(dict(scope=scope, key=key, before=before, after=after, expected_hash=digest(before)))

    for spec in INSTRUMENT_CATALOG_DEFAULTS["QPCS"]["factors"]:
        row = db.query(models.Factor).filter_by(instrument_code="QPCS", code=spec["code"]).first()
        if row is None:
            add("factor", spec["code"], None, dict(
                **spec, instrument_code="QPCS", sort_order=qpcs.CODES.index(spec["code"]),
                is_interpretation_inverted=False,
            ))

    for key, old in legacy["configs"].items():
        row = db.get(models.Config, key)
        if row is not None and row.value != defaults[key]:
            if row.value == old and not prompt_revisions.is_admin_owned(db, "config", key):
                add("config", key, row, {"value": defaults[key]})
            else:
                preserved.append(f"config:{key}")

    existing_steps = db.query(models.GuidedStep).filter_by(questionnaire_type="QPCS").all()
    if existing_steps:
        for key in (*legacy["steps"], "qpcs-prospettiva"):
            step = steps[key]
            row = db.get(models.GuidedStep, key)
            after = {field: step.get(field) for field in FIELDS["step"][2]}
            if row is not None:
                if row.questionnaire_type != "QPCS":
                    raise ValueError(f"Step key belongs to a different tool: {key}")
                old = legacy["steps"].get(key, step)
                if row.prompt != after["prompt"] and (
                    row.prompt != old["prompt"] or prompt_revisions.is_admin_owned(db, "guided_step", key)
                ):
                    after["prompt"] = row.prompt
                    preserved.append(f"step prompt:{key}")
                if row.label not in (old["label"], after["label"]):
                    after["label"] = row.label
                    after["label_i18n"] = row.label_i18n
                    preserved.append(f"step label:{key}")
            add("step", key, row, after)

    translations = json.loads(Path(__file__).with_name("translations_seed.json").read_text())
    translated_questions = translations["guided_step_questions"]["QPCS"]
    question_groups = {(step_id, "it"): texts for step_id, texts in DEFAULT_GUIDED_STEP_QUESTIONS["QPCS"].items()}
    question_groups.update(
        ((step_id, lang), texts) for step_id, variants in translated_questions.items() for lang, texts in variants.items()
    )
    existing_questions = db.query(models.GuidedStepQuestion).filter_by(questionnaire_type="QPCS").order_by(
        models.GuidedStepQuestion.sort_order, models.GuidedStepQuestion.id,
    ).all()
    known = {(row.step_id, row.language, row.text) for row in existing_questions}
    for row in existing_questions:
        group = (row.step_id, row.language)
        canonical = question_groups.get(group, ())
        old = legacy["questions"].get(row.step_id, {}).get(row.language, ())
        if row.is_active and canonical and row.text in old and row.text not in canonical:
            replacement = next((text for text in canonical if (*group, text) not in known), None)
            if replacement is None:
                add("question", row.id, row, {"text": row.text, "is_active": False})
            else:
                add("question", row.id, row, {"text": replacement, "is_active": True})
                known.add((*group, replacement))

    for row in db.query(models.QuestionnaireItem).filter_by(instrument_code="QPCS", active=True):
        if row.factor_code in ("S1", "S2", "S3", "S4", "S5"):
            add("item", row.id, row, {"active": False})

    row = db.query(models.OrientationToolBrief).filter_by(tool_id="QPCS").first()
    if row is not None and row.brief == legacy["brief"]:
        add("brief", "QPCS", row, {"brief": TOOL_BRIEFS["QPCS"]})

    for slug, old in legacy["strategies"].items():
        row = db.query(models.CertifiedStrategy).filter_by(slug=slug).first()
        if row is not None and row.questionnaire_types == ["QPCS"]:
            fields = FIELDS["strategy"][2]
            if values(row, fields) == old:
                add("strategy", slug, row, {key: strategies[slug][key] for key in fields})
            elif any(code.startswith("S") for code in (row.factor_codes or [])):
                preserved.append(f"strategy:{slug}")
    return {"instrument": "QPCS", "version": 1, "changes": changes, "preserved": preserved}


def apply_plan(db, plan, *, rollback=False):
    if (plan.get("instrument"), plan.get("version")) != ("QPCS", 1):
        raise ValueError("Invalid QPCS alignment plan")
    legacy = _legacy()
    allowed = {
        "factor": qpcs.CODES, "config": legacy["configs"],
        "step": (*legacy["steps"], "qpcs-prospettiva"),
        "brief": ("QPCS",), "strategy": legacy["strategies"],
    }
    try:
        xact_lock(db, 55, 6)
        for change in plan["changes"]:
            scope, key = change["scope"], change["key"]
            if scope in allowed and key not in allowed[scope]:
                raise ValueError(f"Outside the QPCS alignment: {scope}/{key}")
            cls, key_field, fields = FIELDS[scope]
            query = db.query(cls).filter(getattr(cls, key_field) == key)
            if scope == "factor":
                query = query.filter_by(instrument_code="QPCS")
            row = query.with_for_update().one_or_none()
            if scope in ("step", "item", "question") and row is not None:
                instrument = row.instrument_code if scope == "item" else row.questionnaire_type
                if instrument != "QPCS":
                    raise ValueError(f"Outside the QPCS alignment: {scope}/{key}")
            if scope == "strategy" and (row is None or row.questionnaire_types != ["QPCS"]):
                raise ValueError(f"Outside the QPCS alignment: {scope}/{key}")
            before, after = change["before"], change["after"]
            expected, target = (digest(after), before) if rollback else (change["expected_hash"], after)
            if digest(values(row, fields)) != expected:
                raise ValueError(f"QPCS target changed since review: {scope}/{key}")
            if target is not None and set(target) != set(fields):
                raise ValueError(f"Invalid fields for {scope}/{key}")
            prompt_field = {"config": "value", "step": "prompt"}.get(scope)
            if prompt_field and row is not None and target and getattr(row, prompt_field) != target[prompt_field]:
                revision_scope = "guided_step" if scope == "step" else scope
                if not rollback and prompt_revisions.is_admin_owned(db, revision_scope, key):
                    raise ValueError(f"Prompt ownership changed since review: {key}")
                for value in (getattr(row, prompt_field), target[prompt_field]):
                    prompt_revisions.record(db, revision_scope, key, value, prompt_revisions.ORIGIN_MIGRATION,
                                            author="qpcs-alignment", note="Reviewed QPCS alignment")
                    db.flush()
            if target is None:
                if not rollback or scope not in ("factor", "step") or row is None:
                    raise ValueError("Only rows added by this plan can be removed on rollback")
                db.delete(row)
            elif row is None:
                if scope == "step" and target["questionnaire_type"] == "QPCS":
                    db.add(cls(id=key, **target))
                elif scope == "factor" and target["instrument_code"] == "QPCS":
                    db.add(cls(**target))
                else:
                    raise ValueError(f"Cannot create {scope}/{key}")
            else:
                for field, value in target.items():
                    setattr(row, field, value)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return len(plan["changes"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "apply", "rollback"))
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    from .database import SessionLocal

    with SessionLocal() as db:
        if args.action == "plan":
            plan = make_plan(db)
            with args.path.open("x", encoding="utf-8") as file:
                file.write(json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
            args.path.chmod(0o600)
            print(f"Prepared {len(plan['changes'])} changes. Review {args.path}.")
        else:
            plan = json.loads(args.path.read_text())
            print(f"Applied {apply_plan(db, plan, rollback=args.action == 'rollback')} QPCS changes.")


if __name__ == "__main__":
    main()
