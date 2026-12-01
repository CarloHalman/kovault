"""Issue 28: editing a todo task's title or description must not move it to doing."""
from kovault_mcp import rules, server as sv


def test_no_automatic_doing_move_left():
    assert not hasattr(sv, "_auto_doing")
    assert "todo->doing" not in open(sv.__file__).read()
    assert "moves it to `doing`" not in rules.RULES
