"""#191: the server image turns off FastMCP's update check against pypi.org."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class UpdateCheckOff(unittest.TestCase):
    def test_image_sets_the_switch(self):
        self.assertIn("ENV FASTMCP_CHECK_FOR_UPDATES=off", (ROOT / "mcp-server/Dockerfile").read_text())

    def test_value_is_accepted_by_fastmcp(self):
        try:
            from fastmcp.settings import Settings
        except ImportError:
            self.skipTest("fastmcp not installed")
        import os
        old = os.environ.get("FASTMCP_CHECK_FOR_UPDATES")
        os.environ["FASTMCP_CHECK_FOR_UPDATES"] = "off"
        try:
            self.assertEqual(Settings().check_for_updates, "off")
        finally:
            if old is None:
                del os.environ["FASTMCP_CHECK_FOR_UPDATES"]
            else:
                os.environ["FASTMCP_CHECK_FOR_UPDATES"] = old


if __name__ == "__main__":
    unittest.main()
