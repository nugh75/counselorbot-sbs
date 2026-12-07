"""Coda della risposta: blocchi di dati privati, recinti aperti, separatori e marcatori scritti
male restano fuori dal testo dello studente; il resto della risposta non cambia."""
import pytest

from backend.chat_logic import strip_trailing_debris


@pytest.mark.parametrize("raw,expected", [
    ("Domanda?\n\n---", "Domanda?"),
    ("Domanda?\n\n_", "Domanda?"),
    ("Domanda?\n\n[AVANZA_STEP]", "Domanda?"),
    ("Domanda?\n\n[recommendations]", "Domanda?"),
    ("Domanda?\n\n```json", "Domanda?"),
    ("Domanda?\n\n``````", "Domanda?"),
    ('Domanda?\n\n***\n\n```json\n{"recommendations": {"strategy": [{"kind": "strategy", "text": "x"}]}}\n```', "Domanda?"),
    ('Domanda?\n\n```json\n{"reading": {"question": "x"}, "strategy": [], "notes": []}\n```', "Domanda?"),
    ('Domanda?\n{"notes": [], "altro": 1}', "Domanda?"),
    ('{"reading": []}', ""),
    ('{{"kind": "hypothesis", "lens": "A1", "text": "x"}}', ""),
])
def test_trailing_debris_is_removed(raw, expected):
    assert strip_trailing_debris(raw) == expected


@pytest.mark.parametrize("text", [
    "Testo.\n\n```python\nprint(1)\n```",
    'Un esempio: {"nome": "Anna"} nel mezzo.',
    'Esempio:\n{"nome": "Anna"}',
    "Elenco:\n- uno\n- due",
    "Risposta normale.",
])
def test_ordinary_text_is_kept(text):
    assert strip_trailing_debris(text) == text
