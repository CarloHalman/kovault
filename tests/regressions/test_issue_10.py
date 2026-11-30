"""Issue 10: the rules cover three write and lookup behaviours from 1.5.2."""
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# The rules the server serves (kovault://rules). rules.py holds plain strings only.
RULES = runpy.run_path(str(ROOT / "mcp-server/kovault_mcp/rules.py"))["RULES"]


class Behaviours152(unittest.TestCase):
    def test_all_three(self):
        self.assertIn("members_add: [a, b, c]", RULES)
        self.assertIn("**`groups_include`** filters in precise mode too", RULES)
        self.assertIn("stored only for pages and headers", RULES)


if __name__ == "__main__":
    unittest.main()
