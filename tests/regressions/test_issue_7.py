"""Issue 7: settings and setup mention embedding.timeout and the unused worker settings."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "plugin/commands"


class EmbeddingTimeoutDocs(unittest.TestCase):
    def test_settings(self):
        text = (ROOT / "settings.md").read_text()
        self.assertIn("embedding.timeout", text)
        self.assertIn("embed_worker.batch", text)
        self.assertIn("embed_worker.max_retries", text)
        self.assertIn("but do nothing", text)

    def test_setup(self):
        text = (ROOT / "setup.md").read_text()
        self.assertIn("higher `embedding.timeout`", text)


if __name__ == "__main__":
    unittest.main()
