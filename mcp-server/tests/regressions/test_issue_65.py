"""Issue 65: precise lookup accepts eq, matches uuid columns by prefix and names the allowed ops."""
import unittest

from kovault_mcp import server as sv

PID = "e7ac2a9c-1111-2222-3333-444444444444"


def _col(udt="text"):
    return {"type": "uuid" if udt == "uuid" else "text", "udt": udt, "max_len": None,
            "is_array": False, "is_generated": False}


SCHEMA = {
    "headers": {"id": _col("uuid"), "page_id": _col("uuid"), "title": _col(), "blurb": _col(),
                "trashed_at": _col(), "created_at": _col()},
}


class RecordingDB:
    def __init__(self):
        self.sql = []
        self.params = []

    def query(self, sql, params=None):
        self.sql.append(" ".join(sql.split()))
        self.params.append(params)
        return []

    def query_one(self, sql, params=None):
        self.sql.append(" ".join(sql.split()))
        self.params.append(params)
        return {"n": 0}


class Case(unittest.TestCase):
    def setUp(self):
        sv._COLS_CACHE.update({t: dict(c) for t, c in SCHEMA.items()})
        self._db = sv._DB
        sv._DB = RecordingDB()

    def tearDown(self):
        for t in SCHEMA:
            sv._COLS_CACHE.pop(t, None)
        sv._DB = self._db

    def lookup(self, column, op, value):
        return sv.lookup(tables=["headers"], filters=[{"column": column, "op": op, "value": value}],
                         count=True)


class TestOps(Case):
    def test_eq_is_accepted_as_equals(self):
        out = self.lookup("title", "eq", "Intro")
        self.assertIn("hits: 0", out)
        self.assertIn("title = %s", sv._DB.sql[-1])

    def test_unknown_op_lists_the_allowed_ones(self):
        out = self.lookup("title", "like", "x")
        for op in ("=", "ilike", "in", "eq"):
            self.assertIn(op, out)

    def test_rows_tool_accepts_eq_too(self):
        out = sv.rows("headers", where=[{"column": "title", "op": "eq", "value": "Intro"}])
        self.assertNotIn("not allowed", out)


class TestUuidColumns(Case):
    def test_ilike_on_a_uuid_column_compares_text(self):
        out = self.lookup("page_id", "ilike", "e7ac2a9c")
        self.assertIn("hits: 0", out)
        self.assertIn("page_id::text ILIKE %s", sv._DB.sql[-1])
        self.assertEqual(sv._DB.params[-1][-1], "e7ac2a9c%")

    def test_ilike_keeps_a_pattern_the_caller_wrote(self):
        self.lookup("id", "ilike", "%a9c")
        self.assertEqual(sv._DB.params[-1][-1], "%a9c")

    def test_equals_with_a_short_id_matches_by_prefix(self):
        self.lookup("page_id", "=", "e7ac2a9c")
        self.assertIn("page_id::text LIKE %s", sv._DB.sql[-1])
        self.assertEqual(sv._DB.params[-1][-1], "e7ac2a9c%")

    def test_equals_with_a_full_id_stays_exact(self):
        self.lookup("page_id", "=", PID)
        self.assertIn("page_id = %s", sv._DB.sql[-1])
