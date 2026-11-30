"""Issue 84: an unknown column error lists the real columns of that table."""
import unittest

from kovault_mcp import server as sv


def _col(udt="text"):
    return {"type": "text", "udt": udt, "max_len": None, "is_array": False, "is_generated": False}


SCHEMA = {
    "tasks": {c: _col() for c in ("id", "title", "description", "status", "title_norm",
                                  "trashed_at", "created_at", "lifecycle")},
}


class FakeDB:
    def query(self, sql, params=None):
        if "information_schema" in sql:     # the one re-reflection after an unknown name
            return [{"name": c, **m} for c, m in SCHEMA[params[0]].items()]
        return []

    def query_one(self, sql, params=None):
        return {"n": 0}


class TestRealColumnsListed(unittest.TestCase):
    def setUp(self):
        sv._COLS_CACHE.update({t: dict(c) for t, c in SCHEMA.items()})
        self._db = sv._DB
        sv._DB = FakeDB()

    def tearDown(self):
        for t in SCHEMA:
            sv._COLS_CACHE.pop(t, None)
        sv._DB = self._db

    def check(self, out):
        self.assertIn("unknown column", out)
        self.assertIn("the columns of tasks are:", out)
        for col in ("description", "status", "title", "lifecycle"):
            self.assertIn(col, out)
        self.assertNotIn("title_norm", out)       # machine columns stay out of the list

    def test_precise_filter_column(self):
        self.check(sv.lookup(tables=["tasks"], filters=[{"column": "freshness", "op": "=",
                                                          "value": "x"}], count=True))

    def test_precise_columns_parameter(self):
        self.check(sv.lookup(tables=["tasks"], filters=[], columns=["label"]))

    def test_fetch_columns_parameter(self):
        self.check(sv.fetch(tasks=["11111111-1111-1111-1111-111111111111"], columns=["freshness"]))

    def test_rows_filter_column(self):
        self.check(sv.rows("tasks", where=[{"column": "trashed", "value": "x"}]))

    def test_other_refusals_get_no_list(self):
        out = sv.fetch(tasks=["11111111-1111-1111-1111-111111111111"], columns=["title_norm"])
        self.assertNotIn("the columns of", out)
