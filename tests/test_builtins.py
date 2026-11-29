"""Feature: built-in time, date, year and month answers."""
import os
import tempfile
import unittest
from datetime import datetime
from unittest import mock

import chatnoir_agent
from chatnoir_agent import ChatNoirAgent

FIXED = datetime(2026, 3, 14, 9, 5)


class FixedDatetime(datetime):
    @classmethod
    def now(cls, tz=None):
        return FIXED


class TestBuiltins(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.agent = ChatNoirAgent(os.path.join(self.dir.name, "empty.csv"))
        patcher = mock.patch.object(chatnoir_agent, "datetime", FixedDatetime)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.dir.cleanup)

    def test_time(self):
        for q in ("what time is it", "whats the time", "what's the time", "What is the time?"):
            self.assertEqual(self.agent.respond_ex(q), ("It's 09:05.", True), q)

    def test_date(self):
        for q in ("what is the date", "today's date", "what day is it"):
            self.assertEqual(self.agent.respond(q), "Today is Saturday, 14 March 2026.", q)

    def test_year(self):
        self.assertEqual(self.agent.respond("what year is it"), "It's 2026.")

    def test_month(self):
        for q in ("what month is it", "what is the month"):
            self.assertEqual(self.agent.respond(q), "It's March.", q)

    def test_maths_routed_before_knowledge(self):
        self.assertEqual(self.agent.respond_ex("what is 15*3"), ("45", True))


if __name__ == "__main__":
    unittest.main()
