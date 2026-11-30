"""Issue 132: ingest is a server prompt. The plugin command is gone, and the session start hook
names the local Kovault folder so the prompt can save originals there."""
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("session_start_132", ROOT / "plugin/hooks/session_start.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class IngestMoved(unittest.TestCase):
    def test_plugin_command_removed(self):
        self.assertFalse((ROOT / "plugin/commands/ingest.md").exists())

    def test_no_text_names_the_old_command(self):
        for rel in ("README.md", "plugin/.claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
                    "plugin/commands/setup.md", "mcp-server/kovault_mcp/rules.py"):
            self.assertNotIn("/kovault:ingest", (ROOT / rel).read_text(), rel)

    def test_session_start_names_the_kovault_folder(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "config.json"
            vault = Path(d) / "vault"
            vault.mkdir()
            cfg.write_text(json.dumps({"username": "someone", "update_mode": "manual",
                                       "vault_path": str(vault)}))
            out = io.StringIO()
            with mock.patch.object(mod, "CONFIG", cfg), \
                    mock.patch.object(mod, "RETIRED_MARKER", Path(d) / "marker"), \
                    mock.patch("sys.stdin", io.StringIO("{}")), mock.patch("sys.stdout", out):
                mod.main()
        context = json.loads(out.getvalue())["hookSpecificOutput"]["additionalContext"]
        self.assertIn(f"Kovault folder: {vault}", context)


if __name__ == "__main__":
    unittest.main()
