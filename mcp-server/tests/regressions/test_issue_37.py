"""Issue 37: a quoted chunk title with a colon is stored without its quote characters."""
import unittest

from kovault_mcp import blocks as bl

PID = "22222222-2222-2222-2222-222222222222"
TITLE = "2.2.1 Business strategy: growth direction and value strategy"


def chunk(title_line):
    return f"---\ntype: header\npage_id: {PID}\nindex: 0\n{title_line}\n---\nbody"


class TestQuotedTitle(unittest.TestCase):
    def test_single_quoted_title(self):
        self.assertEqual(bl.parse_block(chunk(f"title: '{TITLE}'"))["fields"]["title"], TITLE)

    def test_double_quoted_title(self):
        self.assertEqual(bl.parse_block(chunk(f'title: "{TITLE}"'))["fields"]["title"], TITLE)

    def test_unquoted_title_unchanged(self):
        self.assertEqual(bl.parse_block(chunk(f"title: {TITLE}"))["fields"]["title"], TITLE)

    def test_quote_inside_a_title_is_kept(self):
        self.assertEqual(bl.parse_block(chunk("title: Don't panic"))["fields"]["title"], "Don't panic")
        self.assertEqual(bl.parse_block(chunk("title: 'It''s: fine'"))["fields"]["title"], "It's: fine")
