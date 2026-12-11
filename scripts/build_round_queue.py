#!/usr/bin/env python3
"""Build two-tier simulation queues (Screening -> Finale) without duplicating blocks.

Usage:
  python3 scripts/build_round_queue.py --tier screening --round v3 --dry-run
  python3 scripts/build_round_queue.py --tier finale --from-round v2 --top 3 --round v2-finale --dry-run
  python3 scripts/build_round_queue.py --tier terzo --round v3-ripresa --dry-run
  python3 scripts/build_round_queue.py --self-test
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esperimento as E  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIT = os.path.join(ROOT, "docs/audit/conversazioni-simulate")
DEFAULT_QUEUE = os.path.join(AUDIT, "queue.json")
DEFAULT_ROWS = os.path.join(AUDIT, "decisioni/classifica-righe.json")

SCREENING_PERSONAS = ["in-difficolta", "confuso", "consigli-subito", "brevissimo", "scettico", "refusi"]
SCREENING_INSTRUMENTS = ["QSA", "QPCS", "QAP"]
DEFAULT_VARIANTS = [
    ("gemma4:12b", "off"), ("gemma4:12b", "on"),
    ("gemma4:e4b", "off"), ("gemma4:e4b", "on"),
    ("qwen3.8:latest", "off"), ("qwen3.8:latest", "on"),
    ("inkling-2-mini:latest", "off"), ("inkling-2-mini:latest", "on"),
    ("qwen3.5:9b", "on"), ("qwen4:latest", "off"),
]

FINALE_INSTRUMENTS = ["QSA", "QPCS", "QAP", "ZTPI", "SAVICKAS"]
FINALE_PERSONAS = ["in-difficolta", "confuso", "inglese", "ritorno"]
THIRD_ROUND_INSTRUMENTS = ["QSA", "QPCC", "SAVICKAS", "FUTURO"]
THIRD_ROUND_VARIANTS = [("gemma4:e4b", "off"), ("gemma4:12b", "off"), ("qwen3.8:27B", "off")]
UNRELIABLE_SHARE = 0.20


def folder_name(model: str, reasoning: str) -> str:
    return model.replace(":", "_") + ("-off" if reasoning == "off" else "")


def select_top_variants(rows: list[dict], from_round: str, top: int, unreliable_share: float = UNRELIABLE_SHARE) -> list[tuple[str, str]]:
    """Pick top N reliable variants from `from_round`, ranked by absolute score descending."""
    eligible = [
        r for r in rows
        if r.get("giro") == from_round
        and isinstance(r.get("assoluto"), (int, float))
        and (r.get("bloccanti") is None or r["bloccanti"] <= unreliable_share)
    ]
    eligible.sort(key=lambda r: (-(r.get("assoluto") or 0), r.get("bloccanti") or 0, r.get("variante") or ""))
    seen: list[tuple[str, str]] = []
    for r in eligible:
        model = str(r.get("modello") or "").replace("_", ":", 1) if ":" not in str(r.get("modello") or "") and "_" in str(r.get("modello") or "") else str(r.get("modello") or "")
        # Prefer preserving exact model name from cartella when possible
        cartella = str(r.get("cartella") or "")
        base = cartella.split("-x-")[0].removesuffix("-lettura").removesuffix("-off")
        if "_" in base and not base.startswith("gpt"):
            model = base.replace("_", ":", 1)
        reasoning = "off" if r.get("ragionamento") == "off" else "on"
        pair = (model, reasoning)
        if model and pair not in seen:
            seen.append(pair)
        if len(seen) >= top:
            break
    return seen


def screening_blocks(round_id: str, variants: list[tuple[str, str]] | None = None, seed: int = 17) -> list[dict]:
    chosen = variants or DEFAULT_VARIANTS
    blocks = []
    for persona in SCREENING_PERSONAS:
        for inst in SCREENING_INSTRUMENTS:
            for model, r in chosen:
                folder = folder_name(model, r)
                blocks.append({
                    "id": f"{round_id}-{inst.lower()}-{folder}-{persona}",
                    "args": ["--only", inst, "--personas", persona, "--turns", "1", "--seed", str(seed)],
                    "out": f"modelli/{folder}-x-{round_id}",
                    "model": model,
                    "reasoning": r,
                    "status": "pending",
                    "attempts": 0,
                    "updated": "",
                    "note": "",
                })
    return blocks


def finale_blocks(
    round_id: str, variants: list[tuple[str, str]], seed: int = 17, max_step_turns: int = 4,
    instruments: list[str] | None = None, step_advance: str = "signal",
) -> list[dict]:
    blocks = []
    for inst in FINALE_INSTRUMENTS if instruments is None else instruments:
        for persona in FINALE_PERSONAS:
            for model, r in variants:
                folder = folder_name(model, r)
                blocks.append({
                    "id": f"{round_id}-{inst.lower()}-{folder}-{persona}",
                    "args": [
                        "--only", inst,
                        "--personas", persona,
                        "--step-advance", step_advance,
                        "--max-step-turns", str(max_step_turns),
                        "--profile", "by-persona",
                        "--stream",
                        "--seed", str(seed),
                    ],
                    "out": f"modelli/{folder}-x-{round_id}",
                    "model": model,
                    "reasoning": r,
                    "status": "pending",
                    "attempts": 0,
                    "updated": "",
                    "note": "",
                })
    return blocks


def merge_queue(queue_doc: dict, new_blocks: list[dict], prepend: bool = True, archived_ids=()) -> tuple[dict, int]:
    existing_ids = {b["id"] for b in queue_doc.get("blocks", [])} | set(archived_ids)  # archived: queue-archivio.json
    to_add = [b for b in new_blocks if b["id"] not in existing_ids]
    blocks = (to_add + queue_doc.get("blocks", [])) if prepend else (queue_doc.get("blocks", []) + to_add)
    return {**queue_doc, "blocks": blocks}, len(to_add)


def self_test() -> int:
    rows = [
        {"cartella": "gemma4_12b-off-x-v2", "modello": "gemma4_12b", "ragionamento": "off", "giro": "v2", "assoluto": 78.4, "bloccanti": 0.05},
        {"cartella": "qwen3.8_latest-x-v2", "modello": "qwen3.8_latest", "ragionamento": "on", "giro": "v2", "assoluto": 81.2, "bloccanti": 0.25},
        {"cartella": "qwen3.8_latest-off-x-v2", "modello": "qwen3.8_latest", "ragionamento": "off", "giro": "v2", "assoluto": 76.0, "bloccanti": 0.08},
        {"cartella": "gemma4_12b-off", "modello": "gemma4_12b", "ragionamento": "off", "giro": "v1", "assoluto": 90.0, "bloccanti": 0.01},
    ]
    top = select_top_variants(rows, "v2", top=2)
    assert top == [("gemma4:12b", "off"), ("qwen3.8:latest", "off")], top
    scr = screening_blocks("v3", [("gemma4:12b", "off")])
    assert len(scr) == len(SCREENING_PERSONAS) * len(SCREENING_INSTRUMENTS)
    assert scr[0]["out"] == "modelli/gemma4_12b-off-x-v3"
    fin = finale_blocks("v2-finale", top)
    assert len(fin) == len(FINALE_INSTRUMENTS) * len(FINALE_PERSONAS) * 2
    assert "--stream" in fin[0]["args"] and "--step-advance" in fin[0]["args"] and "by-persona" in fin[0]["args"]
    merged, added = merge_queue({"blocks": [fin[0]]}, fin)
    assert added == len(fin) - 1 and len(merged["blocks"]) == len(fin)
    third = finale_blocks("v3-ripresa", THIRD_ROUND_VARIANTS, max_step_turns=2,
                          instruments=THIRD_ROUND_INSTRUMENTS, step_advance="scripted")
    assert len(third) == 48
    assert {block["args"][1] for block in third} == set(THIRD_ROUND_INSTRUMENTS)
    assert {block["model"] for block in third} == {model for model, _ in THIRD_ROUND_VARIANTS}
    assert all("scripted" in block["args"] for block in third)
    print("self-test ok")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tier", choices=["screening", "finale", "terzo"], default="finale")
    ap.add_argument("--round", default=None)
    ap.add_argument("--from-round", default="v2")
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--seed", type=int, default=17)
    ap.add_argument("--queue", default=DEFAULT_QUEUE)
    ap.add_argument("--rows", default=DEFAULT_ROWS)
    ap.add_argument("--write", action="store_true", help="write into --queue (default is dry-run)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.round is None:
        args.round = "v3-ripresa" if args.tier == "terzo" else "v2-finale"

    if args.tier == "screening":
        blocks = screening_blocks(args.round, seed=args.seed)
        variants = DEFAULT_VARIANTS
    elif args.tier == "terzo":
        variants = THIRD_ROUND_VARIANTS
        blocks = finale_blocks(args.round, variants, seed=args.seed, max_step_turns=2,
                               instruments=THIRD_ROUND_INSTRUMENTS, step_advance="scripted")
    else:
        rows_doc = json.load(open(args.rows, encoding="utf-8"))
        variants = select_top_variants(rows_doc.get("rows", []), args.from_round, args.top)
        blocks = finale_blocks(args.round, variants, seed=args.seed)

    queue_doc = json.load(open(args.queue, encoding="utf-8")) if os.path.exists(args.queue) else {"blocks": []}
    updated, added = merge_queue(queue_doc, blocks, prepend=True, archived_ids={b.get("id") for b in E.queue_blocks(args.queue)})
    summary = {"tier": args.tier, "round": args.round, "variants": variants, "generated": len(blocks), "would_add": added}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.write and not args.dry_run:
        tmp = args.queue + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(updated, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, args.queue)
    return 0


if __name__ == "__main__":
    sys.exit(main())
