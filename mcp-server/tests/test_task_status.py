"""A task's status changes only when the write sets `status:`. Editing its title or description
leaves a todo task as it is, and so does every maintenance pass.
"""
import unittest

from kovault_mcp import server as sv
from tests.test_people import ScriptedCursor
from tests.test_write_batch import SCHEMA, FakeCursor, FakeDB

TID = "11111111-1111-1111-1111-111111111111"


class ParamCursor(FakeCursor):
    """FakeCursor that also keeps the bound params (the edit log's payload)."""

    def __init__(self):
        super().__init__()
        self.calls: list[tuple] = []

    def execute(self, sql, params=None):
        self.calls.append((" ".join(str(sql).split()), params))
        super().execute(sql, params)


class Case(unittest.TestCase):
    def setUp(self):
        sv._COLS_CACHE.update({t: dict(c) for t, c in SCHEMA.items()})
        self._db = sv._DB

    def tearDown(self):
        for t in SCHEMA:
            sv._COLS_CACHE.pop(t, None)
        sv._DB = self._db

    def update(self, table="tasks", fields=None, actor="ai"):
        cur = FakeCursor()
        res = sv._update_one(cur, table, TID, fields or {}, "user1", actor)
        return res, cur

    def sets_status(self, cur) -> bool:
        return any("SET status" in s and "UPDATE tasks" in s for s in cur.sql)


class TestNoAutomaticMove(Case):
    def test_description_edit_leaves_status_alone(self):
        res, cur = self.update(fields={"description": "now doing this"})
        self.assertFalse(self.sets_status(cur))
        self.assertEqual(len(res), 2)

    def test_title_edit_leaves_status_alone(self):
        _, cur = self.update(fields={"title": "renamed"})
        self.assertFalse(self.sets_status(cur))

    def test_edit_log_holds_only_the_written_fields(self):
        cur = ParamCursor()
        sv._update_one(cur, "tasks", TID, {"description": "d"}, "user1", "ai")
        edit = next(p for s, p in cur.calls if s.startswith("INSERT INTO edits"))
        self.assertNotIn("status", edit[3])

    def test_explicit_status_is_still_written(self):
        _, cur = self.update(fields={"description": "d", "status": "doing"})
        update = next(s for s in cur.sql if s.startswith("UPDATE tasks SET"))
        self.assertIn("status = %s", update)

    def test_triage_fields_do_not_touch_status(self):
        for field in ({"priority": "high"}, {"scope": "2 weeks"}, {"deadline": "2026-01-01"},
                      {"responsible": ["user1"]}, {"lifecycle": "static"}):
            _, cur = self.update(fields=field)
            self.assertFalse(self.sets_status(cur), field)


class TestThroughWrite(Case):
    def _write(self, blocks):
        cur = FakeCursor()
        sv._DB = FakeDB(cur)
        return sv.write(blocks), cur

    def test_edit_reply_does_not_mention_a_status_move(self):
        out, cur = self._write([f"---\ntype: task\nid: {TID}\ndescription: real work\n---"])
        self.assertFalse(self.sets_status(cur))
        self.assertNotIn("todo->doing", out)
        self.assertEqual(len(out.splitlines()), 1)

    def test_insert_does_not_move_status(self):
        out, cur = self._write(["---\ntype: task\ntitle: brand new\ndescription: d\n---"])
        self.assertFalse(self.sets_status(cur))
        self.assertIn("inserted tasks", out)


class TestMaintenancePassesNeverMoveStatus(Case):
    def test_normalize_people_issues_no_status_write(self):
        cur = ScriptedCursor([
            [{"key": "user1", "name": "user1"}],
            [], [{"id": TID, "v": ["User1"]}], [], [],
        ])
        sv._janitor_normalize_people(cur, "janitor")
        self.assertTrue(cur.updates)
        self.assertFalse(any("status" in s for s, _ in cur.updates))


class TestTextsDoNotPromiseIt(unittest.TestCase):
    def test_rules_and_tool_description(self):
        from kovault_mcp import rules
        self.assertNotIn("moves it to `doing`", rules.RULES)
        doc = sv.write.__doc__ or getattr(sv.write, "description", "") or ""
        self.assertNotIn("moves it to `doing`", doc)


if __name__ == "__main__":
    unittest.main()
