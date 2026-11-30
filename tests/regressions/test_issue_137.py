"""Issue 137: the relocate script sends the auth token to /relocate-sources."""
import importlib.util
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"
spec = importlib.util.spec_from_file_location("kovault_relocate_137", PLUGIN / "scripts/kovault_relocate.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class Resp:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return b'{"updated": 2}'


class RelocateToken(unittest.TestCase):
    def _call(self, token):
        seen = {}

        def fake(req, timeout=None):
            seen["req"] = req
            return Resp()

        with mock.patch.object(mod.urllib.request, "urlopen", fake):
            res = mod.rewrite_refs("http://192.0.2.5:8000/mcp", "/old", "/new", "someone", token)
        return seen["req"], res

    def test_token_sent(self):
        req, res = self._call("t0ken")
        self.assertEqual(req.get_header("Authorization"), "Bearer t0ken")
        self.assertEqual(res["updated"], 2)
        self.assertTrue(req.full_url.endswith("/relocate-sources"))

    def test_no_token_no_header(self):
        req, _ = self._call(None)
        self.assertIsNone(req.get_header("Authorization"))


if __name__ == "__main__":
    unittest.main()
