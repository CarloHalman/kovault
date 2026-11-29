#!/usr/bin/env bash
# Runs every test: the plugin tests in tests/ (Python standard library only) and the server tests
# in mcp-server/tests (pytest, no database needed). The server tests need the packages of
# mcp-server/pyproject.toml and pytest. When the Python in use lacks them, a throwaway virtual
# environment is made and they are installed into it, which needs network access.
# PYTHON picks another interpreter, for example a prepared virtual environment.
set -euo pipefail

root=$(cd "$(dirname "$0")" && pwd)
py=${PYTHON:-python3}
export PYTHONDONTWRITEBYTECODE=1

echo "== plugin tests"
(cd "$root" && "$py" -m unittest discover -s tests -v)

echo "== server tests"
if ! "$py" -c 'import fastmcp, psycopg, httpx, pytest' 2>/dev/null; then
  venv=$(mktemp -d)
  trap 'rm -rf "$venv"' EXIT
  "$py" -m venv "$venv"
  "$venv/bin/pip" install -q "$root/mcp-server" pytest
  py="$venv/bin/python"
fi
(cd "$root/mcp-server" && "$py" -m pytest -q -p no:cacheprovider)
