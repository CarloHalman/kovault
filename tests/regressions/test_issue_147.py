"""Issue 147: the server README lists every module, the prompts, the janitor embedding argument and
the real test runner."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "mcp-server"
README = (ROOT / "README.md").read_text()


class ServerReadme(unittest.TestCase):
    def test_every_module_listed(self):
        for f in sorted((ROOT / "kovault_mcp").glob("*.py")):
            if f.name != "__init__.py":
                self.assertIn(f"  {f.name}", README, f.name)

    def test_current_facts(self):
        self.assertIn("`embedding` argument", README)
        self.assertIn("`ingest`", README)
        self.assertIn("pytest", README)
        self.assertNotIn("stdlib unittest", README)


if __name__ == "__main__":
    unittest.main()
