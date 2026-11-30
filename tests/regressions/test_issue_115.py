"""Issue 115: /update reports one line per write in a fixed format."""
import unittest
from pathlib import Path

TEXT = (Path(__file__).resolve().parents[2] / "plugin/commands/update.md").read_text()


class UpdateReportFormat(unittest.TestCase):
    def test_fixed_format(self):
        self.assertIn("one line per write", TEXT)
        self.assertIn("`<action> - <title> <table>`", TEXT)
        self.assertNotIn("ids + a line each", TEXT)


if __name__ == "__main__":
    unittest.main()
