"""#165: the hook commands fall back to `python` when there is no `python3` on the path."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"


class HookPython(unittest.TestCase):
    def run_hook(self, command, names):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "bin").mkdir()
        for name in names:
            (tmp / "bin" / name).symlink_to(sys.executable)
        (tmp / "hooks").mkdir()
        for script in ("session_start", "user_prompt_submit", "post_tool_use"):
            (tmp / "hooks" / f"{script}.py").write_text("print('ran')\n")
        env = {"PATH": str(tmp / "bin"), "CLAUDE_PLUGIN_ROOT": str(tmp)}
        return subprocess.run(["/bin/bash", "-c", command], env=env, capture_output=True, text=True)

    def commands(self):
        hooks = json.loads((PLUGIN / "hooks/hooks.json").read_text())["hooks"]
        return [h["command"] for group in hooks.values() for entry in group for h in entry["hooks"]]

    def test_every_hook_runs_with_only_python_on_the_path(self):
        for command in self.commands():
            with self.subTest(command):
                p = self.run_hook(command, ["python"])
                self.assertEqual(p.stdout.strip(), "ran", p.stderr)

    def test_every_hook_still_prefers_python3(self):
        for command in self.commands():
            with self.subTest(command):
                p = self.run_hook(command, ["python3", "python"])
                self.assertEqual(p.stdout.strip(), "ran", p.stderr)


if __name__ == "__main__":
    unittest.main()
