"""Issue 130: the fetch dedup is gone. A server cannot tell Claude Code sessions apart, so it could
not move there; the hooks no longer deny a repeat fetch or keep per session files."""
import json
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"


class NoFetchDedup(unittest.TestCase):
    def test_no_dedup_code_left(self):
        text = (PLUGIN / "hooks/post_tool_use.py").read_text()
        self.assertNotIn("page-meta", text)
        self.assertNotIn("kovault-fetched", text)

    def test_no_hook_runs_before_a_fetch(self):
        # the PreToolUse hook that denied a repeat fetch is gone (its debug timer went in issue 131)
        hooks = json.loads((PLUGIN / "hooks/hooks.json").read_text())["hooks"]
        self.assertNotIn("PreToolUse", hooks)
        self.assertFalse((PLUGIN / "hooks/pre_tool_use.py").exists())

if __name__ == "__main__":
    unittest.main()
