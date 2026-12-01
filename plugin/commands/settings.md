---
description: Change your local Kovault config (username / nickname / update mode / debug).
allowed-tools: Bash, Write, Read
---

Change the user's **local** Kovault config (per-user, on this machine).

1. Read `~/.kovault/config.json`. Show the current values (include `debug`, default off).
2. Apply whatever the user asked to change in `$ARGUMENTS` (username, nickname, update mode,
   endpoint, `auth_token`, vault_path, `debug`). Write the file back.
   To move the Kovault folder itself, run the relocate script instead of editing vault_path:
   `-move <path>` moves the folder and rewrites the source references in the vault, `-new <path>`
   starts an empty folder and leaves the old one. Both update the config.
   If `-move` moved the folder but could not rewrite the references (server down), run the same
   command again: it finishes the rewrite and does not move the folder twice.
   ```
   "$(command -v python3 || command -v python)" "${CLAUDE_PLUGIN_ROOT}/scripts/kovault_relocate.py" -move <path>
   ```
3. If `username`, `endpoint` or `auth_token` changed, re-register the MCP server, one script call
   after the config file is written:
   ```
   "$(command -v python3 || command -v python)" "${CLAUDE_PLUGIN_ROOT}/scripts/kovault_register_mcp.py"
   ```
   It reads the just-written `~/.kovault/config.json` itself, drops the old registration (fine if
   there wasn't one), and re-adds it with the same headers `/kovault:setup` uses. Report its
   one-line summary, and remind the user to restart the session (new MCP config is only read at
   session start).
4. **Debug mode** (`debug`: true/false, default false): when on, the PostToolUse hook sends the
   user message and your text that led to each Kovault tool call to the `debug_log` table. The
   server logs the call itself (tool, inputs, result, **token cost**, server time) when its own
   `debug` setting is on, and the text joins that row. If the user is toggling debug, confirm on or
   off explicitly; it stays off unless they ask for it.
   The raw `sql` tool does not depend on this flag: the server opens it only when its own
   `debug` setting is on and only for a token with the `admin` right. Turning debug on here does not
   unlock `sql`.

Note: this command changes the local config only. Server settings (search tuning, the embedding)
live on the server and are the same for every user. The embedding endpoint, model, width and
`timeout` (seconds per embed request, default 300) and `query_timeout` (seconds a lookup waits for its query vector, default 24) change through the `janitor` tool's `embedding`
argument: the server checks the new setting before it stores it, and it needs a token with the
`admin` right. A bare `/mcp__kovault__janitor` run shows whether the current setting works.
