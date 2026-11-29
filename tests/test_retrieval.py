"""Feature: TF-IDF retrieval, typo tolerance, fallbacks and suggestions."""
import unittest

from chatnoir_agent import FALLBACKS, ChatNoirAgent, tokenize
from tests.helpers import TempKnowledgeTestCase


class TestTokenizeAndStem(unittest.TestCase):
    def test_tokenize_lowercases_and_drops_stopwords(self):
        self.assertEqual(tokenize("What is the capital of France?"), ["capital", "france"])

    def test_tokenize_keeps_apostrophes_and_digits(self):
        self.assertEqual(tokenize("Don't stop 2024"), ["don't", "stop", "2024"])

    def test_tokenize_empty(self):
        self.assertEqual(tokenize("!!! ???"), [])

    def test_stem(self):
        stem = ChatNoirAgent._stem
        self.assertEqual(stem("planets"), "planet")
        self.assertEqual(stem("cities"), "city")
        self.assertEqual(stem("glass"), "glass")
        self.assertEqual(stem("is"), "is")
        self.assertEqual(stem("bus"), "bus")


class TestMatching(TempKnowledgeTestCase):
    def test_exact_question(self):
        self.assertEqual(self.agent.respond("capital of france"), "Paris.")

    def test_ignores_case_and_punctuation(self):
        self.assertEqual(self.agent.respond("CAPITAL of France?!"), "Paris.")

    def test_keyword_match(self):
        self.assertIn("Eight", self.agent.respond("how many planets"))

    def test_plural_matches_singular(self):
        self.assertIn("Eight", self.agent.respond("how many planet are in the solar system"))

    def test_typos_are_corrected(self):
        self.assertEqual(self.agent.respond("capitol of frnace"), "Paris.")
        self.assertEqual(self.agent.respond("capital of germny"), "Berlin.")

    def test_several_categories(self):
        self.assertIn("Hello", self.agent.respond("hello"))
        self.assertIn("cheetahs", self.agent.respond("tell me a joke"))
        self.assertIn("piano", self.agent.respond("tell me a riddle"))
        self.assertEqual(self.agent.respond("capital of japan"), "Tokyo.")

    def test_respond_ex_known_flag(self):
        ans, known = self.agent.respond_ex("capital of italy")
        self.assertEqual((ans, known), ("Rome.", True))


class TestFallback(TempKnowledgeTestCase):
    def test_unknown_uses_fallback(self):
        ans, known = self.agent.respond_ex("blorp zzz qqq")
        self.assertFalse(known)
        self.assertTrue(any(ans.startswith(f) for f in FALLBACKS))

    def test_stopwords_only_unknown(self):
        self.assertFalse(self.agent.respond_ex("the of a")[1])

    def test_empty_message(self):
        ans, known = self.agent.respond_ex("   ")
        self.assertTrue(known)
        self.assertIn("type a message", ans)

    def test_did_you_mean_suggestions(self):
        a = ChatNoirAgent(self.path, threshold=0.99)  # force a weak match
        ans, known = a.respond_ex("capital france city")
        self.assertFalse(known)
        self.assertIn("Did you mean:", ans)
        self.assertIn("capital of france", ans)

    def test_threshold_controls_matching(self):
        loose = ChatNoirAgent(self.path, threshold=0.01)
        strict = ChatNoirAgent(self.path, threshold=1.01)
        self.assertTrue(loose.respond_ex("planets in space")[1])
        self.assertFalse(strict.respond_ex("planets in space")[1])

    def test_respond_returns_text_only(self):
        self.assertIsInstance(self.agent.respond("blorp"), str)


if __name__ == "__main__":
    unittest.main()
