"""Issue 57: lookup ignored `limit`. Without it the ladder still gives 9 chunks and 6 pages at
most; with it the ranked CHUNKS and PAGES lists hold that many rows, up to 200."""
import pytest

from kovault_mcp import server as sv

N = 40
SETTINGS = {"rrf_k": 60, "ladder_chunks": {"r": 0.0, "floor": 3, "cap": 9},
            "ladder_pages": {"r": 0.0, "floor": 1, "cap": 6}}


def uid(n):
    return f"00000000-0000-0000-0000-{n:012d}"


class DB:
    def settings(self):
        return SETTINGS

    def query_one(self, sql, params=None):
        return {"n": 0}

    def query(self, sql, params=None):
        s = " ".join(str(sql).split())
        if s.startswith("SELECT page_id AS id"):
            return [{"id": uid(i), "n": 1} for i in range(N)]
        if s.startswith("SELECT id, title, summary FROM pages"):
            return [{"id": pid, "title": f"P{pid[-2:]}", "summary": "s"} for pid in params[0]]
        return []


@pytest.fixture
def lookup(monkeypatch):
    hits = {uid(i): {"id": uid(i), "page_id": uid(i), "title": f"C{i}", "disp": "d",
                     "keyword": float(N - i)} for i in range(N)}
    monkeypatch.setattr(sv, "_DB", DB())
    monkeypatch.setattr(sv, "_keyword_hits", lambda t, inc, exc: hits)
    monkeypatch.setattr(sv, "_query_vector", lambda text: (None, None))
    monkeypatch.setattr(sv, "_graph_points", lambda inc, exc: {})

    def run(**kw):
        out = sv.lookup(tables=["headers"], include=["x"], **kw)
        chunks, pages = out.split("\nPAGES\n")[0], out.split("\nPAGES\n")[1]
        n_chunks = len(chunks.splitlines()) - 2
        n_pages = len([ln for ln in pages.splitlines()[1:] if "|" in ln and not ln.startswith("hits")])
        return n_chunks, n_pages
    return run


def test_without_limit_the_defaults_hold(lookup):
    assert lookup() == (9, 6)


def test_limit_sets_both_lists(lookup):
    assert lookup(limit=20) == (20, 20)
    assert lookup(limit=2) == (2, 2)


def test_limit_is_capped(lookup, monkeypatch):
    monkeypatch.setattr(sv, "ROWS_LIMIT_CAP", 25)
    assert lookup(limit=1000) == (25, 25)
