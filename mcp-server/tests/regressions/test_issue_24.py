"""Issue 24: fetching one source shows the first 20 citing chunks and a count of the rest."""
from kovault_mcp import server as sv

SID = "99999999-aaaa-4222-8333-444455556666"


def hid(i):
    return f"{i:08x}-0000-4000-8000-000000000000"


class FakeDB:
    def __init__(self, n):
        self.n = n

    def query_one(self, sql, params=None):
        return {"id": SID, "title": "Book", "type": "file", "reference": "/a/b.md",
                "lifecycle": "live"}

    def query(self, sql, params=None):
        return [{"header_id": hid(i)} for i in range(self.n)]


class TestSourceReferences:
    def fetch(self, monkeypatch, n, **kw):
        monkeypatch.setattr(sv, "_DB", FakeDB(n))
        return sv.fetch(sources=[SID], **kw)

    def test_default_caps_at_twenty(self, monkeypatch):
        out = self.fetch(monkeypatch, 261)
        assert hid(19) in out and hid(20) not in out
        assert "261 chunks cite this source, 241 not shown" in out

    def test_small_roster_is_unchanged(self, monkeypatch):
        out = self.fetch(monkeypatch, 20)
        assert hid(19) in out and "not shown" not in out

    def test_full_lists_every_id(self, monkeypatch):
        out = self.fetch(monkeypatch, 261, references="full")
        assert hid(260) in out and "not shown" not in out

    def test_count_drops_the_roster(self, monkeypatch):
        out = self.fetch(monkeypatch, 261, references="count")
        assert "referenced by" not in out.split("\n(261")[0]
        assert "261 chunks cite this source" in out

    def test_bad_value_is_refused(self, monkeypatch):
        assert "references must be" in self.fetch(monkeypatch, 3, references="ids")
