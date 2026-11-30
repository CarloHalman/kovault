"""Issue 41: a trash block that also changes other fields is refused, not applied in part."""
from tests import test_write_batch as twb

HID = twb.TID


def trash(*lines):
    return "\n".join(["---", "type: task", f"id: {HID}", *lines, "trashed: true", "---"])


def trashed_rows(cur):
    return [s for s in cur.sql if "SET trashed_at=now()" in s]


class TestTrashWithOtherFields(twb.BatchCase):
    def test_plain_trash_block_still_trashes(self):
        out, cur = self.run_write([trash()])
        self.assertTrue(out.startswith("trashed tasks"), out)
        self.assertEqual(len(trashed_rows(cur)), 1)

    def test_changed_lifecycle_is_refused(self):
        out, cur = self.run_write([trash("lifecycle: archived")])
        self.assertTrue(out.startswith("(error: a block with trashed: true"), out)
        self.assertIn("lifecycle", out)
        self.assertEqual(trashed_rows(cur), [])

    def test_changed_title_is_refused(self):
        out, cur = self.run_write([trash("title: something new")])
        self.assertIn("title", out)
        self.assertEqual(trashed_rows(cur), [])

    def test_new_body_on_a_chunk_is_refused(self):
        block = f"---\ntype: header\nid: {HID}\ntrashed: true\n---\nnew body"
        out, cur = self.run_write([block])
        self.assertIn("body", out)
        self.assertEqual(trashed_rows(cur), [])

    def test_roster_delta_is_refused(self):
        out, cur = self.run_write([trash(f"blockers_add: [{twb.PID}]")])
        self.assertIn("blockers_add", out)
        self.assertEqual(trashed_rows(cur), [])

    def test_echo_of_the_stored_values_still_trashes(self):
        out, cur = self.run_write([trash("title: T", "lifecycle: live", "deadline:")])
        self.assertTrue(out.startswith("trashed tasks"), out)
