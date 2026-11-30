"""Issue 56: lookup outline_page leaves out archived chunks."""
import unittest

from kovault_mcp import server as sv

PID = "e7ac2a9c-1111-2222-3333-444444444444"


class RecordingDB:
    def __init__(self):
        self.sql = []

    def query(self, sql, params=None):
        self.sql.append(" ".join(sql.split()))
        return []

    def query_one(self, sql, params=None):
        self.sql.append(" ".join(sql.split()))
        return {"n": 0}


class TestOutlineHidesArchived(unittest.TestCase):
    def setUp(self):
        self._db = sv._DB
        sv._DB = RecordingDB()

    def tearDown(self):
        sv._DB = self._db

    def test_outline_query_excludes_archived_chunks(self):
        sv.lookup(outline_page=PID)
        outline = [q for q in sv._DB.sql if "FROM headers" in q and "ORDER BY index" in q]
        self.assertEqual(len(outline), 1, sv._DB.sql)
        self.assertIn("trashed_at IS NULL", outline[0])
        self.assertIn("lifecycle <> 'archived'", outline[0])
