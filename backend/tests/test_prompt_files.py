"""Test dei testi di prompt tenuti come file in `backend/prompts/`.

I default di fabbrica sono file `.md`, uno per prompt, caricati da
`prompt_config._text`. Qui si controlla che codice e cartella restino
allineati: un file rinominato o cancellato romperebbe l'import dell'app
all'avvio, e un file orfano e' testo che nessuno serve piu'.

Test puri: nessun database.

Eseguibile senza pytest:
    docker exec counselorbot_backend python -m backend.tests.test_prompt_files
"""
import re
from pathlib import Path

from backend import prompt_config

PROMPTS_DIR = Path(prompt_config.__file__).parent / "prompts"
SOURCE = Path(prompt_config.__file__).read_text(encoding="utf-8")
REFERENCED = set(re.findall(r'_text\("([a-z0-9_]+)"\)', SOURCE))
# I file del percorso Obiettivo sono referenziati per nome in dizionari
# (`_OBIETTIVO_STEP_FILE_NAMES`, `_OBIETTIVO_STEP_VARIANTS`), non con una
# chiamata letterale a `_text`: nessuno di quei nomi deve risultare orfano.
for _name in getattr(prompt_config, "_OBIETTIVO_STEP_FILE_NAMES", {}).values():
    REFERENCED.add(_name)
for _mapping in getattr(prompt_config, "_OBIETTIVO_STEP_VARIANTS", {}).values():
    REFERENCED.update(_mapping.values())
for _name in getattr(prompt_config, "_FUTURO_STEP_FILES", {}).values():
    REFERENCED.add(_name)


def test_every_referenced_prompt_file_exists():
    missing = sorted(name for name in REFERENCED if not (PROMPTS_DIR / f"{name}.md").exists())
    assert not missing, f"file di prompt mancanti: {missing}"


def test_no_orphan_prompt_files():
    on_disk = {path.stem for path in PROMPTS_DIR.glob("*.md")}
    orphans = sorted(on_disk - REFERENCED)
    assert not orphans, f"file di prompt non usati da nessuno: {orphans}"


def test_no_prompt_file_is_empty():
    empty = sorted(p.name for p in PROMPTS_DIR.glob("*.md") if not p.read_text(encoding="utf-8").strip())
    assert not empty, f"file di prompt vuoti: {empty}"


def test_loaded_text_keeps_no_trailing_newline():
    """`_text` toglie l'a capo finale: gli spazi di raccordo stanno nel codice."""
    for name in sorted(REFERENCED):
        loaded = prompt_config._text(name)
        assert loaded == loaded.rstrip("\n"), f"{name}: a capo finale non rimosso"
        assert loaded.strip(), f"{name}: testo vuoto"


def test_every_guided_step_has_a_prompt():
    """I prompt degli step arrivano dai file: nessuno puo' restare vuoto.

    Le chiavi di `configs` non sono incluse: alcune nascono apposta senza testo
    (i `prompt_meta_*` e `pqbl_model`, riempiti dall'admin quando servono).
    """
    step_lists = (
        prompt_config.DEFAULT_GUIDED_STEPS,
        prompt_config.DEFAULT_QSAR_GUIDED_STEPS,
        prompt_config.DEFAULT_ZTPI_GUIDED_STEPS,
        prompt_config.DEFAULT_SAVICKAS_GUIDED_STEPS,
        prompt_config.DEFAULT_IDEA_GUIDED_STEPS,
        prompt_config.DEFAULT_EVENTO_STUDIO_GUIDED_STEPS,
        prompt_config.DEFAULT_EVENTO_PROFESSIONALE_GUIDED_STEPS,
        prompt_config.DEFAULT_FUTURO_GUIDED_STEPS,
        prompt_config.DEFAULT_QPCS_GUIDED_STEPS,
        prompt_config.DEFAULT_QPCC_GUIDED_STEPS,
        prompt_config.DEFAULT_QAP_GUIDED_STEPS,
        prompt_config.DEFAULT_OBIETTIVO_STUDIO_GUIDED_STEPS,
        prompt_config.DEFAULT_OBIETTIVO_DOCENZA_GUIDED_STEPS,
    )
    for steps in step_lists:
        for step in steps:
            assert (step.get("prompt") or "").strip(), f"step senza prompt: {step['id']}"


def test_factor_prompts_close_without_a_question():
    """#1201: QSA and QPCC factor readings tie the reading back without asking.

    The old [ANCHOR] example questions were removed; the new anchor keeps the
    tie-back but explicitly forbids a question.
    """
    defaults = {row["key"]: row.get("default", "") for row in prompt_config.ALL_CONFIG_TEXT_DEFINITIONS}
    for key in ("prompt_factor", "prompt_qpcc_factor"):
        assert "[ANCHOR]" in defaults[key], f"{key}: nuovo [ANCHOR] assente"
        assert "without a question" in defaults[key], f"{key}: l'ancora chiede ancora"
        assert "does not ask" in defaults[key], f"{key}: l'ancora chiede ancora"
    for key in ("prompt_qsar_factor", "prompt_ztpi_factor",
                "prompt_qpcs_factor", "prompt_qap_factor"):
        assert "[ANCHOR]" not in defaults[key], f"{key}: [ANCHOR] fuori scope"


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for test in tests:
        try:
            test()
            print(f"ok   {test.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL {test.__name__}: {exc}")
        except Exception as exc:
            failed += 1
            print(f"ERROR {test.__name__}: {type(exc).__name__}: {exc}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    raise SystemExit(1 if failed else 0)
