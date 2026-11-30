"""Issue 138: the settings command covers the local config only and sends server settings to the
janitor, with no SQL."""
import unittest
from pathlib import Path

TEXT = (Path(__file__).resolve().parents[2] / "plugin/commands/settings.md").read_text()


class SettingsText(unittest.TestCase):
    def test_no_sql(self):
        self.assertNotIn("UPDATE settings", TEXT)
        self.assertNotIn("via SQL", TEXT)

    def test_points_at_the_janitor(self):
        self.assertIn("`janitor` tool's `embedding`", TEXT)
        self.assertIn("changes the local config only", TEXT)


if __name__ == "__main__":
    unittest.main()
