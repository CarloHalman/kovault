"""#161: docker/01-build.sh refuses KOVAULT_EMBED_DIMS above 4000 before any SQL runs."""
import unittest

from tests.regressions.test_issue_62 import build


class TestWidthLimit(unittest.TestCase):
    def test_above_the_limit_stops_the_build_with_a_clear_error(self):
        for dims in ("4001", "5000", "99999999999999999999999"):
            p = build(KOVAULT_EMBED_DIMS=dims)
            self.assertNotEqual(p.returncode, 0, dims)
            self.assertIn("at most 4000", p.stderr)
            self.assertEqual(p.sql, "", dims)

    def test_the_limit_itself_still_builds(self):
        p = build(KOVAULT_EMBED_DIMS="4000")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("halfvec(4000)", p.sql)


if __name__ == "__main__":
    unittest.main()
