"""#172: the database image file carries no stale pin warning or dead build block."""
import unittest
from pathlib import Path

DOCKER = Path(__file__).resolve().parents[2] / "docker"


class DockerfileComments(unittest.TestCase):
    def test_pinned_image_has_no_pin_this_warning(self):
        text = (DOCKER / "Dockerfile").read_text()
        self.assertIn("FROM paradedb/paradedb:0.24.1-pg16", text)
        self.assertNotIn("PIN THIS", text)

    def test_no_commented_out_build_block(self):
        commented = [ln for ln in (DOCKER / "Dockerfile").read_text().splitlines()
                     if ln.startswith(("# RUN", "# FROM", "# COPY", "# ENV"))]
        self.assertEqual(commented, [])

    def test_the_schema_does_not_point_at_the_readme_for_age(self):
        self.assertNotIn("README", (DOCKER / "01-schema.sql").read_text())


if __name__ == "__main__":
    unittest.main()
