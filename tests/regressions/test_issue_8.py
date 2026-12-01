"""Issue 8: setup uses repository relative paths, not the path prefix of the former separate server repository."""
import unittest
from pathlib import Path

TEXT = (Path(__file__).resolve().parents[2] / "plugin/commands/setup.md").read_text()


class SetupPaths(unittest.TestCase):
    def test_old_prefix_gone(self):
        self.assertNotIn("kovault-backend/docker", TEXT)
        self.assertNotIn("kovault-backend/embedding", TEXT)

    def test_new_paths(self):
        self.assertIn("in `docker/.env`", TEXT)
        self.assertIn("`docker/secrets/kovault_auth_token.txt`", TEXT)
        self.assertIn("`cd embedding && docker compose up -d`", TEXT)


if __name__ == "__main__":
    unittest.main()
