"""#171: shipped files do not point at private planning files or carry design labels."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = re.compile(r"BUILD\.md|QUESTIONS\.md|design/settings")
LABEL = re.compile(r"\((?:[A-GI]\d{1,2}|R\d{2})(?:\s*[/+,]\s*[A-GI]\d{1,2})*\)")


def shipped():
    for pattern in ("docker/*", "mcp-server/kovault_mcp/*.py", "mcp-server/tests/**/*.py",
                    "plugin/**/*.py", "plugin/**/*.md", "embedding/docker-compose.yml"):
        for f in ROOT.glob(pattern):
            if f.is_file():
                yield f


class NoPrivateReferences(unittest.TestCase):
    def test_no_private_file_names_or_design_labels(self):
        files = list(shipped())
        self.assertTrue(files)
        for f in files:
            for n, line in enumerate(f.read_text().splitlines(), 1):
                with self.subTest(f"{f.relative_to(ROOT)}:{n}"):
                    self.assertIsNone(PRIVATE.search(line), line)
                    self.assertIsNone(LABEL.search(line), line)


if __name__ == "__main__":
    unittest.main()
