"""#162: rows reads only the vault's own tables, and debug_log needs the admin right."""
import pytest

from kovault_mcp import server as sv
from kovault_mcp import tokens as tk


class FakeDB:
    def __init__(self):
        self.asked = []

    def query(self, sql, params=None):
        self.asked.append(sql)
        return []


@pytest.fixture
def db(monkeypatch):
    fake = FakeDB()
    monkeypatch.setattr(sv, "_DB", fake)
    monkeypatch.setattr(sv, "_cols", lambda table, refresh=False: {"id": {}, "created_at": {}})
    return fake


def as_token(monkeypatch, rights):
    monkeypatch.setattr(sv, "_caller_token", lambda: tk.Token("t", tk.parse_rights(rights), "x"))


@pytest.mark.parametrize("table", ["pg_authid", "pg_shadow", "pg_catalog.pg_authid",
                                   "information_schema.columns", "PAGES", "pages; select 1"])
def test_a_table_outside_the_vault_is_refused_before_any_query(db, monkeypatch, table):
    as_token(monkeypatch, "read")
    assert sv.rows(table) == f"(unknown table {table})"
    assert db.asked == []


def test_a_read_token_still_reads_the_vault_tables(db, monkeypatch):
    as_token(monkeypatch, "read")
    for table in ("pages", "edits", "settings", "janitor_reports"):
        assert sv.rows(table) == "(no rows)"
    assert len(db.asked) == 4


def test_every_table_the_schema_creates_is_allowed():
    import re
    from pathlib import Path
    schema = (Path(__file__).resolve().parents[3] / "docker/01-schema.sql").read_text()
    assert set(re.findall(r"^CREATE TABLE (\w+)", schema, re.M)) == set(sv._ROWS_TABLES)


@pytest.mark.parametrize("rights", ["read", "write"])
def test_debug_log_needs_admin(db, monkeypatch, rights):
    as_token(monkeypatch, rights)
    assert "needs the admin right" in sv.rows("debug_log")
    assert db.asked == []


def test_an_admin_token_reads_debug_log(db, monkeypatch):
    as_token(monkeypatch, "admin")
    assert sv.rows("debug_log") == "(no rows)"
    assert len(db.asked) == 1
