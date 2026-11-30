"""Issue 83: fetch(members=...) arrives wrapped in its own quotes from a double-encoding client."""
from tests import test_group_member_mode as gm


class TestQuotedMembers(gm.Case):
    def test_quoted_full_is_read_as_full(self):
        out = self.fetch(30, members='"full"')
        self.assertNotIn("must be", out)
        self.assertIn("task 0", out)          # labels, although the group is above the threshold

    def test_single_quoted_count_is_read_as_count(self):
        out = self.fetch(3, members="'count'")
        self.assertNotIn("must be", out)
        self.assertIn("3 members", out)

    def test_other_values_still_fail(self):
        self.assertIn("members must be", self.fetch(3, members='"loud"'))
