"""Base-branch check for plan_lint (#674, #761).

An agenda's `base:` must exist and hold everything on origin/main that matters to the work.
Two corrections over the first version (#761):
- Git runs in the agenda's own repo (repo_root), not wherever plan_lint was started: an LSKB
  agenda names an LSKB branch.
- Agendas and minutes merge to main by their own docs PR while the work runs on an umbrella,
  so an umbrella is always "behind" by those commits. For an `umbrella/*` base, commits that
  only touch DOCS_ONLY paths do not count; any other commit still fails the check.
"""

import subprocess
from pathlib import Path

from tools.branch_currency import behind_count, _git

DOCS_ONLY = ("internal_docs/SessionLogs/",)


def repo_root(path):
    """Top of the git repo holding *path*, or None."""
    cp = subprocess.run(["git", "-C", str(Path(path).resolve().parent), "rev-parse",
                         "--show-toplevel"], capture_output=True, text=True)
    return Path(cp.stdout.strip()) if cp.returncode == 0 else None


def code_commits(log_text, docs_only=DOCS_ONLY):
    """Commits touching anything outside *docs_only*, from
    `git log --no-merges --format=@%H --name-only` output."""
    commits, current = {}, None
    for line in log_text.splitlines():
        if line.startswith("@"):
            current = line[1:]
            commits[current] = []
        elif line.strip() and current:
            commits[current].append(line.strip())
    return [h for h, files in commits.items()
            if any(not f.startswith(docs_only) for f in files)]


def check_base(branch):
    """(level, msg) — base must exist and lack no code commit from origin/main."""
    if _git("rev-parse", "--verify", "--quiet", branch).returncode != 0:
        return ("fail", f"base '{branch}' does not exist in this repo")
    behind = behind_count(branch)
    if behind is None:
        return ("warn", f"base '{branch}': currency unknown — rev-list failed")
    if behind == 0:
        return ("ok", f"base '{branch}' current with origin/main")
    if not branch.startswith("umbrella/"):
        return ("fail", f"base '{branch}' is {behind} commit(s) behind origin/main: rebase it onto main")
    log = _git("log", "--no-merges", "--format=@%H", "--name-only", f"{branch}..origin/main").stdout
    code = code_commits(log)
    if code:
        return ("fail", f"base '{branch}' lacks {len(code)} code commit(s) from main: merge main into it")
    return ("ok", f"base '{branch}' lacks only agenda/minutes commits from main ({behind}) — fine")
