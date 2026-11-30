"""Issue 55: the sql and rows tool text says only what the code does about logging."""
from kovault_mcp import server as sv


def test_sql_text_does_not_promise_debug_log_for_every_call():
    doc = " ".join(sv.sql.__doc__.split())
    assert "every call is logged to debug_log" not in doc
    assert "Every call goes to the server log" in doc
    assert "debug_log only when it raises an error" in doc


def test_rows_text_says_server_log():
    doc = " ".join(sv.rows.__doc__.split())
    assert "Every call goes to the server log, not to debug_log" in doc
