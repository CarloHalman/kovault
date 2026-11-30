"""Embed worker: one row per request, failures passed over, one long retry, janitor reports.
Also the 12,000 character cap, the lookup fallback and the janitor list of given-up rows."""
import httpx

from kovault_mcp import embed_worker as ew
from kovault_mcp import embedding_text as et
from kovault_mcp import server


class _Stop:
    """Stands in for threading.Event: stops the loop after `n` checks, never sleeps."""
    def __init__(self, n):
        self.n = n

    def is_set(self):
        self.n -= 1
        return self.n < 0

    def wait(self, _secs):
        return False


def _timeout():
    return httpx.ReadTimeout("slow")


def _drive(monkeypatch, slow=(), down_first=0, rows=5, loops=40, retry_ok=()):
    """Rows h0..h{rows-1} wait, oldest first. A row in `slow` times out on its normal try; on the
    retry it succeeds only if it is in `retry_ok`. The first `down_first` requests find the
    endpoint down. Returns (calls, pending, reports)."""
    pending = [f"h{i}" for i in range(rows)]
    calls, reports = [], []
    state = {"down": down_first}

    def fake_pending(_db, table, limit):
        return [{"id": i, "updated_at": 1} for i in pending[:limit]] if table == "headers" else []

    def fake_batch(_db, _emb, _table, ids, timeout=None):
        assert len(ids) == 1                          # always one row per request
        rid = ids[0]
        calls.append((rid, "retry" if timeout == ew.RETRY_TIMEOUT else "first"))
        if state["down"]:
            state["down"] -= 1
            raise httpx.ConnectError("refused")
        if rid in slow and not (timeout == ew.RETRY_TIMEOUT and rid in retry_ok):
            raise _timeout()
        pending.remove(rid)
        return 1

    monkeypatch.setattr(ew, "_pending", fake_pending)
    monkeypatch.setattr(ew, "_embed_batch", fake_batch)
    monkeypatch.setattr(ew, "_report", lambda _db, t, rid, e, attempt, given_up:
                        reports.append((rid, attempt, given_up)))
    ew.run(None, lambda: None, _Stop(loops), poll=0, batch=4, max_retries=3)
    return calls, pending, reports


def test_one_row_per_request_oldest_first(monkeypatch):
    calls, pending, _ = _drive(monkeypatch, rows=3)
    assert calls == [("h0", "first"), ("h1", "first"), ("h2", "first")]
    assert pending == []


def test_timeout_passes_over_to_the_next_oldest(monkeypatch):
    calls, _, reports = _drive(monkeypatch, slow={"h0"}, retry_ok={"h0"}, rows=3)
    # h0 times out, h1 and h2 go next, then h0 gets its one retry when nothing else waits
    assert calls == [("h0", "first"), ("h1", "first"), ("h2", "first"), ("h0", "retry")]
    assert reports == [("h0", "first", False)]


def test_retry_failure_gives_up_and_reports(monkeypatch):
    calls, pending, reports = _drive(monkeypatch, slow={"h1"}, rows=3)
    assert calls == [("h0", "first"), ("h1", "first"), ("h2", "first"), ("h1", "retry")]
    assert pending == ["h1"]                          # left alone after the retry, never tried again
    assert reports == [("h1", "first", False), ("h1", "retry", True)]


def test_retry_waits_until_nothing_new_waits(monkeypatch):
    calls, _, _ = _drive(monkeypatch, slow={"h0", "h1"}, retry_ok={"h0", "h1"}, rows=4)
    firsts = [c for c in calls if c[1] == "first"]
    retries = [c for c in calls if c[1] == "retry"]
    assert firsts == [("h0", "first"), ("h1", "first"), ("h2", "first"), ("h3", "first")]
    assert retries == [("h0", "retry"), ("h1", "retry")]
    assert calls.index(("h0", "retry")) > calls.index(("h3", "first"))


def test_endpoint_down_blames_no_row(monkeypatch):
    calls, pending, reports = _drive(monkeypatch, down_first=3, rows=2)
    assert pending == [] and reports == []
    assert all(c[1] == "first" for c in calls)


def test_compose_cuts_at_12000_characters():
    row = {"path": "P > H", "blurb": "b", "body": "x" * 50_000}
    assert len(et.compose("headers", row)) == et.MAX_EMBED_CHARS == 12_000
    short = {"path": "P", "blurb": "b", "body": "short"}
    assert et.compose("headers", short) == et.compose_header_text(short)


def test_lookup_query_falls_back_when_embedder_is_slow(monkeypatch):
    seen = {}

    class Slow:
        def embed(self, text, timeout=None):
            seen["timeout"] = timeout
            raise httpx.ReadTimeout("busy")

    monkeypatch.setattr(server, "_embedder", lambda: Slow())
    vec, note = server._query_vector("anything")
    assert vec is None and "12s" in note
    assert seen["timeout"] == server.QUERY_EMBED_TIMEOUT == 12.0


def test_janitor_lists_given_up_rows(monkeypatch):
    class DB:
        def query(self, sql, params=None):
            return [{"t": "headers", "id": "d8684fe6-0405-41e3-b37a-d376fced07bc", "at": 5},
                    {"t": "headers", "id": "11111111-0000-0000-0000-000000000000", "at": 5}]

        def query_one(self, sql, params=None):
            # the second row was edited since, so it is no longer given up
            return {"title": "6.2.3 Het (her)inrichten"} if params[0].startswith("d868") else None

    monkeypatch.setattr(server, "_DB", DB())
    assert server._embed_given_up() == [
        {"table": "headers", "id": "d8684fe6", "title": "6.2.3 Het (her)inrichten",
         "timed_out": False}]


def test_report_writes_a_janitor_row(monkeypatch):
    seen = []

    class Cur:
        def execute(self, sql, params=None):
            seen.append((sql, params))

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class Conn:
        def cursor(self):
            return Cur()

        def commit(self):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class DB:
        def connection(self):
            return Conn()

    ew._report(DB(), "headers", "abc", httpx.ReadTimeout("slow"), "retry", given_up=True)
    sql, params = seen[0]
    assert "janitor_reports" in sql and params[0] == ["embed-worker"]
    assert "timed out on its retry" in params[1] and '"given_up": true' in params[2]
