"""Issue 61: fetch takes id and ids, and finds the kind of each id itself."""
import unittest

from kovault_mcp import server as sv
from tests import test_column_modes as cm

TID = cm.TID


class KindDB(cm.FakeDB):
    """Answers the kind lookup from `where`: a list of (table,) matches for any prefix."""

    def __init__(self, where):
        super().__init__([cm.TASK_ROW])
        self.where = where

    def query(self, sql, params=None):
        if "UNION ALL" in sql:
            return [{"t": t} for t in self.where]
        return super().query(sql, params)


class TestIdAndIds(cm.Case):
    def run_fetch(self, where, **kw):
        sv._DB = KindDB(where)
        return sv.fetch(**kw)

    def test_id_is_fetched_as_its_kind(self):
        out = self.run_fetch(["tasks"], id=TID)
        self.assertIn("title: ship", out)
        self.assertIn("type: task", out)

    def test_ids_list_with_a_short_prefix(self):
        out = self.run_fetch(["tasks"], ids=[TID[:8]])
        self.assertIn("title: ship", out)

    def test_ids_beside_a_kind_list(self):
        out = self.run_fetch(["tasks"], tasks=[TID], ids=[TID])
        self.assertEqual(out.count("title: ship"), 2)

    def test_unknown_id_is_named(self):
        out = self.run_fetch([], ids=["deadbeef"])
        self.assertIn("id starting 'deadbeef' not found", out)

    def test_an_id_in_two_kinds_is_ambiguous(self):
        out = self.run_fetch(["tasks", "decisions"], id="1111")
        self.assertIn("ambiguous id prefix '1111'", out)
        self.assertIn("task", out)
        self.assertIn("decision", out)

    def test_quoted_id_is_read(self):
        out = self.run_fetch(["tasks"], id=f'"{TID}"')
        self.assertIn("title: ship", out)
