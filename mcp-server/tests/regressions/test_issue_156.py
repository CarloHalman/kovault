"""#156: the token rights are tiers. A token with only the admin right can call janitor and so change
the embedding setting, as the docs say; write still includes read and nothing more."""
import unittest

from kovault_mcp import tokens as tk


class TestIssue156(unittest.TestCase):
    def test_admin_includes_write_and_read(self):
        t = tk.Token("admin", tk.parse_rights("admin"), "x")
        self.assertTrue(t.allows(tk.TOOL_RIGHT["janitor"]))
        self.assertTrue(t.allows(tk.TOOL_RIGHT["write"]))
        self.assertTrue(t.allows(tk.TOOL_RIGHT["lookup"]))

    def test_write_does_not_include_admin(self):
        self.assertEqual(tk.parse_rights("write"), frozenset({tk.READ, tk.WRITE}))

    def test_read_is_read_only(self):
        self.assertEqual(tk.parse_rights("read"), frozenset({tk.READ}))


if __name__ == "__main__":
    unittest.main()
