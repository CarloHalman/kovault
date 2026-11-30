"""Issue 4: templates explain the note line lookup adds when the embedder is slow."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "plugin/templates"


class TemplatesNoteLine(unittest.TestCase):
    def test_note_line_explained(self):
        for name in ("CLAUDE.md", "AGENTS.md"):
            text = (ROOT / name).read_text()
            self.assertIn("A `note:` line in a `lookup` result", text, name)
            self.assertIn("keywords, trigrams and links only", text, name)


if __name__ == "__main__":
    unittest.main()
