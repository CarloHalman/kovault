"""Issue 145: the embedding README changes the setting through the janitor and describes the
worker as it is; the worker setting comments say batch does nothing."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
README = (ROOT / "embedding/README.md").read_text()


class EmbeddingReadme(unittest.TestCase):
    def test_no_sql_and_no_forever(self):
        self.assertNotIn("UPDATE settings", README)
        self.assertNotIn("retries forever", README)
        self.assertNotIn("re-embed everything", README)

    def test_janitor_route(self):
        self.assertIn("`janitor` tool's `embedding` argument", README)
        self.assertIn("refuses a model change", README)

    def test_batch_comments(self):
        for rel in ("docker/02-init.sql", "mcp-server/kovault_mcp/db.py"):
            text = (ROOT / rel).read_text()
            self.assertNotIn("is rows per", text, rel)
            self.assertIn("do nothing", text.replace("\n    # ", " ").replace("\n  -- ", " "), rel)


if __name__ == "__main__":
    unittest.main()
