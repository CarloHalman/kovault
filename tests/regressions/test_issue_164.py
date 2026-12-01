"""#164: a -move whose reference rewrite failed can be run again and then finishes the rewrite."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"
spec = importlib.util.spec_from_file_location("kovault_relocate_164", PLUGIN / "scripts/kovault_relocate.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class RelocateRerun(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old, self.new = self.tmp / "old", self.tmp / "new"
        self.old.mkdir()
        (self.old / "a.md").write_text("x")
        self.config = self.tmp / "config.json"
        self.config.write_text(json.dumps({"endpoint": "http://192.0.2.5:8000/mcp",
                                           "vault_path": str(self.old)}))
        self.calls = []

    def run_move(self, rewrite):
        def fake(endpoint, old, new, user, token=None):
            self.calls.append((old, new))
            return rewrite()
        with mock.patch.object(mod, "CONFIG", self.config), \
                mock.patch.object(mod, "rewrite_refs", fake), \
                mock.patch("sys.argv", ["x", "-move", str(self.new)]):
            mod.main()

    def saved(self):
        return json.loads(self.config.read_text())

    def test_a_failed_rewrite_exits_with_a_message_and_a_rerun_finishes_it(self):
        def down():
            raise OSError("connection refused")
        with self.assertRaises(SystemExit) as cm:
            self.run_move(down)
        self.assertIn("Run the same -move command again", str(cm.exception))
        self.assertTrue((self.new / "a.md").exists())
        self.assertEqual(self.saved()["relocate_pending"], {"old": str(self.old), "new": str(self.new)})

        self.run_move(lambda: {"updated": 3})          # server back: no second move, rewrite done
        self.assertEqual(self.calls, [(str(self.old), str(self.new))] * 2)
        self.assertNotIn("relocate_pending", self.saved())
        self.assertEqual(self.saved()["vault_path"], str(self.new))

    def test_a_working_rewrite_leaves_no_pending_record(self):
        self.run_move(lambda: {"updated": 1})
        self.assertNotIn("relocate_pending", self.saved())


if __name__ == "__main__":
    unittest.main()
