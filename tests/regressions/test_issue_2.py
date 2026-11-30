"""Issue 2: janitor help describes -relink and -normalize-people."""
import runpy
import unittest
from pathlib import Path

# The janitor command is a server prompt now (rules.py).
TEXT = runpy.run_path(str(Path(__file__).resolve().parents[2] / "mcp-server/kovault_mcp/rules.py"))["JANITOR_PROMPT"]


class JanitorHelpFlags(unittest.TestCase):
    def test_flag_bullets_present(self):
        self.assertIn("- `-relink`:", TEXT)
        self.assertIn("- `-normalize-people`:", TEXT)


if __name__ == "__main__":
    unittest.main()
