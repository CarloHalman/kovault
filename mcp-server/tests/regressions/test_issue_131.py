"""Issue 131: the server stores Claude Code's call id on its debug_log row, and /debug-log adds
the plugin's conversation text to that row instead of writing a second one."""
import asyncio
import unittest
from contextlib import contextmanager

from fastmcp import Client

from kovault_mcp import server as sv


class Cur:
    def __init__(self, db):
        self.db, self._one = db, None

    def execute(self, sql, params=None):
        self.db.calls.append((sql, params))
        if sql.startswith("UPDATE debug_log"):
            self._one = {"id": "row-1"} if params[-1] in self.db.known else None
        elif "RETURNING id" in sql:
            self._one = {"id": "row-new"}

    def fetchone(self):
        return self._one


class FakeDB:
    def __init__(self, known=()):
        self.calls, self.known = [], set(known)

    def settings(self):
        return {"debug": True}

    @contextmanager
    def connection(self):
        outer = self

        class Conn:
            @contextmanager
            def cursor(self):
                yield Cur(outer)

            def commit(self):
                return None
        yield Conn()


class Req:
    def __init__(self, body):
        self.body = body

    async def json(self):
        return self.body


class Base(unittest.TestCase):
    def setUp(self):
        self._db, self._has = sv._DB, sv._debug_log_has_call_id
        sv._debug_log_has_call_id = lambda: True

    def tearDown(self):
        sv._DB, sv._debug_log_has_call_id = self._db, self._has


class TestServerRow(Base):
    def test_call_id_from_the_request_meta_is_stored(self):
        sv._DB = FakeDB()

        async def go():
            async with Client(sv.mcp) as c:
                await c.call_tool("rows", {"table": "nope"}, meta={sv.CLIENT_CALL_ID_KEY: "toolu_9"},
                                  raise_on_error=False)
        asyncio.run(go())
        sql, params = [c for c in sv._DB.calls if "INSERT INTO debug_log" in c[0]][0]
        self.assertIn("tool_use_id", sql)
        self.assertEqual(params[-1], "toolu_9")

    def test_without_the_column_the_old_row_is_written(self):
        sv._DB = FakeDB()
        sv._debug_log_has_call_id = lambda: False

        async def go():
            async with Client(sv.mcp) as c:
                await c.call_tool("rows", {"table": "nope"}, meta={sv.CLIENT_CALL_ID_KEY: "toolu_9"},
                                  raise_on_error=False)
        asyncio.run(go())
        sql, params = [c for c in sv._DB.calls if "INSERT INTO debug_log" in c[0]][0]
        self.assertNotIn("tool_use_id", sql)
        self.assertEqual(len(params), 8)


class TestDebugLogRoute(Base):
    def post(self, body):
        return asyncio.run(sv.debug_log_ingest(Req(body)))

    def test_text_joins_the_server_row(self):
        sv._DB = FakeDB(known={"toolu_1"})
        self.post({"tool": "lookup", "tool_use_id": "toolu_1", "session_id": "s1",
                   "last_user_msg": "hi", "assistant_text": "looking"})
        sqls = [c[0] for c in sv._DB.calls]
        self.assertTrue(sqls[0].startswith("UPDATE debug_log"))
        self.assertFalse(any(s.startswith("INSERT") for s in sqls))

    def test_no_server_row_writes_one(self):
        sv._DB = FakeDB()
        self.post({"tool": "lookup", "tool_use_id": "toolu_2", "last_user_msg": "hi"})
        sql, params = sv._DB.calls[-1]
        self.assertIn("INSERT INTO debug_log", sql)
        self.assertIn("toolu_2", params)

    def test_old_plugin_without_call_id_inserts_as_before(self):
        sv._DB = FakeDB()
        self.post({"tool": "lookup", "tool_input": {}, "result": "r", "duration_ms": 5})
        sql, _ = sv._DB.calls[-1]
        self.assertIn("result_summary", sql)
        self.assertFalse(any(c[0].startswith("UPDATE") for c in sv._DB.calls))


if __name__ == "__main__":
    unittest.main()
