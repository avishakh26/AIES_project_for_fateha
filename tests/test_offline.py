"""Feature: the app is fully offline and has no API dependencies."""
import ast
import os
import re
import unittest

from tests import ROOT

SOURCES = ["chatnoir_agent.py", "chatnoirwbd.py"]
NETWORK_MODULES = {
    "requests", "urllib", "urllib3", "http", "httpx", "aiohttp", "socket",
    "openai", "anthropic", "google", "gtts", "dotenv", "websocket", "ftplib", "smtplib",
}


def imported_modules(path):
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module.split(".")[0])
    return mods


class TestNoApi(unittest.TestCase):
    def test_no_network_or_api_imports(self):
        for src in SOURCES:
            bad = imported_modules(os.path.join(ROOT, src)) & NETWORK_MODULES
            self.assertFalse(bad, f"{src} imports {bad}")

    def test_no_api_keys_or_env_reads(self):
        for src in SOURCES:
            with open(os.path.join(ROOT, src), encoding="utf-8") as f:
                code = f.read()
            self.assertNotRegex(code, r"(?i)api[_ ]?key|os\.environ|getenv|https?://", src)

    def test_requirements_has_no_packages(self):
        with open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
        self.assertEqual(lines, [])

    def test_no_api_leftovers_in_project_files(self):
        for name in ("README.md", "knowledge.csv", ".gitignore", *SOURCES):
            with open(os.path.join(ROOT, name), encoding="utf-8-sig") as f:
                text = f.read()
            self.assertIsNone(re.search(r"(?i)\bapi\b|\.env\b|reply\.mp3|openai|chatgpt|gemini", text), name)

    def test_only_stdlib_modules_used(self):
        allowed = {"ast", "csv", "difflib", "math", "operator", "os", "random", "re",
                   "collections", "datetime", "tkinter", "ctypes", "chatnoir_agent"}
        for src in SOURCES:
            extra = imported_modules(os.path.join(ROOT, src)) - allowed
            self.assertFalse(extra, f"{src} uses non-stdlib modules {extra}")


if __name__ == "__main__":
    unittest.main()
