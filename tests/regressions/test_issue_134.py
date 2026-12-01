"""Issue 134: setup points at this repository, not at the former separate server repository."""
import unittest
from pathlib import Path

TEXT = (Path(__file__).resolve().parents[2] / "plugin/commands/setup.md").read_text()


class SetupRepository(unittest.TestCase):
    def test_no_old_repository(self):
        self.assertNotIn("kovault-backend", TEXT)

    def test_points_at_server_install(self):
        self.assertIn("*Server install* in the README", TEXT)


if __name__ == "__main__":
    unittest.main()
