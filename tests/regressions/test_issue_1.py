"""Issue 1 (absorbs 3): janitor help covers rows the embed worker gave up on."""
import runpy
import unittest
from pathlib import Path

# The janitor command is a server prompt now (rules.py).
TEXT = runpy.run_path(str(Path(__file__).resolve().parents[2] / "mcp-server/kovault_mcp/rules.py"))["JANITOR_PROMPT"]


class JanitorHelpGivenUp(unittest.TestCase):
    def test_bare_run_mentions_given_up_rows(self):
        self.assertIn("gave up on", TEXT)
        self.assertIn("a split into smaller chunks", TEXT)

    def test_embed_retries_given_up_rows(self):
        self.assertIn("also retries rows", TEXT)
        self.assertIn("inside the call", TEXT)


if __name__ == "__main__":
    unittest.main()
