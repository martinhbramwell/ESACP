#!/usr/bin/env python3
"""Colocated tests for cf-mcp-write-tokens.py (ESACP#750).

The writer must give tokens to every mcp-remote version dir where the client
is registered — including one with no tokens file yet — with mode 0600, and
fail loudly when no registered dir exists.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

WRITER = Path(__file__).resolve().parent / "cf-mcp-write-tokens.py"
HASH = "abc123"
TOKENS = {"access_token": "a", "refresh_token": "r"}


def _run(auth_dir: Path) -> subprocess.CompletedProcess:
    return subprocess.run([str(WRITER), str(auth_dir), HASH], input=json.dumps(TOKENS),
                          capture_output=True, text=True)


def test_writes_into_registered_dir_without_tokens_file(tmp_path):
    for ver, with_tokens in (("0.1.37", False), ("0.1.38", True)):
        d = tmp_path / f"mcp-remote-{ver}"
        d.mkdir()
        (d / f"{HASH}_client_info.json").write_text("{}")
        if with_tokens:
            (d / f"{HASH}_tokens.json").write_text('{"old": 1}')
    assert _run(tmp_path).returncode == 0
    for ver in ("0.1.37", "0.1.38"):
        f = tmp_path / f"mcp-remote-{ver}" / f"{HASH}_tokens.json"
        assert json.loads(f.read_text()) == TOKENS
    new = tmp_path / "mcp-remote-0.1.37" / f"{HASH}_tokens.json"
    assert oct(os.stat(new).st_mode & 0o777) == "0o600"


def test_fails_when_no_registered_dir(tmp_path):
    (tmp_path / "mcp-remote-0.1.38").mkdir()
    r = _run(tmp_path)
    assert r.returncode == 1
    assert "client_info" in r.stderr


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from tools.testkit import run_module_tests
    raise SystemExit(run_module_tests(globals()))
