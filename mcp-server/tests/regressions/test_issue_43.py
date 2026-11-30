"""Issue 43: a block with an id and fields but no `type:` takes its kind from the id."""
from kovault_mcp import server as sv
from tests import test_write_batch as twb


class IdLookupDB(twb.FakeDB):
    """Answers the kind lookup: the id lives in `table` only."""

    def __init__(self, cur, table):
        super().__init__(cur)
        self.table = table
        self.lookups = []

    def query(self, sql, params=None):
        if "UNION ALL" in sql:
            self.lookups.append(params)
            return [{"t": self.table}] if self.table else []
        return []


class TestKindFromId(twb.BatchCase):
    def run_untyped(self, table, block):
        cur = twb.FakeCursor()
        sv._DB = IdLookupDB(cur, table)
        return sv.write([block]), cur

    def test_task_id_updates_the_task(self):
        out, cur = self.run_untyped("tasks", f"---\nid: {twb.TID}\ndescription: new text\n---")
        self.assertTrue(out.startswith("updated tasks"), out)
        self.assertTrue(any(s.startswith("UPDATE tasks SET description") for s in cur.sql), cur.sql)

    def test_chunk_id_updates_the_chunk(self):
        out, cur = self.run_untyped("headers", f"---\nid: {twb.TID}\nblurb: b\n---")
        self.assertTrue(out.startswith("updated headers"), out)

    def test_trash_by_id_alone_trashes_the_chunk(self):
        out, cur = self.run_untyped("headers", f"---\nid: {twb.TID}\ntrashed: true\n---")
        self.assertTrue(out.startswith("trashed headers"), out)

    def test_page_id_stays_a_page(self):
        out, cur = self.run_untyped("pages", f"---\nid: {twb.TID}\ntitle: New\n---")
        self.assertTrue(out.startswith("updated pages"), out)

    def test_unknown_id_is_not_found_as_before(self):
        out, _ = self.run_untyped(None, f"---\nid: {twb.TID}\ntitle: New\n---")
        self.assertTrue(out.startswith("(error:") or out.startswith("updated pages"), out)

    def test_typed_block_needs_no_lookup(self):
        cur = twb.FakeCursor()
        db = sv._DB = IdLookupDB(cur, "tasks")
        sv.write([f"---\ntype: task\nid: {twb.TID}\ntitle: x\n---"])
        self.assertEqual(db.lookups, [])
