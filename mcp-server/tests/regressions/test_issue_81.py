"""Issue 81: `index` on a chunk update is dropped, so the reply must say so."""
from tests import test_write_batch as twb

HID = "33333333-3333-3333-3333-333333333333"


class TestIndexOnUpdate(twb.BatchCase):
    def test_index_next_to_a_blurb_warns(self):
        out, cur = self.run_write([f"---\ntype: header\nid: {HID}\nblurb: new\nindex: 5\n---"])
        self.assertTrue(out.startswith("updated headers"), out)
        self.assertIn("'index' ignored", out)

    def test_index_alone_keeps_the_no_change_line_and_warns(self):
        out, cur = self.run_write([f"---\ntype: header\nid: {HID}\nindex: 5\n---"])
        self.assertIn(f"(no change: headers {HID})", out)
        self.assertIn("'index' ignored", out)

    def test_echoed_index_stays_quiet(self):
        out, cur = self.run_write([f"---\ntype: header\nid: {HID}\nblurb: new\nindex: 0\n---"])
        self.assertNotIn("ignored", out)
