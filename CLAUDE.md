# Kovault

This repository holds the Claude Code plugin and the server it talks to. The README describes both.

## Where things live

- `plugin/`: the plugin. Plugin users get only this folder, so nothing in it may use a file outside it.
- `.claude-plugin/marketplace.json`: the plugin index. It stays at the root: existing installs read it there.
- `mcp-server/`: the server, a Python package. `docker/`: compose file, schema, migrations. `embedding/`: optional embedder.
- `docs/`: longer text the README links to: server install, configuration, upgrading, layout.

## Tests

`./test.sh` runs the plugin and the server tests. Set `PYTHON` to a prepared virtual environment to
skip the package install.

## Rules that are easy to break

- One version for both halves. Raise it together in `plugin/.claude-plugin/plugin.json`,
  `mcp-server/pyproject.toml` and `mcp-server/kovault_mcp/__init__.py`, and add a `CHANGELOG.md`
  section with every upgrade step.
  A plugin update reaches users only when the version in `plugin.json` changes.
- The server runs live with real users. A breaking change needs a migration and a version bump,
  never a rewrite in place.
- A database change ships as a new `docker/migrate_<version>.sql` plus the same change in
  `docker/01-schema.sql`. A released migration file is never edited.
- The default settings in `docker/02-init.sql` and in `mcp-server/kovault_mcp/db.py` must agree. A
  test checks it.

## History and manifests

- History before the tag `v1.6.0` was made in two repositories and joined with one merge commit, so
  older commits do not follow the commit title rules. From `v1.6.0` on the history is a straight
  line.
- The manifests `plugin/.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` name the
  author on purpose.
