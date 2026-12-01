"""#166: the top token right is called admin, not sql. The tool keeps the name sql."""
import unittest

from kovault_mcp import tokens as tk


class TestIssue166(unittest.TestCase):
    def test_admin_is_the_top_tier(self):
        self.assertEqual(tk.parse_rights("admin"), tk.ALL_RIGHTS)
        self.assertEqual(tk.ALL_RIGHTS, frozenset({"read", "write", "admin"}))

    def test_the_old_word_is_no_right_any_more(self):
        self.assertIsNone(tk.parse_rights("sql"))
        with self.assertRaises(tk.TokenListError) as cm:
            tk.parse_token_list("ci sql some-token")
        self.assertIn("admin", str(cm.exception))

    def test_the_sql_tool_needs_admin(self):
        self.assertEqual(tk.TOOL_RIGHT["sql"], tk.ADMIN)
        write = tk.Token("w", tk.parse_rights("write"), "x")
        self.assertFalse(write.allows(tk.TOOL_RIGHT["sql"]))
        self.assertTrue(tk.Token("a", tk.parse_rights("admin"), "y").allows(tk.TOOL_RIGHT["sql"]))

    def test_a_description_names_the_admin_right(self):
        self.assertEqual(tk.Token("a", tk.ALL_RIGHTS, "x").describe(), "a (read,write,admin)")


if __name__ == "__main__":
    unittest.main()
