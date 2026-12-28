#!/usr/bin/env python3
"""Colocated test for the shared lint argparse front (#756)."""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.lint_args import parse_path  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
LINTS = ("agenda_lint.py", "plan_lint.py", "deflection_lint.py")


def test_parse_path_none_when_omitted():
    assert parse_path("lint.py", "desc", "path help", argv=[]) is None


def test_parse_path_returns_path():
    assert parse_path("lint.py", "desc", "path help", argv=["agenda.md"]) == Path("agenda.md")


def test_parse_path_rejects_unknown_option():
    try:
        parse_path("lint.py", "desc", "path help", argv=["--bogus"])
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError("expected SystemExit for an unknown option")


def test_help_prints_usage_and_exits_zero():
    for name in LINTS:
        cp = subprocess.run(
            [str(REPO_ROOT / "tools" / name), "--help"], capture_output=True, text=True,
        )
        assert cp.returncode == 0, f"{name}: exit {cp.returncode}: {cp.stderr}"
        assert "usage:" in cp.stdout.lower(), f"{name}: no usage in {cp.stdout!r}"


def test_short_help_flag_prints_usage():
    for name in LINTS:
        cp = subprocess.run(
            [str(REPO_ROOT / "tools" / name), "-h"], capture_output=True, text=True,
        )
        assert cp.returncode == 0, f"{name}: exit {cp.returncode}: {cp.stderr}"
        assert "usage:" in cp.stdout.lower(), f"{name}: no usage in {cp.stdout!r}"


if __name__ == "__main__":
    from tools.testkit import run_module_tests
    raise SystemExit(run_module_tests(globals()))
