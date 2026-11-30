"""Issue 67: a body edit that leaves the blurb alone warns that the blurb may be stale."""
from tests import test_write_batch as twb

HID = "33333333-3333-3333-3333-333333333333"


class TestStaleBlurb(twb.BatchCase):
    def setUp(self):
        super().setUp()
        twb.ROW.update(blurb="what the chunk says", body="old text")
        self.addCleanup(twb.ROW.update, blurb=None, body=None)

    def test_body_edit_without_blurb_warns(self):
        out, cur = self.run_write([f"---\ntype: header\nid: {HID}\n---\nnew text"])
        self.assertTrue(out.startswith("updated headers"), out)
        self.assertIn("blurb may be stale", out)

    def test_body_edit_with_new_blurb_is_quiet(self):
        out, cur = self.run_write([f"---\ntype: header\nid: {HID}\nblurb: new\n---\nnew text"])
        self.assertNotIn("stale", out)

    def test_blurb_only_edit_is_quiet(self):
        out, cur = self.run_write([f"---\ntype: header\nid: {HID}\nblurb: new\n---"])
        self.assertNotIn("stale", out)

    def test_chunk_without_a_blurb_is_quiet(self):
        twb.ROW["blurb"] = None
        out, cur = self.run_write([f"---\ntype: header\nid: {HID}\n---\nnew text"])
        self.assertNotIn("stale", out)
