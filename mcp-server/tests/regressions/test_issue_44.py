"""Issue 44: a timestamp written in words gets an error that names the field and the format."""
from tests import test_write_batch as twb

WORDS = "24th of October 2026 22:07"


class WordsCursor(twb.FakeCursor):
    def execute(self, sql, params=None):
        super().execute(sql, params)
        if str(sql).lstrip().startswith("INSERT INTO decisions"):
            raise RuntimeError('invalid input syntax for type timestamp with time zone: '
                               f'"{WORDS}"')


class TestWordedTimestamp(twb.BatchCase):
    def write(self, block):
        cur = WordsCursor()
        twb.sv._DB = twb.FakeDB(cur)
        return twb.sv.write([block])

    def test_error_names_the_field_and_says_iso(self):
        out = self.write(f"---\ntype: decision\ntitle: D\nat: {WORDS}\n---")
        self.assertIn("error: block 0 (decision)", out)
        self.assertIn("field 'at'", out)
        self.assertIn("ISO 8601", out)
        self.assertIn("2026-10-24T20:07:00+00:00", out)
        self.assertNotIn("invalid input syntax", out)
