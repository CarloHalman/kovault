"""#163: relocating a folder rewrites only references inside it, not those of a folder whose name
merely starts with the same letters."""
from kovault_mcp import server as sv


class Cur:
    def __init__(self, refs):
        self.refs, self.updates = refs, []

    def execute(self, sql, params=None):
        if sql.startswith("UPDATE sources"):
            self.updates.append(params)

    def fetchall(self):
        return [{"id": str(i), "reference": r} for i, r in enumerate(self.refs)]


def run(refs, old="/notes/kovault", new="/data/kovault"):
    cur = Cur(refs)
    n = sv._relocate_source_refs(cur, old, new, "someone")
    return n, {ref: cur.updates[i][0] for i, ref in enumerate(
        [r for r in refs if sv._under_folder(r, old.rstrip("/\\"))])}


def test_a_sibling_folder_with_the_same_start_is_left_alone(monkeypatch):
    monkeypatch.setattr(sv, "log_edit", lambda *a, **k: None)
    n, out = run(["/notes/kovault/a.md", "/notes/kovault-old/b.md", "/notes/kovault2/c.md"])
    assert n == 1
    assert out == {"/notes/kovault/a.md": "/data/kovault/a.md"}


def test_the_folder_itself_and_a_trailing_slash(monkeypatch):
    monkeypatch.setattr(sv, "log_edit", lambda *a, **k: None)
    n, out = run(["/notes/kovault", "/notes/kovault/sub/d.md"], old="/notes/kovault/", new="/data/kovault/")
    assert n == 2
    assert out == {"/notes/kovault": "/data/kovault", "/notes/kovault/sub/d.md": "/data/kovault/sub/d.md"}


def test_a_windows_folder_matches_on_its_own_separator(monkeypatch):
    monkeypatch.setattr(sv, "log_edit", lambda *a, **k: None)
    n, out = run(["C:\\kv\\a.md", "C:\\kv-old\\a.md"], old="C:\\kv", new="D:\\kv")
    assert n == 1
    assert out == {"C:\\kv\\a.md": "D:\\kv\\a.md"}
