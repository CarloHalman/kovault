"""Issue 68: the authoring rule no longer says one project group per task."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "plugin/templates"


class GroupRule(unittest.TestCase):
    def test_rule_replaced(self):
        for name in ("CLAUDE.md", "AGENTS.md"):
            text = (ROOT / name).read_text()
            self.assertNotIn("exactly one project group", text, name)
            self.assertIn("a subgroup's entries are also in its parent group", text, name)
            self.assertIn("parent group plus one or more subgroups", text, name)


if __name__ == "__main__":
    unittest.main()
