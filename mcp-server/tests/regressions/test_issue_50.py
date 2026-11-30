"""Issue 50 (and 93): a YAML block list under a roster key is read, or reported, never dropped."""
import unittest

from kovault_mcp import blocks as bl

GID = "44444444-4444-4444-4444-444444444444"
A = "95a4b7f3-0000-4000-8000-000000000001"
B = "9a2ded00-0000-4000-8000-000000000002"


def group(*lines):
    return "\n".join(["---", "type: group", f"id: {GID}", *lines, "---"])


class TestBlockList(unittest.TestCase):
    def test_members_block_list(self):
        p = bl.parse_block(group("members:", f"  - {A}", f"  - {B}", "status: active"))
        self.assertEqual(p["members"], [A, B])
        self.assertEqual(p["fields"]["status"], "active")
        self.assertEqual(p["warnings"], [])

    def test_members_add_block_list_unindented_and_quoted(self):
        p = bl.parse_block(group("members_add:", f'- "{A}"', f"- {B}"))
        self.assertEqual(p["members_add"], [A, B])
        self.assertEqual(p["warnings"], [])

    def test_kind_prefixed_items(self):
        p = bl.parse_block(group("members:", "  - page: 95a4b7f3", "  - decision: 9a2ded00"))
        self.assertEqual(p["members"], ["95a4b7f3", "9a2ded00"])

    def test_sources_add_block_list_on_header(self):
        p = bl.parse_block(f"---\ntype: header\nid: {GID}\nsources_add:\n  - {A}\n---")
        self.assertEqual(p["sources_add"], [A])
        self.assertEqual(p["warnings"], [])

    def test_quoted_flow_list_is_read(self):                       # issue 93
        p = bl.parse_block(f'---\ntype: header\nid: {GID}\nsources: ["{A}", "{B}"]\n---')
        self.assertEqual(p["sources"], [A, B])
        self.assertEqual(p["warnings"], [])

    def test_unreadable_shape_warns_and_leaves_roster_alone(self):
        p = bl.parse_block(group("members:", "  page: 95a4b7f3", "title: x"))
        self.assertNotIn("members", p)                             # no accidental clear-all
        self.assertTrue(any("'members'" in w and "not read" in w for w in p["warnings"]),
                        p["warnings"])

    def test_empty_roster_still_clears(self):
        p = bl.parse_block(group("members:", "status: active"))
        self.assertEqual(p["members"], [])
