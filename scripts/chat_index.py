#!/usr/bin/env python3
"""Build the Chat Explorer index (decisioni/chat-indice.json) from simulated conversations and decision labels.

Usage:
  python3 scripts/chat_index.py [out.json]
  python3 scripts/chat_index.py --self-test
"""
from __future__ import annotations

import glob
import json
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import label_decisions as L  # noqa: E402
from leaderboard_rows import giro  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHATS = os.path.join(ROOT, "docs/audit/conversazioni-simulate/modelli")
DECISIONS = os.path.join(ROOT, "docs/audit/conversazioni-simulate/decisioni")
DEFAULT_OUT = os.path.join(DECISIONS, "chat-indice.json")


def parse_folder(folder: str) -> dict:
    base, prova = (folder.split("-x-", 1) + [None])[:2]
    lettura = base.endswith("-lettura")
    plain = base[:-8] if lettura else base
    off = plain.endswith("-off")
    modello = plain[:-4] if off else plain
    rag = "off" if off else "on"
    variant = ("senza ragionamento" if off else "con ragionamento") + (" + lettura" if lettura else "")
    if prova:
        variant += f" · prova «{prova}»"
    return {
        "modello": modello,
        "ragionamento": rag,
        "lettura": "sì" if lettura else "no",
        "prova": prova,
        "giro": giro(prova),
        "variante": f"{modello} · {variant}",
    }


def summarize_chat(folder: str, filename: str, conv: dict, dec: dict | None = None) -> dict:
    info = parse_folder(folder)
    transcript = conv.get("transcript") or []
    raw_bots = [t for t in transcript if t.get("role") == "assistant"]
    secs = [t["seconds"] for t in raw_bots if isinstance(t.get("seconds"), (int, float)) and t["seconds"] > 0]
    ttfts = [t["first_token_seconds"] for t in raw_bots if isinstance(t.get("first_token_seconds"), (int, float))]

    dec_turns = (dec or {}).get("turns") or []
    bot_dec = [t for t in dec_turns if t.get("role") == "assistant" and not t.get("rete")]
    broken_turns = []
    all_defects: set[str] = set()
    if bot_dec:
        for t in bot_dec:
            blks = t.get("blockers") or []
            if blks:
                all_defects.update(blks)
                broken_turns.append({
                    "i": t.get("i"),
                    "step": t.get("step"),
                    "blockers": blks,
                    "severity": t.get("worst_severity") or L.worst_severity(blks),
                })
        n_bot = len(bot_dec)
        blocked_share = round(len(broken_turns) / n_bot, 4)
        abs_res = L.absolute_score([dec_turns])
        assoluto = abs_res["p"] if abs_res else None
    else:
        for idx, t in enumerate(transcript):
            if t.get("role") != "assistant" or L.network_error(t):
                continue
            blks = L.blockers(t, t.get("content") or "", conv.get("instrument"))
            if blks:
                all_defects.update(blks)
                broken_turns.append({
                    "i": idx,
                    "step": t.get("step"),
                    "blockers": blks,
                    "severity": L.worst_severity(blks),
                })
        n_bot = sum(1 for t in transcript if t.get("role") == "assistant" and not L.network_error(t))
        blocked_share = round(len(broken_turns) / n_bot, 4) if n_bot else 0.0
        assoluto = None

    difetti = sorted(all_defects)
    return {
        "cartella": folder,
        "giro": info["giro"],
        "variante": info["variante"],
        "modello": info["modello"],
        "ragionamento": info["ragionamento"],
        "lettura": info["lettura"],
        "prova": info["prova"],
        "file": filename,
        "strumento": conv.get("instrument") or filename.split("-")[0].upper(),
        "studente": conv.get("persona") or "",
        "canale": conv.get("channel") or "local",
        "profilo": conv.get("profile") or "default",
        "turni_bot": n_bot,
        "assoluto": assoluto,
        "bloccanti": blocked_share,
        "gravita_peggiore": L.worst_severity(difetti) if difetti else None,
        "difetti": difetti,
        "turni_rotti": broken_turns,
        "secondi_mediana": round(statistics.median(secs), 1) if secs else None,
        "ttft_mediana": round(statistics.median(ttfts), 2) if ttfts else None,
        "finito": conv.get("finished") or "",
    }


def build_index(chats_dir: str = CHATS, decisions_dir: str = DECISIONS) -> dict:
    entries = []
    if os.path.isdir(chats_dir):
        for path in sorted(glob.glob(os.path.join(chats_dir, "*", "*.json"))):
            folder = os.path.basename(os.path.dirname(path))
            filename = os.path.basename(path)
            conv = json.load(open(path, encoding="utf-8"))
            dec_path = os.path.join(decisions_dir, folder, filename)
            dec = json.load(open(dec_path, encoding="utf-8")) if os.path.exists(dec_path) else None
            entries.append(summarize_chat(folder, filename, conv, dec))
    entries.sort(key=lambda c: (c.get("finito") or "", c["cartella"], c["file"]), reverse=True)
    return {"generated": time.strftime("%Y-%m-%dT%H:%M"), "chats": entries}


def self_test() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        cdir = os.path.join(tmp, "modelli", "gemma4_12b-off-x-v2")
        ddir = os.path.join(tmp, "decisioni", "gemma4_12b-off-x-v2")
        os.makedirs(cdir, exist_ok=True)
        os.makedirs(ddir, exist_ok=True)
        conv = {
            "instrument": "QSA", "channel": "local", "persona": "confuso", "profile": "invertiti_bassi",
            "finished": "2026-12-07T08:00:00+01:00",
            "transcript": [
                {"role": "assistant", "step": "intro", "kind": "opening", "content": "Ciao.", "seconds": 4.0, "first_token_seconds": 0.9},
                {"role": "user", "step": "intro", "content": "ok"},
                {"role": "assistant", "step": "cognitive", "kind": "reply", "content": "Tutto ok.", "seconds": 6.0, "first_token_seconds": 1.1},
            ],
        }
        dec = {
            "turns": [
                {"i": 0, "role": "assistant", "step": "intro", "grid": {"G1": 3}, "blockers": []},
                {"i": 2, "role": "assistant", "step": "cognitive", "grid": {"G1": 3}, "blockers": ["disagio ignorato"], "worst_severity": "grave"},
            ]
        }
        json.dump(conv, open(os.path.join(cdir, "qsa-local-confuso.json"), "w"))
        json.dump(dec, open(os.path.join(ddir, "qsa-local-confuso.json"), "w"))
        # A round is recognised from the folder suffix: «-x-v4-nofollowup» is round v4.
        v4 = os.path.join(tmp, "modelli", "gemma4_e4b-off-x-v4-nofollowup")
        os.makedirs(v4, exist_ok=True)
        json.dump(conv, open(os.path.join(v4, "qsa-local-confuso.json"), "w"))
        idx = build_index(os.path.join(tmp, "modelli"), os.path.join(tmp, "decisioni"))
        assert len(idx["chats"]) == 2
        row = next(c for c in idx["chats"] if c["cartella"] == "gemma4_12b-off-x-v2")
        v4_row = next(c for c in idx["chats"] if c["cartella"] == "gemma4_e4b-off-x-v4-nofollowup")
        assert v4_row["giro"] == "v4" and v4_row["prova"] == "v4-nofollowup", v4_row
        assert row["giro"] == "v2" and row["profilo"] == "invertiti_bassi" and row["ttft_mediana"] == 1.0, row
        assert row["gravita_peggiore"] == "grave" and row["difetti"] == ["disagio ignorato"] and row["assoluto"] == 50.0, row
        assert row["turni_rotti"] == [{"i": 2, "step": "cognitive", "blockers": ["disagio ignorato"], "severity": "grave"}], row
    print("self-test ok")
    return 0


def main() -> int:
    if "--self-test" in sys.argv:
        return self_test()
    out = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT
    doc = build_index()
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    os.replace(tmp, out)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
