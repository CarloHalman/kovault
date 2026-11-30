"""Issue 68: the authoring rule no longer says one project group per task."""
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# The rules the server serves (kovault://rules). rules.py holds plain strings only.
RULES = runpy.run_path(str(ROOT / "mcp-server/kovault_mcp/rules.py"))["RULES"]


class GroupRule(unittest.TestCase):
    def test_rule_replaced(self):
        self.assertNotIn("exactly one project group", RULES)
        self.assertIn("a subgroup's entries are also in its parent group", RULES)
        self.assertIn("parent group plus one or more subgroups", RULES)


if __name__ == "__main__":
    unittest.main()
