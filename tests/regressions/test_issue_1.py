"""Issue 1 (absorbs 3): janitor help covers rows the embed worker gave up on."""
import unittest
from pathlib import Path

TEXT = (Path(__file__).resolve().parents[2] / "plugin/commands/janitor.md").read_text()


class JanitorHelpGivenUp(unittest.TestCase):
    def test_bare_run_mentions_given_up_rows(self):
        self.assertIn("gave up on", TEXT)
        self.assertIn("a split into smaller chunks", TEXT)

    def test_embed_retries_given_up_rows(self):
        self.assertIn("also retries rows", TEXT)
        self.assertIn("inside the call", TEXT)


if __name__ == "__main__":
    unittest.main()
