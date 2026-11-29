"""Feature: CSV knowledge base loading, reload and Teach mode (learn)."""
import csv
import os

from chatnoir_agent import FIELDS, ChatNoirAgent
from tests.helpers import TempKnowledgeTestCase

HEADER = "category,question,answer\n"


class TestLoading(TempKnowledgeTestCase):
    def test_bundled_csv_loads_cleanly(self):
        self.assertGreater(len(self.agent.rows), 100)
        self.assertEqual(self.agent.skipped, 0)
        for row in self.agent.rows:
            self.assertEqual(set(row), set(FIELDS))
            self.assertTrue(row["question"] and row["answer"])

    def test_missing_csv_is_created_with_header(self):
        path = os.path.join(self.dir, "new.csv")
        agent = ChatNoirAgent(path)
        self.assertEqual(agent.rows, [])
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read().strip(), "category,question,answer")

    def test_incomplete_rows_skipped_and_counted(self):
        path = self.write_csv(HEADER + "x,onlyquestion,\nx,,onlyanswer\nx,q,a\n")
        agent = ChatNoirAgent(path)
        self.assertEqual(agent.skipped, 2)
        self.assertEqual(len(agent.rows), 1)

    def test_whitespace_trimmed(self):
        path = self.write_csv(HEADER + "  cat , hi there ,  Hello!  \n")
        self.assertEqual(ChatNoirAgent(path).rows,
                         [{"category": "cat", "question": "hi there", "answer": "Hello!"}])

    def test_excel_bom_is_handled(self):
        path = self.write_csv(HEADER + "t,secret word,Open sesame\n", encoding="utf-8-sig")
        self.assertEqual(ChatNoirAgent(path).respond("secret word"), "Open sesame")

    def test_reload_picks_up_manual_edit(self):
        with open(self.path, "a", encoding="utf-8", newline="") as f:
            f.write("t,secret word,Open sesame\n")
        self.agent.load()
        self.assertEqual(self.agent.respond("secret word"), "Open sesame")


class TestTeach(TempKnowledgeTestCase):
    def test_learn_new_answer(self):
        self.assertFalse(self.agent.learn("favourite game", "Chess"))
        self.assertEqual(self.agent.respond("favourite game"), "Chess")
        self.assertEqual(self.agent.rows[-1]["category"], "taught")

    def test_custom_category(self):
        self.agent.learn("best colour", "Gold", category="prefs")
        self.assertEqual(self.agent.rows[-1]["category"], "prefs")

    def test_saved_to_disk(self):
        self.agent.learn("favourite game", "Chess")
        self.assertEqual(ChatNoirAgent(self.path).respond("favourite game"), "Chess")

    def test_duplicate_question_updates_answer(self):
        n = len(self.agent.rows)
        self.agent.learn("favourite game", "Chess")
        self.assertTrue(self.agent.learn("Favourite  GAME!", "Go"))
        self.assertEqual(len(self.agent.rows), n + 1)
        self.assertEqual(self.agent.respond("favourite game"), "Go")

    def test_overwrites_existing_bundled_answer(self):
        self.assertTrue(self.agent.learn("capital of france", "Paris, France."))
        self.assertEqual(self.agent.respond("capital of france"), "Paris, France.")

    def test_inputs_are_trimmed(self):
        self.agent.learn("  spaced q  ", "  spaced a  ")
        self.assertEqual(self.agent.rows[-1]["question"], "spaced q")
        self.assertEqual(self.agent.rows[-1]["answer"], "spaced a")

    def test_commas_quotes_unicode_round_trip(self):
        self.agent.learn('what is café, "special"', 'Yes, it\'s "café" — ünïcode')
        self.assertEqual(ChatNoirAgent(self.path).respond("what is café special"),
                         'Yes, it\'s "café" — ünïcode')

    def test_empty_values_rejected(self):
        for q, a in (("", "x"), ("x", ""), ("  ", "  ")):
            with self.assertRaises(ValueError):
                self.agent.learn(q, a)

    def test_atomic_save_leaves_no_tmp_file(self):
        self.agent.learn("abc def", "ghi")
        self.assertFalse(os.path.exists(self.path + ".tmp"))

    def test_csv_stays_valid_after_learning(self):
        self.agent.learn("abc def", "ghi")
        with open(self.path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(list(rows[0]), FIELDS)
        self.assertEqual(rows[-1], {"category": "taught", "question": "abc def", "answer": "ghi"})

    def test_learn_into_empty_knowledge_base(self):
        agent = ChatNoirAgent(os.path.join(self.dir, "empty.csv"))
        agent.learn("ping", "pong")
        self.assertEqual(agent.respond("ping"), "pong")
