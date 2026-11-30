"""Issue 18: the duplicate warning must not fire on two titles that only share a phrase."""
import unittest


from kovault_mcp import server as sv


class Cur:
    def __init__(self, hits):
        self.hits = hits

    def execute(self, sql, params=None):
        return None

    def fetchall(self):
        return self.hits


def _hit(title, sim):
    return {"id": "aaaaaaaa-0000-0000-0000-000000000000", "title": title, "sim": sim}


class TestDuplicateThreshold(unittest.TestCase):
    def test_shared_phrase_is_not_a_duplicate(self):
        cur = Cur([_hit("Group membership change shouldn't re-embed group", 0.41)])
        self.assertEqual(sv._similar_task_warn(cur, "Group membership changes are never audited"), [])

    def test_close_title_still_warns_with_clear_text(self):
        cur = Cur([_hit("Fix the login bug", 0.78), _hit("Other thing", 0.41)])
        out = sv._similar_task_warn(cur, "Fix login bug")
        self.assertEqual(len(out), 1)
        self.assertIn("Fix the login bug", out[0])
        self.assertNotIn("Other thing", out[0])
        self.assertIn("same work", out[0])
