#!/usr/bin/env python3
"""B2 client side: the three Python HTTP callers send `Authorization: Bearer <token>` when
~/.kovault/config.json has `auth_token`, send nothing when it does not (the silent upgrade path),
and never leak the token anywhere on a 401 — no output, no stderr, no exception message.

No server involved: `urllib.request.urlopen` is monkeypatched at the module level for each of
kovault_export.py / pre_tool_use.py / post_tool_use.py, loaded directly from their file paths
since they are plain scripts, not an installed package.

Run: python3 -m unittest tests/test_auth_token.py -v   (stdlib only, no dependencies)
"""
import importlib.util
import io
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parent.parent / "plugin"
TOKEN = "s3cr3t-test-token-do-not-leak"


def _load(name: str, relpath: str):
    spec = importlib.util.spec_from_file_location(name, PLUGIN / relpath)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


export_mod = _load("kovault_export", "scripts/kovault_export.py")
pre_mod = _load("pre_tool_use", "hooks/pre_tool_use.py")
post_mod = _load("post_tool_use", "hooks/post_tool_use.py")


class FakeResp:
    """Minimal stand-in for the context-managed object urlopen() returns."""

    def __init__(self, body: bytes = b"{}"):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return self.body


def _http_401(req):
    return urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, None)


def _capturing_urlopen(store: dict, body: bytes = b"{}"):
    """A urlopen() stand-in that records the Request it was given and returns a canned response."""
    def fn(req, timeout=None):
        store["req"] = req
        return FakeResp(body)
    return fn


def _raising_urlopen(exc_factory):
    def fn(req, timeout=None):
        raise exc_factory(req)
    return fn


class TestExportScript(unittest.TestCase):
    def test_no_token_sends_no_auth_header(self):
        captured = {}
        with mock.patch.object(export_mod.urllib.request, "urlopen", _capturing_urlopen(captured, b"z")):
            export_mod.download_zip("http://x/mcp", ["tasks"], False, "u", token=None)
        self.assertIsNone(captured["req"].get_header("Authorization"))

    def test_token_is_sent_as_bearer(self):
        captured = {}
        with mock.patch.object(export_mod.urllib.request, "urlopen", _capturing_urlopen(captured, b"z")):
            export_mod.download_zip("http://x/mcp", ["tasks"], False, "u", token=TOKEN)
        self.assertEqual(captured["req"].get_header("Authorization"), f"Bearer {TOKEN}")

    def test_401_exits_with_a_useful_message_and_never_the_token(self):
        with mock.patch.object(export_mod.urllib.request, "urlopen", _raising_urlopen(_http_401)), \
             mock.patch.object(sys, "argv", ["kovault_export.py"]), \
             mock.patch.object(export_mod, "load_config", lambda: {
                 "endpoint": "http://x/mcp", "vault_path": "/tmp/kovault-test", "auth_token": TOKEN}):
            with self.assertRaises(SystemExit) as cm:
                export_mod.main()
        msg = str(cm.exception)
        self.assertIn("401", msg)
        self.assertNotIn(TOKEN, msg)
        self.assertIn("setup", msg)          # points the user somewhere to fix it


class TestPreToolUseHook(unittest.TestCase):
    def test_no_token_sends_no_auth_header(self):
        captured = {}
        with mock.patch.object(pre_mod.urllib.request, "urlopen",
                               _capturing_urlopen(captured, b'{"a": "b"}')):
            out = pre_mod._current_updated("http://x", ["a"], None)
        self.assertIsNone(captured["req"].get_header("Authorization"))
        self.assertEqual(out, {"a": "b"})

    def test_token_is_sent_as_bearer(self):
        captured = {}
        with mock.patch.object(pre_mod.urllib.request, "urlopen", _capturing_urlopen(captured)):
            pre_mod._current_updated("http://x", ["a"], TOKEN)
        self.assertEqual(captured["req"].get_header("Authorization"), f"Bearer {TOKEN}")

    def test_401_fails_open_never_raises_and_never_prints_the_token(self):
        buf = io.StringIO()
        with mock.patch.object(pre_mod.urllib.request, "urlopen", _raising_urlopen(_http_401)), \
             mock.patch.object(sys, "stderr", buf):
            out = pre_mod._current_updated("http://x", ["a"], "wrong-token")
        self.assertIsNone(out)                       # fails open: dedup allows the fetch
        self.assertNotIn("wrong-token", buf.getvalue())
        self.assertIn("401", buf.getvalue())          # but it is distinguishable in stderr

    def test_unrelated_failure_stays_fully_silent(self):
        buf = io.StringIO()
        with mock.patch.object(pre_mod.urllib.request, "urlopen",
                               _raising_urlopen(lambda req: TimeoutError("boom"))), \
             mock.patch.object(sys, "stderr", buf):
            out = pre_mod._current_updated("http://x", ["a"], None)
        self.assertIsNone(out)
        self.assertEqual(buf.getvalue(), "")          # unchanged behaviour for every other failure


    def test_sql_tool_is_not_gated_by_debug(self):
        # the server checks sql rights per token; the hook no longer denies the call
        stdin = io.StringIO(json.dumps({"tool_name": "mcp__kovault__sql", "tool_input": {}}))
        with mock.patch.object(sys, "stdin", stdin), \
             mock.patch.object(pre_mod, "CONFIG", Path("/nonexistent/config.json")):
            pre_mod.main()                           # no SystemExit(2)


class TestPostToolUseHook(unittest.TestCase):
    def _run(self, cfg: dict, urlopen_fn):
        stdin = {"tool_name": "mcp__kovault__lookup", "tool_use_id": "t1", "session_id": "s1",
                 "tool_input": {}, "tool_response": "ok"}
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(cfg, f)
            cfg_path = f.name
        buf = io.StringIO()
        try:
            with mock.patch.object(post_mod, "CONFIG", Path(cfg_path)), \
                 mock.patch.object(sys, "stdin", io.StringIO(json.dumps(stdin))), \
                 mock.patch.object(post_mod.urllib.request, "urlopen", urlopen_fn), \
                 mock.patch.object(sys, "stderr", buf):
                post_mod.main()
        finally:
            Path(cfg_path).unlink(missing_ok=True)
        return buf.getvalue()

    def test_no_token_sends_no_auth_header(self):
        captured = {}
        self._run({"debug": True, "endpoint": "http://x/mcp"}, _capturing_urlopen(captured))
        self.assertIsNone(captured["req"].get_header("Authorization"))

    def test_token_is_sent_as_bearer(self):
        captured = {}
        self._run({"debug": True, "endpoint": "http://x/mcp", "auth_token": TOKEN},
                  _capturing_urlopen(captured))
        self.assertEqual(captured["req"].get_header("Authorization"), f"Bearer {TOKEN}")

    def test_401_never_raises_and_never_prints_the_token(self):
        out = self._run({"debug": True, "endpoint": "http://x/mcp", "auth_token": "wrong"},
                        _raising_urlopen(_http_401))
        self.assertNotIn("wrong", out)
        self.assertIn("401", out)


if __name__ == "__main__":
    unittest.main()
