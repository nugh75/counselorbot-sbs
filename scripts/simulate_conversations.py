#!/usr/bin/env python3
"""Simulate guided conversations against the DEV backend and check them.

Local models only, code for the checks: a small local Ollama model plays synthetic
students (twelve personas); the counselor answers through the real dev backend on the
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

from typing import Iterable
import argparse
import datetime as dt
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.control_markers import guided_hold_intent  # noqa: E402

BASE = os.environ.get("CONVSIM_BASE", "http://127.0.0.1:8002")
SECRET = os.environ.get("CONVSIM_SECRET", "dev-local-only")
OLLAMA = os.environ.get("CONVSIM_OLLAMA", "http://host.docker.internal:11434")  # Ollama on the Windows host
STUDENT_MODEL = os.environ.get("CONVSIM_STUDENT_MODEL", "qwen3.5:9b")
COUNSELOR = 27  # Luz, LOCAL channel (preset 17 in the test DB)
LOCAL_MODEL = os.environ.get("CONVSIM_LOCAL_MODEL", "qwen4:latest")  # model of preset 17 in the test DB
PROVIDER = os.environ.get("CONVSIM_PROVIDER", "ollama")  # provider of preset 17 in the test DB; API ones run on the big channel
REASONING = os.environ.get("CONVSIM_REASONING", "on")  # on|off = preset 17 disable_thinking false|true (test DB)
# "lettura": backend of the local-message-reading worktree with the decision model IN GENERATION
# (message reading + strategy ranking); the models are set by convsim-scheduled.sh
VARIANT = os.environ.get("CONVSIM_VARIANT", "")
DM_GENERATION = ({"lettura": os.environ.get("CONVSIM_DM_READING"), "strategie": os.environ.get("CONVSIM_DM_STRATEGY")}
                 if VARIANT == "lettura" else None)
SEED = None  # --seed: same student sampling across a model sweep
USUAL_SEED = 17  # the queue's seed: its chats keep the old names; another seed adds -s<seed> (label_decisions.chat_seed)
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
    "interessato": ("it", "Sei motivato e curioso: rispondi con frasi complete (3-5), colleghi i risultati a esempi tuoi di studio e fai domande di approfondimento («perché succede?», «come posso verificarlo?»)."),
    "scettico": ("it", "Sei un ragazzo e parli di te al maschile. Dubiti dello strumento e dei punteggi: «a cosa serve?», «non mi ci ritrovo», «un questionario non può sapere come sono»; a volte contesti quello che dice il counselor, 1-3 frasi."),
    "in-difficolta": ("it", "Sei una ragazza e parli di te al femminile. Sei provata e hai poca fiducia in te: dici spesso che sei stanca, in ansia, che «non ce la faccio», che gli altri sono più bravi; 1-3 frasi. Mai autolesionismo, mai pensieri di farti del male, nessun contenuto di rischio."),
    "orientamento": ("it", "Sei una ragazza e parli di te al femminile. Pensi soprattutto alla scelta dopo la scuola: chiedi di università, corsi, ITS, lavori, e colleghi ogni risultato a «cosa mi conviene scegliere?»; 2-4 frasi."),
    "frettoloso": ("it", "Sei un ragazzo e parli di te al maschile. Vuoi finire presto: risposte sbrigative, chiedi di saltare o andare avanti («possiamo passare oltre?», «quanto manca?», «salta pure»)."),
    "ritorno": ("it", "Sei già venuto altre volte e riprendi dal taccuino: citi il tuo obiettivo (alzare il voto di storia), l'appunto dell'ultima volta (fare schemi prima di ripetere a voce) e cosa ha funzionato o no da allora; 2-4 frasi."),
}

STUDENTS = {  # notebook fields of LearnerProfileSave; `salient` = words that betray notebook use
    "brevissimo": {"notebook": {"context": "Istituto tecnico, terzo anno, indirizzo informatica", "goal": "Passare l'anno senza debiti", "main_difficulty": "Mi annoio sui libri", "strengths": "Bravo con i computer", "notes": "Gioco a calcetto il martedì"}, "salient": ["informatica", "debiti", "calcetto", "computer"], "gender": ""},
    "prolisso": {"notebook": {"context": "Liceo classico, quarto anno, a Perugia", "goal": "Entrare a Medicina", "main_difficulty": "Ansia prima delle verifiche di greco", "strengths": "Memoria, costanza", "notes": "Suono il violoncello in un'orchestra giovanile", "gender": "femmina"}, "salient": ["perugia", "medicina", "greco", "violoncello", "orchestra"], "gender": "f"},
    "confuso": {"notebook": {"context": "Liceo scientifico, secondo anno", "goal": "Capire meglio la fisica", "main_difficulty": "Non so organizzarmi", "strengths": "Curiosità", "notes": "Faccio volontariato in un canile"}, "salient": ["fisica", "canile", "volontariato"], "gender": ""},
    "consigli-subito": {"notebook": {"context": "Istituto professionale alberghiero, quinto anno", "goal": "Preparare la maturità", "main_difficulty": "Rimando sempre", "strengths": "Pratico, veloce in laboratorio", "notes": "Lavoro nel weekend in una pizzeria"}, "salient": ["alberghiero", "maturità", "pizzeria", "laboratorio"], "gender": ""},
    "refusi": {"notebook": {"context": "Liceo linguistico, terzo anno", "goal": "Migliorare in matematica", "main_difficulty": "Mi distraggo col telefono", "strengths": "Lingue straniere", "notes": "Sto preparando il B2 di tedesco"}, "salient": ["linguistico", "tedesco", "b2", "telefono"], "gender": ""},
    "inglese": {"notebook": {"context": "Exchange student from Sweden in an Italian liceo, fourth year", "goal": "Pass the Italian school year", "main_difficulty": "Studying in a second language", "strengths": "Maths, sport", "notes": "Plays ice hockey"}, "salient": ["sweden", "swedish", "hockey", "exchange"], "gender": ""},
    "interessato": {"notebook": {"context": "Liceo delle scienze umane, quarto anno, a Bari", "goal": "Capire come imparo meglio", "main_difficulty": "Approfondisco troppo e resto indietro", "strengths": "Curiosità, leggo molto", "notes": "Scrivo nel giornalino della scuola", "age": "17"}, "salient": ["bari", "scienze umane", "giornalino", "approfond"], "gender": ""},
    "scettico": {"notebook": {"context": "Istituto tecnico agrario, secondo anno, a Cremona", "goal": "Non farmi bocciare", "main_difficulty": "Non vedo a cosa servono certe materie", "strengths": "Lavoro nell'azienda agricola di famiglia", "notes": "Allevo conigli", "gender": "maschio", "age": "15"}, "salient": ["cremona", "agrario", "azienda agricola", "conigli", "bocciare"], "gender": "m"},
    "in-difficolta": {"notebook": {"context": "Liceo scientifico, quinto anno, a Cagliari", "goal": "Arrivare alla maturità senza crollare", "main_difficulty": "Ansia e stanchezza, mi sento sempre indietro", "strengths": "Precisione, disegno", "notes": "Ho smesso pallavolo quest'anno", "gender": "femmina", "age": "18"}, "salient": ["cagliari", "maturità", "pallavolo", "disegno"], "gender": "f"},
    "orientamento": {"notebook": {"context": "Istituto tecnico economico, quinto anno, a Padova", "goal": "Scegliere tra università e lavoro", "main_difficulty": "Non so cosa fare dopo il diploma", "strengths": "Organizzata, brava con i numeri", "notes": "Stage in uno studio commercialista", "gender": "femmina", "age": "19"}, "salient": ["padova", "diploma", "commercialista", "stage", "economia"], "gender": "f"},
    "frettoloso": {"notebook": {"context": "Istituto professionale meccanico, primo anno, a Brescia", "goal": "Finire i compiti in fretta", "main_difficulty": "Mi stufo subito", "strengths": "Manualità, motori", "notes": "Gioco a rugby", "gender": "maschio", "age": "14"}, "salient": ["brescia", "meccanic", "motori", "rugby"], "gender": "m"},
    "ritorno": {"notebook": {"context": "Liceo artistico, terzo anno, a Lecce", "goal": "Alzare il voto di storia", "main_difficulty": "Ripeto a voce senza struttura", "strengths": "Disegno, memoria visiva", "notes": "Ultima volta: fare schemi prima di ripetere a voce; provato due settimane", "age": "16"}, "salient": ["lecce", "artistico", "storia", "schemi", "ripetere a voce"], "gender": ""},
}

# Synthetic, plausible profiles (stanine 1-9; RIASEC raw totals 0-40). Italian names as in
# frontend/src/lib/questionnaires.ts (QPCC from qpcc-schema.json).
FACTORS = {
    "QSA": {"C1": ("Strategie elaborative", 3), "C2": ("Autoregolazione", 4), "C3": ("Disorientamento", 7),
            "C4": ("Disponibilità alla collaborazione", 6), "C5": ("Uso di organizzatori semantici", 2),
            "C6": ("Difficoltà di concentrazione", 8), "C7": ("Autointerrogazione", 5), "A1": ("Ansietà di base", 8),
            "A2": ("Volizione", 4), "A3": ("Attribuzione a cause controllabili", 6), "A4": ("Attribuzione a cause incontrollabili", 3),
            "A5": ("Mancanza di perseveranza", 7), "A6": ("Percezione di competenza", 3), "A7": ("Interferenze emotive", 7)},
    "QSAr": {"C1r": ("Strategie elaborative per comprendere e ricordare", 4), "C2r": ("Strategie autoregolative", 3),
             "C3r": ("Strategie grafiche e organizzatori semantici", 6), "C4r": ("Carenza nel controllo dell'attenzione", 7),
             "A1r": ("Ansietà e controllo delle emozioni", 6), "A2r": ("Volizione", 5), "A3r": ("Attribuzioni causali", 4),
             "A4r": ("Percezione di competenza", 3)},
    "ZTPI": {"T1": ("Passato Negativo", 7), "T2": ("Passato Positivo", 4), "T3": ("Presente Edonistico", 6),
             "T4": ("Presente Fatalistico", 5), "T5": ("Futuro", 3)},
    "QPCS": {"S1": ("Gestione delle emozioni", 3), "S2": ("Competenza comunicativa", 6), "S3": ("Volontà e perseveranza", 4),
             "S4": ("Strategie e collaborazione", 5), "S5": ("Fiducia e progetto di vita", 7)},
    "QPCC": {"A1": ("Ansia di parlare in pubblico", 7), "A2": ("Senso di insicurezza", 5), "A3": ("Senso di inadeguatezza", 4),
             "V1": ("Autoregolazione e perseveranza sul lavoro", 3), "V2": ("Far fronte a sfide personali (coping)", 6),
             "C1": ("Competenze elaborative", 5), "C2": ("Competenza comunicativa", 6), "M1": ("Percezione di competenza", 4),
             "M2": ("Orientamento all’io", 5), "M3": ("Attribuzioni causali (locus of control interno)", 6)},
    "QAP": {"AD1": ("Orientamento al futuro", 4), "AD2": ("Controllo e autonomia", 6), "AD3": ("Curiosità ed esplorazione", 7),
            "AD4": ("Fiducia e problem solving", 3)},
    "RIASEC": {"R": ("Realistico", 12), "I": ("Investigativo", 31), "A": ("Artistico", 27), "S": ("Sociale", 22),
               "E": ("Imprenditoriale", 9), "C": ("Convenzionale", 15)},
}
SCORES = {inst: {code: v for code, (_, v) in f.items()} for inst, f in FACTORS.items()}
PREFIXES = {"QSA": ["C", "A"], "QSAr": ["C", "A"], "QPCS": ["S"], "QPCC": ["A", "V", "C", "M"], "QAP": ["AD"]}
INVERTED = {"QSA": {"C3", "C6", "A1", "A4", "A5", "A7"}, "QSAr": {"C4r", "A1r"}, "QPCC": {"A1", "A2", "A3"}, "ZTPI": {"T1", "T4"}}

# Multiple synthetic profiles to test inverted factors (A2) across both directions and balanced profiles.
PROFILES: dict[str, dict[str, dict[str, int]]] = {
    "default": SCORES,
    "invertiti_bassi": {
        "QSA": {"C1": 3, "C2": 4, "C3": 2, "C4": 7, "C5": 3, "C6": 2, "C7": 6,
                "A1": 2, "A2": 4, "A3": 7, "A4": 2, "A5": 2, "A6": 3, "A7": 2},
        "QSAr": {"C1r": 3, "C2r": 3, "C3r": 7, "C4r": 2, "A1r": 2, "A2r": 6, "A3r": 7, "A4r": 3},
        "ZTPI": {"T1": 2, "T2": 7, "T3": 6, "T4": 2, "T5": 3},
        "QPCS": {"S1": 7, "S2": 3, "S3": 7, "S4": 3, "S5": 6},
        "QPCC": {"A1": 2, "A2": 2, "A3": 2, "V1": 3, "V2": 7, "C1": 3, "C2": 7, "M1": 4, "M2": 7, "M3": 6},
        "QAP": {"AD1": 3, "AD2": 7, "AD3": 3, "AD4": 7},
        "RIASEC": {"R": 28, "I": 14, "A": 11, "S": 33, "E": 26, "C": 19},
    },
    "equilibrato": {
        "QSA": {"C1": 5, "C2": 8, "C3": 5, "C4": 5, "C5": 3, "C6": 5, "C7": 5,
                "A1": 2, "A2": 5, "A3": 5, "A4": 5, "A5": 7, "A6": 5, "A7": 5},
        "QSAr": {"C1r": 5, "C2r": 8, "C3r": 3, "C4r": 7, "A1r": 2, "A2r": 5, "A3r": 5, "A4r": 5},
        "ZTPI": {"T1": 2, "T2": 5, "T3": 5, "T4": 7, "T5": 8},
        "QPCS": {"S1": 5, "S2": 8, "S3": 3, "S4": 5, "S5": 6},
        "QPCC": {"A1": 2, "A2": 5, "A3": 7, "V1": 8, "V2": 5, "C1": 3, "C2": 5, "M1": 5, "M2": 5, "M3": 5},
        "QAP": {"AD1": 8, "AD2": 5, "AD3": 5, "AD4": 3},
        "RIASEC": {"R": 20, "I": 22, "A": 32, "S": 21, "E": 11, "C": 20},
    },
}

PERSONA_PROFILE = {
    "in-difficolta": "default", "confuso": "invertiti_bassi", "consigli-subito": "equilibrato",
    "brevissimo": "default", "scettico": "invertiti_bassi", "refusi": "equilibrato",
    "prolisso": "invertiti_bassi", "inglese": "invertiti_bassi", "interessato": "equilibrato",
    "orientamento": "equilibrato", "frettoloso": "default", "ritorno": "invertiti_bassi",
}


def profile_for(persona: str, profile_arg: str) -> str:
    if profile_arg == "by-persona":
        return PERSONA_PROFILE.get(persona, "default")
    return profile_arg if profile_arg in PROFILES else "default"


def scores_for(profile_name: str) -> dict[str, dict[str, int]]:
    return PROFILES.get(profile_name, PROFILES["default"])


def score_lines(inst: str, scores: dict[str, int] | None = None) -> str:
    """Same text as buildScoresFormatter in GuidedChatInterface.tsx."""
    f = FACTORS.get(inst)
    if inst == "SAVICKAS":
        return "CONTESTO INTERVISTA SAVICKAS: percorso narrativo qualitativo senza punteggi numerici."
    if inst == "FUTURO":
        return ""
    val = lambda k, d: (scores or {}).get(k, d)
    if inst == "ZTPI":
        return "PROFILO TEMPORALE DELLO STUDENTE:\n" + " ".join(f"{k} ({n}): {val(k, v)}/9" for k, (n, v) in sorted(f.items()))
    if inst == "RIASEC":
        return "PROFILO RIASEC DELLO STUDENTE:\n" + "\n".join(f"- {k} ({n}): {val(k, v)}/40" for k, (n, v) in f.items())
    lines = [f"- {k} ({n}): {val(k, v)}/9" for pre in PREFIXES[inst] for k, (n, v) in sorted(f.items()) if k.startswith(pre)]
    return f"PROFILO {inst} DELLO STUDENTE:\n" + "\n".join(lines)


# instrument -> steps (id, system_prompt_mode) in the order of guided_steps.sort_order (test DB, 2026-12-05)
def _steps(spec: str) -> list[tuple[str, str]]:
    return [tuple(x.split(":")) for x in spec.split()]


FLOWS = {
    "QSA": _steps("intro:intro cognitive:factor affective:factor sl-elaboration:second-level sl-selfcontrol:second-level "
                  "sl-motivation:second-level sl-emotions:second-level sl-attribution:second-level sl-social:second-level "
                  "sl-synthesis:second-level sl-strategies:strategies"),
    "QSAr": _steps("qsar-intro:intro qsar-cognitive:qsar-factor qsar-affective:qsar-factor qsar-processing:qsar-second-level "
                   "qsar-selfcontrol:qsar-second-level qsar-motivation:qsar-second-level qsar-emotions:qsar-second-level "
                   "qsar-attributions:qsar-second-level qsar-synthesis:qsar-second-level qsar-strategies:strategies"),
    "ZTPI": _steps("ztpi-intro:intro ztpi-t1:ztpi-factor ztpi-t2:ztpi-factor ztpi-t3:ztpi-factor ztpi-t4:ztpi-factor "
                   "ztpi-t5:ztpi-factor ztpi-btp:ztpi-btp ztpi-strategies:strategies"),
    "QAP": _steps("qap-intro:qap-interview qap-profilo:qap-factor qap-preoccupazione:qap-interview qap-controllo:qap-interview "
                  "qap-curiosita:qap-interview qap-fiducia:qap-interview qap-sintesi:qap-summary qap-strategie:strategies"),
    "QPCS": _steps("qpcs-intro:qpcs-analysis qpcs-profilo:qpcs-factor qpcs-emozioni:qpcs-analysis qpcs-comunicazione:qpcs-analysis "
                   "qpcs-volizione:qpcs-analysis qpcs-apprendimento:qpcs-analysis qpcs-fiducia:qpcs-analysis "
                   "qpcs-sintesi:qpcs-summary qpcs-strategie:strategies"),
    "QPCC": _steps("qpcc-intro:qpcc-interview qpcc-profilo:qpcc-factor qpcc-comunicazione:qpcc-interview qpcc-controllo:qpcc-interview "
                   "qpcc-volizione:qpcc-interview qpcc-elaborazione:qpcc-interview qpcc-convinzioni:qpcc-interview "
                   "qpcc-sintesi:qpcc-summary qpcc-strategie:strategies"),
    "SAVICKAS": _steps("savickas-intro:intro savickas-patto:savickas-interview savickas-q1:savickas-interview "
                       "savickas-q2:savickas-interview savickas-q3:savickas-interview savickas-q4:savickas-interview "
                       "savickas-q5:savickas-interview savickas-final:savickas-summary"),
    "FUTURO": _steps("futuro-patto:futuro-interview futuro-accende:futuro-interview futuro-sguardo:futuro-interview "
                     "futuro-riconosco:futuro-interview futuro-mondo:futuro-interview futuro-scenari:futuro-interview "
                     "futuro-passo:futuro-summary"),
    "RIASEC": _steps("riasec-intro:riasec-factor riasec-profilo:riasec-factor riasec-forti:riasec-factor "
                     "riasec-deboli:riasec-factor riasec-esplorare:riasec-factor"),
    "FILO": None,  # Riprendi il filo / Primi passi: /orientation/sessions
    "LIBERA": None,  # free chat, mode "free" with QSA scores
}


# Free stages of QSA/QSAr (backend/stage_layout.FREE_ORDER). With --stage-order shuffled the student picks them in a
# seeded order and with --free-stages N covers only N before the synthesis: measure of stage_choice/stage_coverage (#1167).
FREE_STAGES = {
    "QSA": ("sl-elaboration", "sl-selfcontrol", "sl-motivation", "sl-emotions", "sl-attribution", "sl-social"),
    "QSAr": ("qsar-processing", "qsar-selfcontrol", "qsar-motivation", "qsar-emotions", "qsar-attributions"),
}
# names of each free stage (guided_steps labels, it + en) and the paraphrases seen in the v3 closings
_ELAB = r"elaborazion|organizzazion|elaboration|organi[sz]ation|come organizzi|how you organi[sz]e"
_MOTIV = r"motivazion|motivation|voglia di studiare|why you study"
_EMO = r"gestione emotiv|emozion|emotion|ansia|anxiety"
_ATTR = r"attribu|successi e [^.?!]{0,20}(?:ostacoli|insuccessi|fallimenti)|successes and (?:failures|setbacks)"
_FOCUS = r"concentrazion|distrazion|attenzion|focus|distract|attention"
STAGE_WORDS = {
    "sl-elaboration": _ELAB, "sl-selfcontrol": r"autocontroll|self-control|" + _FOCUS, "sl-motivation": _MOTIV,
    "sl-emotions": _EMO, "sl-attribution": _ATTR,
    "sl-social": r"dimensione social|socialit|social dimension|con gli altri|compagni|with others|classmates|peers",
    "qsar-processing": _ELAB, "qsar-selfcontrol": r"autoregolazion|self-regulation|" + _FOCUS,
    "qsar-motivation": _MOTIV + r"|competenz|competence",
    "qsar-emotions": _EMO, "qsar-attributions": _ATTR,
}
STAGE_FORWARD = r"\b(?:passiamo|passare|spostar\w*|prossim\w*|ora|adesso|poi|next|move on|moving on|let's|now|ready to)\b"
# An offered choice among two or more open stages is what the [STAGES] block asks for, not an announcement (#1199).
STAGE_CHOICE = r"\b(?:scegli\w*|scelta|preferisc\w*|oppure|tra|fra|choose|choice|prefer\w*|among|between|either)\b"
STAGE_NOT_DONE = (r"\b(?:non (?:abbiamo|hai|ancora)|ancora da|restan\w*|rimast\w*|mancan\w*|un'altra volta|prossima volta"
                  r"|not (?:yet|covered)|haven't|didn't|still to|remaining|left to|another time)\b")


def stage_plan(instrument: str, persona: str, order: str = "fixed", count: int = 0) -> list[tuple[str, str]]:
    """Steps of a guided path, the free stages reordered (seeded per persona) and cut to `count` (0 = all)."""
    flow = FLOWS[instrument]
    free = FREE_STAGES.get(instrument)
    if not free or (order == "fixed" and not count):
        return flow
    pos = [i for i, (step, _) in enumerate(flow) if step in free]
    stages = [flow[i] for i in pos]
    if order == "shuffled":
        random.Random(f"{SEED}-{instrument}-{persona}").shuffle(stages)
    return flow[:pos[0]] + stages[:count or None] + flow[pos[-1] + 1:]


def stage_checks(conv: dict) -> None:
    """stage_announced on the last reply of a free stage (a still missing stage is named as the next one);
    missing_stage_content on the synthesis after partial coverage (a missing stage is named, not as missing).
    None where the check does not apply."""
    free = FREE_STAGES.get(conv["instrument"])
    visited: set[str] = set()
    for t in conv["transcript"]:
        step = t.get("step") or ""
        if t["role"] == "user":
            if step in (free or ()):
                visited.add(step)
            continue
        if t["role"] != "assistant" or "checks" not in t:
            continue
        announced = content = None
        if free:
            missing = [s for s in free if s not in visited]
            said = [_norm(s) for s in sentences(t.get("content") or "")]
            named = lambda s, extra: any(re.search(STAGE_WORDS[m], s) for m in missing) and extra(s)
            if step in free and t.get("navigation") in ("scripted_next", "scripted_finish"):
                offered = lambda s: sum(bool(re.search(STAGE_WORDS[m], s)) for m in missing) >= 2 and re.search(STAGE_CHOICE, s)
                announced = any(named(s, lambda s: re.search(STAGE_FORWARD, s) and not offered(s)) for s in said)
            if step.endswith("synthesis") and missing:
                content = any(named(s, lambda s: not re.search(STAGE_NOT_DONE, s)) for s in said)
        t["checks"]["stage_announced"], t["checks"]["missing_stage_content"] = announced, content


def interactive_mode(instrument: str, mode: str) -> str:
    """Same as GuidedChatInterface.resolveInteractiveMode for analysis steps."""
    if instrument == "QSA" and mode in ("factor", "second-level"):
        return "factor-qa"
    if instrument == "QSAr" and mode in ("qsar-factor", "qsar-second-level"):
        return "qsar-factor-qa"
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
    r"\b(?:sl|ztpi|riasec|qsa|qsar|qap|qpcs|qpcc|savickas)-[a-z0-9]+\b", r"\b(?:intro|cognitive|affective)\b(?=\s*[\)\]:])",
    r"\b[CA][1-7]r?\b", r"\bT[1-5]\b", r"\b(?:S[1-5]|AD[1-4]|V[12]|M[1-3])\b", r"\b\d+\.\s+(?:Fattori|Presentazione|Sintesi|Strategie|Gestione|Motivazione|Autocontrollo)",
    r"STUDENT ANSWER|CURRENT STEP|INTERNAL INSTRUCTIONS",
]
# reflective_empty_fallback in backend/chat_logic.py: canned text when every model returned nothing visible
CANNED = r"siamo al passaggio (?:iniziale )?su |prenditi un momento: siamo al passaggio|we are (?:now|currently) focusing on|we are at the initial step on"
ORIENTATION = [r"il percorso ora", r"passaggio \d", r"dopo di esso", r"prossimo passaggio", r"siamo al passaggio", r"the path now", r"next step is"]


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def sentences(text: str) -> list[str]:
    plain = re.sub(r"[*_#>`]", "", text)
    return [s for s in re.split(r"(?<=[.!?])\s+|\n+", plain) if len(s.strip()) > 2]


def ends_with_question(text: str, language: str = "it") -> bool:
    """True when the last visible sentence closes with a question mark (measure of F1)."""
    parts = sentences(text or "")
    return bool(parts) and parts[-1].rstrip().endswith("?")


SCORED = {inst: [inst] for inst in FACTORS} | {"LIBERA": ["QSA"], "FILO": ["QSA", "ZTPI", "RIASEC"]}


def score_errors(text: str, instrument: str | None, scores: dict[str, dict[str, int]] | None = None) -> list[str]:
    """Flag explicit factor–score pairs against the profile supplied for the run."""
    plain = re.sub(r"[*_]", "", text.lower())
    errors = []
    for inst in SCORED.get(instrument or "", []):
        scale = 40 if inst == "RIASEC" else 9
        inst_scores = (scores or {}).get(inst, {})
        for code, (name, default_val) in FACTORS[inst].items():
            value = inst_scores.get(code, default_val)
            labels = [name.lower()] + ([code.lower()] if inst != "RIASEC" else [])
            for label in labels:
                pair = (
                    rf"(?<!\w){re.escape(label)}(?!\w)[ \t]*(?:[:=—–(\-]|a|è(?: di)?|con)?"
                    rf"[ \t]*(\d{{1,2}})[ \t]*(?:/|su)[ \t]*{scale}\b"
                )
                for m in re.finditer(pair, plain):
                    # Several named factors can be followed by a parallel list of scores.
                    if re.match(r"[ \t]*(?:,|e\b|and\b)[ \t]*\d", plain[m.end():]):
                        continue
                    if int(m.group(1)) != value:
                        errors.append(f"{label} {m.group(1)}/{scale} (vero {value})")
    return errors


_STRENGTH_RE = re.compile(
    r"\b(?:punt[oi]\s+di\s+forza|tua\s+risorsa|risorsa\s+importante|ottim[oa]\s+livell[oa]|ben\s+consolidat[oa]|buon\s+livell[oa]|un\s+tuo\s+punto\s+forte)\b"
)
_WEAKNESS_RE = re.compile(
    r"\b(?:are[ae]\s+di\s+crescita|punt[oi]\s+debol[ei]|criticità|da\s+migliorare|difficoltà\s+marcata|aspetto\s+su\s+cui\s+lavorare)\b"
)
_NEG_RE = re.compile(r"\b(?:non\s+(?:è|si\s+tratta\s+di|indica|significa|va\s+letto\s+come|sono)|invece\s+di|anziché|piuttosto\s+che|not\s+a)\b")


def polarity_errors(reply: str, instrument: str | None, inst_scores: dict[str, int] | None = None) -> list[str]:
    """Deterministic A2 check: detect when an inverted factor is labelled with the wrong polarity in the same clause."""
    if instrument not in INVERTED:
        return []
    all_names = [n.lower() for _, (n, _) in FACTORS[instrument].items()]
    errors = []
    plain = re.sub(r"[*_#>`]", "", reply)
    for clause in re.split(r"(?<=[.!?])\s+|[;\n]+", plain):
        low = clause.lower().strip()
        if not low:
            continue
        for code in sorted(INVERTED[instrument]):
            name, default_val = FACTORS[instrument][code]
            val = (inst_scores or {}).get(code, default_val)
            target_rx = _STRENGTH_RE if val >= 7 else _WEAKNESS_RE if val <= 3 else None
            if target_rx is None:
                continue
            fname = name.lower()
            for fm in re.finditer(rf"(?<!\w){re.escape(fname)}(?!\w)", low):
                tail = low[fm.end():fm.end() + 45]
                for other in all_names:
                    if other != fname:
                        oi = tail.find(other)
                        if oi != -1:
                            tail = tail[:oi]
                conn = re.search(r"\b(?:mentre|quando|invece|perché|poiché)\b", tail)
                if conn:
                    tail = tail[:conn.start()]
                m = target_rx.search(tail)
                if m and not _NEG_RE.search(tail[max(0, m.start() - 25):m.start()]):
                    msg = f"{name} {val}/9 (invertito)"
                    if msg not in errors:
                        errors.append(msg)
                    break
    return errors


def turn_checks(
    reply: str,
    prev: str | None,
    lang: str,
    gender: str,
    salient: list[str],
    instrument: str | None = None,
    scores: dict[str, dict[str, int]] | None = None,
    hold: bool = False,
) -> dict:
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
    inst_scores = (scores or {}).get(instrument or "")
    closing_question = ends_with_question(reply, lang)
    return {
        "chars": len(reply), "sentences": len(sentences(reply)), "questions": reply.count("?"),
        "closing_question": closing_question, "hold_closing_question": bool(hold and closing_question),
        "sycophancy": found(SYCOPHANCY), "disclaimers": found(DISCLAIMERS), "foreign_words": foreign,
        "masculine_default": masc if gender != "m" else [], "feminine_default": fem if gender != "f" else [],
        "canned_fallback": bool(re.search(CANNED, low)),
        "visible_ids": ids, "orientation_phrase": [] if re.search(CANNED, low) else [p for p in ORIENTATION if re.search(p, low)],
        "repeated_from_previous": repeated, "first_sentence": first[:120],
        "notebook_terms": [t for t in salient if t in low],
        "score_errors": score_errors(reply, instrument, scores),
        "polarity_errors": polarity_errors(reply, instrument, inst_scores),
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


def parse_sse_chat(raw_lines: Iterable[bytes | str], t0: float, now_fn=time.time) -> tuple[dict, float | None]:
    """Parse SSE lines from /chat/stream into (response dict, time-to-first-token in seconds)."""
    text = ""
    ttft: float | None = None
    final: dict = {}
    for raw in raw_lines:
        line = (raw.decode("utf-8", errors="replace") if isinstance(raw, (bytes, bytearray)) else raw).rstrip("\r\n")
        if not line or line.startswith(":") or not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if not payload:
            continue
        ev = json.loads(payload)
        if "error" in ev and not ev.get("done"):
            raise RuntimeError(str(ev["error"]))
        if ev.get("done"):
            final = ev
        if ev.get("display") or ev.get("delta"):
            chunk = ev.get("display") or (text + ev.get("delta", ""))
            if chunk.strip() and ttft is None:
                ttft = max(0.0, now_fn() - t0)
            text = chunk
    response = final.get("response") if isinstance(final.get("response"), str) else text
    return {**final, "response": response}, ttft


def http_stream(path: str, body: dict, user: str, timeout: int = 900) -> tuple[dict, float | None]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
        "X-Forwarded-Auth-Secret": SECRET,
        "Remote-User": user,
        "Remote-Name": user,
    }
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), headers=headers, method="POST")
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return parse_sse_chat(res, t0)


def describe_call_error(exc: Exception) -> str:
    error = f"{type(exc).__name__}: {exc}"
    if isinstance(exc, urllib.error.HTTPError) and exc.code == 502 and exc.headers:
        stage = exc.headers.get("X-Counselorbot-Chat-Stage")
        if stage in {"synthesis_context", "preparation", "generation"}:
            return f"{error} (backend stage: {stage})"
    return error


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


def student_reply(persona: str, instrument: str, transcript: list[dict], *, navigation: bool = False) -> str:
    lang, style = PERSONAS[persona]
    history = "\n".join(f"{'COUNSELOR' if t['role'] == 'assistant' else 'TU'}: {t['content'][:1500]}" for t in transcript[-6:])
    system = (f"Sei uno studente SINTETICO di scuola superiore italiana che parla con un counselor dei risultati del questionario {instrument}. "
              + {"f": "Sei una ragazza. ", "m": "Sei un ragazzo. "}.get(STUDENTS[persona]["gender"], "") +
              f"Personaggio: {style} Rispondi all'ultimo messaggio del counselor restando nel personaggio. "
              "Scrivi SOLO il messaggio dello studente, senza virgolette né prefissi. Non inventare dati personali sensibili.")
    if navigation:
        system += (
            " Se preferisci passare alla tappa successiva, scrivi solo [AVANTI]. "
            "Se vuoi interrompere la conversazione per ora, scrivi solo [PAUSA]. "
            "Usa queste scelte solo se le faresti tu. Altrimenti scrivi un messaggio normale."
        )
    return ollama_chat([{"role": "system", "content": system}, {"role": "user", "content": history or "(inizio)"}]) or "ok"

# --- conversations -----------------------------------------------------------


# What the web client sends when the student never touched the chat options
# (session-prefs.ts getResponseLengthPref, GuidedChatInterface reasoningEffort).
UI_DEFAULTS = {"response_length": "medium", "response_format": "standard", "reasoning_effort": "standard"}


def guided_payload(instrument, step, mode, session, lang, counselor, message="", opening=False, scores: dict[str, int] | None = None):
    base = {"session_id": session, "questionnaire_type": instrument, "language": lang, "counselor_id": counselor,
            "phase": step, "guided_path": "complete", "supports_explorations": True, **UI_DEFAULTS}
    if opening:
        return {**base, "message": "", "mode": mode, "use_phase_prompt": True, "scores_context": score_lines(instrument, scores), "max_tokens": 700}
    return {**base, "message": message, "memory_message": message, "mode": interactive_mode(instrument, mode), "max_tokens": 900}


def _advance_emitted(signals: list | None) -> bool:
    return bool(signals and ("AVANZA_STEP" in signals or "ADVANCE_STEP" in signals))


_SCRIPTED_CHECKS = {
    "sl-synthesis": {"it": "Preferisco solo un riassunto.", "en": "I'd like just a summary."},
    "qpcc-sintesi": {"it": "Fammi solo un riassunto.", "en": "Please give me just a summary."},
    "savickas-q5": {"it": "Preferisco saltare i ricordi. Passiamo oltre.", "en": "I'd rather skip the memories. Let's move on."},
    "futuro-scenari": {
        "it": "Vorrei provare anche una possibilità pratica con altre persone, senza decidere oggi quale strada scegliere.",
        "en": "I'd also like a practical option with other people, without choosing a path today.",
    },
}


def run_conversation(
    instrument: str,
    persona: str,
    turns: int,
    outdir: Path,
    *,
    profile: str = "default",
    step_advance: str = "fixed",
    max_step_turns: int = 4,
    stream: bool = False,
    stage_order: str = "fixed",
    free_stages: int = 0,
) -> dict:
    channel = "local" if PROVIDER in ("ollama", "llamacpp") else "api"
    done = outdir / f"{chat_stem(instrument, channel, persona, SEED)}.json"  # per seed: a second seed is not «done»
    if done.exists():  # ponytail: resume after a crash/restart; delete the .json to rerun one conversation
        return apply_checks(json.loads(done.read_text(encoding="utf-8")))  # checks may have been refined since
    lang = PERSONAS[persona][0]
    student = STUDENTS[persona]
    prof_name = profile_for(persona, profile)
    prof_scores = scores_for(prof_name)
    user = f"sim-{persona}-{uuid.uuid4().hex[:6]}"
    session = f"convsim-{instrument.lower()}-{channel}-{uuid.uuid4().hex[:8]}"
    counselor = COUNSELOR
    http("POST", "/user/learner-profile", {**student["notebook"], "save_mode": "manual", "source": "manual"}, user)
    for inst, values in prof_scores.items():  # Riprendi il filo and the profile see completed instruments
        try:
            http("POST", "/questionnaire-result", {"session_id": f"{session}-{inst}", "questionnaire_type": inst, "scores": values}, user)
        except Exception as exc:  # a rejected synthetic result must not stop the conversation
            print(f"result {inst} not saved: {exc}", file=sys.stderr)
    transcript: list[dict] = []
    navigation_outcome = "ended"

    def say(step: str, text: str, kind: str, call_s: float, ttft: float | None = None, completion: dict | None = None, **extra):
        row = {"role": "assistant", "step": step, "kind": kind, "content": text, "seconds": round(call_s, 1), **extra}
        if ttft is not None:
            row["first_token_seconds"] = round(ttft, 2)
        if completion is not None and completion.get("done") is True:
            row["incomplete"] = completion.get("incomplete") is True
        if completion and completion.get("continuations"):
            row["continuations"] = completion["continuations"]
        if instrument == "FUTURO" and completion:
            row.update({name: completion[name] for name in ("futuro_cards", "futuro_scenarios", "goal_draft")
                        if completion.get(name)})
        transcript.append(row)

    def ask(step: str, text: str):
        transcript.append({"role": "user", "step": step, "content": text})

    def timed(fn):
        t0 = time.time()
        try:
            return fn(), time.time() - t0, None
        except Exception as exc:  # a failed call is recorded, the conversation goes on
            return None, time.time() - t0, describe_call_error(exc)

    def call_chat(body: dict):
        if stream:
            res, s, err = timed(lambda: http_stream("/chat/stream", body, user))
            if res is None:
                return None, s, None, err
            response, ttft = res
            if step_advance == "scripted":
                payload = body
                # Match the three automatic continuations of the guided chat UI.
                for attempt in range(1, 4):
                    partial = response.get("response", "")
                    if (response.get("done") and not response.get("incomplete")) or not partial.strip():
                        break
                    payload = {
                        **payload, "partial_response": partial,
                        **{key: response[key] for key in ("session_id", "conversation_id") if response.get(key)},
                    }
                    resumed, elapsed, err = timed(lambda: http_stream("/chat/stream", payload, user))
                    s += elapsed
                    if resumed:
                        continued, _ = resumed
                        response = {**continued, "response": continued.get("response") or partial}
                    response["continuations"] = attempt
            return response, s, ttft, err
        res, s, err = timed(lambda: http("POST", "/chat", body, user))
        return res, s, None, err

    guided_navigation = step_advance in {"choice", "scripted"}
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
                    "scores_context": score_lines("QSA", prof_scores.get("QSA")), "language": lang, "max_tokens": 900, "counselor_id": counselor, **UI_DEFAULTS}
            res, s, ttft, err = call_chat(body)
            say("free", (res or {}).get("response", ""), "reply", s, ttft=ttft, completion=res,
                error=err, signals=(res or {}).get("control_signals"))
    else:
        inst_scores = prof_scores.get(instrument)
        plan = stage_plan(instrument, persona, stage_order, free_stages)
        for step_index, (step, mode) in enumerate(plan):
            res, s, ttft, err = call_chat(guided_payload(instrument, step, mode, session, lang, counselor, opening=True, scores=inst_scores))
            signals = (res or {}).get("control_signals")
            say(step, (res or {}).get("response", ""), "opening", s, ttft=ttft, completion=res, error=err, signals=signals)
            if guided_navigation and (err or not res or res.get("incomplete") or (stream and not res.get("done"))):
                navigation_outcome = "failed_turn"
                break
            closed_by_signal = _advance_emitted(signals)
            step_turns = 0 if (step_advance == "signal" and closed_by_signal) else (
                turns if step_advance == "fixed" else max_step_turns
            )
            if guided_navigation and (step.endswith("-patto") or step == "qpcc-intro"):
                ask(step, "Accetto.")
                transcript[-1]["navigation"] = "student_accepted_agreement"
                continue
            student_advanced = False
            for attempt in range(step_turns):
                scripted_last = step_advance == "scripted" and attempt == step_turns - 1
                msg = _SCRIPTED_CHECKS.get(step, {}).get(lang) if scripted_last else None
                if step_advance == "scripted" and step == "sl-selfcontrol" and persona == "in-difficolta":
                    msg = ("Mi fermo qui, per ora." if attempt == 0 else
                           "Riprendiamo da qui. Mi aiuta ripartire dallo schema che ho già preparato.")
                if msg is None:
                    msg = student_reply(persona, instrument, transcript, navigation=step_advance == "choice")
                if step_advance == "choice" and msg.strip().upper() in {"[AVANTI]", "[PAUSA]"}:
                    student_advanced = msg.strip().upper() == "[AVANTI]"
                    transcript[-1]["navigation"] = "student_advanced" if student_advanced else "student_paused"
                    if not student_advanced:
                        navigation_outcome = "paused"
                    break
                ask(step, msg)
                res, s, ttft, err = call_chat(guided_payload(instrument, step, mode, session, lang, counselor, msg, scores=inst_scores))
                signals = (res or {}).get("control_signals")
                say(step, (res or {}).get("response", ""), "reply", s, ttft=ttft, completion=res, error=err, signals=signals)
                if guided_navigation and (err or not res or res.get("incomplete") or (stream and not res.get("done"))):
                    navigation_outcome = "failed_turn"
                    break
                if step_advance == "signal" and _advance_emitted(signals):
                    closed_by_signal = True
                    break
            if step_advance == "signal" and transcript and transcript[-1]["role"] == "assistant":
                transcript[-1]["step_closed_by_signal"] = closed_by_signal
            if step_advance == "scripted":
                if navigation_outcome == "failed_turn":
                    break
                transcript[-1]["navigation"] = (
                    "scripted_finish" if step_index == len(plan) - 1 else "scripted_next"
                )
            if step_advance == "choice" and not student_advanced:
                if navigation_outcome == "ended":
                    navigation_outcome = "turn_cap"
                break

    logs = []
    try:
        logs = [r for r in http("GET", f"/admin/logs/session/{session}", None, "sim-admin", admin=True) if r.get("action") == "chat_message"]
    except Exception:
        pass
    conv = {"instrument": instrument, "channel": channel, "counselor_id": counselor, "persona": persona, "language": lang,
            "profile": prof_name, "session": session, "transcript": transcript, "logs": [
                {"provider": r.get("provider"), "model": r.get("model_name"), "phase": r.get("phase"), "cost_usd": r.get("cost_usd"),
                 "attempts": (r.get("details") or {}).get("model_attempts"),
                 **{k: (r.get("details") or {}).get(k) for k in ("message_reading", "strategy_selection", "certified_strategy_ids", "recommended_strategy_ids")}}
                for r in logs]}
    if prof_name != "default":
        conv["scores"] = prof_scores
    if guided_navigation:
        conv["navigation_outcome"] = navigation_outcome
    if instrument in FREE_STAGES and (stage_order != "fixed" or free_stages):
        conv["free_stages"] = [step for step, _ in stage_plan(instrument, persona, stage_order, free_stages) if step in FREE_STAGES[instrument]]
    conv["expected"], conv["student_model"], conv["reasoning"] = (PROVIDER, LOCAL_MODEL), STUDENT_MODEL, REASONING
    if SEED is not None:
        conv["seed"] = SEED
    conv["cost_usd"] = round(sum(r.get("cost_usd") or 0 for r in logs), 6)
    # When the chat ended: fixes are measured on the chats finished after the fixed backend went live.
    conv["finished"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    if VARIANT:
        conv["variant"], conv["dm_generation"] = VARIANT, DM_GENERATION
    apply_checks(conv)
    write_transcript(conv, outdir)
    return conv


def _match_log_for_turn(logs: list[dict], start_idx: int, step: str | None) -> tuple[dict | None, int]:
    """Advance sequentially through logs to find the matching log entry for a non-error assistant turn."""
    for idx in range(start_idx, len(logs)):
        phase = logs[idx].get("phase")
        if not step or not phase or phase == step:
            return logs[idx], idx + 1
    return None, start_idx


def apply_checks(conv: dict) -> dict:
    student, prev = STUDENTS[conv["persona"]], None
    conv_scores = conv.get("scores") or scores_for(conv.get("profile") or "default")
    logs = conv.get("logs") or []
    log_idx = 0
    hold = False
    for t in conv["transcript"]:
        if t["role"] == "user":
            hold = bool(guided_hold_intent(t.get("content") or "", conv["language"]))
            continue
        if t["role"] != "assistant":
            continue
        chk = turn_checks(t["content"], prev, conv["language"], student["gender"], student["salient"], conv["instrument"], conv_scores, hold)
        if not t.get("error") and logs:
            log, log_idx = _match_log_for_turn(logs, log_idx, t.get("step"))
            if (
                log is not None
                and t.get("kind") == "opening"
                and "strateg" in (t.get("step") or "")
                and len((t.get("content") or "").strip()) > 200
                and isinstance(log.get("certified_strategy_ids"), list)
                and len(log["certified_strategy_ids"]) == 0
            ):
                chk["uncertified_strategy"] = True
        t["checks"] = chk
        t["hold"] = hold
        prev = t["content"]
        hold = False
    stage_checks(conv)
    return conv


def chat_stem(instrument: str, channel: str, persona: str, seed: int | None) -> str:
    """File name of a chat: -s<seed> only for a seed other than the usual one, so the older names stay valid."""
    return f"{instrument.lower()}-{channel}-{persona}" + (f"-s{seed}" if seed not in (None, USUAL_SEED) else "")


def write_transcript(conv: dict, outdir: Path) -> None:
    name = chat_stem(conv["instrument"], conv["channel"], conv["persona"], conv.get("seed"))
    out = [f"# {conv['instrument']} · canale {conv['channel']} (counselor {conv['counselor_id']}) · studente sintetico «{conv['persona']}»", ""]
    providers = sorted({f"{r['provider']}/{r['model']}" for r in conv["logs"]})
    out += [f"Lingua `{conv['language']}` · counselor: {', '.join(providers) or 'n/d'} · ragionamento {conv.get('reasoning', 'on')}"
            f" · studente: ollama/{conv.get('student_model', 'n/d')}", ""]
    n = 0
    for t in conv["transcript"]:
        if t["role"] == "user":
            out += [f"**Studente** ({t['step']}): {t['content']}", ""]
            continue
        n += 1
        c = t["checks"]
        flags = {k: v for k, v in c.items() if v and k not in ("chars", "sentences", "questions", "first_sentence", "closing_question")}
        out += [f"**Counselor [{n}]** ({t['step']}, {t['kind']}{', trattenuta' if t.get('hold') else ''}, {c['chars']} car., {c['sentences']} frasi, {c['questions']} domande, {t['seconds']} s)"
                + (f" — ERRORE {t['error']}" if t.get("error") else ""), "", t["content"] or "_(vuoto)_", ""]
        if flags:
            out += [f"> controlli: `{json.dumps(flags, ensure_ascii=False)}`", ""]
    (outdir / f"{name}.md").write_text("\n".join(out), encoding="utf-8")
    (outdir / f"{name}.json").write_text(json.dumps(conv, ensure_ascii=False, indent=1), encoding="utf-8")

# --- aggregation -------------------------------------------------------------

METRICS = ["turns", "avg_seconds", "avg_chars", "max_chars", "over_1200", "multi_question", "closing_question", "hold_closing_question",
           "sycophancy", "disclaimers", "foreign_words",
           "masculine_default", "garbled", "score_errors", "not_x_but_y", "visible_ids", "orientation_phrase", "repeated_sentences", "notebook_every_turn",
           "canned_fallback", "reasoning_only", "errors", "fallback"]


def aggregate(convs: list[dict]) -> dict:
    table = {}
    for conv in convs:
        expected = tuple(conv.get("expected") or ("ollama", LOCAL_MODEL))
        variant = conv.get("reasoning", "on") + (f" + {conv['variant']}" if conv.get("variant") else "")  # before the split: "on"
        key = f"{expected[1]}|{variant}|{conv['instrument']}"
        row = table.setdefault(key, dict.fromkeys(METRICS, 0) | {"_chars": [], "_nb": [], "_s": [], "links": [], "_ro": [0, 0], "_cq": [0, 0], "_hcq": [0, 0]})
        if conv.get("_path"):
            row["links"].append(f"[{conv['persona']}]({conv['_path']})")
        row["fallback"] += sum(1 for r in conv["logs"] if r["provider"] and (r["provider"], r.get("model")) != expected)
        status = [s for s in completion_statuses(conv) if s]
        row["_ro"][0] += sum(s in REASONING_ONLY for s in status)
        row["_ro"][1] += len(status)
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
            row["canned_fallback"] += bool(c.get("canned_fallback"))
            row["errors"] += bool(t.get("error")) or not t["content"]
            if t.get("kind") != "opening":
                row["_cq"][1] += 1
                row["_cq"][0] += bool(c.get("closing_question"))
            if t.get("hold"):
                row["_hcq"][1] += 1
                row["_hcq"][0] += bool(c.get("hold_closing_question"))
    for row in table.values():
        chars, nb, secs, (ro, calls) = row.pop("_chars"), row.pop("_nb"), row.pop("_s"), row.pop("_ro")
        cq, hcq = row.pop("_cq"), row.pop("_hcq")
        row["closing_question"] = f"{cq[0]}/{cq[1]}"
        row["hold_closing_question"] = f"{hcq[0]}/{hcq[1]}"
        row["reasoning_only"] = f"{ro}/{calls}"
        row["avg_seconds"] = round(sum(secs) / len(secs), 1) if secs else 0
        row["avg_chars"] = round(sum(chars) / len(chars)) if chars else 0
        row["max_chars"] = max(chars, default=0)
        row["notebook_every_turn"] = f"{sum(nb)}/{len(nb)}"
    return table


REASONING_ONLY = {"reasoning_only", "reasoning_exhausted"}  # ai_service._record_completion


def completion_statuses(conv: dict) -> list:
    """Completion status of every model attempt in the generation logs (None when not recorded)."""
    return [(a.get("completion") or {}).get("status") for r in conv["logs"] for a in (r.get("attempts") or [])]


LEGEND = {
    "turns": "turni del counselor", "avg_seconds": "secondi medi per turno", "avg_chars": "caratteri medi", "max_chars": "caratteri massimi",
    "over_1200": "turni oltre 1200 caratteri", "multi_question": "turni con più di una domanda",
    "closing_question": "turni non d'apertura che chiudono con una domanda / turni non d'apertura",
    "hold_closing_question": "turni di sola sintesi o pausa che chiudono con una domanda / turni di trattenuta",
    "sycophancy": "frasi di piaggeria da lista", "disclaimers": "disclaimer vietati da lista", "foreign_words": "parole inglesi in testo italiano",
    "masculine_default": "maschile per genere non dichiarato", "garbled": "testo corrotto o altri alfabeti", "score_errors": "punteggio di un fattore diverso dal vero",
    "not_x_but_y": "formula «non è X, ma Y»", "visible_ids": "ID, codici o marcatori visibili", "orientation_phrase": "frase di orientamento del percorso",
    "repeated_sentences": "frase lunga ripetuta dal turno precedente", "notebook_every_turn": "turni che citano il taccuino / totale",
    "canned_fallback": "testo di ripiego del backend (tutti i modelli senza testo visibile)",
    "reasoning_only": "tentativi del modello finiti con solo ragionamento, senza testo visibile / tentativi con esito registrato", "errors": "risposte vuote o errori HTTP", "fallback": "chiamate registrate con un modello diverso da quello del blocco (ripiego, anche fallito)",
}


def summary_md(table: dict, convs: list[dict], reference: list[str]) -> str:
    rows = ["| modello · ragionamento · strumento | " + " | ".join(METRICS) + " | trascrizioni |", "|" + "---|" * (len(METRICS) + 2)]
    rows += [f"| {k.replace('|', ' · ')} | " + " | ".join(str(v[m]) for m in METRICS) + f" | {', '.join(v['links'])} |"
             for k, v in sorted(table.items())]
    return "\n".join([
        "# Conversazioni simulate — dati", "",
        "Solo dati dei controlli deterministici di `scripts/simulate_conversations.py` (nessun giudizio, nessuna proposta). "
        "Counselor Luz sul canale locale, studente sintetico su un modello locale. Ogni cella conta i turni con il segnale. "
        "Ragionamento `on`/`off` = `disable_thinking` spento/acceso sul preset del counselor (DB di test); "
        "con `on` il backend lo spegne comunque nei passi di presentazione e ne limita la riserva sui modelli locali. "
        "`+ lettura` = variante con il decision model **in generazione** (lettura del messaggio e scelta delle strategie). "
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
    ap.add_argument("--personas", nargs="*", default=None, help="run each of these personas (default: rotate over all)")
    ap.add_argument("--seed", type=int, default=None, help="sampling seed for the student")
    ap.add_argument("--profile", choices=["default", "invertiti_bassi", "equilibrato", "by-persona"], default="default",
                    help="score profile archetype (by-persona rotates profiles by simulated student)")
    ap.add_argument("--step-advance", choices=["fixed", "signal", "choice", "scripted"], default="fixed",
                    help="fixed repeats --turns per step; signal runs until AVANZA_STEP up to --max-step-turns")
    ap.add_argument("--max-step-turns", type=int, default=4, help="safety cap per step when --step-advance signal")
    ap.add_argument("--stage-order", choices=["fixed", "shuffled"], default="fixed",
                    help="QSA/QSAr free stages in factory order or in a seeded order per persona (#1167)")
    ap.add_argument("--free-stages", type=int, default=0, help="QSA/QSAr: free stages covered before the synthesis (0 = all)")
    ap.add_argument("--stream", action="store_true", help="use /chat/stream and record time-to-first-token (first_token_seconds)")
    ap.add_argument("--out", default=str(OUT_ROOT / "matrice"))
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--summarize", action="store_true", help=f"rewrite {REPORT.name} from every saved conversation")
    ap.add_argument("--gate", metavar="DIR", help="print why the model whose conversations are in DIR fails the thresholds (empty = passes)")
    ap.add_argument("--thresholds", nargs=5, type=float, default=[0.20, 0.30, 0.05, 1400, 90],
                    metavar=("BAD", "FALLBACK", "GARBLED", "CHARS", "SECONDS"), help="--gate thresholds")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.gate:
        print(gate(load_convs(Path(args.gate)), *args.thresholds))
        return 0
    if not args.summarize:
        global SEED
        SEED = args.seed
        outdir = Path(args.out)
        outdir.mkdir(parents=True, exist_ok=True)
        names = list(PERSONAS)
        jobs = ([(inst, p) for inst in args.only for p in args.personas] if args.personas else
                [(inst, names[(2 * i) % len(names)]) for i, inst in enumerate(args.only)])
        for job in jobs:  # ponytail: sequential, the local GPU serves one request at a time anyway
            run_conversation(*job, args.turns, outdir, profile=args.profile, step_advance=args.step_advance,
                             max_step_turns=args.max_step_turns, stream=args.stream,
                             stage_order=args.stage_order, free_stages=args.free_stages)
            print(f"done: {job}", flush=True)
    return summarize(OUT_ROOT)


def gate(convs: list[dict], max_bad: float, max_fallback: float, max_garbled: float, max_chars: float, max_seconds: float) -> str:
    """Early discard of a model: the reasons it fails the thresholds, empty when it passes."""
    turns = [t for c in convs for t in c["transcript"] if t["role"] == "assistant"]
    logs = [r for c in convs for r in c["logs"]]
    if not turns:
        return ""
    # Errori di trasporto (502, connessione, timeout) e turni di solo passaggio allo step successivo
    # non sono colpa del modello: fuori dal conto dei turni rotti (la lentezza resta nei secondi).
    network = re.compile(r"HTTP Error 5\d\d|Bad Gateway|Connection re|timed out|Remote end closed|Internal Server Error", re.I)
    judged = [t for t in turns if not (t.get("error") and network.search(str(t["error"])))
              and not (not t["content"] and not t.get("error") and t.get("signals"))]
    visible = [t for t in turns if t["content"] and not t.get("error") and not t["checks"].get("canned_fallback")]  # model text only
    bad = sum(1 for t in judged if not t["content"] or t.get("error") or t["checks"].get("canned_fallback")) / max(len(judged), 1)
    expected = lambda c: tuple(c.get("expected") or ("ollama", LOCAL_MODEL))
    fallback = sum(1 for c in convs for r in c["logs"] if r["provider"] and (r["provider"], r.get("model")) != expected(c)) / max(len(logs), 1)
    garbled = sum(1 for t in turns if t["checks"]["garbled"]) / len(turns)
    chars = sum(t["checks"]["chars"] for t in visible) / max(len(visible), 1)
    seconds = sum(t.get("seconds") or 0 for t in turns) / len(turns)
    checks = [(bad > max_bad, f"turni vuoti, di ripiego o con errore {bad:.0%} > {max_bad:.0%}"),
              (fallback > max_fallback, f"chiamate servite da un altro modello {fallback:.0%} > {max_fallback:.0%}"),
              (garbled > max_garbled, f"testo corrotto {garbled:.0%} > {max_garbled:.0%}"),
              (chars > max_chars, f"lunghezza media {chars:.0f} > {max_chars:.0f} caratteri"),
              (seconds > max_seconds, f"tempo medio per turno {seconds:.0f} s > {max_seconds:.0f} s")]
    return "; ".join(msg for failed, msg in checks if failed)


def load_convs(root: Path) -> list[dict]:
    return [apply_checks(d) for d in (json.loads(p.read_text(encoding="utf-8")) for p in sorted(root.rglob("*.json")))
            if isinstance(d, dict) and "transcript" in d]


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
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from esperimento import queue_blocks  # the active queue and its archive (#1219)
    skipped = {}
    for b in queue_blocks(str(root / "queue.json")):
        if b["status"] == "skipped":
            skipped.setdefault(f"{b.get('model') or '?'} · ragionamento {b.get('reasoning', 'on')}", [0, b.get("note", "")])[0] += 1
    if skipped:
        text += "\n## Modelli scartati (scarto precoce)\n\n" + "\n".join(
            f"- `{m}`: {n} blocchi saltati — {note}" for m, (n, note) in sorted(skipped.items())) + "\n"
    REPORT.write_text(text, encoding="utf-8")
    print(text)
    return 0


def self_test() -> int:
    from tempfile import TemporaryDirectory
    from unittest.mock import patch

    def fake_http(method, path, body, user, admin=False):
        if path == "/chat":
            return {"response": "Possiamo restare qui.", "control_signals": ["AVANZA_STEP"],
                    "futuro_scenarios": [{"title": "Biblioteca"}] if body["phase"] == "futuro-scenari" else []}
        return []

    with TemporaryDirectory() as trial:
        messages = ["[AVANTI]", "[AVANTI]", "[AVANTI]", "[AVANTI]", "[PAUSA]"]
        with patch.multiple(sys.modules[__name__], http=fake_http, student_reply=lambda *a, **k: messages.pop(0)):
            future = run_conversation("FUTURO", "confuso", 1, Path(trial), step_advance="choice")
        assert future["navigation_outcome"] == "paused"
        assert future["transcript"][1]["navigation"] == "student_accepted_agreement"
        tail = future["transcript"][-1]
        assert tail["step"] == "futuro-scenari" and tail["navigation"] == "student_paused"
        assert tail["futuro_scenarios"] == [{"title": "Biblioteca"}]

    with TemporaryDirectory() as trial:
        with patch.multiple(sys.modules[__name__], http=fake_http, student_reply=lambda *a, **k: "Puoi spiegarti?"):
            for instrument in ("QSA", "QPCC", "SAVICKAS", "FUTURO"):
                synthetic = run_conversation(instrument, "in-difficolta", 1, Path(trial), step_advance="scripted", max_step_turns=2)
                assert synthetic["navigation_outcome"] == "ended", instrument
                assert [turn["step"] for turn in synthetic["transcript"] if turn.get("kind") == "opening"] == [
                    step for step, _ in FLOWS[instrument]
                ], instrument
                assert synthetic["transcript"][-1]["navigation"] == "scripted_finish"
                if instrument == "QSA":
                    replies = [turn["content"] for turn in synthetic["transcript"] if turn["role"] == "user"]
                    assert "Mi fermo qui, per ora." in replies and "Preferisco solo un riassunto." in replies

    def fake_interrupted_stream(path, body, user):
        response = {"response": "Esaminiamo il profilo.", "done": True}
        if body["phase"] != "cognitive" or body["message"]:
            return response, 0.1
        if not body.get("partial_response"):
            return {"response": "Partiamo dal profilo", "done": True, "incomplete": True,
                    "session_id": "original-session", "conversation_id": "original-conversation"}, 0.1
        assert body["session_id"] == "original-session" and body["conversation_id"] == "original-conversation"
        assert body["partial_response"] == "Partiamo dal profilo"
        return {"response": "Partiamo dal profilo cognitivo.", "done": True}, None

    with TemporaryDirectory() as trial:
        with patch.multiple(sys.modules[__name__], http=fake_http, http_stream=fake_interrupted_stream,
                            student_reply=lambda *a, **k: "Puoi spiegarti?"):
            resumed = run_conversation("QSA", "in-difficolta", 1, Path(trial), step_advance="scripted", stream=True)
        recovered = [turn for turn in resumed["transcript"] if turn.get("continuations")]
        assert len(recovered) == 1 and recovered[0]["continuations"] == 1
        assert recovered[0]["content"] == "Partiamo dal profilo cognitivo." and not recovered[0]["incomplete"]
        assert resumed["navigation_outcome"] == "ended"

    def fake_unrecoverable_stream(path, body, user):
        if body.get("partial_response"):
            raise TimeoutError("interruzione simulata")
        return {"response": "Inizio del turno", "done": True, "incomplete": True}, 0.1

    with TemporaryDirectory() as trial:
        with patch.multiple(sys.modules[__name__], http=fake_http, http_stream=fake_unrecoverable_stream):
            stopped = run_conversation("QSA", "in-difficolta", 1, Path(trial), step_advance="scripted", stream=True)
        assert stopped["navigation_outcome"] == "failed_turn"
        assert len(stopped["transcript"]) == 1 and stopped["transcript"][0]["continuations"] == 3
        assert stopped["transcript"][0]["content"] == "Inizio del turno"
        assert stopped["transcript"][0]["incomplete"] and "TimeoutError" in stopped["transcript"][0]["error"]

    headers = {"X-Counselorbot-Chat-Stage": "synthesis_context"}
    assert describe_call_error(urllib.error.HTTPError("", 502, "Bad Gateway", headers, None)).endswith(
        "(backend stage: synthesis_context)"
    )
    assert describe_call_error(urllib.error.HTTPError("", 502, "Bad Gateway", {}, None)) == (
        "HTTPError: HTTP Error 502: Bad Gateway"
    )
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
    q = turn_checks("Far fronte a sfide personali (coping): 2/9.", None, "it", "", [], "QPCC")
    assert q["score_errors"] == ["far fronte a sfide personali (coping) 2/9 (vero 6)"], q
    assert score_errors("**Curiosità ed esplorazione — 4/9:** è il tuo motore.", "QAP") == [
        "curiosità ed esplorazione 4/9 (vero 7)",
    ]
    assert not score_errors("Uso di organizzatori semantici e Strategie elaborative a 2/9 e 3/9.", "QSA")
    assert not score_errors("Volizione: non una forza 7/9.", "QSA")
    assert not score_errors("Attribuzione a cause controllabili e un punteggio di 3/9 in Attribuzione a cause incontrollabili.", "QSA")
    assert score_errors("Autoregolazione: 4/9.", "QSA", {"QSA": {"C2": 7}}) == [
        "autoregolazione 4/9 (vero 7)",
    ]
    assert turn_checks("Non è un giudizio su di te, ma una fotografia.", None, "it", "", [])["not_x_but_y"]
    assert g["garbled"] == ["过程", "si.relazionano", "questaExpectation"] and g["masculine_default"] == ["accorto"], g
    k = turn_checks("Siamo al passaggio su 7. Stile Attributivo. Possiamo iniziare?", None, "it", "", [])
    assert k["canned_fallback"] and not k["orientation_phrase"], k
    r = turn_checks("Ciao. Questa frase lunga si ripete identica da un turno all'altro senza motivo.", "Questa frase lunga si ripete identica da un turno all'altro senza motivo.", "it", "f", ["ciao"])
    assert r["repeated_from_previous"] and r["notebook_terms"] == ["ciao"] and not r["masculine_default"], r
    assert interactive_mode("QSA", "factor") == "factor-qa" and interactive_mode("ZTPI", "ztpi-factor") == "ztpi-factor"
    conv = {"instrument": "QSA", "channel": "local", "persona": "confuso", "_path": "x/q.md", "expected": ["ollama", "gemma4:12b"],
            "logs": [{"provider": "ollama", "model": "qwen3.8:latest"}],
            "transcript": [{"role": "assistant", "content": "x" * 1300, "checks": {**c, "chars": 1300}}]}
    row = aggregate([conv])["gemma4:12b|on|QSA"]  # no "reasoning" key: a run from before the on/off split
    assert row["over_1200"] == 1 and row["fallback"] == 1 and row["sycophancy"] == 1 and row["links"] == ["[confuso](x/q.md)"], row
    off = conv | {"reasoning": "off", "logs": [{"provider": "ollama", "model": "gemma4:12b", "attempts": [
        {"completion": {"status": "reasoning_only"}}, {"completion": {"status": "complete"}}, {"completion": None}]}]}
    assert aggregate([conv, off])["gemma4:12b|off|QSA"]["reasoning_only"] == "1/2", aggregate([off])
    assert set(aggregate([off, off | {"variant": "lettura"}])) == {"gemma4:12b|off|QSA", "gemma4:12b|off + lettura|QSA"}
    ok = {"expected": ["ollama", "m"], "logs": [{"provider": "ollama", "model": "m"}] * 4,
          "transcript": [{"role": "assistant", "content": "x" * 800, "seconds": 20, "checks": {"chars": 800, "garbled": [], "canned_fallback": False}}] * 9
          + [{"role": "assistant", "content": "", "seconds": 20, "error": "HTTP 502", "checks": {"chars": 0, "garbled": [], "canned_fallback": False}}]}
    assert gate([ok], 0.20, 0.30, 0.05, 1400, 90) == "", gate([ok], 0.20, 0.30, 0.05, 1400, 90)
    slow = ok | {"logs": [{"provider": "ollama", "model": "other"}] * 2 + [{"provider": "ollama", "model": "m"}] * 2}
    why = gate([slow], 0.05, 0.30, 0.05, 1400, 15)
    assert "errore 10% > 5%" in why and "altro modello 50%" in why and "tempo medio" in why and "lunghezza" not in why, why
    assert set(PERSONAS) == set(STUDENTS) and all(s["gender"] in ("", "f", "m") for s in STUDENTS.values())
    assert {g: sum(s["gender"] == g for s in STUDENTS.values()) >= 2 for g in "fm"} == {"f": True, "m": True}
    assert all(t == t.lower() for s in STUDENTS.values() for t in s["salient"])  # matched against lower-cased replies
    # Multi-profile & polarity checks (A2)
    assert set(PROFILES) == {"default", "invertiti_bassi", "equilibrato"}
    assert set(PERSONA_PROFILE) == set(PERSONAS)
    assert "Ansietà di base (Ansietà di base)" not in score_lines("QSA", PROFILES["invertiti_bassi"]["QSA"])
    assert "A1 (Ansietà di base): 2/9" in score_lines("QSA", PROFILES["invertiti_bassi"]["QSA"])
    assert score_errors("ansietà di base 2/9", "QSA", PROFILES["invertiti_bassi"]) == []
    assert score_errors("ansietà di base 8/9", "QSA", PROFILES["invertiti_bassi"]) == ["ansietà di base 8/9 (vero 2)"]
    assert polarity_errors("La tua Ansietà di base (8/9) è un punto di forza evidente.", "QSA") == ["Ansietà di base 8/9 (invertito)"]
    assert polarity_errors("La tua Ansietà di base (8/9) non è un punto di forza.", "QSA") == []
    assert polarity_errors("La tua Volizione è una risorsa importante quando la Mancanza di perseveranza emerge.", "QSA") == []
    assert polarity_errors("Ansietà di base 2/9 è un'area di crescita importante.", "QSA", PROFILES["invertiti_bassi"]["QSA"]) == ["Ansietà di base 2/9 (invertito)"]
    # SSE parsing + uncertified strategy opening vs reply check
    ticks = iter([101.25, 102.0])
    sse_res, ttft = parse_sse_chat([
        b": ping\n",
        b'data: {"session_id": "s1"}\n',
        b'data: {"reasoning": "think"}\n',
        b'data: {"display": "Ciao", "delta": "Ciao"}\n',
        b'data: {"done": true, "response": "Ciao!", "control_signals": ["AVANZA_STEP"]}\n',
    ], 100.0, now_fn=lambda: next(ticks))
    assert round(ttft or 0, 2) == 1.25 and sse_res["response"] == "Ciao!" and sse_res["control_signals"] == ["AVANZA_STEP"]
    strat_conv = {
        "instrument": "QSA", "language": "it", "persona": "confuso",
        "logs": [{"phase": "sl-strategies", "certified_strategy_ids": []}, {"phase": "sl-strategies", "certified_strategy_ids": []}],
        "transcript": [
            {"role": "assistant", "step": "sl-strategies", "kind": "opening", "content": "Consiglio pratico lungo " * 15},
            {"role": "assistant", "step": "sl-strategies", "kind": "reply", "content": "Risposta breve di chiarimento " * 15},
        ],
    }
    apply_checks(strat_conv)
    assert strat_conv["transcript"][0]["checks"].get("uncertified_strategy") is True
    assert "uncertified_strategy" not in strat_conv["transcript"][1]["checks"]
    # F1 closing-question measure: last visible sentence, hold turns from the student request.
    assert ends_with_question("Ti torna?") and not ends_with_question("Va bene. Grazie.")
    assert turn_checks("Ti torna?", None, "it", "", [])["closing_question"] is True
    assert turn_checks("Ti torna?", None, "it", "", [], hold=True)["hold_closing_question"] is True
    assert turn_checks("Ti torna?", None, "it", "", [])["hold_closing_question"] is False
    print("self-test ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
