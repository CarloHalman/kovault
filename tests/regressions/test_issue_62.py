"""Issue 62 (merged with 90): a fresh install builds its vector width and embedding model from
settings instead of a hardcoded 4000 and the 8b model.

Runs docker/01-build.sh with a fake psql on PATH that keeps the SQL it is asked to run.
"""
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

DOCKER = Path(__file__).resolve().parents[2] / "docker"

FAKE_PSQL = """#!/bin/sh
while [ $# -gt 0 ]; do
  if [ "$1" = "-f" ]; then cat "$2" >> "$OUT"; echo "-- next file" >> "$OUT"; fi
  shift
done
"""


def build(**env) -> subprocess.CompletedProcess:
    tmp = Path(tempfile.mkdtemp())
    (tmp / "bin").mkdir()
    psql = tmp / "bin" / "psql"
    psql.write_text(FAKE_PSQL)
    psql.chmod(0o755)
    out = tmp / "out.sql"
    full = {"PATH": f"{tmp / 'bin'}:{os.environ['PATH']}", "OUT": str(out),
            "KOVAULT_SQL_DIR": str(DOCKER)}
    full.update(env)
    proc = subprocess.run(["bash", str(DOCKER / "01-build.sh")], env=full,
                          capture_output=True, text=True)
    proc.sql = out.read_text() if out.exists() else ""
    return proc


class TestFreshInstallBuild(unittest.TestCase):
    def test_defaults_match_the_running_vault(self):
        p = build()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn("__EMBED", p.sql)
        self.assertEqual(set(re.findall(r"halfvec\((\d+)\)", p.sql)), {"1024"})
        self.assertIn('"model": "qwen3-embedding:0.6b"', p.sql)
        self.assertIn('"dims": 1024', p.sql)

    def test_the_chosen_model_and_width_are_used(self):
        p = build(KOVAULT_EMBED_MODEL="nomic-embed-text", KOVAULT_EMBED_DIMS="768")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(set(re.findall(r"halfvec\((\d+)\)", p.sql)), {"768"})
        self.assertIn('"model": "nomic-embed-text"', p.sql)
        self.assertIn('"dims": 768', p.sql)

    def test_the_schema_runs_before_the_seed(self):
        p = build()
        self.assertLess(p.sql.index("CREATE TABLE"), p.sql.index("INSERT INTO settings"))

    def test_a_bad_width_or_model_stops_the_build(self):
        for env in ({"KOVAULT_EMBED_DIMS": "abc"}, {"KOVAULT_EMBED_DIMS": "0"},
                    {"KOVAULT_EMBED_MODEL": "x'; DROP TABLE pages; --"}):
            p = build(**env)
            self.assertNotEqual(p.returncode, 0, env)
            self.assertEqual(p.sql, "", env)


if __name__ == "__main__":
    unittest.main()
