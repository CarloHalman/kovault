"""Issue 132: ingest is a server prompt that carries the whole ingest procedure."""
from kovault_mcp import rules, server


def render(source=""):
    return server.ingest_prompt(source)


def test_prompt_names_what_to_ingest():
    assert "What to ingest: https://example.com/page" in render("https://example.com/page")
    assert "What to ingest: the text or attachment pasted in this session" in render()


def test_prompt_keeps_the_ingest_steps():
    text = render("-inbox")
    for step in ("H1 to H3", "sha256", "type: header", "sources: [<the source id>]",
                 "Kovault folder: <path>", "_inbox/", "sources/", "<action> - <title> <table>"):
        assert step in text, step


def test_help_lists_the_server_command():
    assert "/mcp__kovault__ingest" in rules.HELP_PROMPT
    assert "/kovault:ingest" not in rules.HELP_PROMPT + rules.RULES + rules.CORE
