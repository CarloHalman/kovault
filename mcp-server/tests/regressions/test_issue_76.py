"""Issue 76: a dropped key gets a 'did you mean' hint from every kind's keys and common mistakes."""
import unittest

from kovault_mcp import blocks as bl


def _warns(kind, key):
    p = bl.parse_block(f"---\ntype: {kind}\ntitle: x\n{key}: v\n---")
    return p["warnings"]


class TestHints(unittest.TestCase):
    def test_summary_on_a_group_points_to_description(self):
        w = bl.parse_block("---\ntype: group\nname: g\nsummary: v\n---")["warnings"]
        self.assertEqual(len(w), 1)
        self.assertIn("did you mean 'description'", w[0])

    def test_freshness_points_to_lifecycle(self):
        self.assertIn("did you mean 'lifecycle'", _warns("task", "freshness")[0])

    def test_groups_on_a_group_points_to_members(self):
        w = bl.parse_block("---\ntype: group\nname: g\ngroups: v\n---")["warnings"]
        self.assertIn("did you mean 'members'", w[0])

    def test_decided_by_and_trashed_at(self):
        self.assertIn("did you mean 'by'", _warns("decision", "decided_by")[0])
        self.assertIn("did you mean 'trashed'", _warns("task", "trashed_at")[0])

    def test_unrelated_key_gets_no_hint_and_is_still_dropped(self):
        w = _warns("task", "colour")
        self.assertEqual(len(w), 1)
        self.assertNotIn("did you mean", w[0])
        self.assertNotIn("colour", bl.parse_block("---\ntype: task\ncolour: v\n---")["fields"])

    def test_hint_is_never_a_key_the_kind_lacks(self):
        # 'at' belongs to decisions only: a task typing 'date' must not be pointed at it
        self.assertNotIn("did you mean", _warns("task", "date")[0])

    def test_a_mistake_is_not_accepted(self):
        f = bl.parse_block("---\ntype: group\nname: g\nsummary: v\n---")["fields"]
        self.assertNotIn("summary", f)
        self.assertNotIn("description", f)
