---
description: Change your local Kovault config (username / nickname / update mode / debug).
allowed-tools: Bash, Write, Read
---

Change the user's **local** Kovault config (per-user, on this machine).

1. Read `~/.kovault/config.json`. Show the current values (include `debug`, default off).
2. Apply whatever the user asked to change in `$ARGUMENTS` (username, nickname, update mode,
   endpoint, vault_path, `debug`). Write the file back.
3. If `username` or `endpoint` changed, re-register the MCP server — one script call, after the
   config file is written:
   ```
   "$(command -v python3 || command -v python)" "${CLAUDE_PLUGIN_ROOT}/scripts/kovault_register_mcp.py"
   ```
   It reads the just-written `~/.kovault/config.json` itself, drops the old registration (fine if
   there wasn't one), and re-adds it with the same headers `/kovault:setup` uses. Report its
   one-line summary, and remind the user to restart the session (new MCP config is only read at
   session start).
4. **Debug mode** (`debug`: true/false, default false): when on, the PostToolUse hook logs every
   Kovault tool call (tool, inputs, result shape, **token cost**, latency, and the user message + your
   text that led to it) into the `debug_log` table. If the user is toggling debug, confirm on or
   off explicitly; it stays off unless they ask for it.
   The raw read-only `sql` tool is gated **server-side**, not by this flag: an admin opens it with
   `UPDATE settings SET value='true' WHERE key='debug';` on the backend. This local flag only
   controls the PostToolUse logging, so turning it on here does not unlock `sql`.

Note: **server-wide** settings (RRF k, cutoff ladder, embedding
model/endpoint, `embedding.timeout`) live in the DB `settings` table, not here — they are
admin-tunable via SQL, not per user. `embedding.timeout` is the time limit of one embed request in
seconds, default 300. The settings `embed_worker.batch` and `embed_worker.max_retries` are still
stored but do nothing: the worker always sends one row per request.
