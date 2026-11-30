"""Issue 4: the rules explain the note line lookup adds when the embedder is slow."""
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# The rules the server serves (kovault://rules). rules.py holds plain strings only.
RULES = runpy.run_path(str(ROOT / "mcp-server/kovault_mcp/rules.py"))["RULES"]


class RulesNoteLine(unittest.TestCase):
    def test_note_line_explained(self):
        self.assertIn("A `note:` line in a `lookup` result", RULES)
        self.assertIn("keywords, trigrams and links only", RULES)


if __name__ == "__main__":
    unittest.main()
