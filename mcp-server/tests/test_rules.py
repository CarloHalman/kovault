"""The server serves its own rules (issue 64): the instructions core, the tool descriptions and the
resource kovault://rules. Nothing of the old vault CLAUDE.md template may be lost in the split, the
core and the descriptions must fit what Claude Code keeps, and the resource works on both protocol
eras. The prompts have their own tests in test_prompts.py."""
import asyncio
import re
import unittest

from kovault_mcp import rules
from kovault_mcp import server as sv
from tests.test_fastmcp4 import ERAS, Base

# Claude Code keeps 4,096 characters of server instructions and of the description of a tool that
# loads upfront (https://code.claude.com/docs/en/mcp, "For MCP server authors"); older versions
# kept 2,048. The core stays under 3,800 so the cut never reaches its closing pointer.
DESCRIPTION_CAP = 4096


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("`", "").replace("*", "")).lower()


# One entry per rule of the vault CLAUDE.md template, as a key phrase. Each must be found in the core, in a tool
# description or in the resource.
KEY_PHRASES = [
    "search before answering", "never answer from memory", "outline", "does not mean",
    "foo-viewer", "other language", "12 seconds", "no ranking by meaning", "never write sql",
    "backup path only", "tables: [\"groups\"]", "ids print short", "ambiguous prefix", "never guesses",
    "[\"+extra\",\"-blurb\"]", "every entry signed", "every entry bare", "do not mix the two forms",
    "members=\"full\"|\"ids\"|\"count\"", "count=true", "groups_include", "resolves to no group",
    "fetch before editing", "lifecycle: archived", "trash, never delete", "tri-state",
    "present but empty revives", "hard-deletes that audit log row", "content last changed",
    "edits log", "nickname", "never open a reply with it", "---`-fenced", "id: present",
    "not a new row", "write the page first", "fetch(outline=true)", "blockers_add",
    "blockers_remove", "members_add", "members_remove", "sources_add", "sources_remove",
    "both the full roster and a delta", "[a, b, c]", "stored only for pages and headers",
    "description: frontmatter", "fire and forget", "do not lookup", "fails on its own",
    "n committed, m failed", "never the whole batch", "responsible", "sha256", "participants",
    "by (who decided)", "at (when)", "todo|doing|done", "low|medium|high|urgent",
    "live|archived|static", "website|file|server|database", "sourcetype:", "grouptype:",
    "group_type:", "source_type:", "active|completed|idle", "scope is freeform",
    "do not narrate", "one line saying what changed", "never restate a fetched page",
    "lead with the answer", "by its title", "never print a bare uuid", "no parentheses in a title",
    "build v1.3", "one idea per chunk", "one line blurb", "[text](<kind>:<uuid>)",
    "[[wikilinks]]", "10th of december 2020 21:20", "subgroup's entries are also in its parent",
    "don't leave a task in no group", "never a placeholder date", "set status: doing only once",
    "don't leave either empty", "state the guess back", "decisions go in decisions",
    "agreed work in tasks", "up to 64 characters", "up to 256 characters", "up to 512 characters",
    "up to 1024 characters", "stored in a column named summary", "up to 16 characters",
    "_inbox/", "sources/", "vault_path",
]


class TestNothingIsLost(unittest.TestCase):
    def setUp(self):
        self.tools = {t.name: t.description for t in asyncio.run(sv.mcp.list_tools())}
        self.everything = flat(rules.CORE + " " + " ".join(self.tools.values()) + " " + rules.RULES)

    def test_every_key_phrase_is_served_somewhere(self):
        missing = [p for p in KEY_PHRASES if flat(p) not in self.everything]
        self.assertEqual(missing, [])

    def test_the_rules_that_belong_to_a_tool_are_in_its_description(self):
        need = {
            "write": ["description", "by (who decided)", "grouptype", "sourcetype", "group_type",
                      "todo|doing|done", "64", "256", "512", "1024", "members_add", "blockers",
                      "sources", "kovault://rules"],
            "lookup": ["count=true", "groups_include", "note:", "other language", "filters",
                       "columns", "kovault://rules"],
            "fetch": ["short prefix", "ambiguous prefix", "columns", "members", "outline",
                      "kovault://rules"],
        }
        for tool, words in need.items():
            text = flat(self.tools[tool])
            for w in words:
                self.assertIn(flat(w), text, f"{tool}: {w}")


class TestSizes(unittest.TestCase):
    def test_core_is_at_most_3800_characters(self):
        self.assertLessEqual(len(rules.CORE), 3800)
        self.assertEqual(rules.CORE_MAX, 3800)

    def test_the_core_wins_over_old_copies_and_points_at_the_resource(self):
        self.assertIn("win over any Kovault CLAUDE.md", rules.CORE)
        self.assertIn("kovault://rules", rules.CORE.splitlines()[-1])

    def test_the_server_sends_the_core_as_its_instructions(self):
        self.assertEqual(sv.mcp.instructions, rules.CORE)

    def test_every_tool_description_fits_what_claude_code_keeps(self):
        for t in asyncio.run(sv.mcp.list_tools()):
            self.assertLessEqual(len(t.description), DESCRIPTION_CAP, t.name)

    def test_the_text_has_no_em_or_en_dash_outside_the_old_descriptions(self):
        for text in (rules.CORE, rules.RULES):
            self.assertNotRegex(text, "[–—]")


class TestOverTheWire(Base):
    HEADERS = {"Authorization": "Bearer " + __import__("tests.test_auth", fromlist=["TOKEN"]).TOKEN}

    def test_instructions_arrive_in_each_era(self):
        # a pinned modern client skips server/discover, so the modern era is reached by probing
        for mode, version in {"auto": "2026-07-28", "legacy": "2025-11-25"}.items():
            async def body(factory):
                async with self.client(factory, mode, self.HEADERS) as c:
                    return c.protocol_version, c.instructions
            with self.subTest(version):
                proto, instructions = self.run_app(body)
                self.assertEqual(proto, version)
                self.assertEqual(instructions, rules.CORE)

    def test_the_resource_is_listed_and_read_in_each_era(self):
        for version, mode in ERAS.items():
            async def body(factory):
                async with self.client(factory, mode, self.HEADERS) as c:
                    res = await c.list_resources()
                    got = await c.read_resource("kovault://rules")
                    return c.protocol_version, res, got
            with self.subTest(version):
                proto, res, got = self.run_app(body)
                self.assertEqual(proto, version)
                self.assertEqual([str(r.uri) for r in res], ["kovault://rules"])
                self.assertEqual(res[0].mime_type, "text/markdown")
                self.assertEqual(got[0].text, rules.RULES)
                self.assertEqual(got[0].mime_type, "text/markdown")

    def test_the_resource_is_behind_the_gate(self):
        for version, mode in ERAS.items():
            async def body(factory):
                async with self.client(factory, mode, {}) as c:
                    await c.read_resource("kovault://rules")
            with self.subTest(version):
                with self.assertRaises(BaseException):
                    self.run_app(body)
