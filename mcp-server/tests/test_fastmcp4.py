"""FastMCP 4: the real server app, driven by real MCP clients over HTTP, on both protocol eras.

FastMCP 4 serves protocol 2026-07-28 and the older 2025-11-25 on the same /mcp address. Old
plugins keep working only if both stay reachable, if the identity headers still arrive in the
tool code under both, and if the bearer gate still stands in front of /mcp and every custom route.
The app is mounted exactly as main.main mounts it and called in process through ASGI.
"""
import asyncio
import unittest

import httpx2
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport

from kovault_mcp import server as sv
from tests.test_auth import BODIES, ROUTES, TOKEN, StubDB

TOOLS = {"lookup", "fetch", "snippet", "rows", "sql", "write", "janitor", "export"}
ERAS = {"2026-07-28": "2026-07-28", "2025-11-25": "legacy"}      # protocol version -> client mode


class DB(StubDB):
    def settings(self):
        return {"debug": False}


def whoami() -> str:
    """Test only: what the tool code sees of the caller's identity headers."""
    return repr(sv._identity())


class Base(unittest.TestCase):
    def setUp(self):
        self._db = sv._DB
        sv._DB = DB()
        sv.mcp.add_tool(whoami)

    def tearDown(self):
        sv.mcp.local_provider.remove_tool("whoami")
        sv._DB = self._db

    def run_app(self, body):
        """body(app, factory) runs inside the app's lifespan; factory builds in-process HTTP clients."""
        async def go():
            app = sv.mcp.http_app(middleware=sv.http_middleware([TOKEN]))
            async with app.router.lifespan_context(app):
                def factory(**kw):
                    kw.pop("transport", None)
                    return httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), **kw)
                return await body(factory)
        return asyncio.run(go())

    @staticmethod
    def client(factory, mode, headers):
        transport = StreamableHttpTransport("http://kovault/mcp", headers=headers,
                                            httpx_client_factory=factory)
        return Client(transport, mode=mode)


class TestBothProtocolEras(Base):
    HEADERS = {"Authorization": f"Bearer {TOKEN}", "X-Kovault-User": "User2",
               "X-Kovault-Actor": "human"}

    def test_each_era_lists_and_calls_tools(self):
        for version, mode in ERAS.items():
            async def body(factory):
                async with self.client(factory, mode, self.HEADERS) as c:
                    tools = {t.name for t in await c.list_tools()}
                    reply = await c.call_tool("sql", {"query": "select 1"})
                    return c.protocol_version, tools, reply.content[0].text
            with self.subTest(version):
                proto, tools, text = self.run_app(body)
                self.assertEqual(proto, version)
                self.assertTrue(TOOLS <= tools, tools)
                self.assertIn("sql is off", text)

    def test_identity_headers_reach_the_tool_code_in_each_era(self):
        for version, mode in ERAS.items():
            async def body(factory):
                async with self.client(factory, mode, self.HEADERS) as c:
                    return (await c.call_tool("whoami", {})).content[0].text
            with self.subTest(version):
                self.assertEqual(self.run_app(body), "('User2', 'human')")

    def test_no_identity_header_falls_back_to_the_defaults_in_each_era(self):
        headers = {"Authorization": f"Bearer {TOKEN}"}
        for version, mode in ERAS.items():
            async def body(factory):
                async with self.client(factory, mode, headers) as c:
                    return (await c.call_tool("whoami", {})).content[0].text
            with self.subTest(version):
                self.assertEqual(self.run_app(body), repr(sv._identity()))
                self.assertNotIn("User2", self.run_app(body))


class TestToolAnnotations(Base):
    READ_ONLY = {"lookup", "fetch", "snippet", "rows", "sql", "export"}
    DESTRUCTIVE = {"write", "janitor"}

    def test_the_hints_are_listed_in_each_era(self):
        headers = {"Authorization": f"Bearer {TOKEN}"}
        for version, mode in ERAS.items():
            async def body(factory):
                async with self.client(factory, mode, headers) as c:
                    return {t.name: t.annotations for t in await c.list_tools()}
            with self.subTest(version):
                listed = self.run_app(body)
                for name in self.READ_ONLY:
                    self.assertTrue(listed[name].read_only_hint, name)
                    self.assertFalse(listed[name].destructive_hint, name)
                for name in self.DESTRUCTIVE:
                    self.assertTrue(listed[name].destructive_hint, name)
                    self.assertFalse(listed[name].read_only_hint, name)


class TestGateInFrontOfEverything(Base):
    def test_a_client_without_a_token_cannot_connect_in_either_era(self):
        for version, mode in ERAS.items():
            async def body(factory):
                async with self.client(factory, mode, {}) as c:
                    await c.list_tools()
            with self.subTest(version):
                with self.assertRaises(BaseException):
                    self.run_app(body)

    def test_every_route_refuses_a_missing_or_wrong_token(self):
        async def body(factory):
            out = {}
            async with factory(base_url="http://kovault") as c:
                for auth in ({}, {"Authorization": "Bearer nope"}):
                    for method, path in ROUTES:
                        r = await c.request(method, path, headers=auth, json=BODIES.get(path))
                        out[(path, bool(auth))] = r.status_code
            return out
        codes = self.run_app(body)
        self.assertEqual(set(codes.values()), {401}, codes)
        self.assertEqual(len(codes), 2 * len(ROUTES))

    def test_every_custom_route_is_in_the_gated_list(self):
        mounted = {r.path for r in sv.mcp.http_app().routes}
        for path in ("/export", "/relocate-sources", "/page-meta", "/debug-log"):
            self.assertIn(path, mounted)
        self.assertEqual({p for _, p in ROUTES} - {"/mcp"}, mounted - {"/mcp"})


if __name__ == "__main__":
    unittest.main()
