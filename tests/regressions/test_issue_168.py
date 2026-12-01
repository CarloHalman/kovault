"""#168: code comments and strings carry no tracker numbers."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NUMBER = re.compile(r"\b(?:issue|bug)s? #?\d+|\(#\d+\)", re.I)


class NoTrackerNumbers(unittest.TestCase):
    def test_server_and_plugin_code(self):
        files = [*(ROOT / "mcp-server/kovault_mcp").glob("*.py"),
                 *(ROOT / "plugin").rglob("*.py"), *(ROOT / "plugin").rglob("*.md"),
                 *(ROOT / "plugin").rglob("*.json")]
        self.assertTrue(files)
        for f in files:
            for n, line in enumerate(f.read_text().splitlines(), 1):
                with self.subTest(f"{f.relative_to(ROOT)}:{n}"):
                    self.assertIsNone(NUMBER.search(line), line)


if __name__ == "__main__":
    unittest.main()
