"""The rights of the MCP tools: a token sees only the tools it may use in tools/list and is
refused the others, on both protocol eras.

The tests drive the real app with real MCP clients over in-process HTTP, because the rights of a
call must come from the token of THAT request.
"""
import asyncio
import unittest

import httpx2
from fastmcp import Client

from kovault_mcp import server as sv
from kovault_mcp import tokens as tk
from tests.regressions.test_issue_71 import FakeDB as LogDB
from tests.test_fastmcp4 import ERAS
from tests.test_token_rights import (ALL_SECRETS, ANALYST, DB, EDITOR, OLD, ROBOT, TOKENS, VIEWER,
                                     client, run_app)

READ_TOOLS = {"lookup", "fetch", "snippet", "rows", "export"}
WRITE_TOOLS = {"write", "janitor"}
SQL_TOOLS = {"sql"}
EVERY_TOOL = READ_TOOLS | WRITE_TOOLS | SQL_TOOLS

# what each token should see in tools/list
VISIBLE = {
    OLD: EVERY_TOOL,
    VIEWER: READ_TOOLS,
    EDITOR: READ_TOOLS | WRITE_TOOLS,       # write includes read
    ANALYST: READ_TOOLS | SQL_TOOLS,        # sql includes read
    ROBOT: EVERY_TOOL,
}


class TestEveryToolHasARight(unittest.TestCase):
    def test_tools(self):
        registered = {t.name for t in asyncio.run(sv.mcp.list_tools())}
        self.assertEqual(registered, set(tk.TOOL_RIGHT))


class TestToolsOverHttp(unittest.TestCase):
    def listed(self, secret, mode):
        async def body(factory):
            async with client(factory, mode, secret) as c:
                return {t.name for t in await c.list_tools()}
        return run_app(body)

    def test_each_token_sees_only_the_tools_it_may_use_in_each_era(self):
        for version, mode in ERAS.items():
            for secret, expected in VISIBLE.items():
                with self.subTest(version, token=secret):
                    self.assertEqual(self.listed(secret, mode), expected)

    def test_a_read_token_is_refused_write_janitor_and_sql_in_each_era(self):
        calls = {"write": {"blocks": []}, "janitor": {}, "sql": {"query": "select 1"}}
        for version, mode in ERAS.items():
            async def body(factory):
                out = {}
                async with client(factory, mode, VIEWER) as c:
                    for name, args in calls.items():
                        r = await c.call_tool(name, args, raise_on_error=False)
                        out[name] = (r.is_error, r.content[0].text)
                return out
            with self.subTest(version):
                for name, (is_error, text) in run_app(body).items():
                    self.assertTrue(is_error, name)
                    self.assertIn("viewer", text)
                    self.assertIn(f"may not use the {name} tool", text)
                    self.assertNotIn(VIEWER, text)

    def test_a_read_token_can_still_read_in_each_era(self):
        for version, mode in ERAS.items():
            async def body(factory):
                async with client(factory, mode, VIEWER) as c:
                    return await c.call_tool("rows", {"table": "nope"}, raise_on_error=False)
            with self.subTest(version):
                r = run_app(body)
                self.assertFalse(r.is_error)
                self.assertEqual(r.content[0].text, "(unknown table nope)")

    def test_a_write_token_can_write_and_cannot_use_sql_in_each_era(self):
        for version, mode in ERAS.items():
            async def body(factory):
                async with client(factory, mode, EDITOR) as c:
                    w = await c.call_tool("write", {"blocks": []}, raise_on_error=False)
                    q = await c.call_tool("sql", {"query": "select 1"}, raise_on_error=False)
                    return w, q
            with self.subTest(version):
                w, q = run_app(body)
                self.assertNotIn("may not use", w.content[0].text if w.content else "")
                self.assertTrue(q.is_error)
                self.assertIn("may not use the sql tool", q.content[0].text)

    def test_a_sql_token_reaches_the_sql_tool_and_cannot_write(self):
        async def body(factory):
            async with client(factory, "2026-07-28", ANALYST) as c:
                q = await c.call_tool("sql", {"query": "DELETE FROM pages"}, raise_on_error=False)
                w = await c.call_tool("write", {"blocks": []}, raise_on_error=False)
                return q, w
        q, w = run_app(body)
        self.assertIn("only SELECT / WITH", q.content[0].text)     # the tool's own check, not ours
        self.assertTrue(w.is_error)
        self.assertIn("may not use the write tool", w.content[0].text)

    def test_the_old_single_token_keeps_full_rights_in_each_era(self):
        for version, mode in ERAS.items():
            async def body(factory):
                async with client(factory, mode, OLD) as c:
                    q = await c.call_tool("sql", {"query": "DELETE FROM pages"}, raise_on_error=False)
                    w = await c.call_tool("write", {"blocks": []}, raise_on_error=False)
                    return q, w
            with self.subTest(version):
                q, w = run_app(body)
                self.assertIn("only SELECT / WITH", q.content[0].text)
                self.assertNotIn("may not use", w.content[0].text if w.content else "")

    def test_a_missing_or_wrong_token_cannot_connect_in_either_era(self):
        for version, mode in ERAS.items():
            for secret in (None, "nope", VIEWER + "x"):
                async def body(factory):
                    async with client(factory, mode, secret) as c:
                        await c.list_tools()
                with self.subTest(version, token=secret):
                    with self.assertRaises(BaseException):
                        run_app(body)

    def test_each_call_uses_the_token_of_that_call(self):
        # one app, one client each, interleaved: the rights follow the request, not the session
        async def body(factory):
            async with client(factory, "2026-07-28", VIEWER) as v, \
                    client(factory, "2026-07-28", ROBOT) as r:
                a = await v.call_tool("sql", {"query": "DELETE FROM pages"}, raise_on_error=False)
                b = await r.call_tool("sql", {"query": "DELETE FROM pages"}, raise_on_error=False)
                c = await v.call_tool("sql", {"query": "DELETE FROM pages"}, raise_on_error=False)
                return a, b, c
        a, b, c = run_app(body)
        self.assertTrue(a.is_error)
        self.assertIn("only SELECT / WITH", b.content[0].text)
        self.assertTrue(c.is_error)

    def test_open_mode_keeps_every_tool(self):
        for version, mode in ERAS.items():
            async def body(factory):
                async with client(factory, mode, None) as c:
                    return {t.name for t in await c.list_tools()}
            with self.subTest(version):
                self.assertEqual(run_app(body, tokens=[]), EVERY_TOOL)

    def test_a_request_that_skipped_the_gate_gets_no_tools(self):
        # an app built without the gate is a wiring mistake: it must close, not open
        async def go():
            app = sv.mcp.http_app()
            async with app.router.lifespan_context(app):
                def factory(**kw):
                    kw.pop("transport", None)
                    return httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), **kw)
                async with client(factory, "2026-07-28", None) as c:
                    listed = {t.name for t in await c.list_tools()}
                    r = await c.call_tool("rows", {"table": "nope"}, raise_on_error=False)
                    return listed, r
        old, sv._DB = sv._DB, DB()
        try:
            listed, r = asyncio.run(go())
        finally:
            sv._DB = old
        self.assertEqual(listed, set())
        self.assertTrue(r.is_error)

    def test_in_process_calls_are_not_checked(self):
        async def go():
            async with Client(sv.mcp) as c:
                return {t.name for t in await c.list_tools()}
        self.assertEqual(asyncio.run(go()), EVERY_TOOL)


class TestNothingLeaksFromTools(unittest.TestCase):
    def test_no_secret_in_a_refusal_or_its_log_line(self):
        seen = []

        async def body(factory):
            async with client(factory, "2026-07-28", VIEWER) as c:
                r = await c.call_tool("sql", {"query": "select 1"}, raise_on_error=False)
                seen.append(r.content[0].text)
        with self.assertLogs("kovault_mcp", level="DEBUG") as logs:
            run_app(body)
        text = "\n".join(seen) + "\n".join(logs.output)
        self.assertIn("viewer", text)                    # the label is fine to show
        for secret in ALL_SECRETS:
            self.assertNotIn(secret, text)


    def test_a_refusal_is_recorded_in_the_call_log_with_the_label_only(self):
        db = LogDB(True)
        db.query = lambda sql, params=None: []

        async def body(factory):
            async with client(factory, "2026-07-28", VIEWER) as c:
                await c.call_tool("rows", {"table": "nope"}, raise_on_error=False)
                await c.call_tool("sql", {"query": "select 1"}, raise_on_error=False)
        run_app(body, db=db)
        rows = db.cur.rows
        self.assertEqual([r[2] for r in rows], ["rows", "sql"])
        self.assertEqual(rows[0][4], "ok (token: viewer)")
        self.assertEqual(rows[1][4], "error: ToolError (token: viewer)")
        self.assertIn("may not use the sql tool", rows[1][5])
        for row in rows:
            for field in row:
                self.assertNotIn(VIEWER, str(field))


if __name__ == "__main__":
    unittest.main()
