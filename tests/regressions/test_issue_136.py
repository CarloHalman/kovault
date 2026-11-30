"""Issue 136: the export 401 message names where the server really keeps its tokens."""
import importlib.util
import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"
spec = importlib.util.spec_from_file_location("kovault_export_136", PLUGIN / "scripts/kovault_export.py")
export_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export_mod)


class Export401Text(unittest.TestCase):
    def test_message_names_the_secret_file_and_token_list(self):
        def raise_401(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, None)

        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "config.json"
            cfg.write_text(json.dumps({"endpoint": "http://192.0.2.5:8000/mcp", "vault_path": d,
                                       "auth_token": "wrong"}))
            with mock.patch.object(export_mod, "CONFIG", cfg), \
                    mock.patch.object(export_mod.urllib.request, "urlopen", raise_401), \
                    mock.patch("sys.argv", ["kovault_export.py"]), \
                    mock.patch("sys.stderr", io.StringIO()):
                with self.assertRaises(SystemExit) as e:
                    export_mod.main()
        msg = str(e.exception.code)
        self.assertIn("docker/secrets/kovault_auth_token.txt", msg)
        self.assertIn("KOVAULT_TOKEN_LIST", msg)
        self.assertNotIn("check KOVAULT_AUTH_TOKEN", msg)
        self.assertNotIn("wrong", msg)


if __name__ == "__main__":
    unittest.main()
