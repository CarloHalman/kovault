"""The plugin renames the vault CLAUDE.md and AGENTS.md of older plugins to .bak, once, and never
overwrites an existing .bak or deletes anything. The server serves the rules now."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "plugin/hooks/session_start.py"
spec = importlib.util.spec_from_file_location("session_start_under_test", PATH)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
H = mod.OLD_RULES_HEADING + "\n"


class RetireRulesFiles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.vault = Path(tmp.name) / "vault"
        self.vault.mkdir()
        self.marker = Path(tmp.name) / "config" / "rules-files-retired"

    def run_once(self):
        mod.retire_rules_files(str(self.vault), self.marker)

    def test_both_files_are_renamed(self):
        (self.vault / "CLAUDE.md").write_text(H + "claude")
        (self.vault / "AGENTS.md").write_text(H + "agents")
        self.run_once()
        self.assertFalse((self.vault / "CLAUDE.md").exists())
        self.assertFalse((self.vault / "AGENTS.md").exists())
        self.assertEqual((self.vault / "CLAUDE.md.bak").read_text(), H + "claude")
        self.assertEqual((self.vault / "AGENTS.md.bak").read_text(), H + "agents")

    def test_it_happens_once(self):
        (self.vault / "CLAUDE.md").write_text(H + "old")
        self.run_once()
        (self.vault / "CLAUDE.md").write_text("written later by the user")
        self.run_once()
        self.assertEqual((self.vault / "CLAUDE.md").read_text(), "written later by the user")
        self.assertEqual((self.vault / "CLAUDE.md.bak").read_text(), H + "old")

    def test_an_existing_bak_is_never_overwritten(self):
        (self.vault / "CLAUDE.md").write_text(H + "new")
        (self.vault / "CLAUDE.md.bak").write_text("kept")
        self.run_once()
        self.assertEqual((self.vault / "CLAUDE.md.bak").read_text(), "kept")
        self.assertEqual((self.vault / "CLAUDE.md").read_text(), H + "new")

    def test_a_claude_md_the_user_wrote_is_left_alone(self):
        (self.vault / "CLAUDE.md").write_text("# My own folder notes\n")
        self.run_once()
        self.assertEqual((self.vault / "CLAUDE.md").read_text(), "# My own folder notes\n")
        self.assertFalse((self.vault / "CLAUDE.md.bak").exists())

    def test_a_vault_without_the_files_is_left_alone(self):
        self.run_once()
        self.assertEqual(list(self.vault.iterdir()), [])

    def test_the_vault_claude_md_is_no_longer_loaded(self):
        text = PATH.read_text()
        self.assertNotIn("--- Kovault CLAUDE.md ---", text)


if __name__ == "__main__":
    unittest.main()
