"""Multilingual guided-step labels.

The Italian label lives in `guided_steps.label` (base value); every other
language lives in the `guided_steps.label_i18n` JSON column ({lang: label}).
`/qsa/guided-ui-texts?lang=XX` resolves label_i18n[lang] with fallback to the
Italian base label.

Keys are the guided_steps primary keys (globally unique across questionnaires).
Seeding is idempotent and only fills languages that are still missing, so
admin-customised translations are never overwritten.
"""

import re
from typing import Dict

from .obiettivo_layout import PREFIXES as OBIETTIVO_PREFIXES
from .obiettivo_layout import current_label
from .obiettivo_layout import step_labels as obiettivo_step_labels

SECONDARY_LANGS = ["en", "es", "fr", "de", "sv"]

_STEP_ORDINAL_PREFIX = re.compile(
    r"^\s*(?:\d{1,3}(?:\.\d{1,3})+|\d{1,3}[.)]|\d{1,3}\s*[-–—:])\s*"
)


def strip_step_ordinal(label: str) -> str:
    """Remove a legacy ordinal prefix from a student-facing step label."""
    if not label:
        return label
    cleaned = _STEP_ORDINAL_PREFIX.sub("", label, count=1).strip()
    return cleaned or label.strip()

STEP_LABEL_I18N: Dict[str, Dict[str, str]] = {
    # --- QSA ---
    "intro": {
        "en": "0. Introduction", "es": "0. Presentación", "fr": "0. Présentation",
        "de": "0. Vorstellung", "sv": "0. Presentation",
    },
    "cognitive": {
        "en": "1. Cognitive Factors", "es": "1. Factores Cognitivos", "fr": "1. Facteurs Cognitifs",
        "de": "1. Kognitive Faktoren", "sv": "1. Kognitiva faktorer",
    },
    "affective": {
        "en": "2. Affective Factors", "es": "2. Factores Afectivos", "fr": "2. Facteurs Affectifs",
        "de": "2. Affektive Faktoren", "sv": "2. Affektiva faktorer",
    },
    "sl-elaboration": {
        "en": "3. Elaboration and Organisation", "es": "3. Elaboración y Organización",
        "fr": "3. Élaboration et Organisation", "de": "3. Verarbeitung und Organisation",
        "sv": "3. Bearbetning och organisation",
    },
    "sl-selfcontrol": {
        "en": "4. Self-control", "es": "4. Autocontrol", "fr": "4. Autocontrôle",
        "de": "4. Selbstkontrolle", "sv": "4. Självkontroll",
    },
    "sl-motivation": {
        "en": "5. Motivation", "es": "5. Motivación", "fr": "5. Motivation",
        "de": "5. Motivation", "sv": "5. Motivation",
    },
    "sl-emotions": {
        "en": "6. Emotional Management", "es": "6. Gestión Emocional", "fr": "6. Gestion Émotionnelle",
        "de": "6. Emotionsregulation", "sv": "6. Känslohantering",
    },
    "sl-attribution": {
        "en": "7. Attributional Style", "es": "7. Estilo Atribucional", "fr": "7. Style d'Attribution",
        "de": "7. Attributionsstil", "sv": "7. Attributionsstil",
    },
    "sl-social": {
        "en": "8. Social Dimension", "es": "8. Dimensión Social", "fr": "8. Dimension Sociale",
        "de": "8. Soziale Dimension", "sv": "8. Social dimension",
    },
    "sl-synthesis": {
        "en": "9. Integrated Synthesis", "es": "9. Síntesis Integrada",
        "fr": "9. Synthèse Intégrée", "de": "9. Integrierte Synthese",
        "sv": "9. Integrerad syntes",
    },
    # --- QSAr ---
    "qsar-intro": {
        "en": "0. Introduction", "es": "0. Presentación", "fr": "0. Présentation",
        "de": "0. Vorstellung", "sv": "0. Presentation",
    },
    "qsar-cognitive": {
        "en": "1. Cognitive Factors", "es": "1. Factores Cognitivos", "fr": "1. Facteurs Cognitifs",
        "de": "1. Kognitive Faktoren", "sv": "1. Kognitiva faktorer",
    },
    "qsar-affective": {
        "en": "2. Affective Factors", "es": "2. Factores Afectivos", "fr": "2. Facteurs Affectifs",
        "de": "2. Affektive Faktoren", "sv": "2. Affektiva faktorer",
    },
    "qsar-processing": {
        "en": "3. Elaboration and Organisation", "es": "3. Elaboración y Organización",
        "fr": "3. Élaboration et Organisation", "de": "3. Verarbeitung und Organisation",
        "sv": "3. Bearbetning och organisation",
    },
    "qsar-selfcontrol": {
        "en": "4. Self-regulation and Attention", "es": "4. Autorregulación y Atención",
        "fr": "4. Autorégulation et Attention", "de": "4. Selbstregulation und Aufmerksamkeit",
        "sv": "4. Självreglering och uppmärksamhet",
    },
    "qsar-motivation": {
        "en": "5. Motivation and Competence", "es": "5. Motivación y Competencia",
        "fr": "5. Motivation et Compétence", "de": "5. Motivation und Kompetenz",
        "sv": "5. Motivation och kompetens",
    },
    "qsar-emotions": {
        "en": "6. Emotional Management", "es": "6. Gestión Emocional", "fr": "6. Gestion Émotionnelle",
        "de": "6. Emotionsregulation", "sv": "6. Känslohantering",
    },
    "qsar-attributions": {
        "en": "7. Causal Attributions", "es": "7. Atribuciones Causales", "fr": "7. Attributions Causales",
        "de": "7. Kausalattributionen", "sv": "7. Kausala attributioner",
    },
    "qsar-synthesis": {
        "en": "8. Integrated Synthesis", "es": "8. Síntesis Integrada",
        "fr": "8. Synthèse Intégrée", "de": "8. Integrierte Synthese",
        "sv": "8. Integrerad syntes",
    },
    # --- ZTPI (the "T1 - " code prefixes are stripped for students by the endpoint sanitizer) ---
    "ztpi-intro": {
        "en": "0. Introduction", "es": "0. Presentación", "fr": "0. Présentation",
        "de": "0. Vorstellung", "sv": "0. Presentation",
    },
    "ztpi-t1": {
        "en": "1. T1 - Negative Past", "es": "1. T1 - Pasado Negativo", "fr": "1. T1 - Passé Négatif",
        "de": "1. T1 - Negative Vergangenheit", "sv": "1. T1 - Negativt förflutet",
    },
    "ztpi-t2": {
        "en": "2. T2 - Positive Past", "es": "2. T2 - Pasado Positivo", "fr": "2. T2 - Passé Positif",
        "de": "2. T2 - Positive Vergangenheit", "sv": "2. T2 - Positivt förflutet",
    },
    "ztpi-t3": {
        "en": "3. T3 - Hedonistic Present", "es": "3. T3 - Presente Hedonista",
        "fr": "3. T3 - Présent Hédoniste", "de": "3. T3 - Hedonistische Gegenwart",
        "sv": "3. T3 - Hedonistisk nutid",
    },
    "ztpi-t4": {
        "en": "4. T4 - Fatalistic Present", "es": "4. T4 - Presente Fatalista",
        "fr": "4. T4 - Présent Fataliste", "de": "4. T4 - Fatalistische Gegenwart",
        "sv": "4. T4 - Fatalistisk nutid",
    },
    "ztpi-t5": {
        "en": "5. T5 - Future", "es": "5. T5 - Futuro", "fr": "5. T5 - Futur",
        "de": "5. T5 - Zukunft", "sv": "5. T5 - Framtid",
    },
    "ztpi-btp": {
        "en": "6. Balanced Time Perspective", "es": "6. Perfil Temporal Equilibrado",
        "fr": "6. Profil Temporel Équilibré", "de": "6. Ausgewogene Zeitperspektive",
        "sv": "6. Balanserat tidsperspektiv",
    },
    # --- SAVICKAS ---
    "savickas-intro": {
        "en": "0. Introduction", "es": "0. Presentación", "fr": "0. Présentation",
        "de": "0. Vorstellung", "sv": "0. Presentation",
    },
    "savickas-patto": {
        "en": "0. Collaboration Agreement", "es": "0. Pacto de Colaboración",
        "fr": "0. Pacte de Collaboration", "de": "0. Kooperationsvereinbarung",
        "sv": "0. Samarbetsöverenskommelse",
    },
    "savickas-q1": {
        "en": "1. Role Models", "es": "1. Modelos de Rol", "fr": "1. Modèles de Rôle",
        "de": "1. Rollenvorbilder", "sv": "1. Förebilder",
    },
    "savickas-q2": {
        "en": "2. Favourite Media", "es": "2. Medios Favoritos", "fr": "2. Médias Préférés",
        "de": "2. Lieblingsmedien", "sv": "2. Favoritmedier",
    },
    "savickas-q3": {
        "en": "3. Favourite Story", "es": "3. Historia Favorita", "fr": "3. Histoire Préférée",
        "de": "3. Lieblingsgeschichte", "sv": "3. Favoritberättelse",
    },
    "savickas-q4": {
        "en": "4. Personal Motto", "es": "4. Lema Personal", "fr": "4. Devise Personnelle",
        "de": "4. Persönliches Motto", "sv": "4. Personligt motto",
    },
    "savickas-q5": {
        "en": "5. Early Recollections", "es": "5. Recuerdos Tempranos", "fr": "5. Souvenirs Précoces",
        "de": "5. Frühe Erinnerungen", "sv": "5. Tidiga minnen",
    },
    "savickas-final": {
        "en": "6. Narrative Synthesis and Action Plan", "es": "6. Síntesis Narrativa y Plan de Acción",
        "fr": "6. Synthèse Narrative et Plan d'Action", "de": "6. Narrative Synthese und Aktionsplan",
        "sv": "6. Narrativ syntes och handlingsplan",
    },
    # --- QPCS (detailed path) ---
    "qpcs-intro": {
        "en": "0. Collaboration Agreement", "es": "0. Pacto de Colaboración",
        "fr": "0. Pacte de Collaboration", "de": "0. Kooperationsvereinbarung",
        "sv": "0. Samarbetsöverenskommelse",
    },
    "qpcs-emozioni": {
        "en": "2. Managing Emotions", "es": "2. Gestión de las Emociones",
        "fr": "2. Gestion des Émotions", "de": "2. Umgang mit Emotionen",
        "sv": "2. Känslohantering",
    },
    "qpcs-comunicazione": {
        "en": "3. Communication Competence", "es": "3. Competencia Comunicativa",
        "fr": "3. Compétence Communicative", "de": "3. Kommunikative Kompetenz",
        "sv": "3. Kommunikativ kompetens",
    },
    "qpcs-volizione": {
        "en": "4. Will and Perseverance", "es": "4. Voluntad y Perseverancia",
        "fr": "4. Volonté et Persévérance", "de": "4. Wille und Ausdauer",
        "sv": "4. Vilja och uthållighet",
    },
    "qpcs-apprendimento": {
        "en": "5. Strategies and Collaboration", "es": "5. Estrategias y Colaboración",
        "fr": "5. Stratégies et Collaboration", "de": "5. Strategien und Zusammenarbeit",
        "sv": "5. Strategier och samarbete",
    },
    "qpcs-fiducia": {
        "en": "6. Confidence and Life Project", "es": "6. Confianza y Proyecto de Vida",
        "fr": "6. Confiance et Projet de Vie", "de": "6. Zuversicht und Lebensplan",
        "sv": "6. Tillit och livsprojekt",
    },
    "qpcs-sintesi": {
        "en": "7. Synthesis and Action Plan", "es": "7. Síntesis y Plan de Acción",
        "fr": "7. Synthèse et Plan d'Action", "de": "7. Synthese und Aktionsplan",
        "sv": "7. Syntes och handlingsplan",
    },
    # QPCS compact defaults (fresh installs only)
    "qpcs-welcome": {
        "en": "0. Introduction", "es": "0. Presentación", "fr": "0. Présentation",
        "de": "0. Vorstellung", "sv": "0. Presentation",
    },
    "qpcs-factors": {
        "en": "1. Competence Analysis", "es": "1. Análisis de las Competencias",
        "fr": "1. Analyse des Compétences", "de": "1. Kompetenzanalyse",
        "sv": "1. Kompetensanalys",
    },
    # --- QPCC (detailed path) ---
    "qpcc-intro": {
        "en": "0. Collaboration Agreement", "es": "0. Pacto de Colaboración",
        "fr": "0. Pacte de Collaboration", "de": "0. Kooperationsvereinbarung",
        "sv": "0. Samarbetsöverenskommelse",
    },
    'qpcc-comunicazione': {'en': '2. Public speaking anxiety', 'es': '2. Ansiedad al hablar en público', 'fr': '2. Anxiété de parler en public', 'de': '2. Angst vor öffentlichem Sprechen', 'sv': '2. Oro inför att tala inför publik'},
    'qpcc-controllo': {'en': '3. Insecurity and inadequacy', 'es': '3. Inseguridad e inadecuación', 'fr': '3. Insécurité et inadéquation', 'de': '3. Unsicherheit und Unzulänglichkeit', 'sv': '3. Osäkerhet och otillräcklighet'},
    'qpcc-volizione': {'en': '4. Volitional dimension', 'es': '4. Dimensión volitiva', 'fr': '4. Dimension volitive', 'de': '4. Volitionale Dimension', 'sv': '4. Viljemässig dimension'},
    'qpcc-elaborazione': {'en': '5. Cognitive dimension', 'es': '5. Dimensión cognitiva', 'fr': '5. Dimension cognitive', 'de': '5. Kognitive Dimension', 'sv': '5. Kognitiv dimension'},
    'qpcc-convinzioni': {'en': '6. Motivational dimension', 'es': '6. Dimensión motivacional', 'fr': '6. Dimension motivationnelle', 'de': '6. Motivationale Dimension', 'sv': '6. Motivationsmässig dimension'},
    "qpcc-sintesi": {
        "en": "7. Synthesis and Action Plan", "es": "7. Síntesis y Plan de Acción",
        "fr": "7. Synthèse et Plan d'Action", "de": "7. Synthese und Aktionsplan",
        "sv": "7. Syntes och handlingsplan",
    },
    # QPCC compact defaults (fresh installs only)
    "qpcc-welcome": {
        "en": "0. Introduction", "es": "0. Presentación", "fr": "0. Présentation",
        "de": "0. Vorstellung", "sv": "0. Presentation",
    },
    "qpcc-factors": {
        "en": "1. Analysis of Competences and Beliefs", "es": "1. Análisis de Competencias y Convicciones",
        "fr": "1. Analyse des Compétences et Convictions", "de": "1. Analyse von Kompetenzen und Überzeugungen",
        "sv": "1. Analys av kompetenser och föreställningar",
    },
    # --- QAP (detailed path) ---
    "qap-intro": {
        "en": "0. Collaboration Agreement", "es": "0. Pacto de Colaboración",
        "fr": "0. Pacte de Collaboration", "de": "0. Kooperationsvereinbarung",
        "sv": "0. Samarbetsöverenskommelse",
    },
    "qap-preoccupazione": {
        "en": "2. Future Orientation", "es": "2. Orientación al Futuro",
        "fr": "2. Orientation vers l'Avenir", "de": "2. Zukunftsorientierung",
        "sv": "2. Framtidsorientering",
    },
    "qap-controllo": {
        "en": "3. Control and Autonomy", "es": "3. Control y Autonomía",
        "fr": "3. Contrôle et Autonomie", "de": "3. Kontrolle und Autonomie",
        "sv": "3. Kontroll och autonomi",
    },
    "qap-curiosita": {
        "en": "4. Curiosity and Exploration", "es": "4. Curiosidad y Exploración",
        "fr": "4. Curiosité et Exploration", "de": "4. Neugier und Erkundung",
        "sv": "4. Nyfikenhet och utforskande",
    },
    "qap-fiducia": {
        "en": "5. Confidence and Problem Solving", "es": "5. Confianza y Resolución de Problemas",
        "fr": "5. Confiance et Résolution de Problèmes", "de": "5. Zuversicht und Problemlösen",
        "sv": "5. Tillit och problemlösning",
    },
    "qap-sintesi": {
        "en": "6. Synthesis and Action Plan", "es": "6. Síntesis y Plan de Acción",
        "fr": "6. Synthèse et Plan d'Action", "de": "6. Synthese und Aktionsplan",
        "sv": "6. Syntes och handlingsplan",
    },
    # QAP compact defaults (fresh installs only)
    "qap-welcome": {
        "en": "0. Introduction", "es": "0. Presentación", "fr": "0. Présentation",
        "de": "0. Vorstellung", "sv": "0. Presentation",
    },
    "qap-factors": {
        "en": "1. Resource Analysis", "es": "1. Análisis de los Recursos",
        "fr": "1. Analyse des Ressources", "de": "1. Ressourcenanalyse",
        "sv": "1. Resursanalys",
    },
    # --- Idea ---
    "idea-intro": {
        "en": "What we are talking about", "es": "De qué hablamos",
        "fr": "De quoi parlons-nous", "de": "Worum es geht",
        "sv": "Vad vi talar om",
    },
    "idea-statement": {
        "en": "The idea in one sentence", "es": "La idea en una frase",
        "fr": "L'idée en une phrase", "de": "Die Idee in einem Satz",
        "sv": "Idén i en mening",
    },
    "idea-assumptions": {
        "en": "What I take for granted", "es": "Qué doy por sentado",
        "fr": "Ce que je tiens pour acquis", "de": "Was ich voraussetze",
        "sv": "Vad jag tar för givet",
    },
    "idea-evidence": {
        "en": "What I am basing this on", "es": "En qué me baso",
        "fr": "Sur quoi je m'appuie", "de": "Worauf ich mich stütze",
        "sv": "Vad jag bygger på",
    },
    "idea-alternatives": {
        "en": "How else it could be seen", "es": "Cómo podría verse de otro modo",
        "fr": "Comment le voir autrement", "de": "Wie man es anders sehen könnte",
        "sv": "Hur det kan ses annorlunda",
    },
    "idea-implications": {
        "en": "Where it leads", "es": "Adónde lleva",
        "fr": "Où cela mène", "de": "Wohin es führt",
        "sv": "Vart det leder",
    },
    "idea-question": {
        "en": "Is it the right question?", "es": "¿Es la pregunta correcta?",
        "fr": "Est-ce la bonne question ?", "de": "Ist es die richtige Frage?",
        "sv": "Är det rätt fråga?",
    },
    "idea-synthesis": {
        "en": "Map and next step", "es": "Mapa y próximo paso",
        "fr": "Carte et prochaine étape", "de": "Karte und nächster Schritt",
        "sv": "Karta och nästa steg",
    },
}


# --- EVENTO_STUDIO / EVENTO_PROFESSIONALE: stesso percorso, stesse etichette ---
_EVENTO_STEP_LABELS: Dict[str, Dict[str, str]] = {
    "intro": {
        "en": "0. Introduction", "es": "0. Presentación", "fr": "0. Présentation",
        "de": "0. Vorstellung", "sv": "0. Presentation",
    },
    "patto": {
        "en": "0. Collaboration Agreement", "es": "0. Pacto de Colaboración",
        "fr": "0. Pacte de Collaboration", "de": "0. Kooperationsvereinbarung",
        "sv": "0. Samarbetsöverenskommelse",
    },
    "evento": {
        "en": "1. The event", "es": "1. El evento", "fr": "1. L’événement",
        "de": "1. Das Ereignis", "sv": "1. Händelsen",
    },
    "fatto": {
        "en": "2. What happened", "es": "2. Lo que pasó", "fr": "2. Ce qui s’est passé",
        "de": "2. Was geschah", "sv": "2. Vad som hände",
    },
    "funzionato": {
        "en": "3. What worked", "es": "3. Lo que funcionó", "fr": "3. Ce qui a fonctionné",
        "de": "3. Was funktioniert hat", "sv": "3. Det som fungerade",
    },
    "criticita": {
        "en": "4. What did not work", "es": "4. Lo que no funcionó", "fr": "4. Ce qui n’a pas fonctionné",
        "de": "4. Was nicht funktioniert hat", "sv": "4. Det som inte fungerade",
    },
    "rilettura": {
        "en": "5. A second look", "es": "5. Una segunda mirada", "fr": "5. Un second regard",
        "de": "5. Ein zweiter Blick", "sv": "5. En andra blick",
    },
    "prossima": {
        "en": "6. Next time", "es": "6. La próxima vez", "fr": "6. La prochaine fois",
        "de": "6. Beim nächsten Mal", "sv": "6. Nästa gång",
    },
    "final": {
        "en": "7. Summary of the event", "es": "7. Síntesis del evento", "fr": "7. Synthèse de l’événement",
        "de": "7. Zusammenfassung des Ereignisses", "sv": "7. Sammanfattning av händelsen",
    },
}
for _prefix in ("evstudio", "evprof"):
    for _suffix, _labels in _EVENTO_STEP_LABELS.items():
        STEP_LABEL_I18N[f"{_prefix}-{_suffix}"] = dict(_labels)


# --- FUTURO: «Pensare il futuro», sette passi ---
_FUTURO_STEP_LABELS: Dict[str, Dict[str, str]] = {
    "patto": {
        "en": "0. Agreement", "es": "0. Pacto", "fr": "0. Pacte",
        "de": "0. Vereinbarung", "sv": "0. Överenskommelse",
    },
    "accende": {
        "en": "1. What lights me up", "es": "1. Lo que me enciende", "fr": "1. Ce qui m’anime",
        "de": "1. Was mich begeistert", "sv": "1. Det som tänder mig",
    },
    "sguardo": {
        "en": "2. How I look at the future", "es": "2. Cómo miro el futuro", "fr": "2. Comment je regarde l’avenir",
        "de": "2. Wie ich auf die Zukunft schaue", "sv": "2. Hur jag ser på framtiden",
    },
    "riconosco": {
        "en": "3. Do I recognise myself?", "es": "3. ¿Me reconozco?", "fr": "3. Est-ce que je me reconnais ?",
        "de": "3. Erkenne ich mich wieder?", "sv": "3. Känner jag igen mig?",
    },
    "mondo": {
        "en": "4. The world I would like", "es": "4. El mundo que querría", "fr": "4. Le monde que je voudrais",
        "de": "4. Die Welt, die ich mir wünsche", "sv": "4. Världen jag skulle vilja ha",
    },
    "scenari": {
        "en": "5. Three possible futures", "es": "5. Tres futuros posibles", "fr": "5. Trois avenirs possibles",
        "de": "5. Drei mögliche Zukünfte", "sv": "5. Tre möjliga framtider",
    },
    "passo": {
        "en": "6. A first step", "es": "6. Un primer paso", "fr": "6. Un premier pas",
        "de": "6. Ein erster Schritt", "sv": "6. Ett första steg",
    },
}
for _suffix, _labels in _FUTURO_STEP_LABELS.items():
    STEP_LABEL_I18N[f"futuro-{_suffix}"] = dict(_labels)


# --- OBIETTIVO_STUDIO / OBIETTIVO_DOCENZA: fasi d'azione, per strumento ---
# Studio parla in prima persona, Docenza dei destinatari: le etichette vivono in
# obiettivo_layout insieme alla lettura delle etichette di fabbrica precedenti.
for _prefix in OBIETTIVO_PREFIXES.values():
    for _suffix, _labels in obiettivo_step_labels(_prefix).items():
        STEP_LABEL_I18N[f"{_prefix}-{_suffix}"] = {lang: text for lang, text in _labels.items() if lang != "it"}


def resolve_step_label(step, lang: str) -> str:
    """Return the localized label for a GuidedStep, falling back to the Italian base.

    A factory label that was later renamed reads as its current version; a label
    written by an administrator is returned as it is.
    """
    if lang and lang != "it" and step.label_i18n:
        localized = step.label_i18n.get(lang)
        if localized:
            return current_label(step.id, localized)
    return current_label(step.id, step.label)


def seed_step_label_i18n(db, models) -> int:
    """Fill missing label_i18n translations for existing guided steps (idempotent)."""
    updated = 0
    for step in db.query(models.GuidedStep).all():
        translations = STEP_LABEL_I18N.get(step.id)
        if not translations:
            continue
        current = dict(step.label_i18n or {})
        missing = {lang: text for lang, text in translations.items() if lang not in current}
        if missing:
            current.update(missing)
            step.label_i18n = current
            updated += 1
    if updated:
        db.commit()
    return updated
