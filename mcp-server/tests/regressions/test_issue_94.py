"""Issue 94: a YAML block scalar (`description: |` and indented lines) stores its text."""
import unittest

from kovault_mcp import blocks as bl

TID = "11111111-1111-1111-1111-111111111111"


def block(*lines):
    return "\n".join(["---", "type: decision", f"id: {TID}", *lines, "---"])


class TestBlockScalar(unittest.TestCase):
    def test_literal_scalar_keeps_text_and_line_breaks(self):
        p = bl.parse_block(block("description: |", "  first line", "  second: with colon",
                                 "", "  after blank", "title: Next"))
        self.assertEqual(p["fields"]["description"],
                         "first line\nsecond: with colon\n\nafter blank")
        self.assertEqual(p["fields"]["title"], "Next")
        self.assertEqual(p["warnings"], [])           # no 'unknown key' fragment of prose

    def test_folded_scalar_joins_lines(self):
        p = bl.parse_block(block("description: >-", "  one", "  two", "title: T"))
        self.assertEqual(p["fields"]["description"], "one two")

    def test_scalar_as_last_field(self):
        p = bl.parse_block(block("description: |", "    deep", "    text"))
        self.assertEqual(p["fields"]["description"], "deep\ntext")

    def test_plain_and_quoted_values_unchanged(self):
        p = bl.parse_block(block('description: "a | b"', "title: x"))
        self.assertEqual(p["fields"]["description"], "a | b")
