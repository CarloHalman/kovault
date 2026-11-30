"""Issue 10: templates cover three write and lookup behaviours from 1.5.2."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "plugin/templates"


class Behaviours152(unittest.TestCase):
    def test_all_three(self):
        for name in ("CLAUDE.md", "AGENTS.md"):
            text = (ROOT / name).read_text()
            self.assertIn("members_add: [a, b, c]", text, name)
            self.assertIn("**`groups_include`** filters in precise mode too", text, name)
            self.assertIn("stored only for pages and headers", text, name)


if __name__ == "__main__":
    unittest.main()
