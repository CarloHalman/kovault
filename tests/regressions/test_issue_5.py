"""Issue 5: no promise of a few seconds before a row is searchable."""
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# The rules the server serves (kovault://rules). rules.py holds plain strings only.
RULES = runpy.run_path(str(ROOT / "mcp-server/kovault_mcp/rules.py"))["RULES"]


class SearchableDelay(unittest.TestCase):
    def test_rules(self):
        self.assertNotIn("~5s delay", RULES)
        self.assertIn("minutes for a long chunk on a slow embedder", RULES)

    def test_setup_polls_longer(self):
        text = (ROOT / "plugin/commands/setup.md").read_text()
        self.assertIn("keep polling for up to about 5 minutes", text)


if __name__ == "__main__":
    unittest.main()
