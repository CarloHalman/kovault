"""Issue 36: the rules list the field names of each row type, including decision by."""
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# The rules the server serves (kovault://rules). rules.py holds plain strings only.
RULES = runpy.run_path(str(ROOT / "mcp-server/kovault_mcp/rules.py"))["RULES"]


class FieldTable(unittest.TestCase):
    def test_field_names_listed(self):
        self.assertIn("**Field names by row type**", RULES)
        self.assertIn("`by` (who decided), `at` (when)", RULES)
        self.assertIn("`grouptype`", RULES)
        self.assertIn("`sourcetype`", RULES)


if __name__ == "__main__":
    unittest.main()
