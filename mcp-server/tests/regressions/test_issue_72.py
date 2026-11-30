"""Issue 72: the write docs state the two step rule for a page and its chunks."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SENTENCE = "A chunk cannot point at a page made in the same write call"


def test_write_docstring_states_rule():
    text = (ROOT / "mcp-server/kovault_mcp/server.py").read_text()
    assert SENTENCE in text


def test_templates_state_rule():
    for name in ("CLAUDE.md", "AGENTS.md"):
        text = (ROOT / "plugin/templates" / name).read_text()
        assert SENTENCE in text, name
