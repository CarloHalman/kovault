"""#160: the sql tool is not read only, so nothing may call it that."""
import re
from pathlib import Path

from kovault_mcp import server as sv

ROOT = Path(__file__).resolve().parents[3]


def test_the_description_says_full_access_not_read_only():
    doc = sv.sql.__doc__
    assert "full database access" in doc
    assert not re.search(r"read[- ]only", doc.replace("read only transaction", ""), re.I)


def test_the_tool_is_not_marked_read_only():
    src = (ROOT / "mcp-server/kovault_mcp/server.py").read_text()
    head = src[:src.index("def sql(")].rsplit("@mcp.tool", 1)[1]
    assert "readOnlyHint" not in head and "destructiveHint" in head


def test_no_text_outside_the_tests_calls_sql_read_only():
    for rel in ("mcp-server/README.md", "plugin/commands/settings.md", "docker/02-init.sql"):
        text = (ROOT / rel).read_text()
        assert not re.search(r"read[- ]only[^.\n]{0,20}`?sql`?", text, re.I), rel
