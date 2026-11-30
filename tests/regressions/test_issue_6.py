"""Issue 6: setup no longer says a failing embedding endpoint is retried forever."""
import unittest
from pathlib import Path

TEXT = (Path(__file__).resolve().parents[2] / "plugin/commands/setup.md").read_text()


class SetupRetryText(unittest.TestCase):
    def test_wrong_claim_gone(self):
        self.assertNotIn("retries forever", TEXT)

    def test_real_behaviour_and_report(self):
        self.assertIn("gives up on the", TEXT)
        self.assertIn("janitor_reports", TEXT)
        self.assertIn("bare `/mcp__kovault__janitor` run", TEXT)


if __name__ == "__main__":
    unittest.main()
