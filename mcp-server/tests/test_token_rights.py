"""Several bearer tokens, each with a label and rights (read, write, sql): the token list, the
gate in front of every route, and the rights each route needs. The rights of the MCP tools are in
test_token_tools.py.

The route tests drive the real app with plain HTTP requests, as main mounts it.
"""
import asyncio
import unittest
from unittest import mock

import httpx2
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport

from kovault_mcp import server as sv
from kovault_mcp import tokens as tk
from kovault_mcp.config import Config
from tests.regressions.test_issue_71 import FakeDB as LogDB
from tests.test_auth import BODIES, ROUTES, StubDB

# obviously fake values, one per kind of token
OLD = "old-single-token-for-tests"
VIEWER = "viewer-token-for-tests-0001"
EDITOR = "editor-token-for-tests-0002"
ANALYST = "analyst-token-for-tests-0003"
ROBOT = "robot-token-for-tests-0004"
ALL_SECRETS = (OLD, VIEWER, EDITOR, ANALYST, ROBOT)

LIST = f"""
# label  rights  token
viewer   read    {VIEWER}
editor   write   {EDITOR}
analyst  sql     {ANALYST}
robot    all     {ROBOT}
"""
CFG = Config(auth_token=OLD, token_list=LIST)
TOKENS = CFG.tokens


class DB(StubDB):
    def settings(self):
        return {"debug": True}


def run_app(body, tokens=TOKENS, db=None):
    """body(factory) runs inside the app's lifespan; factory builds in-process HTTP clients."""
    old = sv._DB
    sv._DB = db or DB()

    async def go():
        app = sv.mcp.http_app(middleware=sv.http_middleware(tokens))
        async with app.router.lifespan_context(app):
            def factory(**kw):
                kw.pop("transport", None)
                return httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), **kw)
            return await body(factory)
    try:
        return asyncio.run(go())
    finally:
        sv._DB = old


def client(factory, mode, secret):
    headers = {"Authorization": f"Bearer {secret}"} if secret else {}
    return Client(StreamableHttpTransport("http://kovault/mcp", headers=headers,
                                          httpx_client_factory=factory), mode=mode)


class TestParse(unittest.TestCase):
    def test_entries_comments_and_both_separators(self):
        toks = tk.parse_token_list("# note\n\na read,write t1\n b sql t2 ;c all t3;\n")
        self.assertEqual([t.label for t in toks], ["a", "b", "c"])
        self.assertEqual(toks[0].rights, frozenset({"read", "write"}))
        self.assertEqual(toks[1].rights, frozenset({"read", "sql"}))     # sql includes read
        self.assertEqual(toks[2].rights, tk.ALL_RIGHTS)

    def test_write_and_sql_include_read_but_not_each_other(self):
        self.assertEqual(tk.parse_rights("write"), frozenset({"read", "write"}))
        self.assertEqual(tk.parse_rights("sql"), frozenset({"read", "sql"}))
        self.assertEqual(tk.parse_rights("READ"), frozenset({"read"}))

    def test_no_rights_given_keeps_full_rights(self):
        (t,) = tk.parse_token_list("robot some-token")
        self.assertEqual(t.rights, tk.ALL_RIGHTS)

    def test_a_token_set_the_old_way_has_every_right(self):
        cfg = Config(auth_token=f"{OLD},second-old-token", token_list="")
        self.assertEqual([t.rights for t in cfg.tokens], [tk.ALL_RIGHTS] * 2)
        self.assertEqual({t.label for t in cfg.tokens}, {tk.SHARED_LABEL})

    def test_the_list_is_added_to_the_old_token(self):
        self.assertEqual([t.label for t in TOKENS], ["shared", "viewer", "editor", "analyst", "robot"])

    def test_nothing_set_still_means_open(self):
        self.assertEqual(Config(auth_token="", token_list="").tokens, [])

    def test_a_list_alone_is_enough_to_close_the_server(self):
        cfg = Config(auth_token="", token_list=f"viewer read {VIEWER}")
        self.assertEqual([t.label for t in cfg.tokens], ["viewer"])

    def test_bad_lists_stop_the_server_and_never_name_a_token(self):
        bad = ["a b c d", "a reed secret-one", "a read,, secret-two", "a read", "a write",
               "a read s1\nb read s1", "x" * 65 + " read secret-three", "justonefield"]
        for text in bad:
            with self.subTest(text):
                with self.assertRaises(tk.TokenListError) as cm:
                    tk.parse_token_list(text)
                for secret in ("secret-one", "secret-two", "secret-three", " s1"):
                    self.assertNotIn(secret, str(cm.exception))

    def test_the_same_token_in_the_old_setting_and_the_list_is_refused(self):
        with self.assertRaises(tk.TokenListError) as cm:
            Config(auth_token=OLD, token_list=f"viewer read {OLD}").tokens
        self.assertNotIn(OLD, str(cm.exception))

    def test_a_token_never_shows_in_repr_or_description(self):
        for t in TOKENS:
            self.assertNotIn(t.secret, repr(t))
            self.assertNotIn(t.secret, t.describe())
            self.assertNotIn(t.secret, str(t))


class TestStartup(unittest.TestCase):
    def test_a_list_that_cannot_be_read_stops_the_server_and_names_no_token(self):
        from kovault_mcp import main
        bad = Config(auth_token=OLD, token_list="oops reed secret-in-a-typo-line")
        with mock.patch.object(main, "build", lambda: (bad, object())), \
                self.assertLogs("kovault_mcp", level="ERROR") as logs:
            with self.assertRaises(SystemExit) as cm:
                main.main()
        self.assertEqual(cm.exception.code, 2)
        self.assertIn("oops", "\n".join(logs.output))
        for secret in (OLD, "secret-in-a-typo-line"):
            self.assertNotIn(secret, "\n".join(logs.output))


class TestEveryRouteHasARight(unittest.TestCase):
    def test_routes(self):
        custom = {r.path for r in sv.mcp.http_app().routes} - {tk.MCP_PATH}
        self.assertEqual(custom, set(tk.ROUTE_RIGHT))


class TestUnlistedRights(unittest.TestCase):
    def test_an_unlisted_tool_or_path_needs_every_right(self):
        viewer = next(t for t in TOKENS if t.label == "viewer")
        robot = next(t for t in TOKENS if t.label == "robot")
        self.assertFalse(viewer.allows(None))
        self.assertTrue(robot.allows(None))


class TestRoutes(unittest.TestCase):
    ALLOWED = {"/export": {"read"}, "/page-meta": {"read"},
               "/relocate-sources": {"write"}, "/debug-log": {"write"}}

    def codes(self, secret):
        async def body(factory):
            out = {}
            async with factory(base_url="http://kovault") as c:
                headers = {"Authorization": f"Bearer {secret}"} if secret else {}
                for m, p in ROUTES:
                    r = await c.request(m, p, headers=headers, json=BODIES.get(p))
                    out[p] = r.status_code
            return out
        return run_app(body)

    def test_no_token_and_a_wrong_token_are_refused_everywhere(self):
        for secret in (None, "nope", VIEWER + "x", ""):
            codes = self.codes(secret)
            self.assertEqual(set(codes.values()), {401}, (secret, codes))

    def test_each_route_needs_its_right(self):
        for token in TOKENS:
            codes = self.codes(token.secret)
            for path, needs in self.ALLOWED.items():
                with self.subTest(token.label, path=path):
                    if needs <= token.rights:
                        self.assertNotIn(codes[path], (401, 403), codes)
                    else:
                        self.assertEqual(codes[path], 403, codes)
            self.assertNotIn(codes["/mcp"], (401, 403), codes)      # the tools decide on /mcp

    def test_the_old_single_token_still_reaches_every_route(self):
        codes = self.codes(OLD)
        self.assertNotIn(401, codes.values())
        self.assertNotIn(403, codes.values())

    def test_the_403_says_which_right_is_missing_and_names_no_token(self):
        async def body(factory):
            async with factory(base_url="http://kovault") as c:
                return await c.post("/relocate-sources", json=BODIES["/relocate-sources"],
                                    headers={"Authorization": f"Bearer {VIEWER}"})
        r = run_app(body)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["error"], "forbidden")
        self.assertIn("viewer", r.json()["detail"])
        self.assertIn("write", r.json()["detail"])
        self.assertNotIn(VIEWER, r.text)

    def test_an_unlisted_path_needs_every_right(self):
        async def body(factory):
            out = {}
            async with factory(base_url="http://kovault") as c:
                for secret in (VIEWER, EDITOR, ROBOT):
                    r = await c.get("/somewhere-new", headers={"Authorization": f"Bearer {secret}"})
                    out[secret] = r.status_code
            return out
        codes = run_app(body)
        self.assertEqual(codes[VIEWER], 403)
        self.assertEqual(codes[EDITOR], 403)
        self.assertEqual(codes[ROBOT], 404)         # past the gate, nothing there

    def test_open_mode_lets_every_route_through(self):
        async def body(factory):
            async with factory(base_url="http://kovault") as c:
                return {p: (await c.request(m, p, json=BODIES.get(p))).status_code
                        for m, p in ROUTES}
        codes = run_app(body, tokens=[])
        self.assertNotIn(401, codes.values())
        self.assertNotIn(403, codes.values())


class TestNothingLeaks(unittest.TestCase):
    def test_no_secret_in_any_log_line_or_route_reply(self):
        seen = []

        async def body(factory):
            async with factory(base_url="http://kovault") as c:
                for secret in ("nope", VIEWER):
                    for m, p in ROUTES:
                        r = await c.request(m, p, json=BODIES.get(p),
                                            headers={"Authorization": f"Bearer {secret}"})
                        seen.append(r.text)
        with self.assertLogs("kovault_mcp", level="DEBUG") as logs:
            run_app(body)
        text = "\n".join(seen) + "\n".join(logs.output)
        self.assertIn("viewer", text)                    # the label is fine to show
        for secret in ALL_SECRETS + ("nope",):
            self.assertNotIn(secret, text)

    def test_the_startup_line_names_labels_and_rights_only(self):
        line = ", ".join(t.describe() for t in TOKENS)
        self.assertIn("viewer (read)", line)
        self.assertIn("editor (read,write)", line)
        self.assertIn("analyst (read,sql)", line)
        for secret in ALL_SECRETS:
            self.assertNotIn(secret, line)


if __name__ == "__main__":
    unittest.main()
