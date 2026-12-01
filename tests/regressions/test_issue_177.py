"""#177: no em or en dash used as punctuation in the files a user reads or the server shows."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DASH = re.compile("[–—]")
# These lines use the em dash as the separator of a rendered list entry (`id — title`), which is an
# output format, not punctuation in a sentence.
FORMAT = re.compile(r"`[^`\n]*—[^`\n]*`|f\"[^\"\n]*\{[^\"\n]*—")


def files():
    for pattern in ("docker/*", "embedding/docker-compose.yml", "mcp-server/pyproject.toml",
                    "mcp-server/Dockerfile", "mcp-server/kovault_mcp/*.py", "plugin/commands/*.md",
                    "plugin/hooks/*.py", "plugin/scripts/*.py"):
        for f in ROOT.glob(pattern):
            if f.is_file():
                yield f


class NoDashPunctuation(unittest.TestCase):
    def test_no_dash_in_shipped_text(self):
        found = list(files())
        self.assertTrue(found)
        for f in found:
            for n, line in enumerate(f.read_text().splitlines(), 1):
                if DASH.search(line) and not FORMAT.search(line):
                    with self.subTest(f"{f.relative_to(ROOT)}:{n}"):
                        self.fail(line)


if __name__ == "__main__":
    unittest.main()
