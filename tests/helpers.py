"""Shared fixtures: every test works on a private copy of knowledge.csv."""
import os
import shutil
import tempfile
import unittest

from chatnoir_agent import DEFAULT_CSV, ChatNoirAgent


class TempKnowledgeTestCase(unittest.TestCase):
    """Copies the real knowledge.csv into a temp dir so tests never touch it."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "knowledge.csv")
        shutil.copy(DEFAULT_CSV, self.path)
        self.agent = ChatNoirAgent(self.path)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def write_csv(self, text, name="custom.csv", encoding="utf-8"):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding=encoding, newline="") as f:
            f.write(text)
        return path
