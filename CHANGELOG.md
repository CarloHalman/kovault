# Changelog

## 1.5.1

- **Setup registers the vault at user scope.** It used the CLI's default local scope, so the vault
  existed only in the directory setup ran in. Run `/kovault:setup` once to replace an old entry.
- **Templates say `description`, not `summary`.** The server drops `summary:` on a page, so new
  pages lost their description.
- **Repository history was rewritten.** Old commit hashes are gone. An existing clone recovers with
  `git fetch origin` and `git reset --hard origin/main`, which discards local edits to tracked files.

## 1.5.0

This file covers the `kovault` (plugin) half of the release. The
backend's half, including the schema migration and the tool removals this plugin's docs now
describe, is `kovault-backend`'s own `CHANGELOG.md` — read it too if you run the backend
yourself.

### Breaking / requires action

- **The backend now requires `Authorization: Bearer <token>` once you set one**, and this plugin
  sends it on every HTTP call it makes: the MCP registration (`/mcp`), the export script
  (`/export`), and both hooks (`/page-meta`, `/debug-log`). **If you upgrade the plugin before
  setting a token on the backend, nothing changes** — no `auth_token` in
  `~/.kovault/config.json` means no header is sent, which is exactly the no-auth behaviour the
  backend still accepts with an empty token file. Once you do set a token on the backend, run
  `/kovault:setup` (or change `username`/`endpoint` via `/kovault:settings`, which re-registers
  automatically) so the plugin picks the token up and re-registers the MCP connection with the
  header.
- **A `401` is handled per caller, never left to crash anything:** the export script exits with a
  message pointing at `auth_token` and `/kovault:setup`; the fetch-dedup PreToolUse hook and the
  debug-log PostToolUse hook fail open exactly as they already do on a timeout or DNS miss, with a
  one-line stderr note that distinguishes a 401 from silence. No path ever prints the token.
- **Five backend tools are gone:** `insert`, `update`, `delete`, `group`, `link`. Everything they
  did now goes through `write`. The backend-side steps (schema migration, network, port exposure)
  aren't part of this plugin — `kovault-backend`'s `CHANGELOG.md` carries the full migration.
- **Templates rewritten for the 1.5.0 schema.** `CLAUDE.md`/`AGENTS.md` no longer describe
  `freshness`/hot-warm-cold, a group's `archived:` key, an all-or-nothing write, or a `scope`
  enum. In their place: tri-state `trashed:`/revive, `lifecycle:`, group `status`, the
  `_add:`/`_remove:` roster deltas, the `columns:` parameter, group member modes, and short ids.
  If you've customized your own copies of these templates off the old ones, diff against the new
  versions — the conversion table lives in `kovault-backend`'s `CHANGELOG.md`.
- **`-freshness` is gone** from the janitor command, its argument hint, the help listing and the
  top-level README — the backend column it recomputed no longer exists. An unrecognized janitor
  flag is now reported by name with the list of valid ones, instead of quietly running a bare
  diagnose (this bit someone running `-freshness` out of muscle memory: it used to run, say
  nothing, and leave them believing a pass had happened).

### Fixed
- `settings.md` said the local `debug` flag unlocks the raw `sql` tool. It doesn't any more —
  that gate moved server-side on the backend in 1.5.0. The doc now says the local flag controls
  PostToolUse logging only, and gives the SQL an admin runs on the backend to open `sql`.
- `ingest.md`'s chunk-attribution instructions named a `source_ids:` key that never existed; the
  real junction key is `sources:`.
- `ingest.md` and `update.md` no longer instruct the model to use `insert`/`update`/`delete`/
  `link`/`group` — those tools are gone in 1.5.0; both files were rewritten to route the same
  steps through `write` instead.

### New in setup
- `/kovault:setup` now captures the backend's auth token: reads the local secret file when the
  backend runs on the same machine, otherwise prompts to paste it. Stored in
  `~/.kovault/config.json` as `auth_token`, same place the hooks already read private config from.
- `/kovault:setup` walks port exposure and probes the embedding endpoint's dimension from inside
  the container, then ends by writing a row and confirming it becomes searchable — the only thing
  that actually proves the embedder is wired up end to end.
- MCP re-registration (needed after changing `username`/`endpoint`, or after setting a token) is
  now one script (`kovault_register_mcp.py`) instead of a hand-composed two-part shell sequence
  that used to be duplicated across two files.

### Documentation
- Four new rules in the templates: every task belongs to exactly one project group; planned work
  needs a real `scope` and a `responsible`; a `deadline` only when a real external one exists;
  `status: doing` when work actually starts — with scope/priority estimated from what's known
  rather than left empty, and the guess said back when confirming.
- `scope`'s 16-character limit is documented — it's freeform text now, and an unbounded guess
  would hit a database error.
- Recency semantics documented: `updated_at` moves only on content changes (trash, revive,
  lifecycle flips and janitor passes deliberately leave it alone), so anything needing true change
  history should read the `edits` log instead of `updated_at`.
- Search recall documented as a real limitation, not silently left implicit: the keyword arm
  matches tokens exactly, so a strong BM25 hit can crowd out a cross-lingual vector hit — retry
  the other surface form or the other language when a `lookup` comes back thin.
- A note on why Kovault can show as connected with zero tools right after setup (a session that
  read its MCP config before `/kovault:setup` wrote it) — not a broken install.
