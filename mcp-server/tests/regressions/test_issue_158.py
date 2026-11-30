"""Issue 158: the initialize answer reports the Kovault version, not the FastMCP one."""
import kovault_mcp
from kovault_mcp.server import mcp


def test_server_version_is_package_version():
    assert mcp.version == kovault_mcp.__version__
    assert mcp._mcp_server.version == kovault_mcp.__version__
