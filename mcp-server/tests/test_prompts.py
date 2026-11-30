"""The server prompts update, ingest, janitor and help replace the plugin commands of the same
names (issues 64 and 132). They are listed and render on both protocol eras, and they need no local file or
plugin script."""
import unittest

from kovault_mcp import rules
from tests.test_auth import TOKEN
from tests.test_fastmcp4 import ERAS, Base


class TestPrompts(Base):
    HEADERS = {"Authorization": f"Bearer {TOKEN}"}

    def run_client(self, mode, work):
        async def body(factory):
            async with self.client(factory, mode, self.HEADERS) as c:
                return await work(c)
        return self.run_app(body)

    def test_the_four_prompts_are_listed_in_each_era(self):
        for version, mode in ERAS.items():
            with self.subTest(version):
                prompts = self.run_client(mode, lambda c: c.list_prompts())
                self.assertEqual({p.name for p in prompts}, {"update", "ingest", "janitor", "help"})
                for p in prompts:
                    self.assertTrue(p.description, p.name)

    def test_each_prompt_renders_in_each_era(self):
        for version, mode in ERAS.items():
            for name, marker in (("update", "Harvest step"), ("janitor", "`janitor` tool"),
                                 ("help", "list of Kovault commands"),
                                 ("ingest", "Ingest content into Kovault")):
                async def work(c, name=name):
                    got = await c.get_prompt(name)
                    return got.messages[0].content.text
                with self.subTest(f"{version} {name}"):
                    text = self.run_client(mode, work)
                    self.assertIn(marker, text)

    def test_janitor_passes_the_flags_it_is_given(self):
        for version, mode in ERAS.items():
            async def work(c):
                bare = (await c.get_prompt("janitor")).messages[0].content.text
                flagged = (await c.get_prompt(
                    "janitor", {"flag1": "-lint", "flag2": "-dedupe"})).messages[0].content.text
                return bare, flagged
            with self.subTest(version):
                bare, flagged = self.run_client(mode, work)
                self.assertIn("flags` list: none (diagnose only)", bare)
                self.assertIn("flags` list: -lint, -dedupe", flagged)

    def test_the_prompts_need_no_local_file_or_plugin_script(self):
        text = "\n".join((rules.UPDATE_PROMPT, rules.JANITOR_PROMPT, rules.HELP_PROMPT,
                          rules.INGEST_PROMPT))
        for word in ("$ARGUMENTS", "allowed-tools", "vault_path", ".py", "CLAUDE_PLUGIN_ROOT", "Read tool"):
            self.assertNotIn(word, text)
        self.assertNotRegex(text, "[–—]")

    def test_the_prompts_are_behind_the_gate(self):
        for version, mode in ERAS.items():
            async def body(factory):
                async with self.client(factory, mode, {}) as c:
                    await c.list_prompts()
            with self.subTest(version):
                with self.assertRaises(BaseException):
                    self.run_app(body)


if __name__ == "__main__":
    unittest.main()
