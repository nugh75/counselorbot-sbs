"""Catalogo DB-backed delle strategie di apprendimento certificate.

Separato da `strategy_memory` (knowledge base su file Markdown): qui le voci sono
righe `CertifiedStrategy` curate dall'admin, con link a fattori e gating sul
profilo. Solo le strategie `status == "certified"` e `is_active` entrano nel
contesto della chat; il gating `match_mode` (any/all) decide se i `factor_codes`
collegati risultano salienti nel materiale gia' presente nella conversazione
(scores_context + query). Il ranking riusa `memory_embedder` come `StrategyMemory`.
"""
from __future__ import annotations

import re
import time
from typing import Dict, List

from sqlalchemy import func
from sqlalchemy.orm import Session

from . import decision_models, models
from .content_version_service import served_locale
from .i18n_fields import localized
from .memory_embeddings import memory_embedder

# Il tetto copre intestazione + elenco. La direttiva sulla sidebar ha allungato
# l'intestazione di ~200 caratteri: il tetto sale di altrettanto, cosi' le
# strategie mantengono lo spazio che avevano prima.
MAX_CERTIFIED_CONTEXT_CHARS = 1610

_SIDEBAR_INSTRUCTION = {
    "it": "Catalogo autorizzato: scegli solo strategie effettivamente proposte nella risposta. Nomina una volta la strategia scelta e collegala alla situazione dello studente. Solo le scelte appariranno nel pannello dopo la risposta; non parlare del pannello.",
    "en": "Approved catalogue: select only strategies actually proposed in the reply. Name the selected strategy once and connect it to the student’s situation. Only selected items appear in the panel after the reply; do not discuss the panel.",
    "es": "Catálogo aprobado: selecciona solo estrategias propuestas en la respuesta. Nombra una vez la elegida y relaciónala con la situación del estudiante. Solo las elegidas aparecerán en el panel después; no hables del panel.",
    "fr": "Catalogue approuvé : sélectionne seulement les stratégies proposées dans la réponse. Nomme une fois la stratégie choisie et relie-la à la situation de l’étudiant. Seules les stratégies choisies apparaîtront ensuite dans le panneau ; ne parle pas du panneau.",
    "de": "Geprüfter Katalog: Wähle nur im Antworttext vorgeschlagene Strategien. Nenne die gewählte Strategie einmal und beziehe sie auf die Situation des Studierenden. Nur gewählte Einträge erscheinen danach im Bereich Empfehlungen; erwähne diesen Bereich nicht.",
    "sv": "Godkänd katalog: välj bara strategier som föreslås i svaret. Nämn den valda strategin en gång och koppla den till studentens situation. Bara valda poster visas i panelen efter svaret; tala inte om panelen."
}

_QSA_INVERTED_CODES = {"C3", "C6", "A1", "A4", "A5", "A7"}
# QSAr usa codici con suffisso "r" (costrutto/direzione diversi dal QSA): solo
# C4r (carenza nel controllo dell'attenzione) e A1r (ansieta') sono invertiti.
_QSAR_INVERTED_CODES = {"C4R", "A1R"}

_BAND_LABELS = {
    "it": {
        "growth": "Area di crescita",
        "adequate": "Adeguato",
        "normal": "Normale",
        "strength": "Forza",
    },
    "en": {
        "growth": "Area for growth",
        "adequate": "Adequate",
        "normal": "Normal",
        "strength": "Strength",
    },
}

_TARGET_BAND_PATTERNS = {
    "growth": re.compile(
        r"(area\s+di\s+crescita|area\s+da\s+migliorare|difficolt[aà]|critic|growth|improvement|mejora)",
        re.IGNORECASE,
    ),
    "strength": re.compile(r"(forza|risorsa|strength|fortaleza|st[äa]rke|styrka)", re.IGNORECASE),
    "adequate": re.compile(r"(adeguat|normal|normale|adequate)", re.IGNORECASE),
}

_SCORE_RE = re.compile(r"\b([CA]\d{1,2}[A-Za-z]?)\b[^\n\r0-9]{0,80}?([1-9])\s*/\s*9\b", re.IGNORECASE)


class CertifiedStrategyMemory:
    """Recupera dal catalogo le strategie certificate pertinenti a un turno di chat."""

    def retrieve(
        self,
        db: Session,
        questionnaire_type: str,
        scores_context: str = "",
        query: str = "",
        language: str = "it",
        limit: int = 2,
        ai_service=None,
        excluded_ids: set[str] | None = None,
        allowed_ids: set[str] | None = None,
        channel: str = "grande",
        message: str = "",
    ) -> List[Dict[str, str]]:
        questionnaire = (questionnaire_type or "").upper()
        rows = (
            db.query(models.CertifiedStrategy)
            .filter(
                models.CertifiedStrategy.status == "certified",
                models.CertifiedStrategy.is_active.is_(True),
            )
            .order_by(
                models.CertifiedStrategy.sort_order.asc(),
                models.CertifiedStrategy.id.asc(),
            )
            .all()
        )

        # Fattori salienti = quelli gia' citati nel profilo/conversazione corrente.
        # I punteggi, quando disponibili, rendono il retrieval score-aware: una
        # strategia dichiarata per "area di crescita" non deve essere proposta
        # come intervento se quel fattore e' una forza nel profilo corrente.
        salient = self._factor_tokens(f"{scores_context} {query}")
        score_bands = self._score_bands(questionnaire, scores_context)
        excluded = {str(item).strip() for item in (excluded_ids or set()) if str(item).strip()}
        allowed = None if allowed_ids is None else {
            str(item).strip() for item in allowed_ids if str(item).strip()
        }
        profile_alignment: dict[int, dict[str, str]] = {}
        matched_on: dict[int, list[str]] = {}
        eligible = []
        for row in rows:
            if questionnaire == 'QPCC' and any(str(code).upper().startswith('K') for code in (row.factor_codes or [])):
                continue
            if row.slug in excluded:
                continue
            if allowed is not None and row.slug not in allowed:
                continue
            scope = {item.upper() for item in (row.questionnaire_types or [])}
            if scope and questionnaire and questionnaire not in scope:
                continue
            if not scope and not (row.factor_codes or []):
                # Stessa regola del catalogo letture: una voce che entra ovunque
                # non e' una raccomandazione. Le voci senza codici fattore restano
                # legittime (SAVICKAS non ha fattori), ma devono dichiarare almeno
                # lo strumento a cui appartengono.
                continue
            if not self._factors_satisfied(row, salient):
                continue
            alignment = self._profile_alignment(db, row, questionnaire, score_bands, language)
            if alignment["role"] == "exclude":
                continue
            profile_alignment[row.id] = alignment
            # Perche' questa voce e' entrata: i codici fattore salienti che hanno
            # aperto il gate, o lo strumento quando la voce non ne dichiara
            # (SAVICKAS non ha fattori).
            codes = {str(code).upper() for code in (row.factor_codes or []) if str(code).strip()}
            matched_on[row.id] = sorted(codes & salient) or [f"scope:{questionnaire}"]
            eligible.append(row)

        # Solo canale locale: il modello decisionale ordina i candidati gia'
        # filtrati. Il canale grande non lo interroga mai.
        selection = {"method": "default", "latency_ms": None}
        decided = None
        config = getattr(ai_service, "config", None) or {}
        # ponytail: con candidati <= limit passano tutti, la chiamata non cambia la scelta.
        if channel == "locale" and len(eligible) > limit and decision_models.enabled(config):
            started = time.monotonic()
            decided = self._decision_rank(
                db, eligible, questionnaire, message or query,
                sorted({code for codes in matched_on.values() for code in codes}),
                language, limit, config,
            )
            selection["latency_ms"] = round((time.monotonic() - started) * 1000)
            if decided:
                selection["method"] = "decision"
        if ai_service is not None:
            ai_service.last_strategy_selection = selection

        selected = None
        query_terms = self._terms(query)
        if not decided and (query_terms or scores_context):
            documents = [
                f"{row.keywords or ''} "
                f"{self._localized(db, row, 'name', language)} "
                f"{self._localized(db, row, 'recommended_when', language)}".strip()
                for row in eligible
            ]
            ranked = memory_embedder.rank(
                ai_service, f"{scores_context} {query}".strip(), documents, limit=limit
            )
            if ranked is not None:
                selected = [eligible[index] for index in ranked]

        if decided:
            selected = decided
        elif selected is None:
            # Il gating sui fattori e' gia' il filtro di pertinenza: le keyword qui
            # servono solo a ordinare, non a escludere (a differenza di StrategyMemory).
            candidates = [
                (
                    self._profile_rank(profile_alignment.get(row.id, {}))
                    + len(self._terms(row.keywords or "") & query_terms),
                    row,
                )
                for row in eligible
            ]
            candidates.sort(key=lambda item: item[0], reverse=True)
            selected = [row for _, row in candidates[:limit]]
        else:
            selected.sort(key=lambda row: self._profile_rank(profile_alignment.get(row.id, {})), reverse=True)

        result = []
        for row in selected:
            name = self._localized(db, row, "name", language)
            recommended = self._localized(db, row, "recommended_when", language)
            how = self._localized(db, row, "description", language)
            if not (name or how or recommended):
                continue
            result.append(
                {
                    "id": row.slug,
                    "name": name,
                    "recommended_when": recommended,
                    "description": how,
                    "advice_role": profile_alignment.get(row.id, {}).get("role", "primary"),
                    "matched_on": matched_on.get(row.id, []),
                    "profile_note": profile_alignment.get(row.id, {}).get("note", ""),
                }
            )
        return result

    def render_context(self, strategies: List[Dict[str, str]], language: str = "it") -> str:
        if not strategies:
            return ""
        lines = [
            "[CERTIFIED_STRATEGIES]",
            "## Strategie di apprendimento certificate",
            _SIDEBAR_INSTRUCTION.get((language or "").lower(), _SIDEBAR_INSTRUCTION["en"]),
            "Fonte autorizzata per consigli pratici, esercizi, piani d'azione e "
            "strategie di studio. Proponi solo queste strategie quando sono "
            "pertinenti; adattale alla situazione e non citarne l'identificatore. "
            "Se una strategia e' indicata come intervento principale, usala come "
            "base del piano pratico; se e' indicata come supporto, usala solo per "
            "valorizzare una risorsa e non trasformarla in problema.",
        ]
        for entry in strategies:
            parts = [f"- {entry['name'] or entry['id']}"]
            if entry.get("advice_role"):
                role = "intervento principale" if entry["advice_role"] == "primary" else "supporto/risorsa"
                parts.append(f"Ruolo: {role}")
            if entry.get("profile_note"):
                parts.append(f"Profilo: {entry['profile_note']}")
            if entry.get("recommended_when"):
                parts.append(f"Quando: {entry['recommended_when']}")
            if entry.get("description"):
                parts.append(f"Come: {entry['description']}")
            lines.append(" — ".join(parts))
        return "\n".join(lines)[:MAX_CERTIFIED_CONTEXT_CHARS]

    # --- helpers ---
    def _decision_rank(self, db, eligible, questionnaire, message, codes, language, limit, config):
        """Primi `limit` candidati per probabilita' della domanda Choice, senza "none"."""
        factors = (
            db.query(models.Factor)
            .filter(func.upper(models.Factor.instrument_code) == questionnaire)
            .all()
        ) if codes else []
        names = [localized(f, "label", language) or f.code for f in factors if f.code.upper() in codes]
        criteria = {
            row.slug: f"{self._localized(db, row, 'name', language)}. {self._localized(db, row, 'description', language)}"
            for row in eligible
        }
        criteria["none"] = "None of these strategies fits what the student describes."
        answers = decision_models.ask(
            config,
            {"pick": {
                "type": "choice",
                "instructions": "Which study strategy would help most with the difficulty the student describes in `student_message`?",
                "criteria": criteria,
            }},
            {"student_message": message, "salient_factors": ", ".join(names)},
        )
        probabilities = ((answers or {}).get("pick") or {}).get("probabilities")
        if not isinstance(probabilities, dict):
            return None
        by_slug = {row.slug: row for row in eligible}
        # "none" spesso vince il primo posto: non e' una strategia, fuori dalla classifica.
        ranked = sorted(
            (slug for slug, p in probabilities.items() if slug in by_slug and isinstance(p, (int, float))),
            key=lambda slug: probabilities[slug],
            reverse=True,
        )
        return [by_slug[slug] for slug in ranked[:limit]]

    def _factors_satisfied(self, row: models.CertifiedStrategy, salient: set[str]) -> bool:
        codes = {str(code).upper() for code in (row.factor_codes or []) if str(code).strip()}
        if not codes:
            return True
        if (row.match_mode or "any") == "all":
            return codes.issubset(salient)
        return bool(codes & salient)

    def _factor_tokens(self, text: str) -> set[str]:
        # Codici fattore: lettera/e + cifre + suffisso opzionale (C6, A2, T1, AD1,
        # C1r, A4r...). Match come token isolato; upper-case per confronto stabile.
        return {token.upper() for token in re.findall(r"\b[A-Za-z]{1,3}\d{1,2}[A-Za-z]?\b", text or "")}

    def _score_bands(self, questionnaire: str, scores_context: str) -> dict[str, dict[str, str]]:
        if questionnaire == 'QPCC':
            from .qpcc import CODES, INVERTED
            out = {}
            for code, raw in re.findall(r'\b([AVCM][1-3])\b[^\n\r0-9]{0,120}?([1-9])\s*/\s*9\b', scores_context or ''):
                if code not in CODES:
                    continue
                band = 'normal' if code == 'M2' else self._band_for_qsa_score('C1', 10 - int(raw) if code in INVERTED else int(raw))
                out[code] = {'score': raw, 'band': band, 'label_it': 'Orientamento all’io' if code == 'M2' else _BAND_LABELS['it'][band]}
            return out
        if questionnaire not in ("QSA", "QSAR") or not scores_context:
            return {}
        out: dict[str, dict[str, str]] = {}
        for code, raw_score in _SCORE_RE.findall(scores_context):
            code = code.upper()
            score = int(raw_score)
            band = self._band_for_qsa_score(code, score)
            out[code] = {"score": str(score), "band": band, "label_it": _BAND_LABELS["it"][band]}
        return out

    def _band_for_qsa_score(self, code: str, score: int) -> str:
        code_u = code.upper()
        inverted = _QSAR_INVERTED_CODES if code_u.endswith("R") else _QSA_INVERTED_CODES
        if code_u in inverted:
            if score <= 3:
                return "strength"
            if score <= 6:
                return "normal"
            return "growth"
        if score <= 3:
            return "growth"
        if score <= 6:
            return "adequate"
        return "strength"

    def _target_bands(self, db: Session, row: models.CertifiedStrategy, language: str) -> set[str]:
        text = self._localized(db, row, "recommended_when", language)
        return {band for band, pattern in _TARGET_BAND_PATTERNS.items() if pattern.search(text or "")}

    def _profile_alignment(
        self,
        db: Session,
        row: models.CertifiedStrategy,
        questionnaire: str,
        score_bands: dict[str, dict[str, str]],
        language: str,
    ) -> dict[str, str]:
        codes = [str(code).upper() for code in (row.factor_codes or []) if str(code).strip()]
        if questionnaire not in ("QSA", "QSAR", "QPCC") or not codes or not score_bands:
            return {"role": "primary", "note": ""}

        code_bands = {code: score_bands[code] for code in codes if code in score_bands}
        if not code_bands:
            return {"role": "primary", "note": ""}

        target_bands = self._target_bands(db, row, language)
        if target_bands and not any(info["band"] in target_bands for info in code_bands.values()):
            return {"role": "exclude", "note": ""}

        growth_codes = [code for code, info in code_bands.items() if info["band"] == "growth"]
        role = "primary" if growth_codes or "growth" in target_bands else "support"
        note = "; ".join(
            f"{code}={info['score']}/9 ({info['label_it']})" for code, info in sorted(code_bands.items())
        )
        if role == "primary" and growth_codes:
            note = f"{note}; target di intervento: {', '.join(sorted(growth_codes))}"
        elif role == "support":
            note = f"{note}; usare solo come risorsa di supporto"
        return {"role": role, "note": note}

    def _profile_rank(self, alignment: dict[str, str]) -> int:
        role = alignment.get("role")
        if role == "primary":
            return 100
        if role == "support":
            return 10
        return 0

    def _localized(
        self, db: Session, row: models.CertifiedStrategy, prefix: str, language: str
    ) -> str:
        """Testo nella lingua certificata richiesta, altrimenti italiano certificato."""
        lang = served_locale(
            db, "certified_strategy", row.slug, language or "it", fallbacks=("it",)
        )
        return (localized(row, prefix, lang) or "").strip() if lang else ""

    def _terms(self, text: str) -> set[str]:
        return set(re.findall(r"[A-Za-zÀ-ÿ0-9]{2,}", (text or "").casefold()))


certified_strategy_memory = CertifiedStrategyMemory()


# --- API pubblica riusata dal motore di skill ---------------------------------
# Il parsing dei punteggi e dei codici fattore resta qui: e' logica di dominio
# gia' testata. Il motore di skill la consuma da queste due funzioni invece di
# duplicare le regex.

def factor_tokens(text: str) -> set[str]:
    """Codici fattore citati nel testo (C6, A2, T1, C4r...), upper-case."""
    return certified_strategy_memory._factor_tokens(text)


def score_bands(questionnaire: str, scores_context: str) -> dict[str, str]:
    """Mappa codice -> banda (growth/adequate/normal/strength) per QSA/QSAr."""
    raw = certified_strategy_memory._score_bands((questionnaire or "").upper(), scores_context or "")
    return {code: info["band"] for code, info in raw.items()}
