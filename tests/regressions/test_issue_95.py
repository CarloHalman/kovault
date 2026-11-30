"""Issue 95: the SessionStart probe retries for about 25 seconds before it reports failure."""
import importlib.util
import unittest
from pathlib import Path
from unittest import mock

PATH = Path(__file__).resolve().parents[2] / "plugin/hooks/session_start.py"
spec = importlib.util.spec_from_file_location("session_start_under_test", PATH)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class ProbeRetries(unittest.TestCase):
    def test_late_binding_port_is_reachable(self):
        calls = []

        def connect(addr, timeout):
            calls.append(addr)
            if len(calls) < 4:
                raise ConnectionRefusedError
            return mock.MagicMock()

        with mock.patch.object(mod.socket, "create_connection", connect), \
                mock.patch.object(mod.time, "sleep"):
            self.assertTrue(mod.reachable("http://127.0.0.1:8000/mcp"))
        self.assertEqual(len(calls), 4)

    def test_dead_port_waits_about_25_seconds_then_fails(self):
        slept = []
        with mock.patch.object(mod.socket, "create_connection", side_effect=ConnectionRefusedError), \
                mock.patch.object(mod.time, "sleep", slept.append):
            self.assertFalse(mod.reachable("http://127.0.0.1:8000/mcp"))
        self.assertEqual(sum(slept), 25)


if __name__ == "__main__":
    unittest.main()
