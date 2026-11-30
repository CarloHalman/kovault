"""Issue 122: a whole page fetch shows the short id next to each chunk heading."""
from kovault_mcp import render as rnd
from kovault_mcp import server as sv
from tests import test_render as tr

H1 = "aaaaaaaa-1111-4222-8333-444455556666"
H2 = "bbbbbbbb-1111-4222-8333-444455556666"


class FakeDB:
    def query_one(self, sql, params=None):
        return tr.page_row()

    def query(self, sql, params=None):
        return [{"id": H1, "title": None, "body": "intro text", "index": 0},
                {"id": H2, "title": "Steps", "body": "do it", "index": 1}]


class TestPageIds:
    def test_fetch_shows_chunk_ids(self, monkeypatch):
        monkeypatch.setattr(sv, "_DB", FakeDB())
        out = sv.fetch(pages=[tr.U])
        assert "(intro) (aaaaaaaa)" in out
        assert "Steps (bbbbbbbb)" in out
        assert "intro text" in out and "do it" in out

    def test_render_without_ids_is_unchanged(self):
        out = rnd.render_page(tr.page_row(), [{"id": H2, "title": "Steps", "body": "x"}])
        assert "Steps\n" in out and "bbbbbbbb" not in out
