#!/usr/bin/env python3
"""Tests for tools/memory_index_lint.py (#772)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.memory_index_lint import check, main  # noqa: E402


def idx(n, width=40):
    return "\n".join("- " + "x" * width for _ in range(n)) + "\n"


def test_small_index_ok():
    assert check(idx(150))[0] == "ok"


def test_warn_margin_by_lines():
    assert check(idx(181))[0] == "warn"


def test_fail_past_line_limit():
    level, msgs = check(idx(201))
    assert level == "fail" and "NOT loaded" in msgs[0]


def test_fail_past_byte_limit():
    assert check(idx(150, width=170))[0] == "fail"   # ~25.8 KB


def test_long_hook_warns():
    level, msgs = check(idx(10) + "- " + "y" * 250 + "\n")
    assert level == "warn" and "[11]" in msgs[-1]


def test_main_exit_codes(tmp_path):
    p = tmp_path / "MEMORY.md"
    p.write_text(idx(201))
    assert main(["lint", str(p)]) == 1
    p.write_text(idx(10))
    assert main(["lint", str(p)]) == 0
    assert main(["lint", str(tmp_path / "missing.md")]) == 1


if __name__ == "__main__":
    from tools.testkit import run_module_tests
    raise SystemExit(run_module_tests(globals()))
