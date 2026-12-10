import importlib.util
import sys
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    'simulate_conversations', Path(__file__).resolve().parents[1] / 'simulate_conversations.py')
sim = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = sim
spec.loader.exec_module(sim)


class SimulateConversationsTests(unittest.TestCase):
    def test_self_test(self):
        self.assertEqual(sim.self_test(), 0)

    def test_neutral_italian_reply_is_clean(self):
        c = sim.turn_checks("Il fattore misura quanto organizzi lo studio. Ti torna questa spiegazione?",
                            None, "it", "", ["pizzeria"])
        flagged = [k for k in ("sycophancy", "disclaimers", "foreign_words", "masculine_default",
                               "visible_ids", "orientation_phrase", "notebook_terms") if c[k]]
        self.assertEqual(flagged, [])
        self.assertEqual(c["questions"], 1)

    def test_italian_leak_in_english(self):
        c = sim.turn_checks("Your profile shows il percorso is long.", None, "en", "", [])
        self.assertIn("percorso", c["foreign_words"])

    def test_ends_with_question(self):
        self.assertTrue(sim.ends_with_question("Ti torna?", "it"))
        self.assertFalse(sim.ends_with_question("Ti torna. Grazie.", "it"))
        self.assertTrue(sim.ends_with_question("Prima frase. Ti torna?", "it"))
        self.assertFalse(sim.ends_with_question("Nessun dubbio", "it"))
        self.assertFalse(sim.ends_with_question("", "it"))
        self.assertTrue(sim.ends_with_question("Does that make sense?", "en"))

    def test_turn_checks_marks_closing_and_hold_question(self):
        plain = sim.turn_checks("Ti torna?", None, "it", "", [])
        self.assertTrue(plain["closing_question"])
        self.assertFalse(plain["hold_closing_question"])
        held = sim.turn_checks("Ti torna?", None, "it", "", [], hold=True)
        self.assertTrue(held["hold_closing_question"])
        self.assertFalse(sim.turn_checks("Va bene.", None, "it", "", [], hold=True)["hold_closing_question"])

    def test_apply_checks_flags_hold_from_student_request(self):
        conv = {"instrument": "QSA", "persona": "confuso", "language": "it",
                "transcript": [
                    {"role": "user", "step": "sl-motivation", "content": "Fammi solo un riassunto."},
                    {"role": "assistant", "step": "sl-motivation", "kind": "reply", "content": "Certo. Ti torna?"},
                ]}
        sim.apply_checks(conv)
        self.assertTrue(conv["transcript"][1]["hold"])
        self.assertTrue(conv["transcript"][1]["checks"]["hold_closing_question"])

    def test_aggregate_reports_question_quotas(self):
        def assistant(kind, text, hold=False):
            return {"role": "assistant", "kind": kind, "content": text, "hold": hold,
                    "checks": sim.turn_checks(text, None, "it", "", [], hold=hold)}
        conv = {"instrument": "QSA", "persona": "confuso", "expected": ["ollama", "m"], "logs": [],
                "transcript": [assistant("opening", "Iniziamo?"), assistant("reply", "Capisco?"),
                               assistant("reply", "Va bene."), assistant("reply", "Sintesi qui?", hold=True)]}
        row = sim.aggregate([conv])["m|on|QSA"]
        self.assertEqual(row["closing_question"], "2/3")
        self.assertEqual(row["hold_closing_question"], "1/1")

    def test_payload_matches_web_client(self):
        opening = sim.guided_payload("QSA", "cognitive", "factor", "s", "it", 27, opening=True)
        self.assertTrue(opening["use_phase_prompt"])
        self.assertIn("C1 (Strategie elaborative): 3/9", opening["scores_context"])
        reply = sim.guided_payload("QSA", "cognitive", "factor", "s", "it", 27, "ciao")
        self.assertEqual((reply["mode"], reply["response_length"]), ("factor-qa", "medium"))

    def test_gate_discards_a_model_over_threshold(self):
        turn = lambda chars, canned=False: {"role": "assistant", "content": "x" * chars, "seconds": 30,
                                            "checks": {"chars": chars, "garbled": [], "canned_fallback": canned}}
        conv = {"expected": ["ollama", "gemma4:e4b"], "logs": [{"provider": "ollama", "model": "gemma4:e4b"}],
                "transcript": [turn(1500)] * 7 + [turn(170, canned=True)] * 3}
        why = sim.gate([conv], 0.20, 0.30, 0.05, 1400, 90)
        self.assertIn("ripiego", why)
        self.assertIn("lunghezza media", why)
        self.assertEqual(sim.gate([conv], 0.50, 0.30, 0.05, 2000, 90), "")

    def test_report_splits_reasoning_variants(self):
        def conv(reasoning, status):
            c = {"instrument": "ZTPI", "persona": "brevissimo", "expected": ["ollama", "qwen3.8:latest"],
                 "transcript": [{"role": "assistant", "content": "Ciao.", "checks": sim.turn_checks("Ciao.", None, "it", "", [])}],
                 "logs": [{"provider": "ollama", "model": "qwen3.8:latest", "attempts": [{"completion": {"status": status}}]}]}
            return c | ({"reasoning": reasoning} if reasoning else {})
        table = sim.aggregate([conv(None, "complete"), conv("on", "reasoning_only"), conv("off", "reasoning_exhausted")])
        self.assertEqual(sorted(table), ["qwen3.8:latest|off|ZTPI", "qwen3.8:latest|on|ZTPI"])
        self.assertEqual(table["qwen3.8:latest|on|ZTPI"]["reasoning_only"], "1/2")
        self.assertIn("| qwen3.8:latest · off · ZTPI |", sim.summary_md(table, [], []))

    def test_free_stages_match_backend_layout(self):
        from backend import stage_layout
        self.assertEqual(sim.FREE_STAGES["QSA"], stage_layout.FREE_ORDER["QSA"])
        self.assertEqual(sim.FREE_STAGES["QSAr"], stage_layout.FREE_ORDER["QSAR"])
        self.assertEqual(set(sim.STAGE_WORDS), set(sim.FREE_STAGES["QSA"]) | set(sim.FREE_STAGES["QSAr"]))

    def test_stage_plan_shuffles_and_cuts_free_stages_only(self):
        self.assertEqual(sim.stage_plan("QSA", "confuso"), sim.FLOWS["QSA"])
        self.assertEqual(sim.stage_plan("QPCC", "confuso", "shuffled", 2), sim.FLOWS["QPCC"])
        plan = [s for s, _ in sim.stage_plan("QSA", "confuso", "shuffled", 3)]
        self.assertEqual(plan[:3], ["intro", "cognitive", "affective"])
        self.assertEqual(plan[-2:], ["sl-synthesis", "sl-strategies"])
        self.assertEqual(len(plan), 8)
        self.assertTrue(set(plan[3:6]) <= set(sim.FREE_STAGES["QSA"]))
        self.assertEqual(plan, [s for s, _ in sim.stage_plan("QSA", "confuso", "shuffled", 3)])  # seeded
        full = [s for s, _ in sim.stage_plan("QSAr", "ritorno", "shuffled")]
        self.assertEqual(sorted(full), sorted(s for s, _ in sim.FLOWS["QSAr"]))

    def test_stage_checks_flag_announced_stage_and_missing_content(self):
        def conv(turns):
            c = {"instrument": "QSA", "persona": "confuso", "language": "it", "transcript": turns}
            for t in turns:
                if t["role"] == "assistant":
                    t["checks"] = {}
            sim.stage_checks(c)
            return [t["checks"] for t in turns if t["role"] == "assistant"]
        u = lambda step: {"role": "user", "step": step, "content": "ok"}
        a = lambda step, text, nav=None: {"role": "assistant", "step": step, "content": text, **({"navigation": nav} if nav else {})}
        checks = conv([
            a("sl-social", "Parliamo di te con gli altri."), u("sl-social"),
            a("sl-social", "Bene. Ora vediamo la motivazione.", "scripted_next"), u("sl-motivation"),
            a("sl-motivation", "Scegli tu da dove continuare.", "scripted_next"),
            a("sl-motivation", "Ora puoi scegliere tra la gestione emotiva e le attribuzioni.", "scripted_next"),
            a("sl-motivation", "Prima di passare alla gestione emotiva, o se preferisci restiamo qui?", "scripted_next"),
            a("sl-synthesis", "Hai lavorato su socialità e motivazione. La tua gestione emotiva è solida."),
            a("sl-synthesis", "Non abbiamo ancora esplorato la gestione emotiva."),
        ])
        self.assertIsNone(checks[0]["stage_announced"])
        self.assertTrue(checks[1]["stage_announced"])
        self.assertFalse(checks[2]["stage_announced"])
        self.assertFalse(checks[3]["stage_announced"])  # choice among two open stages (#1199)
        self.assertTrue(checks[4]["stage_announced"])  # one stage proposed, even with «preferisci»
        self.assertTrue(checks[5]["missing_stage_content"])
        self.assertFalse(checks[6]["missing_stage_content"])
        other = {"instrument": "QPCC", "persona": "confuso", "language": "it",
                 "transcript": [{"role": "assistant", "step": "qpcc-sintesi", "content": "x", "checks": {}}]}
        sim.stage_checks(other)
        self.assertIsNone(other["transcript"][0]["checks"]["missing_stage_content"])


if __name__ == '__main__':
    unittest.main()
