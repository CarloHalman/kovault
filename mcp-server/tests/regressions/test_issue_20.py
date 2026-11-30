"""Issue 20: a group write names the group, also when the block does not carry its name."""
from tests import test_write_batch as twb

GID = "44444444-4444-4444-4444-444444444444"


class TestGroupLabel(twb.BatchCase):
    def setUp(self):
        super().setUp()
        saved = dict(twb.ROW)
        twb.ROW.pop("title")                      # a group row has a name, not a title
        twb.ROW.update(name="Release work")
        self.addCleanup(lambda: (twb.ROW.clear(), twb.ROW.update(saved)))

    def test_members_only_update_prints_the_stored_name(self):
        out, cur = self.run_write([f"---\ntype: group\nid: {GID}\nmembers_add: []\n---"])
        self.assertIn('updated group "Release work"', out)
        self.assertNotIn("untitled", out)

    def test_rename_prints_the_new_name(self):
        out, cur = self.run_write([f"---\ntype: group\nid: {GID}\nname: Renamed\n---"])
        self.assertIn('updated group "Renamed"', out)
