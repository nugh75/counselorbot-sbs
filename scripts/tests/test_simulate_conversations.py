import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    'simulate_conversations', Path(__file__).resolve().parents[1] / 'simulate_conversations.py')
sim = importlib.util.module_from_spec(spec)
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

    def test_payload_matches_web_client(self):
        opening = sim.guided_payload("QSA", "cognitive", "factor", "s", "it", 27, opening=True)
        self.assertTrue(opening["use_phase_prompt"])
        self.assertIn("C1 (Strategie elaborative): 3/9", opening["scores_context"])
        reply = sim.guided_payload("QSA", "cognitive", "factor", "s", "it", 27, "ciao")
        self.assertEqual((reply["mode"], reply["response_length"]), ("factor-qa", "medium"))


if __name__ == '__main__':
    unittest.main()
