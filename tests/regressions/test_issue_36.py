"""Issue 36: templates list the field names of each row type, including decision by."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "plugin/templates"


class FieldTable(unittest.TestCase):
    def test_field_names_listed(self):
        for name in ("CLAUDE.md", "AGENTS.md"):
            text = (ROOT / name).read_text()
            self.assertIn("**Field names by row type**", text, name)
            self.assertIn("`by` (who decided), `at` (when)", text, name)
            self.assertIn("`grouptype`", text, name)
            self.assertIn("`sourcetype`", text, name)


if __name__ == "__main__":
    unittest.main()
