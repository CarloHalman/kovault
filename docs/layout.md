# Repository layout

- `.claude-plugin/`: the plugin index Claude Code reads. It stays at the root, or existing installs
  stop updating.
- `plugin/`: the Claude Code plugin. Plugin users get only this folder.
- `tests/`: the plugin's tests.
- `mcp-server/`: the server, a Python package with its tests.
- `docker/`: the compose file, the database schema and the migration files.
- `embedding/`: the optional bundled embedder.
- `docs/`: longer text that the README links to.

## Tests

`./test.sh` runs the plugin tests (Python standard library only) and the server tests (pytest, no
database needed).
