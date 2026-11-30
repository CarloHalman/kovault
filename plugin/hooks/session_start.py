#!/usr/bin/env python3
"""SessionStart hook.

Checks the MCP endpoint is reachable and injects the local config (username/nickname +
update mode) and the Kovault CLAUDE.md into context, before the model does any work. Stdlib
only — runs in the user's environment (Windows/macOS/Linux).
"""
import json
import socket
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

CONFIG = Path.home() / ".kovault" / "config.json"


def load_config() -> dict:
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except Exception:
        return {}


# Seconds to wait before each retry. The server can need about 17 seconds after a cold boot to
# bind its port, so the probe tries at t=0, 1, 3, 7, 13 and 25 seconds, then warns.
RETRY_DELAYS = (1, 2, 4, 6, 12)


def reachable(endpoint: str) -> bool:
    try:
        u = urlparse(endpoint)
        port = u.port or (443 if u.scheme == "https" else 80)
        host = u.hostname
    except Exception:
        return False
    for delay in (0,) + RETRY_DELAYS:
        if delay:
            time.sleep(delay)
        try:
            with socket.create_connection((host, port), timeout=2):
                return True
        except Exception:
            continue
    return False


def main() -> None:
    try:
        json.load(sys.stdin)                       # consume hook input (unused)
    except Exception:
        pass
    cfg = load_config()
    lines: list[str] = []
    if not cfg:
        lines.append("Kovault: no local config found. Run /kovault:setup to connect to your backend.")
    else:
        nick = cfg.get("nickname") or cfg.get("username") or "the user"
        lines.append(f"Kovault connected as '{cfg.get('username', '?')}'. The user's name is {nick}; never open a reply with the name.")
        lines.append(f"Update mode: {cfg.get('update_mode', 'manual')}.")
        if cfg.get("update_mode") == "auto":
            lines.append(
                "Kovault auto-harvest ON. Each message: save/update decisions to decisions table, "
                "agreed/completed work to tasks, durable facts to pages, sources to sources. "
                "Lookup first (dedupe), fetch before edit, group new pages. End of message: report "
                "one line per write, format <action> - <title> <table>. Nothing to save: skip.")
        endpoint = cfg.get("endpoint")
        if endpoint and not reachable(endpoint):
            lines.append(f"WARNING: Kovault MCP endpoint {endpoint} is not reachable — check the server.")
        vault_path = cfg.get("vault_path")
        if vault_path:
            claude_md = Path(vault_path) / "CLAUDE.md"
            if claude_md.is_file():
                lines.append("\n--- Kovault CLAUDE.md ---\n" + claude_md.read_text(encoding="utf-8"))
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": "\n".join(lines),
        }
    }))


if __name__ == "__main__":
    main()
