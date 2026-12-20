#!/usr/bin/env python3
"""Memory-index load-limit lint (#772).

The session loader keeps only the first 200 lines / ~24.4 KB of MEMORY.md and
drops the rest silently. That bit twice (bytes 2026-12-06, lines #771) before
anyone noticed. Exit 1 when entries are being lost, 2 when within the warning
margin, 0 otherwise. Optional argv[1]: path to MEMORY.md.
"""

import os
import sys
from pathlib import Path

LINE_LIMIT, BYTE_LIMIT = 200, 24_400          # loader cut-offs
LINE_WARN, BYTE_WARN, HOOK_WARN = 180, 22_000, 200


def default_index():
    """Same derivation as platforms/kvm/session_start.py."""
    proj = os.environ.get("ESACP_PROJECT_DIR") or str(Path(__file__).resolve().parents[1])
    return Path.home() / ".claude" / "projects" / proj.replace("/", "-") / "memory" / "MEMORY.md"


def check(text):
    """Return (level, messages); level is 'ok', 'warn' or 'fail'."""
    lines, size = text.splitlines(), len(text.encode())
    msgs, level = [], "ok"
    if len(lines) > LINE_LIMIT or size > BYTE_LIMIT:
        level = "fail"
        msgs.append(f"{len(lines)} lines / {size} bytes — past the {LINE_LIMIT}-line / "
                    f"{BYTE_LIMIT}-byte load limit: the tail is NOT loaded")
    elif len(lines) > LINE_WARN or size > BYTE_WARN:
        level = "warn"
        msgs.append(f"{len(lines)} lines / {size} bytes — near the load limit "
                    f"(warn at {LINE_WARN} / {BYTE_WARN})")
    long_hooks = [n for n, line in enumerate(lines, 1) if len(line) > HOOK_WARN]
    if long_hooks:
        level = "fail" if level == "fail" else "warn"
        msgs.append(f"lines over {HOOK_WARN} chars: {long_hooks}")
    if level == "ok":
        msgs.append(f"{len(lines)} lines / {size} bytes")
    return level, msgs


def main(argv):
    path = Path(argv[1]) if len(argv) > 1 else default_index()
    if not path.is_file():
        print(f"memory index not found: {path}")
        return 1
    level, msgs = check(path.read_text())
    for m in msgs:
        print(f"  {m}")
    return {"ok": 0, "warn": 2, "fail": 1}[level]


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
