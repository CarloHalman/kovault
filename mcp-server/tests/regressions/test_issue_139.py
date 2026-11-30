"""Issue 139: no text claims a whole page fetch hides chunk ids (it prints them since issue 122)."""
from kovault_mcp import rules, server as sv


def test_no_text_says_chunk_ids_are_hidden():
    for text in (sv.fetch.__doc__ or "", sv.write.__doc__ or "", rules.RULES, rules.CORE):
        assert "has no chunk ids" not in text
        assert "does not show them" not in text


def test_texts_say_where_chunk_ids_are():
    assert "prints each chunk's id after its heading" in sv.fetch.__doc__
    assert "after each heading of a whole page fetch" in sv.write.__doc__
    assert "after each heading of a whole page fetch" in rules.RULES
