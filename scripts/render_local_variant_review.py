#!/usr/bin/env python3
"""Write docs/prompts/varianti-canale-locale.md: each short variant beside its factory original.

Run from the repository root: python3 scripts/render_local_variant_review.py
The texts come from the code (backend/prompt_short_variants.py); the notes on what
was removed and the production lengths (read-only snapshot, 2026-12-04) live here.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.prompt_short_variants import SHORT_PROMPT_VARIANTS, _FACTORY  # noqa: E402

OUT = ROOT / "docs" / "prompts" / "varianti-canale-locale.md"

_INTRO_CUT = ("Le regole universali dell'introduzione ridotte a un paragrafo (elenco completo delle formule vietate, "
              "spiegazione estesa del ruolo del counselor); il flusso di benvenuto ridotto a 2-3 punti.")
REMOVED = {
    "counselorbot_chat_context": "Elenchi lunghi e ripetizioni: bibliografia dei percorsi Obiettivo, dettagli su versione essenziale, esempi di eventi, "
                                 "navigazione dell'introduzione e del catalogo, preferenze di input, cronologia delle bozze. Restano strumenti, termini, "
                                 "privacy della condivisione, limiti dell'AI e il rimando al riferimento vivo delle funzioni.",
    "site_chat_knowledge_card": "Descrizioni estese di QPCC (destinatari, durata, assenza di risposte giuste), di Savickas, IDEA, Evento e Obiettivo. "
                                "Restano tutti i codici e i nomi dei fattori, le scale invertite e l'elenco degli strumenti senza punteggi.",
    "prompt_counselorbot_chat_studente": "Elenco dettagliato degli argomenti e le regole comuni di grounding riscritte in forma breve (stesse regole).",
    "prompt_counselorbot_chat_docente": "Elenco dettagliato degli argomenti e le regole comuni di grounding riscritte in forma breve (stesse regole); "
                                        "tolta la frase sui permessi dei cataloghi (resta nel contesto della piattaforma).",
    "prompt_site_chat_studente": "Regole comuni di grounding riscritte in forma breve (stesse regole).",
    "prompt_site_chat_docente": "Elenco degli strumenti (resta nella scheda strumenti) e regole comuni riscritte in forma breve.",
    "prompt_idea_focus": "Motivazioni delle regole (perché una sola domanda, perché nominare il problema), divieto di frasi di apertura in forma estesa. "
                         "Restano una domanda per turno, blocco `idea` finale, piano numerato a chiusura, [OPEN FIRST].",
    "prompt_qpcs_analysis": "Spiegazioni sul ritmo per area e sul rispetto della guida dello studente in forma estesa; il prefisso «Pellerey.». "
                            "Restano autovalutazione, una domanda per turno, niente consigli, marcatore [[AVANZA_STEP]].",
    "prompt_qpcc_factor": "Durata, destinatari, numero di item e l'elenco completo delle formule vietate. "
                          "Restano le dieci scale, la lettura come ipotesi, la tabella e il divieto di consigli.",
    "prompt_obiettivo_interview": "Riferimenti bibliografici estesi, esempi di risposta, regole su ripetizione e apertura di passo. "
                                  "Restano una domanda per turno, obiettivo della persona, marcatore [[AVANZA_STEP]].",
    "prompt_qsar_second_level": "Esempi di interazione tra fattori e spiegazioni estese dei blocchi; i blocchi restano con le stesse etichette.",
    "prompt_second_level": "Esempi di interazione tra fattori e indicazioni stilistiche estese; i blocchi restano con le stesse etichette.",
}
# Production values (characters), read-only snapshot taken by the Timoniere on 2026-12-04.
PRODUCTION = {
    "counselorbot_chat_context": 8500, "prompt_obbdocenza_intro": 3624, "prompt_obbstudio_intro": 3578,
    "prompt_idea_focus": 3473, "prompt_counselorbot_chat_studente": 3208, "prompt_counselorbot_chat_docente": 3163,
    "prompt_qpcs_analysis": 2684, "prompt_second_level": 2397, "prompt_qsar_second_level": 2247,
}
WITHOUT_VARIANT = {
    "prompt_ztpi_factor": (2456, "fabbrica 1051 caratteri, sotto la soglia: nessuna variante; il valore di produzione è personalizzato e "
                                  "il canale locale lo riceve intero"),
    "prompt_qap_factor": (2227, "fabbrica 1277 caratteri, sotto la soglia: nessuna variante; il valore di produzione è personalizzato e "
                                 "il canale locale lo riceve intero"),
    "prompt_meta_QSA_sl-selfcontrol": (2413, "meta prompt: il livello Ristretto lo omette già (meta = no), nessuna variante necessaria"),
}


def _production(key: str) -> str:
    if key not in PRODUCTION:
        return "non rilevato nello snapshot (sotto i prompt più lunghi): da confrontare in Salute dei prompt."
    if PRODUCTION[key] == len(_FACTORY[key]):
        return f"{PRODUCTION[key]} caratteri, uguale alla fabbrica."
    return (f"**{PRODUCTION[key]} caratteri, diverso dalla fabbrica ({len(_FACTORY[key])})**: valore probabilmente personalizzato; "
            "la variante parte dal testo di fabbrica e potrebbe non riflettere la personalizzazione.")


def render() -> str:
    lines = [
        "# Varianti corte del canale locale — revisione",
        "",
        "Generato da `scripts/render_local_variant_review.py` (non modificare a mano). Testi: `backend/prompts/ristretto/` "
        "e `backend/prompt_short_variants.py`. Ogni variante entra nel DB come `<chiave>__level_ristretto` solo se manca; "
        "un valore già salvato (anche vuoto) o una vecchia riga `__short` non vengono mai toccati. "
        "La usano solo i modelli del canale locale (Ollama, llama.cpp) al livello Ristretto; le API ricevono il testo originale.",
        "",
        "Lingua: tutte le varianti sono in inglese, come ogni prompt AI (regola dell'utente). Lo snapshot di produzione "
        "riporta solo le lunghezze, non la lingua: se un valore DB attuale fosse in italiano, la variante resta comunque "
        "in inglese. I testi rivolti agli studenti restano nelle loro lingue.",
        "",
        "## Riepilogo",
        "",
        "| Chiave | Fabbrica | Corta | % | Produzione |",
        "|---|---:|---:|---:|---|",
    ]
    for key in sorted(SHORT_PROMPT_VARIANTS):
        original, short = _FACTORY[key], SHORT_PROMPT_VARIANTS[key]
        prod = PRODUCTION.get(key)
        flag = "—" if prod is None else (f"{prod} =" if prod == len(original) else f"{prod} ≠")
        lines.append(f"| `{key}` | {len(original)} | {len(short)} | {100 * len(short) / len(original):.0f}% | {flag} |")
    lines += ["", "Prompt lunghi senza variante:", ""]
    lines += [f"- `{key}` (produzione {size}): {why}." for key, (size, why) in WITHOUT_VARIANT.items()]
    for key in sorted(SHORT_PROMPT_VARIANTS):
        original, short = _FACTORY[key], SHORT_PROMPT_VARIANTS[key]
        lines += [
            "", f"## `{key}`", "",
            f"- Lunghezza: {len(original)} → {len(short)} caratteri ({100 * len(short) / len(original):.0f}%).",
            f"- Produzione: {_production(key)}",
            f"- Tolto: {REMOVED.get(key, _INTRO_CUT)}",
            "", "Originale (fabbrica):", "", "````text", original, "````",
            "", "Corta (canale locale):", "", "````text", short, "````",
        ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(), encoding="utf-8")
    print(OUT.relative_to(ROOT))
