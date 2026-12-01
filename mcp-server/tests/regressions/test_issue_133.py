"""Issue 133: the janitor checks the embedder, and changes the embedding setting only after the
same check and only for a token with the admin right."""
import contextlib
import unittest

import httpx

from kovault_mcp import server as sv
from kovault_mcp import tokens as tk
from kovault_mcp.embedding import EmbeddingClient

SETTING = {"endpoint": "http://embedding:11434", "model": "m1", "dims": 1024, "timeout": 300}


class FakeDB:
    def __init__(self, width=1024, embedded=False):
        self.setting = dict(SETTING)
        self.width, self.embedded, self.stored = width, embedded, None

    def settings(self):
        return {"embedding": self.setting, "debug": False}

    def query_one(self, sql, params=None):
        if "format_type" in sql:
            return {"t": f"halfvec({self.width})"}
        if "embedded_at IS NOT NULL" in sql:
            return {"any": self.embedded}
        return None

    def connection(self):
        db = self

        @contextlib.contextmanager
        def conn_cm():
            class Cur:
                def execute(self, sql, params=None):
                    if "INSERT INTO settings" in sql:
                        db.stored = params[0].obj

            class Conn:
                def cursor(self):
                    return contextlib.nullcontext(Cur())

                def commit(self):
                    return None
            yield Conn()
        return conn_cm()


class Base(unittest.TestCase):
    def setUp(self):
        self._db, self._raw, self._tok = sv._DB, EmbeddingClient._raw, sv._caller_token
        self.db = sv._DB = FakeDB()
        self.answer(1024)
        sv._caller_token = lambda: None          # in process: no token to check

    def tearDown(self):
        sv._DB, EmbeddingClient._raw, sv._caller_token = self._db, self._raw, self._tok

    def answer(self, width=None, exc=None):
        def raw(client, text, timeout=None):
            if exc:
                raise exc
            return [0.1] * width
        EmbeddingClient._raw = raw


class TestCheck(Base):
    def test_working_embedder(self):
        text = "\n".join(sv._embedding_check())
        self.assertIn("the model sends 1024 numbers per vector, the vector columns hold 1024", text)
        self.assertNotIn("FAILED", text)

    def test_narrow_model(self):
        self.answer(768)
        self.assertIn("cannot be padded", "\n".join(sv._embedding_check()))

    def test_unreachable(self):
        self.answer(exc=httpx.ConnectError("Name or service not known"))
        self.assertIn("unreachable from the server", "\n".join(sv._embedding_check()))

    def test_dims_differs_from_columns(self):
        self.db.setting["dims"] = 768
        self.assertIn("Set dims to 1024", "\n".join(sv._embedding_check()))


class TestSet(Base):
    def test_endpoint_change_is_checked_and_stored(self):
        lines, stored = sv._set_embedding({"endpoint": "http://192.0.2.5:11434"})
        self.assertEqual(stored["endpoint"], "http://192.0.2.5:11434")
        self.assertEqual(self.db.stored["model"], "m1")
        self.assertIn("Embedding setting changed.", lines)

    def test_failing_setting_is_not_stored(self):
        self.answer(exc=httpx.ConnectError("refused"))
        lines, stored = sv._set_embedding({"endpoint": "http://192.0.2.5:11434"})
        self.assertIsNone(stored)
        self.assertIsNone(self.db.stored)
        self.assertIn("Embedding setting NOT changed.", lines)

    def test_needs_the_admin_right(self):
        sv._caller_token = lambda: tk.Token("agent", frozenset({tk.READ, tk.WRITE}), "x")
        lines, stored = sv._set_embedding({"endpoint": "http://192.0.2.5:11434"})
        self.assertIsNone(stored)
        self.assertIn("needs the admin right", lines[0])

    def test_model_change_refused_once_rows_are_embedded(self):
        self.db.embedded = True
        lines, stored = sv._set_embedding({"model": "m2"})
        self.assertIsNone(stored)
        self.assertIn("full re-embed", lines[0])

    def test_model_change_allowed_on_an_empty_vault(self):
        _, stored = sv._set_embedding({"model": "m2"})
        self.assertEqual(stored["model"], "m2")

    def test_unknown_key_refused(self):
        lines, stored = sv._set_embedding({"modell": "m2"})
        self.assertIsNone(stored)
        self.assertIn("unknown key(s) modell", lines[0])


if __name__ == "__main__":
    unittest.main()
