"""Issue 5: no promise of a few seconds before a row is searchable."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "plugin"


class SearchableDelay(unittest.TestCase):
    def test_templates(self):
        for name in ("CLAUDE.md", "AGENTS.md"):
            text = (ROOT / "templates" / name).read_text()
            self.assertNotIn("~5s delay", text, name)
            self.assertIn("minutes for a long chunk on a slow embedder", text, name)

    def test_setup_polls_longer(self):
        text = (ROOT / "commands/setup.md").read_text()
        self.assertIn("keep polling for up to about 5 minutes", text)


if __name__ == "__main__":
    unittest.main()
