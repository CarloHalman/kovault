"""Issue 144: the ingest prompt does not ask for a chunk path, which the server builds itself and
a write does not take."""
from kovault_mcp import blocks, rules


def test_no_path_instruction():
    text = rules.INGEST_PROMPT
    assert "`page title > H1" not in text
    assert "Do not send a `path`" in text


def test_path_is_server_managed():
    assert "path" in blocks._META_KEYS
