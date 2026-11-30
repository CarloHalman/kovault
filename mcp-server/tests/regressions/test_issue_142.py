"""Issue 142: rows and sql say every call reaches debug_log while the server debug setting is on,
which is what the call log middleware does."""
from kovault_mcp import server as sv


def test_rows_names_debug_log_when_debug_is_on():
    doc = " ".join(sv.rows.__doc__.split())
    assert "not to debug_log" not in doc
    assert "to debug_log while the server's debug setting is on" in doc


def test_sql_says_every_call_reaches_debug_log():
    doc = " ".join(sv.sql.__doc__.split())
    assert "only when it raises" not in doc
    assert "every call also goes to debug_log" in doc
