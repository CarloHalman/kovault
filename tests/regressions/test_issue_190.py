"""#190: setup does not ask for an embedding model or width, because the database already exists
with its width. The docs say to set both in docker/.env before the first start."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(rel):
    return (ROOT / rel).read_text()


class SetupDoesNotAsk(unittest.TestCase):
    def test_setup_has_no_model_question(self):
        text = read("plugin/commands/setup.md")
        self.assertNotIn("ask which embedding model", text)
        self.assertNotIn("offer\n     to set `KOVAULT_EMBED_DIMS`", text)
        self.assertIn("Do not ask which model or width", text)

    def test_readme_quick_start_names_the_settings_before_up(self):
        text = read("README.md")
        up = text.index("docker compose up --build -d")
        before = text[:up]
        self.assertIn("KOVAULT_EMBED_DIMS", before[before.rindex("cp .env.example"):])

    def test_docs_agree(self):
        for rel in ("docs/server-install.md", "docs/configuration.md"):
            self.assertIn("cannot change", read(rel), rel)


if __name__ == "__main__":
    unittest.main()
