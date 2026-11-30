"""Issue 141: the export command's argument hint uses only the flags the script takes."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "plugin"
CMD = (ROOT / "commands/export.md").read_text()
SCRIPT = (ROOT / "scripts/kovault_export.py").read_text()


class ExportHint(unittest.TestCase):
    def test_hint_only_has_known_flags(self):
        hint = re.search(r'^argument-hint: "(.*)"$', CMD, re.M).group(1)
        for word in re.findall(r"\[([^\]\s]+)", hint):
            self.assertTrue(word.startswith("--"), word)
            self.assertIn(f'"{word}"', SCRIPT, word)

    def test_texts_name_the_token(self):
        self.assertIn("`auth_token`", CMD)
        self.assertIn("`auth_token`", SCRIPT)


if __name__ == "__main__":
    unittest.main()
