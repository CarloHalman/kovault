"""Issue 31: renaming a chunk rebuilds the chunk half of its path breadcrumb."""
from tests import test_write_batch as twb

HID = "33333333-3333-3333-3333-333333333333"


def _path_updates(cur):
    return [s for s in cur.sql if s.startswith("UPDATE headers SET path")]


class TestChunkRenamePath(twb.BatchCase):
    def test_title_change_rewrites_path(self):
        out, cur = self.run_write([f"---\ntype: header\nid: {HID}\ntitle: Voorwoord\n---"])
        self.assertTrue(out.startswith("updated headers"), out)
        self.assertEqual(len(_path_updates(cur)), 1)

    def test_path_uses_page_title_and_new_chunk_title(self):
        # the fake returns one row for every SELECT, so its title is the page title ("T")
        captured = []
        orig = twb.FakeCursor.execute

        def spy(self, sql, params=None):
            if " ".join(str(sql).split()).startswith("UPDATE headers SET path"):
                captured.append(params)
            return orig(self, sql, params)

        twb.FakeCursor.execute = spy
        self.addCleanup(setattr, twb.FakeCursor, "execute", orig)
        self.run_write([f"---\ntype: header\nid: {HID}\ntitle: Voorwoord\n---"])
        self.assertEqual(captured[0][0], "T > Voorwoord")

    def test_blurb_only_edit_leaves_path_alone(self):
        out, cur = self.run_write([f"---\ntype: header\nid: {HID}\nblurb: new\n---"])
        self.assertEqual(_path_updates(cur), [])
