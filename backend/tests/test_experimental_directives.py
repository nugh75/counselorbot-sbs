"""Interruttori delle istruzioni di prova: spenti non cambiano il prompt."""
from backend import experimental_directives as E


def test_off_by_default_and_unknown_keys_ignored():
    assert E.enabled({}) == [] and E.enabled({E.CONFIG_KEY: ""}) == []
    assert E.enabled({E.CONFIG_KEY: "nope, distress_first ,"}) == ["distress_first"]
    assert E.apply("BASE", []) == "BASE"


def test_enabled_directive_is_appended_once():
    out = E.apply("BASE\n", E.enabled({E.CONFIG_KEY: "distress_first,distress_first"}))
    assert out.startswith("BASE\n\nDISTRESS FIRST.") and out.count("DISTRESS FIRST.") == 1
