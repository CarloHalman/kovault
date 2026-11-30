"""Issue 45: the vector query asks pgvector for an iterative index scan, in its own transaction."""
import unittest

from kovault_mcp import server as sv
from tests import test_write_batch as twb

QVEC = "[0.1,0.2]"


class VectorCursor(twb.FakeCursor):
    def fetchall(self):
        return [{"id": "e7ac2a9c-1111-2222-3333-444444444444", "page_id": None,
                 "title": "t", "disp": "d", "score": 0.5}]


class TestIterativeScan(unittest.TestCase):
    def setUp(self):
        self._db = sv._DB
        self.cur = VectorCursor()
        sv._DB = twb.FakeDB(self.cur)

    def tearDown(self):
        sv._DB = self._db

    def test_setting_is_sent_before_the_vector_query(self):
        for table in ("headers", "tasks"):
            self.cur.sql.clear()
            hits = sv._vector_hits(table, QVEC)
            self.assertEqual(len(hits), 1)
            self.assertEqual(self.cur.sql[0], "SET LOCAL hnsw.iterative_scan = relaxed_order")
            self.assertIn("<=>", self.cur.sql[1])
