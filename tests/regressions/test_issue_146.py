"""Issue 146: setup registers the server through the register script, at user scope, like settings."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "plugin"
SETUP = (ROOT / "commands/setup.md").read_text()
SCRIPT = (ROOT / "scripts/kovault_register_mcp.py").read_text()


class SetupRegistration(unittest.TestCase):
    def test_setup_uses_the_script(self):
        self.assertIn("scripts/kovault_register_mcp.py", SETUP)
        self.assertNotIn("claude mcp add --transport", SETUP)

    def test_script_registers_at_user_scope(self):
        self.assertIn('"--scope", "user"', SCRIPT)


if __name__ == "__main__":
    unittest.main()
