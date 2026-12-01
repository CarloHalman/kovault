"""Issue 33: the name rule must not tell the model to address the user."""
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# The rules the server serves (kovault://rules). rules.py holds plain strings only.
RULES = runpy.run_path(str(ROOT / "mcp-server/kovault_mcp/rules.py"))["RULES"]


class NameRule(unittest.TestCase):
    def test_hook_wording(self):
        text = (ROOT / "plugin/hooks/session_start.py").read_text()
        self.assertNotIn("Address the user", text)
        self.assertIn("The user's name is", text)

    def test_rules_wording(self):
        self.assertNotIn("Address the user", RULES)
        self.assertIn("nickname", RULES)


if __name__ == "__main__":
    unittest.main()
