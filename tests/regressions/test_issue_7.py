"""Issue 7: the docs mention embedding.timeout and the unused worker settings."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "plugin/commands"


class EmbeddingTimeoutDocs(unittest.TestCase):
    def test_server_settings(self):
        # the server settings moved from the settings command to the README (issue 138)
        text = (ROOT.parents[1] / "README.md").read_text()
        self.assertIn("embedding.timeout", text)
        self.assertIn("embed_worker.batch", text)
        self.assertIn("embed_worker.max_retries", text)
        self.assertIn("but do nothing", text)

    def test_setup(self):
        text = (ROOT / "setup.md").read_text()
        self.assertIn("higher `embedding.timeout`", text)


if __name__ == "__main__":
    unittest.main()
