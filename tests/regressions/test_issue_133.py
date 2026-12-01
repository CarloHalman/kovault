"""Issue 133: setup checks and sets the embedding through the server's janitor, not with a script
in the container and hand written SQL."""
import unittest
from pathlib import Path

TEXT = (Path(__file__).resolve().parents[2] / "plugin/commands/setup.md").read_text()


class SetupEmbedding(unittest.TestCase):
    def test_no_container_probe_or_sql(self):
        self.assertNotIn("UPDATE settings", TEXT)
        self.assertNotIn("exec kovault-mcp python3", TEXT)

    def test_janitor_check_and_set(self):
        self.assertIn("`Embedding check` lines", TEXT)
        self.assertIn('`embedding: {"endpoint": "<url>"}`', TEXT)
        self.assertIn("`admin` right", TEXT)


if __name__ == "__main__":
    unittest.main()
