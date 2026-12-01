"""Issue 47: lookup names an unreachable embedding service and its endpoint, not the DNS error."""
import unittest

import httpx

from kovault_mcp import server as sv

ENDPOINT = "http://user:secret@embed.example.invalid:8080/base?token=abc"


class FakeDB:
    def settings(self):
        return {"embedding": {"endpoint": ENDPOINT, "model": "m", "dims": 4}}


class Broken:
    def __init__(self, exc):
        self.exc = exc

    def embed(self, text, timeout=None):
        raise self.exc


class TestUnreachableEmbedder(unittest.TestCase):
    def setUp(self):
        self._db, self._emb = sv._DB, sv._embedder
        sv._DB = FakeDB()

    def tearDown(self):
        sv._DB, sv._embedder = self._db, self._emb

    def note(self, exc):
        sv._embedder = lambda: Broken(exc)
        vec, note = sv._query_vector("anything")
        self.assertIsNone(vec)
        return note

    def test_dns_failure_says_unreachable_and_names_the_endpoint(self):
        note = self.note(httpx.ConnectError("[Errno -2] Name or service not known"))
        self.assertIn("embedding service is unreachable", note)
        self.assertIn("http://embed.example.invalid:8080/base", note)
        self.assertNotIn("Errno", note)

    def test_endpoint_shows_no_secret(self):
        note = self.note(httpx.ConnectError("x"))
        for secret in ("secret", "user", "token", "abc"):
            self.assertNotIn(secret, note)

    def test_slow_embedder_keeps_the_timeout_note(self):
        note = self.note(httpx.ReadTimeout("busy"))
        self.assertIn("did not answer within 24s", note)
