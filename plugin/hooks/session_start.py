#!/usr/bin/env python3
"""SessionStart hook.

Injects the local config (username/nickname, update mode, Kovault folder) into context, before the model does
any work. The working rules come from the server, so no CLAUDE.md is loaded from the vault
folder. Stdlib only — runs in the user's environment (Windows/macOS/Linux).
"""
import json
import sys
from pathlib import Path

CONFIG = Path.home() / ".kovault" / "config.json"
# Written once the old vault rules files have been dealt with, so it happens only once.
RETIRED_MARKER = Path.home() / ".kovault" / "rules-files-retired"
# First line of the rules file older plugins copied into the vault. Only a file that starts with it
# is renamed, so a CLAUDE.md the user wrote is never touched.
OLD_RULES_HEADING = "# CLAUDE.md: working inside your Kovault"


def load_config() -> dict:
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except Exception:
        return {}


def retire_rules_files(vault_path: str, marker: Path = RETIRED_MARKER) -> None:
    """Once, rename the vault CLAUDE.md and AGENTS.md that older plugins wrote to .bak.

    The server serves the rules now, and Claude Code also loads a CLAUDE.md from a folder someone
    works in, so an old copy would be read as well. An existing .bak is never overwritten and
    nothing is deleted.
    """
    if marker.exists():
        return
    try:
        for name in ("CLAUDE.md", "AGENTS.md"):
            src = Path(vault_path) / name
            dst = Path(vault_path) / (name + ".bak")
            if src.is_file() and not dst.exists() and src.read_text(errors="replace").startswith(OLD_RULES_HEADING):
                src.rename(dst)
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch()
    except Exception as e:
        print(f"Kovault: could not rename the old vault rules files: {e}", file=sys.stderr)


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
        vault_path = cfg.get("vault_path")
        if vault_path:
            # the server's ingest prompt reads the local folder from this line
            lines.append(f"Kovault folder: {vault_path}")
            retire_rules_files(vault_path)
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": "\n".join(lines),
        }
    }))


if __name__ == "__main__":
    main()
