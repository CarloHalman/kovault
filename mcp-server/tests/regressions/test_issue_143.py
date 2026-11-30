"""Issue 143: every report format text in the rules and prompts is `<action> - <title> <table>`,
and none asks for an id."""
from kovault_mcp import rules


def test_one_format_everywhere():
    assert "plus the id" not in rules.RULES
    assert "`updated: " not in rules.UPDATE_PROMPT
    assert "`updated - Release notes pages`" in rules.UPDATE_PROMPT
    assert "one line per write, in the format `<action> - <title> <table>`" in rules.RULES
