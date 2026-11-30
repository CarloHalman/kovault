"""Issue 9: example bind address comes from the documentation range."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = ("plugin/commands/setup.md", "docker/.env.example")


class ExampleAddress(unittest.TestCase):
    def test_documentation_range_only(self):
        for name in FILES:
            text = (ROOT / name).read_text()
            self.assertNotRegex(text, re.compile(r"\b10(\.\d{1,3}){3}\b"), name)
            self.assertIn("192.0.2.5", text, name)


if __name__ == "__main__":
    unittest.main()
