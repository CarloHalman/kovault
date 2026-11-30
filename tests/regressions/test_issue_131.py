"""Issue 131: the PostToolUse hook sends only the conversation side of a call, with Claude Code's
call id, and the PreToolUse timer is gone."""
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"
spec = importlib.util.spec_from_file_location("post_tool_use_131", PLUGIN / "hooks/post_tool_use.py")
post = importlib.util.module_from_spec(spec)
spec.loader.exec_module(post)


class Resp:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return b"{}"


class DebugPayload(unittest.TestCase):
    def test_sends_call_id_and_conversation_only(self):
        sent = {}

        def fake(req, timeout=None):
            sent["body"] = json.loads(req.data)
            return Resp()

        call = {"tool_name": "mcp__kovault__lookup", "tool_use_id": "toolu_1", "session_id": "s1",
                "tool_input": {"query": "x"}, "tool_response": "a long result"}
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "config.json"
            cfg.write_text(json.dumps({"debug": True, "endpoint": "http://192.0.2.5:8000/mcp",
                                       "username": "someone"}))
            with mock.patch.object(post, "CONFIG", cfg), \
                    mock.patch("sys.stdin", io.StringIO(json.dumps(call))), \
                    mock.patch.object(post.urllib.request, "urlopen", fake):
                post.main()
        body = sent["body"]
        self.assertEqual(body["tool_use_id"], "toolu_1")
        self.assertEqual(body["tool"], "lookup")
        self.assertEqual(body["session_id"], "s1")
        for gone in ("tool_input", "result", "result_summary", "result_tokens", "duration_ms"):
            self.assertNotIn(gone, body)

    def test_no_pre_tool_use_hook(self):
        hooks = json.loads((PLUGIN / "hooks/hooks.json").read_text())["hooks"]
        self.assertEqual(set(hooks), {"SessionStart", "UserPromptSubmit", "PostToolUse"})


if __name__ == "__main__":
    unittest.main()
