"""Issue 188: opening the MCP port with KOVAULT_BIND must not open the database port."""
import re
import unittest
from pathlib import Path

COMPOSE = Path(__file__).resolve().parents[2] / "docker" / "docker-compose.yml"


def _port_binding(host_port: str) -> str:
    for line in COMPOSE.read_text().splitlines():
        m = re.search(r'-\s*"([^"]+):%s:\d+"' % host_port, line)
        if m:
            return m.group(1)
    raise AssertionError("no published port " + host_port)


class TestPortBinds(unittest.TestCase):
    def test_database_port_uses_db_bind(self):
        self.assertEqual(_port_binding("5433"), "${KOVAULT_DB_BIND:-127.0.0.1}")

    def test_mcp_port_uses_bind(self):
        self.assertEqual(_port_binding("8000"), "${KOVAULT_BIND:-127.0.0.1}")


if __name__ == "__main__":
    unittest.main()
