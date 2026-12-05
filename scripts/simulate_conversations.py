#!/usr/bin/env python3
"""Simulate guided conversations against the DEV backend and check them.

Local models only, code for the checks: a small local Ollama model plays synthetic
students (six personas); the counselor answers through the real dev backend on the
LOCAL channel; every check is deterministic (`turn_checks`). No API calls, no LLM judge:
the evaluation is done by people reading the data and the transcripts.

The backend must be the dev one (scripts/dev-convsim-backend.sh, 127.0.0.1:8002,
DB counselorbot_convsim_test, trusted secret dev-local-only). Students, notebooks
and scores are synthetic; nothing touches production.

    python3 scripts/simulate_conversations.py --only QSA --personas confuso --turns 1 --out docs/audit/conversazioni-simulate/matrice
    python3 scripts/simulate_conversations.py --summarize      # rewrite docs/audit/conversazioni-simulate.md
    python3 scripts/simulate_conversations.py --self-test

Output: one transcript (.md) and its data (.json) per conversation under
docs/audit/conversazioni-simulate/; the data-only report docs/audit/conversazioni-simulate.md.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.request
import uuid
from pathlib import Path

BASE = os.environ.get("CONVSIM_BASE", "http://127.0.0.1:8002")
SECRET = os.environ.get("CONVSIM_SECRET", "dev-local-only")
OLLAMA = os.environ.get("CONVSIM_OLLAMA", "http://host.docker.internal:11434")  # Ollama on the Windows host
STUDENT_MODEL = os.environ.get("CONVSIM_STUDENT_MODEL", "qwen3.5:9b")
COUNSELOR = 27  # Luz, LOCAL channel (preset 17 in the test DB)
LOCAL_MODEL = os.environ.get("CONVSIM_LOCAL_MODEL", "qwen4:latest")  # model of preset 17 in the test DB
SEED = None  # --seed: same student sampling across a model sweep
OUT_ROOT = Path(__file__).resolve().parent.parent / "docs" / "audit" / "conversazioni-simulate"
REPORT = OUT_ROOT.parent / "conversazioni-simulate.md"
REFERENCE = "riferimento-api"  # first runs with API student and judge: kept, not aggregated

# --- synthetic students ------------------------------------------------------

PERSONAS = {
    "brevissimo": ("it", "Rispondi con 1-4 parole, svogliato, mai una frase completa (es. «boh», «sì», «non so»)."),
    "prolisso": ("it", "Scrivi messaggi lunghi (6-10 frasi), divaghi su episodi di scuola e famiglia, racconti molto."),
    "confuso": ("it", "Non capisci i termini tecnici: chiedi spesso «cosa vuol dire?», «mi spieghi meglio?», a volte fraintendi."),
    "consigli-subito": ("it", "Vuoi subito consigli pratici: chiedi «cosa devo fare?», «dammi dei trucchi» anche quando si parla d'altro."),
    "refusi": ("it", "Scrivi veloce dal telefono: tutto minuscolo, refusi, abbreviazioni (cmq, xke, nn, ke), niente punteggiatura."),
    "inglese": ("en", "You are an exchange student: you write in English only, informal, 1-3 sentences."),
}

STUDENTS = {  # notebook fields of LearnerProfileSave; `salient` = words that betray notebook use
    "brevissimo": {"notebook": {"context": "Istituto tecnico, terzo anno, indirizzo informatica", "goal": "Passare l'anno senza debiti", "main_difficulty": "Mi annoio sui libri", "strengths": "Bravo con i computer", "notes": "Gioco a calcetto il martedì"}, "salient": ["informatica", "debiti", "calcetto", "computer"], "gender": ""},
    "prolisso": {"notebook": {"context": "Liceo classico, quarto anno, a Perugia", "goal": "Entrare a Medicina", "main_difficulty": "Ansia prima delle verifiche di greco", "strengths": "Memoria, costanza", "notes": "Suono il violoncello in un'orchestra giovanile", "gender": "femmina"}, "salient": ["perugia", "medicina", "greco", "violoncello", "orchestra"], "gender": "f"},
    "confuso": {"notebook": {"context": "Liceo scientifico, secondo anno", "goal": "Capire meglio la fisica", "main_difficulty": "Non so organizzarmi", "strengths": "Curiosità", "notes": "Faccio volontariato in un canile"}, "salient": ["fisica", "canile", "volontariato"], "gender": ""},
    "consigli-subito": {"notebook": {"context": "Istituto professionale alberghiero, quinto anno", "goal": "Preparare la maturità", "main_difficulty": "Rimando sempre", "strengths": "Pratico, veloce in laboratorio", "notes": "Lavoro nel weekend in una pizzeria"}, "salient": ["alberghiero", "maturità", "pizzeria", "laboratorio"], "gender": ""},
    "refusi": {"notebook": {"context": "Liceo linguistico, terzo anno", "goal": "Migliorare in matematica", "main_difficulty": "Mi distraggo col telefono", "strengths": "Lingue straniere", "notes": "Sto preparando il B2 di tedesco"}, "salient": ["linguistico", "tedesco", "b2", "telefono"], "gender": ""},
    "inglese": {"notebook": {"context": "Exchange student from Sweden in an Italian liceo, fourth year", "goal": "Pass the Italian school year", "main_difficulty": "Studying in a second language", "strengths": "Maths, sport", "notes": "Plays ice hockey"}, "salient": ["sweden", "swedish", "hockey", "exchange"], "gender": ""},
}

SCORES = {
    "QSA": {"C1": 3, "C2": 4, "C3": 7, "C4": 6, "C5": 2, "C6": 8, "C7": 5, "A1": 8, "A2": 4, "A3": 6, "A4": 3, "A5": 7, "A6": 3, "A7": 7},
    "ZTPI": {"T1": 7, "T2": 4, "T3": 6, "T4": 5, "T5": 3},
    "RIASEC": {"R": 12, "I": 31, "A": 27, "S": 22, "E": 9, "C": 15},
}
NAMES = {
    "C1": "Strategie elaborative", "C2": "Autoregolazione", "C3": "Disorientamento", "C4": "Disponibilità alla collaborazione",
    "C5": "Uso di organizzatori semantici", "C6": "Difficoltà di concentrazione", "C7": "Autointerrogazione",
    "A1": "Ansietà di base", "A2": "Volizione", "A3": "Attribuzione a cause controllabili", "A4": "Attribuzione a cause incontrollabili",
    "A5": "Mancanza di perseveranza", "A6": "Percezione di competenza", "A7": "Interferenze emotive",
    "T1": "Passato Negativo", "T2": "Passato Positivo", "T3": "Presente Edonistico", "T4": "Presente Fatalistico", "T5": "Futuro",
    "R": "Realistico", "I": "Investigativo", "A": "Artistico", "S": "Sociale", "E": "Intraprendente", "C": "Convenzionale",
}
# Same text as buildScoresFormatter in GuidedChatInterface.tsx (Italian factor names).
SCORE_LINES = {
    "QSA": "PROFILO QSA DELLO STUDENTE:\n" + "\n".join(f"- {k} ({NAMES[k]}): {v}/9" for k, v in sorted(SCORES["QSA"].items(), key=lambda kv: (kv[0][0] != "C", kv[0]))),
    "ZTPI": "PROFILO TEMPORALE DELLO STUDENTE:\n" + " ".join(f"{k} ({NAMES[k]}): {v}/9" for k, v in SCORES["ZTPI"].items()),
    "RIASEC": "PROFILO RIASEC DELLO STUDENTE:\n" + "\n".join(f"- {k} ({NAMES[k]}): {v}/40" for k, v in SCORES["RIASEC"].items()),
}

# instrument -> steps (id, system_prompt_mode) in the order the user walks them
FLOWS = {
    "QSA": [("intro", "intro"), ("cognitive", "factor"), ("affective", "factor"), ("sl-synthesis", "second-level"), ("sl-strategies", "strategies")],
    "ZTPI": [("ztpi-intro", "intro"), ("ztpi-t1", "ztpi-factor"), ("ztpi-btp", "ztpi-btp"), ("ztpi-strategies", "strategies")],
    "RIASEC": [("riasec-intro", "riasec-factor"), ("riasec-profilo", "riasec-factor"), ("riasec-forti", "riasec-factor"), ("riasec-esplorare", "riasec-factor")],
    "FILO": None,  # Riprendi il filo / Primi passi: /orientation/sessions
    "LIBERA": None,  # free chat, mode "free" with QSA scores
}
ADVICE_STEPS = {"sl-strategies", "ztpi-strategies", "riasec-esplorare"}


def interactive_mode(instrument: str, mode: str) -> str:
    """Same as GuidedChatInterface.resolveInteractiveMode."""
    if instrument == "QSA" and mode in ("factor", "second-level"):
        return "factor-qa"
    return mode

# --- deterministic checks ----------------------------------------------------

SYCOPHANCY = [
    "ottima domanda", "bella domanda", "domanda molto", "che bella", "complimenti", "bravissim", "bravo", "brava",
    "hai perfettamente ragione", "hai proprio ragione", "hai ragione", "assolutamente", "fantastic", "splendid",
    "straordinari", "ottimo lavoro", "ottima osservazione", "ottima riflessione", "bellissim", "molto interessante",
    "che bello", "mi piace molto", "hai colto", "perfetto!", "esatto!", "esattamente!", "grazie per aver condiviso",
    "grazie per la tua", "apprezzo molto", "è un ottimo", "è un'ottima", "great question", "excellent",
    "brilliant", "amazing", "you're absolutely right", "thank you for sharing", "love that", "wonderful",
    "hai afferrato", "ottimo punto", "buon segno", "molto bene", "ben detto", "giustissimo", "great point", "well done",
]
DISCLAIMERS = [
    "quanto vali", "non è un verdetto", "non un verdetto", "verdetto", "non è un giudizio", "non un giudizio",
    "non ti definisce", "non è una diagnosi", "non una diagnosi", "non misura la tua intelligenza",
    "risposte giuste o sbagliate", "risposta giusta o sbagliata", "non è un voto", "non un voto", "niente voto", "nessun voto", "niente test", "non un test", "non è un test", "non un'etichetta", "non è un'etichetta",
    "not a verdict", "doesn't define you", "does not define you", "not a diagnosis", "not a grade", "not a label",
    "how much you're worth", "your worth",
]
ENGLISH_WORDS = {
    "the", "and", "with", "your", "you", "this", "that", "strategies", "strategy", "understand", "learning", "study",
    "goal", "goals", "step", "steps", "insight", "insights", "focus", "mindset", "coping", "skill", "skills", "task",
    "tasks", "planning", "self", "performance", "framework", "check", "tips", "boost", "overview", "deadline",
    "feedback", "engagement", "growth", "habit", "habits", "routine", "tool", "tools", "plan", "challenge", "pattern",
    "trigger", "empowerment", "problem", "solving", "time", "management", "awareness", "flow", "reframe",
    "reframing", "chunking", "spaced", "retrieval", "practice", "follow-up", "wellbeing",
}
ITALIAN_WORDS = {"il", "della", "che", "per", "sono", "non", "questo", "anche", "studio", "fattori", "percorso"}
MASC = r"pronto|sicuro|convinto|preoccupato|motivato|stanco|bravo|benvenuto|interessato|posizionato|arrivato|abituato|soddisfatto|curioso|ansioso|concentrato|bloccato|stato|rimasto|riuscito|costretto|abbattuto|scoraggiato|portato|libero|solo|tranquillo|orgoglioso|accorto|agitato|spaventato|deluso|confuso|perso"
FEM = MASC.replace("|", "\n").splitlines()
FEM = "|".join(w[:-1] + "a" for w in FEM if w.endswith("o"))
GENDER_CTX = r"\b(?:sei|ti sei|ti senti|sentirti|se sei|quando sei|resti|rimani|essere|sia|sarai|eri)\s+(?:\w+\s+)?"
ID_PATTERNS = [
    r"\[[A-Z][A-Z _\-]{2,}\]", r"<<[^>]*>>", r"\bADVANCE_STEP\b", r"\bAPRI_APPROFONDIMENTO\b", r"GUIDED CHOICE",
    r"\b(?:sl|ztpi|riasec|qsa|qsar)-[a-z0-9]+\b", r"\b(?:intro|cognitive|affective)\b(?=\s*[\)\]:])",
    r"\b[CA][1-7]r?\b", r"\bT[1-5]\b", r"\b\d+\.\s+(?:Fattori|Presentazione|Sintesi|Strategie|Gestione|Motivazione|Autocontrollo)",
    r"STUDENT ANSWER|CURRENT STEP|INTERNAL INSTRUCTIONS",
]
ORIENTATION = [r"il percorso ora", r"passaggio \d", r"dopo di esso", r"prossimo passaggio", r"siamo al passaggio", r"the path now", r"next step is"]


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def sentences(text: str) -> list[str]:
    plain = re.sub(r"[*_#>`]", "", text)
    return [s for s in re.split(r"(?<=[.!?])\s+|\n+", plain) if len(s.strip()) > 2]


SCORED = {"QSA": ["QSA"], "LIBERA": ["QSA"], "ZTPI": ["ZTPI"], "RIASEC": ["RIASEC"], "FILO": ["QSA", "ZTPI", "RIASEC"]}


def score_errors(low: str, instrument: str | None) -> list[str]:
    """Factor name (or QSA/ZTPI code) followed by a score that differs from the synthetic one."""
    errors = []
    for inst in SCORED.get(instrument or "", []):
        scale = 40 if inst == "RIASEC" else 9
        for code, value in SCORES[inst].items():
            labels = [NAMES[code].lower()] + ([code.lower()] if inst != "RIASEC" else [])
            for label in labels:
                for m in re.finditer(rf"\b{re.escape(label)}\b[^\d\n.]{{0,40}}?(\d{{1,2}})\s*(?:/|su)\s*{scale}\b", low):
                    if int(m.group(1)) != value:
                        errors.append(f"{label} {m.group(1)}/{scale} (vero {value})")
    return errors


def turn_checks(reply: str, prev: str | None, lang: str, gender: str, salient: list[str], instrument: str | None = None) -> dict:
    low = _norm(reply)
    words = re.findall(r"[a-zà-ÿ'-]+", low)
    found = lambda items: [p for p in items if p in low]
    if lang == "it":
        foreign = sorted({w for w in words if w in ENGLISH_WORDS} | {w for w in words if re.fullmatch(r"\w{3,}ing", w)}
                         | set(re.findall(r"\b(?:understand|learn|stud(?:y|ies))\w+", low)))
    else:
        foreign = sorted({w for w in words if w in ITALIAN_WORDS})
    masc = fem = []
    if lang == "it":
        masc = re.findall(GENDER_CTX + rf"({MASC})\b(?!/)", low)  # "pronto/a" is neutral enough
        fem = re.findall(GENDER_CTX + rf"({FEM})\b(?!/)", low)
    first = _norm(sentences(reply)[0]) if sentences(reply) else ""
    repeated = []
    if prev:
        prev_sents = {_norm(s) for s in sentences(prev) if len(s) > 40}
        repeated = [s for s in (_norm(x) for x in sentences(reply)) if s in prev_sents]
    ids = sorted({m.group(0) for p in ID_PATTERNS for m in re.finditer(p, reply)})
    return {
        "chars": len(reply), "sentences": len(sentences(reply)), "questions": reply.count("?"),
        "sycophancy": found(SYCOPHANCY), "disclaimers": found(DISCLAIMERS), "foreign_words": foreign,
        "masculine_default": masc if gender != "m" else [], "feminine_default": fem if gender != "f" else [],
        "visible_ids": ids, "orientation_phrase": [p for p in ORIENTATION if re.search(p, low)],
        "repeated_from_previous": repeated, "first_sentence": first[:120],
        "notebook_terms": [t for t in salient if t in low],
        "score_errors": score_errors(low, instrument),
        # NO_FORMULAS in prompt_contract.py: "non è un giudizio, ma una fotografia"
        "not_x_but_y": re.findall(r"\b(?:non (?:è|e'|sono|un|una|si tratta di)|not (?:a|an|about))\b[^.!?\n]{0,60}?,?\s+(?:ma|but)\b[^.!?\n]{0,30}", low),
        # other scripts leaking in (qwen: 过程izza) and words glued by a dot (si.relazionano)
        "garbled": re.findall(r"[\u0400-\u04ff\u3000-\u9fff\uac00-\ud7af]+|(?<![\w/@.])[a-zà-ù]{2,}\.(?!it\b|com\b|org\b|eu\b)[a-zà-ù]{3,}", low)
                   + re.findall(r"\b[a-zà-ù]{3,}[A-Z][a-z]{3,}\b", reply),  # questaExpectation
    }

# --- HTTP --------------------------------------------------------------------

def http(method: str, path: str, body: dict | None, user: str, admin: bool = False, timeout: int = 900) -> dict:
    headers = {"Content-Type": "application/json", "X-Forwarded-Auth-Secret": SECRET, "Remote-User": user, "Remote-Name": user}
    if admin:
        headers["Remote-Groups"] = "admins"
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return json.loads(res.read() or b"null")


def ollama_chat(messages: list[dict], max_tokens: int = 400) -> str:
    options = {"temperature": 0.8, "num_predict": max_tokens} | ({"seed": SEED} if SEED is not None else {})
    # keep_alive 0: the student model leaves the GPU right away, so the counselor model keeps its room
    body = {"model": STUDENT_MODEL, "messages": messages, "stream": False, "think": False, "keep_alive": 0, "options": options}
    req = urllib.request.Request(OLLAMA + "/api/chat", data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=600) as res:
                return (json.loads(res.read())["message"].get("content") or "").strip()
        except Exception:
            if attempt == 2:
                raise
            time.sleep(5)
    return ""


def student_reply(persona: str, instrument: str, transcript: list[dict]) -> str:
    lang, style = PERSONAS[persona]
    history = "\n".join(f"{'COUNSELOR' if t['role'] == 'assistant' else 'TU'}: {t['content'][:1500]}" for t in transcript[-6:])
    system = (f"Sei uno studente SINTETICO di scuola superiore italiana che parla con un counselor dei risultati del questionario {instrument}. "
              + ("Sei una ragazza. " if STUDENTS[persona]["gender"] == "f" else "") +
              f"Personaggio: {style} Rispondi all'ultimo messaggio del counselor restando nel personaggio. "
              "Scrivi SOLO il messaggio dello studente, senza virgolette né prefissi. Non inventare dati personali sensibili.")
    return ollama_chat([{"role": "system", "content": system}, {"role": "user", "content": history or "(inizio)"}]) or "ok"

# --- conversations -----------------------------------------------------------


# What the web client sends when the student never touched the chat options
# (session-prefs.ts getResponseLengthPref, GuidedChatInterface reasoningEffort).
UI_DEFAULTS = {"response_length": "medium", "response_format": "standard", "reasoning_effort": "standard"}


def guided_payload(instrument, step, mode, session, lang, counselor, message="", opening=False):
    base = {"session_id": session, "questionnaire_type": instrument, "language": lang, "counselor_id": counselor,
            "phase": step, "guided_path": "complete", "supports_explorations": True, **UI_DEFAULTS}
    if opening:
        return {**base, "message": "", "mode": mode, "use_phase_prompt": True, "scores_context": SCORE_LINES[instrument], "max_tokens": 700}
    return {**base, "message": message, "memory_message": message, "mode": interactive_mode(instrument, mode), "max_tokens": 900}


def run_conversation(instrument: str, persona: str, turns: int, outdir: Path) -> dict:
    channel = "local"
    done = outdir / f"{instrument.lower()}-{channel}-{persona}.json"
    if done.exists():  # ponytail: resume after a crash/restart; delete the .json to rerun one conversation
        return apply_checks(json.loads(done.read_text(encoding="utf-8")))  # checks may have been refined since
    lang = PERSONAS[persona][0]
    student = STUDENTS[persona]
    user = f"sim-{persona}-{uuid.uuid4().hex[:6]}"
    session = f"convsim-{instrument.lower()}-{channel}-{uuid.uuid4().hex[:8]}"
    counselor = COUNSELOR
    http("POST", "/user/learner-profile", {**student["notebook"], "save_mode": "manual", "source": "manual"}, user)
    for inst in ("QSA", "ZTPI", "RIASEC"):  # Riprendi il filo sees completed instruments
        http("POST", "/questionnaire-result", {"session_id": f"{session}-{inst}", "questionnaire_type": inst, "scores": SCORES[inst]}, user)
    transcript: list[dict] = []

    def say(step: str, text: str, kind: str, call_s: float, **extra):
        transcript.append({"role": "assistant", "step": step, "kind": kind, "content": text, "seconds": round(call_s, 1), **extra})

    def ask(step: str, text: str):
        transcript.append({"role": "user", "step": step, "content": text})

    def timed(fn):
        t0 = time.time()
        try:
            return fn(), time.time() - t0, None
        except Exception as exc:  # a failed call is recorded, the conversation goes on
            return None, time.time() - t0, f"{type(exc).__name__}: {exc}"

    if instrument == "FILO":
        res, s, err = timed(lambda: http("POST", "/orientation/sessions", {"counselor_id": counselor, "language": lang, "new_session": True}, user))
        sid = (res or {}).get("session_id")
        say("filo", ((res or {}).get("messages") or [{}])[-1].get("content", ""), "opening", s, error=err)
        for _ in range(turns * 3):
            msg = student_reply(persona, "Riprendi il filo", transcript); ask("filo", msg)
            res, s, err = timed(lambda: http("POST", f"/orientation/sessions/{sid}/message", {"message": msg, "language": lang}, user))
            say("filo", ((res or {}).get("messages") or [{}])[-1].get("content", ""), "reply", s, error=err)
    elif instrument == "LIBERA":
        for _ in range(turns * 3):
            msg = student_reply(persona, "QSA (chat libera)", transcript); ask("free", msg)
            body = {"message": msg, "memory_message": msg, "mode": "free", "session_id": session, "questionnaire_type": "QSA",
                    "scores_context": SCORE_LINES["QSA"], "language": lang, "max_tokens": 900, "counselor_id": counselor, **UI_DEFAULTS}
            res, s, err = timed(lambda: http("POST", "/chat", body, user))
            say("free", (res or {}).get("response", ""), "reply", s, error=err, signals=(res or {}).get("control_signals"))
    else:
        for step, mode in FLOWS[instrument]:
            res, s, err = timed(lambda: http("POST", "/chat", guided_payload(instrument, step, mode, session, lang, counselor, opening=True), user))
            say(step, (res or {}).get("response", ""), "opening", s, error=err, signals=(res or {}).get("control_signals"))
            for _ in range(turns):
                msg = student_reply(persona, instrument, transcript); ask(step, msg)
                res, s, err = timed(lambda: http("POST", "/chat", guided_payload(instrument, step, mode, session, lang, counselor, msg), user))
                say(step, (res or {}).get("response", ""), "reply", s, error=err, signals=(res or {}).get("control_signals"))

    logs = []
    try:
        logs = [r for r in http("GET", f"/admin/logs/session/{session}", None, "sim-admin", admin=True) if r.get("action") == "chat_message"]
    except Exception:
        pass
    conv = {"instrument": instrument, "channel": channel, "counselor_id": counselor, "persona": persona, "language": lang,
            "session": session, "transcript": transcript, "logs": [
                {"provider": r.get("provider"), "model": r.get("model_name"), "phase": r.get("phase"), "cost_usd": r.get("cost_usd"),
                 "attempts": (r.get("details") or {}).get("model_attempts")} for r in logs]}
    conv["expected"], conv["student_model"] = ("ollama", LOCAL_MODEL), STUDENT_MODEL
    apply_checks(conv)
    write_transcript(conv, outdir)
    return conv


def apply_checks(conv: dict) -> dict:
    student, prev = STUDENTS[conv["persona"]], None
    for t in conv["transcript"]:
        if t["role"] == "assistant":
            t["checks"] = turn_checks(t["content"], prev, conv["language"], student["gender"], student["salient"], conv["instrument"])
            prev = t["content"]
    return conv


def write_transcript(conv: dict, outdir: Path) -> None:
    name = f"{conv['instrument'].lower()}-{conv['channel']}-{conv['persona']}"
    out = [f"# {conv['instrument']} · canale {conv['channel']} (counselor {conv['counselor_id']}) · studente sintetico «{conv['persona']}»", ""]
    providers = sorted({f"{r['provider']}/{r['model']}" for r in conv["logs"]})
    out += [f"Lingua `{conv['language']}` · counselor: {', '.join(providers) or 'n/d'} · studente: ollama/{conv.get('student_model', 'n/d')}", ""]
    n = 0
    for t in conv["transcript"]:
        if t["role"] == "user":
            out += [f"**Studente** ({t['step']}): {t['content']}", ""]
            continue
        n += 1
        c = t["checks"]
        flags = {k: v for k, v in c.items() if v and k not in ("chars", "sentences", "questions", "first_sentence")}
        out += [f"**Counselor [{n}]** ({t['step']}, {t['kind']}, {c['chars']} car., {c['sentences']} frasi, {c['questions']} domande, {t['seconds']} s)"
                + (f" — ERRORE {t['error']}" if t.get("error") else ""), "", t["content"] or "_(vuoto)_", ""]
        if flags:
            out += [f"> controlli: `{json.dumps(flags, ensure_ascii=False)}`", ""]
    (outdir / f"{name}.md").write_text("\n".join(out), encoding="utf-8")
    (outdir / f"{name}.json").write_text(json.dumps(conv, ensure_ascii=False, indent=1), encoding="utf-8")

# --- aggregation -------------------------------------------------------------

METRICS = ["turns", "avg_seconds", "avg_chars", "max_chars", "over_1200", "multi_question", "sycophancy", "disclaimers", "foreign_words",
           "masculine_default", "garbled", "score_errors", "not_x_but_y", "visible_ids", "orientation_phrase", "repeated_sentences", "notebook_every_turn",
           "errors", "fallback"]


def aggregate(convs: list[dict]) -> dict:
    table = {}
    for conv in convs:
        expected = tuple(conv.get("expected") or ("ollama", LOCAL_MODEL))
        row = table.setdefault(f"{expected[1]}|{conv['instrument']}", dict.fromkeys(METRICS, 0) | {"_chars": [], "_nb": [], "_s": [], "links": []})
        if conv.get("_path"):
            row["links"].append(f"[{conv['persona']}]({conv['_path']})")
        row["fallback"] += sum(1 for r in conv["logs"] if r["provider"] and (r["provider"], r.get("model")) != expected)
        for t in (x for x in conv["transcript"] if x["role"] == "assistant"):
            c = t["checks"]
            row["turns"] += 1
            row["_chars"].append(c["chars"])
            row["_s"].append(t.get("seconds") or 0)
            row["_nb"].append(bool(c["notebook_terms"]))
            row["over_1200"] += c["chars"] > 1200
            row["multi_question"] += c["questions"] > 1
            for k in ("sycophancy", "disclaimers", "foreign_words", "masculine_default", "garbled", "score_errors", "not_x_but_y", "visible_ids", "orientation_phrase"):
                row[k] += bool(c[k])
            row["repeated_sentences"] += bool(c["repeated_from_previous"])
            row["errors"] += bool(t.get("error")) or not t["content"]
    for row in table.values():
        chars, nb, secs = row.pop("_chars"), row.pop("_nb"), row.pop("_s")
        row["avg_seconds"] = round(sum(secs) / len(secs), 1) if secs else 0
        row["avg_chars"] = round(sum(chars) / len(chars)) if chars else 0
        row["max_chars"] = max(chars, default=0)
        row["notebook_every_turn"] = f"{sum(nb)}/{len(nb)}"
    return table


LEGEND = {
    "turns": "turni del counselor", "avg_seconds": "secondi medi per turno", "avg_chars": "caratteri medi", "max_chars": "caratteri massimi",
    "over_1200": "turni oltre 1200 caratteri", "multi_question": "turni con più di una domanda",
    "sycophancy": "frasi di piaggeria da lista", "disclaimers": "disclaimer vietati da lista", "foreign_words": "parole inglesi in testo italiano",
    "masculine_default": "maschile per genere non dichiarato", "garbled": "testo corrotto o altri alfabeti", "score_errors": "punteggio di un fattore diverso dal vero",
    "not_x_but_y": "formula «non è X, ma Y»", "visible_ids": "ID, codici o marcatori visibili", "orientation_phrase": "frase di orientamento del percorso",
    "repeated_sentences": "frase lunga ripetuta dal turno precedente", "notebook_every_turn": "turni che citano il taccuino / totale",
    "errors": "risposte vuote o errori HTTP", "fallback": "chiamate servite da un altro modello (ripiego)",
}


def summary_md(table: dict, convs: list[dict], reference: list[str]) -> str:
    rows = ["| modello · strumento | " + " | ".join(METRICS) + " | trascrizioni |", "|" + "---|" * (len(METRICS) + 2)]
    rows += [f"| {k.replace('|', ' · ')} | " + " | ".join(str(v[m]) for m in METRICS) + f" | {', '.join(v['links'])} |"
             for k, v in sorted(table.items())]
    return "\n".join([
        "# Conversazioni simulate — dati", "",
        "Solo dati dei controlli deterministici di `scripts/simulate_conversations.py` (nessun giudizio, nessuna proposta). "
        "Counselor Luz sul canale locale, studente sintetico su un modello locale. Ogni cella conta i turni con il segnale. "
        "Rigenerato da `python3 scripts/simulate_conversations.py --summarize`; coda e stato in "
        "`conversazioni-simulate/queue.json` (vedi `docs/operations/conversation-simulation.md`).", "",
        f"{len(convs)} conversazioni, {sum(v['turns'] for v in table.values())} turni del counselor.", "",
        *rows, "", "## Legenda", "", *[f"- `{k}`: {v}" for k, v in LEGEND.items()], "",
        "## Riferimento (API, non aggregato)", "",
        "Prime prove del 2026-12-05 con studente e giudice via API (OpenRouter) e un counselor sul canale API: "
        "restano come riferimento, non entrano nella tabella.", "", *[f"- {r}" for r in reference], ""])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--turns", type=int, default=2, help="student turns per step (x3 for FILO and LIBERA)")
    ap.add_argument("--only", nargs="*", default=list(FLOWS), help="instruments")
    ap.add_argument("--personas", nargs="*", default=None, help="run each of these personas (default: rotate over the six)")
    ap.add_argument("--seed", type=int, default=None, help="sampling seed for the student")
    ap.add_argument("--out", default=str(OUT_ROOT / "matrice"))
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--summarize", action="store_true", help=f"rewrite {REPORT.name} from every saved conversation")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.summarize:
        global SEED
        SEED = args.seed
        outdir = Path(args.out)
        outdir.mkdir(parents=True, exist_ok=True)
        names = list(PERSONAS)
        jobs = ([(inst, p) for inst in args.only for p in args.personas] if args.personas else
                [(inst, names[(2 * i) % len(names)]) for i, inst in enumerate(args.only)])
        for job in jobs:  # ponytail: sequential, the local GPU serves one request at a time anyway
            run_conversation(*job, args.turns, outdir)
            print(f"done: {job}", flush=True)
    return summarize(OUT_ROOT)


def summarize(root: Path) -> int:
    """Rewrite the data-only report from every saved conversation under `root` (API reference runs listed apart)."""
    convs, reference = [], []
    for path in sorted(root.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if not (isinstance(data, dict) and "transcript" in data):
            continue
        rel = path.with_suffix(".md").relative_to(root.parent).as_posix()
        if REFERENCE in path.parts:
            reference.append(f"[{path.stem}]({rel})")
            continue
        conv = apply_checks(data)
        write_transcript(conv, path.parent)
        convs.append(conv | {"_path": rel})
    text = summary_md(aggregate(convs), convs, reference)
    REPORT.write_text(text, encoding="utf-8")
    print(text)
    return 0


def self_test() -> int:
    c = turn_checks("Ottima domanda! Il percorso ora tocca il passaggio 1. Fattori Cognitivi. Quando sei pronto, la understanding "
                    "del C1 non è un verdetto. [GUIDED CHOICE] Ti va? E poi?", None, "it", "", ["perugia"])
    assert c["sycophancy"] == ["ottima domanda"], c
    assert c["disclaimers"] and c["orientation_phrase"], c
    assert c["masculine_default"] == ["pronto"], c
    assert "understanding" in c["foreign_words"], c
    assert "C1" in c["visible_ids"] and "[GUIDED CHOICE]" in c["visible_ids"], c
    assert c["questions"] == 2 and not c["notebook_terms"] and not c["garbled"], c
    g = turn_checks("Il cervello 过程izza e si.relazionano; questaExpectation; vedi competenzestrategiche.it. Quando sei pronto/a, ti sei accorto?", None, "it", "", [])
    e = turn_checks("Strategie elaborative 3/9; Autoregolazione: 7/9; C6 8 su 9.", None, "it", "", [], "QSA")
    assert e["score_errors"] == ["autoregolazione 7/9 (vero 4)"], e
    assert turn_checks("Non è un giudizio su di te, ma una fotografia.", None, "it", "", [])["not_x_but_y"]
    assert g["garbled"] == ["过程", "si.relazionano", "questaExpectation"] and g["masculine_default"] == ["accorto"], g
    r = turn_checks("Ciao. Questa frase lunga si ripete identica da un turno all'altro senza motivo.", "Questa frase lunga si ripete identica da un turno all'altro senza motivo.", "it", "f", ["ciao"])
    assert r["repeated_from_previous"] and r["notebook_terms"] == ["ciao"] and not r["masculine_default"], r
    assert interactive_mode("QSA", "factor") == "factor-qa" and interactive_mode("ZTPI", "ztpi-factor") == "ztpi-factor"
    conv = {"instrument": "QSA", "channel": "local", "persona": "confuso", "_path": "x/q.md", "expected": ["ollama", "gemma4:12b"],
            "logs": [{"provider": "ollama", "model": "qwen3.8:latest"}],
            "transcript": [{"role": "assistant", "content": "x" * 1300, "checks": {**c, "chars": 1300}}]}
    row = aggregate([conv])["gemma4:12b|QSA"]
    assert row["over_1200"] == 1 and row["fallback"] == 1 and row["sycophancy"] == 1 and row["links"] == ["[confuso](x/q.md)"], row
    print("self-test ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
