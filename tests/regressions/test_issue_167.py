"""#167: no rule says where in a reply the name may or may not go. The nickname itself stays."""
import re
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULES = runpy.run_path(str(ROOT / "mcp-server/kovault_mcp/rules.py"))["RULES"]
HOOK = (ROOT / "plugin/hooks/session_start.py").read_text()


class NameRule(unittest.TestCase):
    def test_no_rule_about_opening_a_reply(self):
        for text in (RULES, HOOK):
            self.assertIsNone(re.search(r"open a reply", text, re.I))

    def test_the_nickname_is_still_used(self):
        self.assertIn("nickname", RULES)
        self.assertIn("nickname", HOOK)


if __name__ == "__main__":
    unittest.main()
