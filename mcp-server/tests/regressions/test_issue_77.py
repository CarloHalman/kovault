"""Issue 77: sql ignores write words inside quotes and comments, and still refuses real writes."""
import unittest
from contextlib import contextmanager

from kovault_mcp import server as sv

REFUSED = "(read-only: write/DDL keywords are not allowed)"


class Cur:
    def __init__(self):
        self.ran = []

    def execute(self, sql, params=None):
        self.ran.append(sql)

    def fetchall(self):
        return []


class FakeDB:
    def __init__(self):
        self.cur = Cur()

    def settings(self):
        return {"debug": True}

    @contextmanager
    def connection(self):
        outer = self

        class Conn:
            @contextmanager
            def cursor(self):
                yield outer.cur

            def rollback(self):
                return None

        yield Conn()


class TestSqlGate(unittest.TestCase):
    def setUp(self):
        self._db = sv._DB
        sv._DB = FakeDB()

    def tearDown(self):
        sv._DB = self._db

    def passes(self, q):
        sv._DB.cur.ran.clear()
        out = sv.sql(q)
        self.assertNotEqual(out, REFUSED, q)
        self.assertTrue(sv._DB.cur.ran, q)

    def refused(self, q):
        sv._DB.cur.ran.clear()
        self.assertEqual(sv.sql(q), REFUSED, q)
        self.assertFalse(sv._DB.cur.ran, q)

    def test_write_word_inside_quotes_or_comments_passes(self):
        for q in (
            "SELECT id FROM pages WHERE title ILIKE '%drop%'",
            "SELECT id FROM pages WHERE title = 'kovault-next-update'",
            "SELECT 'it''s a delete' AS x",
            'SELECT 1 AS "update"',
            "SELECT 1 -- insert here",
            "SELECT 1 /* create /* nested copy */ grant */",
            "SELECT E'it\\'s a drop'",
        ):
            self.passes(q)

    def test_real_writes_are_still_refused(self):
        for q in (
            "SELECT 1; DROP TABLE pages",
            "SELECT 'x'; delete FROM pages",
            "WITH d AS (DELETE FROM pages RETURNING id) SELECT * FROM d",
            "SELECT 1 /* note */; UPDATE pages SET title = 'x'",
            "SELECT 1 -- note\n; TRUNCATE pages",
            "SELECT E'\\'' ; drop table pages; --'",
            "SELECT $$ x $$; COPY pages TO '/tmp/x'",
        ):
            self.refused(q)
