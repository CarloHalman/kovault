#!/usr/bin/env python3
"""Re-register the Kovault MCP server after a config change. No AI, no SQL.

  python kovault_register_mcp.py

Reads ~/.kovault/config.json for `endpoint`, `username`, `auth_token`, runs
`claude mcp remove kovault` (fine if it wasn't registered yet) then re-adds it with the same
headers /kovault:setup uses. Used by /kovault:settings right after it writes a changed
username or endpoint, so the two commands stay byte-for-byte in sync instead of each
reconstructing the `claude mcp add` invocation from memory.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

CONFIG = Path.home() / ".kovault" / "config.json"


def load_config() -> dict:
    if not CONFIG.exists():
        sys.exit(f"no config at {CONFIG}; run /kovault:setup first")
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def main() -> None:
    if not shutil.which("claude"):
        sys.exit("`claude` CLI not found on PATH; cannot register the MCP server")

    cfg = load_config()
    endpoint = cfg.get("endpoint", "")
    username = cfg.get("username", "")
    token = cfg.get("auth_token", "")
    if not endpoint or not username:
        sys.exit(f"config at {CONFIG} is missing `endpoint` or `username`; fix it (or re-run "
                 "/kovault:setup) before registering")

    # Both scopes: `local` is where older versions of this script registered (it is the CLI's
    # default), and a leftover local entry shadows the user one in that directory.
    for scope in ("local", "user"):
        subprocess.run(["claude", "mcp", "remove", "kovault", "-s", scope], capture_output=True)

    # --scope user, not the CLI default. A vault is not a per-directory tool: registered locally it
    # exists only in the directory setup happened to run in, and every other project silently has
    # no Kovault at all.
    cmd = ["claude", "mcp", "add", "--scope", "user", "--transport", "http", "kovault", endpoint]
    if token:
        cmd += ["--header", f"Authorization: Bearer {token}"]
    cmd += ["--header", f"X-Kovault-User: {username}", "--header", "X-Kovault-Actor: ai"]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"`claude mcp add` failed (exit {result.returncode}): "
                 f"{result.stderr.strip() or result.stdout.strip()}")

    print(f"registered kovault MCP server -> {endpoint} as {username} "
         f"(token: {'yes' if token else 'no'}). Restart this session to see its tools.")


if __name__ == "__main__":
    main()
