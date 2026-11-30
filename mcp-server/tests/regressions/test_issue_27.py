"""Issue 27: a chunk's sources roster is shown on fetch and accepted in `columns`."""
from kovault_mcp import server as sv
from tests import test_render as tr

S1 = "11111111-aaaa-4222-8333-444455556666"
S2 = "22222222-aaaa-4222-8333-444455556666"


class FakeDB:
    def __init__(self, sources):
        self.sources = sources

    def query_one(self, sql, params=None):
        return tr.header_row()

    def query(self, sql, params=None):
        if "header_sources" in sql:
            return [{"source_id": s} for s in self.sources]
        return []


class TestSourcesOnFetch:
    def fetch(self, monkeypatch, sources, **kw):
        monkeypatch.setattr(sv, "_DB", FakeDB(sources))
        monkeypatch.setattr(sv, "_cols", lambda t, refresh=False: tr.header_row())
        return sv.fetch(headers=[tr.U], **kw)

    def test_plain_fetch_shows_sources(self, monkeypatch):
        out = self.fetch(monkeypatch, [S1, S2])
        assert f"sources: {S1}, {S2}" in out

    def test_empty_roster_is_visible(self, monkeypatch):
        assert "sources: \n" in self.fetch(monkeypatch, [])

    def test_plus_sources_in_columns(self, monkeypatch):
        out = self.fetch(monkeypatch, [S1], columns=["+sources"])
        assert f"sources: {S1}" in out and "unknown column" not in out

    def test_bare_columns_without_sources_omit_it(self, monkeypatch):
        out = self.fetch(monkeypatch, [S1], columns=["title"])
        assert "sources:" not in out
