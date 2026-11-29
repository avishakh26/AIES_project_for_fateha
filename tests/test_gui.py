"""Feature: the Tkinter desktop GUI."""
import tkinter
import unittest
from unittest import mock

import chatnoirwbd
from chatnoir_agent import ChatNoirAgent
from tests.helpers import TempKnowledgeTestCase


def setUpModule():
    try:
        tkinter.Tk().destroy()
    except tkinter.TclError:
        raise unittest.SkipTest("no display available for Tkinter")


class GuiTestCase(TempKnowledgeTestCase):
    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(chatnoirwbd.App, "reply_delay_ms", 0)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.app = chatnoirwbd.App()
        self.app.agent = self.agent
        self.app.refresh_subtitle()
        self.app.deiconify()
        self.app.update()

    def tearDown(self):
        self.app.destroy()
        super().tearDown()

    def log(self):
        return self.app.log.get("1.0", "end")

    def send(self, msg):
        self.app.entry.delete(0, "end")
        self.app.entry.insert(0, msg)
        self.app.send()
        self.app.update()

    def fake_dialog(self, result):
        class Fake:
            def __init__(s, parent, question=""):
                s.question, s.result = question, result
        self.app.wait_window = lambda _w: None
        return mock.patch.object(chatnoirwbd, "TeachDialog", Fake)


class TestWindow(GuiTestCase):
    def test_title_and_greeting(self):
        self.assertEqual(self.app.title(), chatnoirwbd.APP_NAME)
        self.assertIn("Hello! How can I help", self.log())
        self.assertIn("Ctrl+T teaches", self.log())

    def test_toolbar_buttons(self):
        self.assertEqual(set(self.app.buttons), {"Teach", "Reload", "Clear"})

    def test_subtitle_shows_answer_count(self):
        self.assertIn(f"{len(self.agent.rows)} answers", self.app.subtitle.cget("text"))

    def test_suggestion_chips_send_messages(self):
        chips = self.app.chips.winfo_children()
        self.assertEqual(len(chips), len(chatnoirwbd.SUGGESTIONS))
        chips[2].command()  # "What is 15*3?"
        self.app.update()
        self.assertIn("  45  ", self.log())


class TestChat(GuiTestCase):
    def test_send_shows_reply_and_clears_entry(self):
        self.send("capital of france")
        self.assertRegex(self.log(), r"You  \d\d:\d\d")
        self.assertRegex(self.log(), r"Assistant  \d\d:\d\d")
        self.assertIn("Paris.", self.log())
        self.assertEqual(self.app.entry.get(), "")

    def test_maths_in_chat(self):
        self.send("2+2")
        self.assertIn("  4  ", self.log())

    def test_enter_key_sends(self):
        self.app.entry.insert(0, "hello")
        self.app.entry.focus_force()
        self.app.update()
        self.app.entry.event_generate("<Return>")
        self.app.update()
        self.assertEqual(self.app.history, ["hello"])

    def test_blank_message_ignored(self):
        before = self.log()
        self.send("   ")
        self.assertEqual(self.log(), before)
        self.assertEqual(self.app.history, [])

    def test_agent_error_does_not_crash(self):
        with mock.patch.object(self.agent, "respond_ex", side_effect=RuntimeError("boom")):
            self.send("hello")
        self.assertIn("Something went wrong: boom", self.log())

    def test_typing_indicator_with_delay(self):
        self.app.reply_delay_ms = 50
        self.send("hello")
        self.assertIn("Typing…", self.log())
        self.assertIsNotNone(self.app._pending)
        self.app.after(150, self.app.quit)
        self.app.mainloop()
        self.assertNotIn("Typing…", self.log())
        self.assertIn("Hello", self.log())

    def test_unknown_message_offers_teach(self):
        self.send("blorp zzz qqq")
        self.assertEqual(self.app.last_unknown, "blorp zzz qqq")
        self.assertIn("press Teach (Ctrl+T)", self.log())


class TestHistory(GuiTestCase):
    def test_up_down_recall(self):
        self.send("one")
        self.send("two")
        steps = [(-1, "two"), (-1, "one"), (-1, "one"), (1, "two"), (1, "")]
        for step, want in steps:
            self.app.recall(step)
            self.assertEqual(self.app.entry.get(), want)

    def test_recall_with_no_history(self):
        self.assertEqual(self.app.recall(-1), "break")
        self.assertEqual(self.app.entry.get(), "")


class TestClearAndReload(GuiTestCase):
    def test_clear(self):
        self.send("hello")
        self.app.clear()
        self.assertNotIn("You  ", self.log())
        self.assertIn("Hello! How can I help", self.log())

    def test_clear_cancels_pending_reply(self):
        self.app.reply_delay_ms = 5000
        self.send("hello")
        self.app.clear()
        self.assertIsNone(self.app._pending)
        self.assertNotIn("Typing…", self.log())

    def test_reload_reads_new_rows(self):
        with open(self.path, "a", encoding="utf-8", newline="") as f:
            f.write("t,secret word,Open sesame\n")
        self.app.reload()
        self.assertIn(f"Reloaded {len(self.agent.rows)} entries.", self.log())
        self.send("secret word")
        self.assertIn("Open sesame", self.log())

    def test_reload_reports_skipped_rows(self):
        with open(self.path, "a", encoding="utf-8", newline="") as f:
            f.write("t,no answer,\n")
        self.app.reload()
        self.assertIn("(1 incomplete rows skipped)", self.log())

    def test_reload_error_shows_message(self):
        with mock.patch.object(self.agent, "load", side_effect=OSError("locked")), \
                mock.patch.object(chatnoirwbd.messagebox, "showerror") as err:
            self.app.reload()
        err.assert_called_once()
        self.assertNotIn("Reloaded", self.log())


class TestTeachDialog(GuiTestCase):
    def test_prefill_and_save(self):
        d = chatnoirwbd.TeachDialog(self.app, "prefilled q")
        self.assertEqual(d.q.get(), "prefilled q")
        d.a.insert("1.0", "  my answer ")
        d.save()
        self.assertEqual(d.result, ("prefilled q", "my answer"))

    def test_missing_fields_warns(self):
        d = chatnoirwbd.TeachDialog(self.app)
        with mock.patch.object(chatnoirwbd.messagebox, "showwarning") as warn:
            d.save()
        warn.assert_called_once()
        self.assertIsNone(d.result)
        d.destroy()

    def test_cancel(self):
        d = chatnoirwbd.TeachDialog(self.app)
        d.destroy()
        self.assertIsNone(d.result)


class TestTeachFlow(GuiTestCase):
    def test_teach_adds_answer(self):
        self.send("blorp zzz qqq")
        with self.fake_dialog(("fav game", "Chess")):
            self.app.teach()
        self.assertIn("Learned! Added to knowledge.csv.", self.log())
        self.assertEqual(self.app.last_unknown, "")
        self.send("fav game")
        self.assertIn("Chess", self.log())

    def test_teach_existing_question_updates(self):
        with self.fake_dialog(("capital of france", "Paris!")):
            self.app.teach()
        self.assertIn("Updated an existing answer.", self.log())

    def test_teach_cancel_changes_nothing(self):
        n = len(self.agent.rows)
        with self.fake_dialog(None):
            self.app.teach()
        self.assertEqual(len(self.agent.rows), n)

    def test_teach_save_error_shows_message(self):
        with self.fake_dialog(("q", "a")), \
                mock.patch.object(self.agent, "learn", side_effect=OSError("disk full")), \
                mock.patch.object(chatnoirwbd.messagebox, "showerror") as err:
            self.app.teach()
        err.assert_called_once()
        self.assertNotIn("Learned!", self.log())


class TestPillButton(GuiTestCase):
    def make_pill(self, command, **kw):
        win = tkinter.Toplevel(self.app)
        pill = chatnoirwbd.Pill(win, "Go", command, **kw)
        pill.pack()
        win.update()
        return pill

    def test_click_runs_command(self):
        calls = []
        pill = self.make_pill(lambda: calls.append(1))
        pill.event_generate("<Button-1>", x=5, y=5)
        self.app.update()
        self.assertEqual(calls, [1])

    def test_hover_changes_colour(self):
        pill = self.make_pill(lambda: None, primary=True)
        pill.event_generate("<Enter>")
        self.assertEqual(pill.itemcget(pill.shape, "fill"), chatnoirwbd.GOLD_HOVER)
        pill.event_generate("<Leave>")
        self.app.update()
        self.assertEqual(pill.itemcget(pill.shape, "fill"), chatnoirwbd.GOLD)


if __name__ == "__main__":
    unittest.main()
