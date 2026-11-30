#!/usr/bin/env python3
"""PreToolUse hook (Kovault). When debug is on, stamp the tool start time for PostToolUse latency.
Matched to `mcp__kovault__.*` in hooks.json. Stdlib only; never blocks the turn (exits 0)."""
import json
import sys
import tempfile
import time
from pathlib import Path

CONFIG = Path.home() / ".kovault" / "config.json"


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    cfg = {}
    try:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    except Exception:
        pass
    if not cfg.get("debug"):
        return
    tuid = data.get("tool_use_id")
    if not tuid:
        return
    try:
        (Path(tempfile.gettempdir()) / f"kovault-debug-{tuid}").write_text(
            str(time.time()), encoding="utf-8")
    except Exception:
        pass


if __name__ == "__main__":
    main()
