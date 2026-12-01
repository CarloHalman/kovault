"""#161: an embedding width above 4000 is refused, since the vector index cannot be built for it."""
from kovault_mcp import server as sv
from tests.regressions.test_issue_133 import Base


class TestWidthLimit(Base):
    def test_a_width_above_the_limit_is_refused_and_not_stored(self):
        self.answer(5000)
        lines, stored = sv._set_embedding({"dims": 4001})
        self.assertIsNone(stored)
        self.assertIsNone(self.db.stored)
        self.assertIn("between 1 and 4000", " ".join(lines))

    def test_the_limit_itself_passes(self):
        self.db.width = 4000
        self.answer(4000)
        lines, stored = sv._set_embedding({"dims": 4000})
        self.assertEqual(stored["dims"], 4000)
