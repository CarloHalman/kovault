"""Issue 135: the README diagram puts the rules on the server, not in the plugin."""
import unittest
from pathlib import Path

TEXT = (Path(__file__).resolve().parents[2] / "README.md").read_text()


class ReadmeDiagram(unittest.TestCase):
    def test_plugin_carries_no_rules(self):
        self.assertNotIn("vault rules", TEXT.split("## Quick start")[0])

    def test_server_carries_rules(self):
        self.assertIn("tools, rules and server commands", TEXT)


if __name__ == "__main__":
    unittest.main()
