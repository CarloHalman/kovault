"""Issue 86: a header update that leaves out the body must not empty it."""
from kovault_mcp import blocks as bl
from tests import test_write_batch as twb

HID = "33333333-3333-3333-3333-333333333333"


def _update_sql(cur):
    return [s for s in cur.sql if s.startswith("UPDATE headers SET")]


class TestBodyOmitted(twb.BatchCase):
    def test_parser_leaves_body_out_when_none_is_given(self):
        p = bl.parse_block(f"---\ntype: header\nid: {HID}\nblurb: new\n---")
        self.assertNotIn("body", p["fields"])
        self.assertEqual(p["warnings"], [])

    def test_blurb_only_update_does_not_write_body(self):
        twb.ROW["body"] = "old body"          # the stored chunk has text that must survive
        self.addCleanup(twb.ROW.update, body=None)
        out, cur = self.run_write([f"---\ntype: header\nid: {HID}\nblurb: new\n---"])
        self.assertTrue(out.startswith("updated headers"), out)
        sql = _update_sql(cur)
        self.assertEqual(len(sql), 1)
        self.assertNotIn("body", sql[0])

    def test_body_after_fence_still_replaces(self):
        p = bl.parse_block(f"---\ntype: header\nid: {HID}\n---\nnew text")
        self.assertEqual(p["fields"]["body"], "new text")

    def test_empty_body_line_clears_it(self):
        p = bl.parse_block(f"---\ntype: header\nid: {HID}\nbody:\n---")
        self.assertIn("body", p["fields"])
        self.assertIsNone(p["fields"]["body"])
        self.assertEqual(p["warnings"], [])
