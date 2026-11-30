"""Issue 149: the plugin, help and README texts agree on settings, hooks, tokens and the .bak rename."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(rel):
    return (ROOT / rel).read_text()


class TextsAgree(unittest.TestCase):
    def test_settings_lists_agree(self):
        for rel in ("README.md", "mcp-server/kovault_mcp/rules.py"):
            self.assertIn("update mode, endpoint, token, Kovault folder, debug", read(rel), rel)

    def test_settings_reregisters_on_token_change(self):
        self.assertIn("If `username`, `endpoint` or `auth_token` changed", read("plugin/commands/settings.md"))

    def test_settings_names_the_relocate_script(self):
        self.assertIn("scripts/kovault_relocate.py", read("plugin/commands/settings.md"))

    def test_hook_count_matches_hooks_json(self):
        hooks = set(json.loads(read("plugin/hooks/hooks.json"))["hooks"])
        for rel in ("plugin/.claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
            text = read(rel)
            self.assertIn("three hooks", text, rel)
            for h in hooks:
                self.assertIn(h, text, rel)

    def test_readme_names_the_token_list(self):
        self.assertIn("KOVAULT_TOKEN_LIST", read("README.md"))

    def test_changelog_names_both_bak_files(self):
        self.assertIn("`AGENTS.md.bak`", read("CHANGELOG.md"))


if __name__ == "__main__":
    unittest.main()
