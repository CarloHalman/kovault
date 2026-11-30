"""Issue 115: /update reports one line per write in a fixed format."""
import runpy
import unittest
from pathlib import Path

# The update command is a server prompt now (rules.py).
TEXT = runpy.run_path(str(Path(__file__).resolve().parents[2] / "mcp-server/kovault_mcp/rules.py"))["UPDATE_PROMPT"]


class UpdateReportFormat(unittest.TestCase):
    def test_fixed_format(self):
        self.assertIn("one line per write", TEXT)
        self.assertIn("`<action> - <title> <table>`", TEXT)
        self.assertNotIn("ids + a line each", TEXT)


if __name__ == "__main__":
    unittest.main()
