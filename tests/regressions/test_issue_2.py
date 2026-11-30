"""Issue 2: janitor help describes -relink and -normalize-people."""
import unittest
from pathlib import Path

TEXT = (Path(__file__).resolve().parents[2] / "plugin/commands/janitor.md").read_text()


class JanitorHelpFlags(unittest.TestCase):
    def test_flag_bullets_present(self):
        self.assertIn("- **`-relink`**", TEXT)
        self.assertIn("- **`-normalize-people`**", TEXT)


if __name__ == "__main__":
    unittest.main()
