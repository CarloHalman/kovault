"""Issue 55: the sql and rows tool text says only what the code does about logging. Updated for
issue 142: since the server's call log middleware, every call reaches debug_log while debug is on."""
from kovault_mcp import server as sv


def test_sql_text_does_not_promise_more_than_the_code():
    doc = " ".join(sv.sql.__doc__.split())
    assert "every call is logged to debug_log" not in doc
    assert "debug_log only when it raises an error" not in doc


def test_rows_text_says_server_log():
    doc = " ".join(sv.rows.__doc__.split())
    assert "Every call goes to the server log" in doc
