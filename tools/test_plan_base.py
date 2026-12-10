#!/usr/bin/env python3
"""Colocated test for plan_base (#761): the agenda's repo and an umbrella's docs-only lag."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.plan_base import check_base, code_commits, repo_root  # noqa: E402

LOG = ("@aaa\n\ninternal_docs/SessionLogs/2026-12-09-2140-next-agenda.md\n"
       "@bbb\n\ntools/plan_lint.py\ninternal_docs/SessionLogs/x.md\n"
       "@ccc\n\n")


def git(*args):
    subprocess.run(["git", *args], check=True, capture_output=True)


def commit(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text)
    git("add", path)
    git("-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
        "commit", "-q", "-m", path)


def in_repo(scenario):
    """Run scenario() in a fresh repo: main + umbrella/x + feat/x at one base commit."""
    here = os.getcwd()
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        try:
            git("init", "-q", "-b", "main")
            commit("README.md", "base")
            git("branch", "umbrella/x")
            git("branch", "feat/x")
            return scenario()
        finally:
            os.chdir(here)


def advance_main(path):
    commit(path, path)
    git("update-ref", "refs/remotes/origin/main", "main")


def test_code_commits_ignores_docs_only_and_empty():
    assert code_commits(LOG) == ["bbb"]


def test_repo_root_finds_the_agendas_repo():
    def scenario():
        commit("internal_docs/SessionLogs/a.md", "agenda")
        return repo_root("internal_docs/SessionLogs/a.md")
    assert scenario and in_repo(scenario).name.startswith("tmp")


def test_missing_base_fails():
    def scenario():
        git("update-ref", "refs/remotes/origin/main", "main")
        return check_base("umbrella/nope")
    assert in_repo(scenario)[0] == "fail"


def test_umbrella_behind_only_by_an_agenda_passes():
    def scenario():
        advance_main("internal_docs/SessionLogs/2026-12-10-next-agenda.md")
        return check_base("umbrella/x")
    level, msg = in_repo(scenario)
    assert level == "ok" and "agenda/minutes" in msg


def test_umbrella_lacking_code_fails_with_the_fix():
    def scenario():
        advance_main("internal_docs/SessionLogs/a.md")
        advance_main("tools/x.py")
        return check_base("umbrella/x")
    level, msg = in_repo(scenario)
    assert level == "fail" and "lacks 1 code commit" in msg and "merge main into it" in msg


def test_non_umbrella_behind_by_docs_still_fails():
    def scenario():
        advance_main("internal_docs/SessionLogs/a.md")
        return check_base("feat/x")
    level, msg = in_repo(scenario)
    assert level == "fail" and "rebase it onto main" in msg


if __name__ == "__main__":
    from tools.testkit import run_module_tests
    raise SystemExit(run_module_tests(globals()))
