"""Background embedding worker (F6).

Writes ack immediately with `embedded_at` left NULL; this daemon is the "waiting list": it drains
the pending set (`embedded_at IS NULL OR embedded_at < updated_at`) oldest-first and writes the
vectors back. `janitor -embed` stays the manual backstop and a restart just resumes draining.

One row per request, always. A CPU embedder needs minutes for one long chunk, so a batch only
makes each request slower and more likely to time out, without making the queue any faster.

A row that fails or times out is passed over, so the next oldest row goes next and one slow row
never blocks the rows behind it. When nothing else waits, each passed-over row gets ONE retry with
`RETRY_TIMEOUT`. If that fails too, the worker gives up on it until the row is edited or the server
restarts. Every failure, and every give-up, is written to `janitor_reports` (flag `embed-worker`),
and a bare janitor run lists the rows given up on. Editing such a row (for example splitting a huge
chunk) queues it as new.

An embedder that cannot be reached (refused connection, 5xx) is not the row's fault: the worker
waits and blames no row. Rows are READ unlocked; the write-back UPDATE guards on `updated_at`, so a
row edited mid-embed re-queues instead of storing a stale vector.
"""
from __future__ import annotations

import json
import logging
import threading

import httpx

from . import embedding_text as et

log = logging.getLogger("kovault_mcp.embed_worker")

_TABLES = ("headers", "tasks", "decisions", "sources")
# The endpoint is down or broken: wait, blame no row.
_DOWN = {"ConnectError", "ConnectTimeout", "PoolTimeout", "ReadError", "RemoteProtocolError"}
# How long the one retry of a passed-over row may take, in seconds.
RETRY_TIMEOUT = 600.0


def _pending(db, table: str, limit: int) -> list[dict]:
    return db.query(
        f"SELECT id, updated_at FROM {table} WHERE trashed_at IS NULL "
        f"AND (embedded_at IS NULL OR embedded_at < updated_at) ORDER BY updated_at LIMIT %s",
        (limit,))


def _embed_batch(db, embedder, table: str, ids: list, timeout: float | None = None) -> int:
    """Compose + embed `ids` in one request and write back. Returns rows actually updated."""
    col = et.COMPOSERS[table][1]
    rows = db.query(f"SELECT * FROM {table} WHERE id = ANY(%s)", ([str(i) for i in ids],))
    payload = [(str(r["id"]), et.compose(table, dict(r)), r.get("updated_at")) for r in rows]
    payload = [(rid, text, ua) for rid, text, ua in payload if text.strip()]
    if not payload:
        return 0
    vecs = embedder.embed_many([text for _, text, _ in payload], timeout=timeout)
    n = 0
    with db.connection() as conn:
        with conn.cursor() as cur:
            for (rid, _text, ua), literal in zip(payload, vecs):
                cur.execute(
                    f"UPDATE {table} SET {col} = %s::halfvec, embedded_at = now() "
                    f"WHERE id = %s AND updated_at = %s", (literal, rid, ua))
                n += cur.rowcount
        conn.commit()
    return n


def _endpoint_down(e: Exception) -> bool:
    if e.__class__.__name__ in _DOWN:
        return True
    # 404: the model is not pulled yet. The row is fine; the endpoint is not ready.
    return isinstance(e, httpx.HTTPStatusError) and (
        e.response.status_code >= 500 or e.response.status_code == 404)


def _report(db, table: str, rid: str, err: Exception, attempt: str, given_up: bool) -> None:
    """One janitor_reports row per failure, so failures stay visible after a restart."""
    kind = "timed out" if isinstance(err, httpx.TimeoutException) else "failed"
    when = "its first try" if attempt == "first" else "its retry"
    text = (f"embed worker: {table} row {rid} {kind} on {when}: "
            f"{err.__class__.__name__}: {err}"
            + ((". Given up until the row is edited; split or shorten it." if kind == "timed out"
                else ". Given up until the row is edited.") if given_up else
               ". Passed over; retried once when nothing else waits."))
    counts = {"table": table, "id": rid, "attempt": attempt, "error": err.__class__.__name__,
              "timed_out": kind == "timed out", "given_up": given_up}
    try:
        with db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("INSERT INTO janitor_reports (flags, report, counts) "
                            "VALUES (%s, %s, %s::jsonb)",
                            (["embed-worker"], text, json.dumps(counts)))
            conn.commit()
    except Exception as e2:                                   # reporting must never stop the worker
        log.warning("could not write janitor report for %s %s: %s", table, rid, e2)
    log.warning(text)


def run(db, embedder_factory, stop: threading.Event, poll: float = 3.0,
        batch: int = 1, max_retries: int = 1) -> None:
    """`batch` and `max_retries` are accepted for the settings row and ignored: one row per
    request, one normal try, one retry with RETRY_TIMEOUT."""
    passed: dict = {}       # (table, id) -> updated_at of the version that failed its first try
    given_up: dict = {}     # (table, id) -> updated_at of the version that failed its retry

    def _skip(table, r) -> bool:
        k, ua = (table, str(r["id"])), r["updated_at"]
        return passed.get(k) == ua or given_up.get(k) == ua

    while not stop.is_set():
        did = 0
        try:
            embedder = embedder_factory()
            fresh = None
            for table in _TABLES:
                # read past the rows already passed over, so they never take the slot
                rows = [r for r in _pending(db, table, 1 + len(passed) + len(given_up))
                        if not _skip(table, r)][:1]
                if rows:
                    fresh = (table, rows[0])
                    break
            if fresh:
                table, r = fresh
                try:
                    did += _embed_batch(db, embedder, table, [r["id"]])
                except Exception as e:
                    if _endpoint_down(e):
                        log.warning("embed endpoint issue (%s); backing off: %s", table, e)
                        stop.wait(min(poll * 4, 30))
                    else:
                        passed[(table, str(r["id"]))] = r["updated_at"]
                        _report(db, table, str(r["id"]), e, "first", given_up=False)
            elif passed:                                      # nothing new waits: one retry
                (table, rid), ua = next(iter(passed.items()))
                del passed[(table, rid)]
                try:
                    did += _embed_batch(db, embedder, table, [rid], timeout=RETRY_TIMEOUT)
                except Exception as e:
                    if _endpoint_down(e):
                        passed[(table, rid)] = ua             # not its fault: keep it for later
                        log.warning("embed endpoint issue (%s); backing off: %s", table, e)
                        stop.wait(min(poll * 4, 30))
                    else:
                        given_up[(table, rid)] = ua
                        _report(db, table, rid, e, "retry", given_up=True)
        except Exception as e:                                # never let the loop die
            log.warning("embed worker loop error: %s", e)
            stop.wait(poll)
        if did == 0:
            stop.wait(poll)


def start(db, embedder_factory, poll: float = 3.0, batch: int = 1,
          max_retries: int = 1) -> threading.Event:
    """Spawn the worker as a daemon thread (dies with the process). Returns its stop Event."""
    stop = threading.Event()
    threading.Thread(target=run, args=(db, embedder_factory, stop),
                     kwargs={"poll": poll, "batch": batch, "max_retries": max_retries},
                     name="kovault-embed-worker", daemon=True).start()
    log.info("embed worker started (poll=%ss, one row per request, retry timeout %ss; "
             "settings batch=%s and max_retries=%s are not used)", poll, RETRY_TIMEOUT,
             batch, max_retries)
    return stop
