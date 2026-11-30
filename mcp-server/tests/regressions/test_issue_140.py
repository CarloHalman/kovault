"""Issue 140: the export tool names the real download command, /kovault:export."""
from kovault_mcp import server as sv


def test_description_names_the_plugin_command():
    doc = sv.export.__doc__
    assert "/kovault:export" in doc
    assert "/export\n    command" not in doc and "curls" not in doc


def test_manifest_names_the_plugin_command(monkeypatch):
    monkeypatch.setattr(sv.export_mod, "counts", lambda db, sel, ids: {t: 1 for t in sel})
    monkeypatch.setattr(sv, "_DB", object())
    out = sv.export(tables=["tasks"])
    assert "save it with /kovault:export" in out
    assert "the /export command" not in out
