"""Issue 130: the fetch dedup is gone. A server cannot tell Claude Code sessions apart, so it could
not move there; the hooks no longer deny a repeat fetch or keep per session files."""
import importlib.util
import io
import json
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, PLUGIN / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class NoFetchDedup(unittest.TestCase):
    def test_no_dedup_code_left(self):
        for rel in ("hooks/pre_tool_use.py", "hooks/post_tool_use.py"):
            text = (PLUGIN / rel).read_text()
            self.assertNotIn("page-meta", text, rel)
            self.assertNotIn("kovault-fetched", text, rel)

    def test_a_repeat_fetch_is_not_denied(self):
        pre = _load("pre_tool_use_130", "hooks/pre_tool_use.py")
        call = {"tool_name": "mcp__kovault__fetch", "tool_input": {"pages": ["a"]},
                "session_id": "s", "tool_use_id": "t"}
        for _ in range(3):
            with mock.patch("sys.stdin", io.StringIO(json.dumps(call))), \
                    mock.patch.object(pre, "CONFIG", Path("/nonexistent/config.json")):
                pre.main()                       # never SystemExit(2)


if __name__ == "__main__":
    unittest.main()
