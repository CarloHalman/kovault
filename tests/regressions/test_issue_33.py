"""Issue 33: the name rule must not make every reply open with the user's name."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "plugin"


class NameRule(unittest.TestCase):
    def test_hook_wording(self):
        text = (ROOT / "hooks/session_start.py").read_text()
        self.assertNotIn("Address the user", text)
        self.assertIn("never open a reply with the name", text)

    def test_template_wording(self):
        for name in ("CLAUDE.md", "AGENTS.md"):
            text = (ROOT / "templates" / name).read_text()
            self.assertNotIn("Address the user", text, name)
            self.assertIn("never open a\n  reply with it", text, name)


if __name__ == "__main__":
    unittest.main()
