#!/usr/bin/env python3
"""Relocate the local Kovault folder. No AI, no hand-written SQL.

  python kovault_relocate.py -new  /path/to/new     scaffold a FRESH Kovault folder there, leave the
                                                 old folder and the DB untouched, just repoint
                                                 config.vault_path. Old source references keep
                                                 pointing at the old folder (which still exists).

  python kovault_relocate.py -move /path/to/new     MOVE the current Kovault folder to the new path AND
                                                 rewrite the DB source references that lived under
                                                 it, then repoint config.vault_path.

Reads ~/.kovault/config.json for `endpoint`, `vault_path`, `username` and `auth_token`. The only DB change (only for -move) is a
source-reference prefix rewrite, done through the MCP server's /relocate-sources route (the sole
component with DB access) so this script never needs DB credentials.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import urllib.request
from pathlib import Path

CONFIG = Path.home() / ".kovault" / "config.json"


def load_config() -> dict:
    if not CONFIG.exists():
        sys.exit(f"no config at {CONFIG}; run /kovault:setup first")
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def save_config(cfg: dict) -> None:
    CONFIG.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def scaffold(path: Path) -> None:
    """Create _inbox/ and sources/. The working rules come from the server, so no CLAUDE.md or
    AGENTS.md is written."""
    (path / "_inbox").mkdir(parents=True, exist_ok=True)
    (path / "sources").mkdir(parents=True, exist_ok=True)


def base_url(endpoint: str) -> str:
    e = (endpoint or "").rstrip("/")
    return e[:-4] if e.endswith("/mcp") else e


def rewrite_refs(endpoint: str, old_prefix: str, new_prefix: str, user: str | None,
                 token: str | None = None) -> dict:
    payload = json.dumps({"old_prefix": old_prefix, "new_prefix": new_prefix}).encode()
    headers = {"Content-Type": "application/json", "X-Kovault-User": user or "script"}
    if token:                                   # no token configured: no header, like the other callers
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(base_url(endpoint) + "/relocate-sources", data=payload, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def main() -> None:
    ap = argparse.ArgumentParser(description="Relocate the local Kovault folder (-new or -move).")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("-new", dest="new", metavar="PATH", help="scaffold a fresh folder here; old + DB untouched")
    g.add_argument("-move", dest="move", metavar="PATH", help="move the folder here and rewrite DB source refs")
    args = ap.parse_args()

    cfg = load_config()
    old = Path(cfg.get("vault_path", "")).expanduser()
    target = Path(args.new or args.move).expanduser().resolve()

    if args.new:
        scaffold(target)
        cfg["vault_path"] = str(target)
        save_config(cfg)
        print(f"scaffolded fresh Kovault at {target}")
        print(f"config.vault_path -> {target}")
        print(f"old folder {old} and the DB (incl. source pointers) left untouched")
        return

    # -move
    pending = cfg.get("relocate_pending")
    if pending:                                  # an earlier -move got as far as the folder only
        print(f"an earlier move of {pending['old']} to {pending['new']} is not finished: "
              "the folder moved, the references in the vault were not rewritten", file=sys.stderr)
        if Path(pending["new"]) != target:
            print(f"finishing that first; {target} is ignored. Run -move again afterwards if you "
                  "still want it.", file=sys.stderr)
        finish_rewrite(cfg)
        return
    if not str(old) or not old.exists():
        sys.exit(f"current vault_path {old!s} not found; nothing to move")
    if target.exists() and any(target.iterdir()):
        sys.exit(f"target {target} exists and is not empty")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(old), str(target))
    cfg["vault_path"] = str(target)
    cfg["relocate_pending"] = {"old": str(old), "new": str(target)}   # kept until the rewrite works
    save_config(cfg)
    print(f"moved {old} -> {target}")
    finish_rewrite(cfg)


def finish_rewrite(cfg: dict) -> None:
    """Rewrite the references in the vault for the move recorded in config.relocate_pending, then
    forget it. On failure the record stays, so running -move again finishes the job."""
    pending = cfg["relocate_pending"]
    try:
        res = rewrite_refs(cfg.get("endpoint", ""), pending["old"], pending["new"],
                           cfg.get("username"), cfg.get("auth_token"))
    except Exception as e:                       # the folder is already moved: stay recoverable
        sys.exit(f"the folder moved, but rewriting the references in the vault failed: {e}\n"
                 "Run the same -move command again once the server is reachable: it finishes the "
                 "rewrite and does not move the folder again.")
    del cfg["relocate_pending"]
    save_config(cfg)
    print(f"rewrote {res.get('updated', 0)} source reference(s) in the vault under the old path")


if __name__ == "__main__":
    main()
