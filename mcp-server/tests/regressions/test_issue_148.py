"""Issue 148: small lookup, fetch, write and instruction texts match the code."""
import asyncio

from kovault_mcp import rules, server as sv


def flat(s):
    return " ".join(s.split())


def test_lookup_scores_columns():
    assert "4 extra columns" in flat(sv.lookup.__doc__)


def test_fetch_roster_threshold_matches_code():
    assert sv._GROUP_IDS_ONLY_MAX == 25
    assert "labels up to 25 members" in flat(sv.fetch.__doc__)


def test_note_line_names_every_arm():
    assert "keywords, trigrams and links" in rules.CORE


def test_write_text_is_tidy_and_under_the_cap():
    doc = flat(sv.write.__doc__)
    assert " . scope" not in doc and "one transaction" not in doc
    assert "minutes for a long chunk" in doc
    write = [t for t in asyncio.run(sv.mcp.list_tools()) if t.name == "write"][0]
    assert len(write.description) < 4096


def test_page_meta_names_older_plugins():
    assert "plugins before 1.7.0" in flat(sv.page_meta.__doc__)
