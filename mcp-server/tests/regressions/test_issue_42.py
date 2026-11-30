"""Issue 42: a short id prefix in a body link is expanded to the full uuid on write."""
import unittest

from kovault_mcp import server as sv

HID = "0f22826d-aaaa-bbbb-cccc-111111111111"
HID2 = "0f22826d-aaaa-bbbb-cccc-222222222222"
FROM = "99999999-9999-9999-9999-999999999999"
TID = "5e5e5e5e-aaaa-bbbb-cccc-111111111111"


class LinkCursor:
    """Knows which ids exist per table. Records writes."""

    def __init__(self, ids):
        self.ids = ids            # {table: [uuid, ...]}
        self.sql = []
        self.updates = []
        self._rows = []

    def execute(self, sql, params=None):
        s = " ".join(sql.split())
        self.sql.append(s)
        self._rows = []
        if s.startswith("SELECT id::text AS id FROM"):
            table = s.split("FROM ")[1].split()[0]
            self._rows = [{"id": i} for i in self.ids.get(table, [])
                          if i.startswith(params[0].rstrip("%"))][:2]
        elif s.startswith("SELECT 1 FROM"):
            table = s.split("FROM ")[1].split()[0]
            self._rows = [{"x": 1}] if params[0] in self.ids.get(table, []) else []
        elif s.startswith("UPDATE"):
            self.updates.append(params)

    def fetchall(self):
        return self._rows

    def fetchone(self):
        return self._rows[0] if self._rows else None


class TestShortLinks(unittest.TestCase):
    def sync(self, text, ids):
        cur = LinkCursor(ids)
        warns = sv._sync_links(cur, "header", FROM, text, "headers", "body")
        return cur, warns

    def test_unique_prefix_is_expanded_and_graphed(self):
        cur, warns = self.sync("see [Results](header:0f22826d) now", {"headers": [HID]})
        self.assertEqual(cur.updates, [(f"see [Results](header:{HID}) now", FROM)])
        self.assertEqual(warns, [])
        self.assertTrue(any(s.startswith("INSERT INTO links") for s in cur.sql), cur.sql)

    def test_other_kinds_resolve_in_their_own_table(self):
        cur, _ = self.sync("[t](task:5e5e5e5e)", {"tasks": [TID], "headers": [HID]})
        self.assertEqual(cur.updates[0][0], f"[t](task:{TID})")

    def test_ambiguous_prefix_stays_and_warns(self):
        cur, warns = self.sync("[x](header:0f22826d)", {"headers": [HID, HID2]})
        self.assertEqual(cur.updates, [])
        self.assertTrue(any("ambiguous" in w and "0f22826d" in w for w in warns), warns)

    def test_unknown_prefix_stays_and_warns(self):
        cur, warns = self.sync("[x](header:abcd1234)", {"headers": [HID]})
        self.assertEqual(cur.updates, [])
        self.assertTrue(any("abcd1234" in w and "no live header" in w for w in warns), warns)

    def test_good_and_bad_links_in_one_body(self):
        cur, warns = self.sync("[a](header:0f22826d) [b](header:abcd1234)", {"headers": [HID]})
        self.assertEqual(cur.updates[0][0], f"[a](header:{HID}) [b](header:abcd1234)")
        self.assertEqual(len(warns), 1)

    def test_full_uuid_and_web_links_are_left_alone(self):
        cur, warns = self.sync(f"[a](header:{HID}) [w](https://example.com/abcd1234)",
                               {"headers": [HID]})
        self.assertEqual(cur.updates, [])
        self.assertEqual(warns, [])

    def test_a_description_over_its_cap_is_not_rewritten(self):
        cur = LinkCursor({"tasks": [TID]})
        text = "x" * 1000 + " [t](task:5e5e5e5e)"
        warns = sv._sync_links(cur, "task", FROM, text, "tasks", "description")
        self.assertEqual(cur.updates, [])
        self.assertTrue(any("exceeds description cap" in w for w in warns), warns)
