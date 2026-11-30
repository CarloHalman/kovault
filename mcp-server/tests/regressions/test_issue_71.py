"""Issue 71: a tool call that raises is written to debug_log, with the error, and still raises."""
import asyncio
import unittest
from contextlib import contextmanager

from fastmcp import Client

from kovault_mcp import server as sv


class Cur:
    def __init__(self):
        self.rows = []

    def execute(self, sql, params=None):
        if "INSERT INTO debug_log" in sql:
            self.rows.append(params)


class FakeDB:
    def __init__(self, debug):
        self.cur = Cur()
        self.debug = debug

    def settings(self):
        return {"debug": self.debug}

    @contextmanager
    def connection(self):
        outer = self

        class Conn:
            @contextmanager
            def cursor(self):
                yield outer.cur

            def commit(self):
                return None

        yield Conn()


async def call_fetch_with_bad_argument():
    async with Client(sv.mcp) as c:
        return await c.call_tool("fetch", {"pages": "not a list"}, raise_on_error=False)


class TestFailedCallLogged(unittest.TestCase):
    def setUp(self):
        self._db = sv._DB

    def tearDown(self):
        sv._DB = self._db

    def test_failed_call_is_logged_with_the_error(self):
        sv._DB = FakeDB(True)
        res = asyncio.run(call_fetch_with_bad_argument())
        self.assertTrue(res.is_error)                       # the client still sees the failure
        self.assertEqual(len(sv._DB.cur.rows), 1)
        row = sv._DB.cur.rows[0]
        self.assertEqual(row[2], "fetch")
        self.assertTrue(row[4].startswith("error: "))
        self.assertTrue(row[5])                             # the error text is stored

    def test_nothing_is_logged_while_server_debug_is_off(self):
        sv._DB = FakeDB(False)
        res = asyncio.run(call_fetch_with_bad_argument())
        self.assertTrue(res.is_error)
        self.assertEqual(sv._DB.cur.rows, [])
