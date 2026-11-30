"""Issue 116: an export counts what it wrote against the live tables and fails on a mismatch."""
import io
import zipfile

import pytest

from kovault_mcp import export as ex

U = "2f0c4a1e-1111-4222-8333-444455556666"


class CountDB:
    """Serves `tasks` rows to the bundle and a possibly different live count to counts()."""

    def __init__(self, rows, live):
        self.rows, self.live = rows, live

    def query(self, sql, params=None):
        if "FROM tasks" in sql and "task_dependencies" not in sql:
            return self.rows
        return []

    def query_one(self, sql, params=None):
        return {"n": self.live}


def task(i):
    return {"id": f"{i:08x}-1111-4222-8333-444455556666", "title": f"T{i}", "description": "d",
            "status": "todo", "created_at": None, "updated_at": None}


class TestExportVerifies:
    def test_matching_counts_pass_and_are_written_to_the_index(self):
        files = dict(ex.build_bundle(CountDB([task(1), task(2)], 2), ["tasks"], None, verify=True))
        assert "tasks 2" in files["index.md"]

    def test_mismatch_raises(self):
        with pytest.raises(ex.ExportMismatch) as e:
            ex.build_bundle(CountDB([task(1)], 2), ["tasks"], None, verify=True)
        assert "tasks: wrote 1, live 2" in str(e.value)

    def test_zip_download_verifies(self):
        with pytest.raises(ex.ExportMismatch):
            ex.bundle_zip(CountDB([task(1)], 2), ["tasks"], None)
        data = ex.bundle_zip(CountDB([task(1)], 1), ["tasks"], None)
        assert "index.md" in zipfile.ZipFile(io.BytesIO(data)).namelist()
