"""Issue 181: how long a lookup waits for the query vector is the setting `embedding.query_timeout`,
24 seconds when the key is missing, and the janitor checks and sets it."""
import unittest

import httpx

from kovault_mcp import server as sv
from kovault_mcp.db import DEFAULT_SETTINGS
from tests.regressions.test_issue_133 import Base


class Slow:
    def __init__(self):
        self.seen = {}

    def embed(self, text, timeout=None):
        self.seen["timeout"] = timeout
        raise httpx.ReadTimeout("busy")


class TestLookupWait(Base):
    def setUp(self):
        super().setUp()
        self._emb = sv._embedder
        self.slow = Slow()
        sv._embedder = lambda: self.slow

    def tearDown(self):
        sv._embedder = self._emb
        super().tearDown()

    def test_missing_key_means_24_seconds(self):
        self.assertNotIn("query_timeout", self.db.setting)
        _, note = sv._query_vector("anything")
        self.assertEqual(self.slow.seen["timeout"], 24.0)
        self.assertIn("within 24s", note)

    def test_the_setting_is_used(self):
        self.db.setting["query_timeout"] = 40
        _, note = sv._query_vector("anything")
        self.assertEqual(self.slow.seen["timeout"], 40.0)
        self.assertIn("within 40s", note)

    def test_an_unusable_value_falls_back(self):
        for bad in ("soon", 0, -5, None):
            self.db.setting["query_timeout"] = bad
            sv._query_vector("anything")
            self.assertEqual(self.slow.seen["timeout"], 24.0, bad)

    def test_the_default_is_seeded(self):
        self.assertEqual(DEFAULT_SETTINGS["embedding"]["query_timeout"], 24)


class TestJanitorSetsIt(Base):
    def test_set_and_stored(self):
        lines, stored = sv._set_embedding({"query_timeout": "36"})
        self.assertEqual(stored["query_timeout"], 36.0)
        self.assertEqual(self.db.stored["query_timeout"], 36.0)
        self.assertIn("Embedding setting changed.", lines)

    def test_not_a_number_is_refused(self):
        lines, stored = sv._set_embedding({"query_timeout": "soon"})
        self.assertIsNone(stored)
        self.assertIsNone(self.db.stored)

    def test_zero_is_refused(self):
        lines, stored = sv._set_embedding({"query_timeout": 0})
        self.assertIsNone(stored)


if __name__ == "__main__":
    unittest.main()
