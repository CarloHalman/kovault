"""Issue 35: lookup(outline_page=...) takes a short id prefix, the way fetch does."""
import unittest

from kovault_mcp import server as sv

PID = "2fe8cbc1-1111-2222-3333-444444444444"
HID = "aaaaaaaa-1111-2222-3333-444444444444"


class OutlineDB:
    """Knows one page. A uuid comparison against a short id fails like Postgres would."""

    def __init__(self, page_ids=(PID,)):
        self.page_ids = page_ids
        self.outline_params = None

    def query(self, sql, params=None):
        sql = " ".join(sql.split())
        if "FROM pages WHERE id::text LIKE" in sql:
            return [{"id": i} for i in self.page_ids if i.startswith(params[0].rstrip("%"))]
        if "FROM headers WHERE page_id=%s" in sql:
            if len(params[0]) < 36:
                raise RuntimeError(f'invalid input syntax for type uuid: "{params[0]}"')
            self.outline_params = params
            return [{"id": HID, "index": 0, "title": "Intro", "blurb": "b"}]
        return []


class TestOutlineShortId(unittest.TestCase):
    def setUp(self):
        self._db = sv._DB

    def tearDown(self):
        sv._DB = self._db

    def test_short_prefix_gives_the_outline(self):
        sv._DB = OutlineDB()
        out = sv.lookup(outline_page="2fe8cbc1")
        self.assertIn("PAGE OUTLINE", out)
        self.assertIn("Intro", out)
        self.assertEqual(sv._DB.outline_params[0], PID)

    def test_full_id_still_works(self):
        sv._DB = OutlineDB()
        self.assertIn("Intro", sv.lookup(outline_page=PID))

    def test_unknown_prefix_says_not_found(self):
        sv._DB = OutlineDB()
        self.assertIn("not found", sv.lookup(outline_page="ffffffff"))

    def test_ambiguous_prefix_is_named(self):
        sv._DB = OutlineDB(page_ids=(PID, "2fe8cbc1-9999-2222-3333-444444444444"))
        self.assertIn("ambiguous", sv.lookup(outline_page="2fe8cbc1"))
