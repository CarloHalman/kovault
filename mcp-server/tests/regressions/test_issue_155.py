"""Issue 155: a 404 from the embedder (model not pulled) is an outage, not the row's fault."""
import httpx

from kovault_mcp import embed_worker as ew
from kovault_mcp import server


def _status(code):
    req = httpx.Request("POST", "http://192.0.2.7/v1/embeddings")
    return httpx.HTTPStatusError("x", request=req, response=httpx.Response(code, request=req))


def test_404_counts_as_endpoint_down():
    assert ew._endpoint_down(_status(404))
    assert ew._endpoint_down(_status(503))
    assert not ew._endpoint_down(_status(400))


def test_row_is_not_given_up_for_a_missing_model(monkeypatch):
    reports, calls = [], []

    class Stop:
        n = 12

        def is_set(self):
            self.n -= 1
            return self.n < 0

        def wait(self, _s):
            return False

    def fake_batch(_db, _emb, _table, ids, timeout=None):
        calls.append(ids[0])
        raise _status(404)

    monkeypatch.setattr(ew, "_pending", lambda _d, t, n: [{"id": "h0", "updated_at": 1}]
                        if t == "headers" else [])
    monkeypatch.setattr(ew, "_embed_batch", fake_batch)
    monkeypatch.setattr(ew, "_report", lambda *a, **k: reports.append(a))
    ew.run(None, lambda: None, Stop(), poll=0)
    assert len(calls) > 1 and reports == []


def test_given_up_text_calls_only_timeouts_too_slow(monkeypatch):
    texts, commits = [], []

    class DB:
        def connection(self):
            return self

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def cursor(self):
            return self

        def execute(self, sql, params=None):
            texts.append(params[1])

        def commit(self):
            commits.append(len(texts))

    ew._report(DB(), "headers", "h0", _status(400), "retry", given_up=True)
    assert "split or shorten" not in texts[0] and "HTTPStatusError" in texts[0]
    ew._report(DB(), "headers", "h1", httpx.ReadTimeout("slow"), "retry", given_up=True)
    assert "split or shorten" in texts[1]
    assert commits == [1, 2]            # each report is committed on its own


def test_janitor_line_does_not_blame_speed_for_other_failures(monkeypatch):
    class DB:
        def query(self, sql, params=None):
            return [{"t": "headers", "id": "d8684fe6-0405-41e3-b37a-d376fced07bc", "at": 5,
                     "timed_out": False}]

        def query_one(self, sql, params=None):
            return {"title": "A page"}

    monkeypatch.setattr(server, "_DB", DB())
    got = server._embed_given_up()
    assert got[0]["timed_out"] is False
