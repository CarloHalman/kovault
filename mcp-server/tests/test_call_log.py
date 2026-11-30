"""Server middleware: every tool call is timed and recorded in debug_log, errors included, and
only while the server's `debug` setting is on."""
import asyncio
import unittest

from fastmcp import Client

from kovault_mcp import server as sv
from tests.regressions import test_issue_71


class FakeDB(test_issue_71.FakeDB):
    def query(self, sql, params=None):
        return []


async def call(name, args):
    async with Client(sv.mcp) as c:
        return await c.call_tool(name, args, raise_on_error=False)


class TestCallLog(unittest.TestCase):
    def setUp(self):
        self._db = sv._DB

    def tearDown(self):
        sv._DB = self._db

    def test_a_successful_call_is_recorded_with_its_reply_and_a_server_time(self):
        sv._DB = FakeDB(True)
        res = asyncio.run(call("rows", {"table": "nope"}))
        self.assertFalse(res.is_error)
        self.assertEqual(len(sv._DB.cur.rows), 1)
        session, user, tool, tool_input, summary, text, tokens, ms = sv._DB.cur.rows[0]
        self.assertEqual(tool, "rows")
        self.assertEqual(summary, "ok")
        self.assertEqual(text, "(unknown table nope)")
        self.assertEqual(tokens, len(text) // 4)
        self.assertIsInstance(ms, int)
        self.assertGreaterEqual(ms, 0)

    def test_a_failed_call_is_recorded_as_an_error_and_still_fails(self):
        sv._DB = FakeDB(True)
        res = asyncio.run(call("fetch", {"pages": "not a list"}))
        self.assertTrue(res.is_error)
        row = sv._DB.cur.rows[0]
        self.assertEqual(row[2], "fetch")
        self.assertTrue(row[4].startswith("error: "))
        self.assertGreaterEqual(row[7], 0)

    def test_nothing_is_written_while_debug_is_off(self):
        sv._DB = FakeDB(False)
        asyncio.run(call("rows", {"table": "nope"}))
        asyncio.run(call("fetch", {"pages": "not a list"}))
        self.assertEqual(sv._DB.cur.rows, [])

    def test_a_broken_log_does_not_change_the_reply(self):
        class Broken(FakeDB):
            def connection(self):
                raise RuntimeError("database down")
        sv._DB = Broken(True)
        res = asyncio.run(call("rows", {"table": "nope"}))
        self.assertFalse(res.is_error)
        self.assertEqual(res.content[0].text, "(unknown table nope)")


if __name__ == "__main__":
    unittest.main()
