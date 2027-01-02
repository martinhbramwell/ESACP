#!/usr/bin/env python3
"""Tests: the rented servers' file, the one question and the rows (ESACP#783). Made-up servers only."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from tools.pipeline.orchestration import monitoring_server_answers as answers  # noqa: E402
from tools.pipeline.orchestration import rented_servers as rs  # noqa: E402
from tools.pipeline.orchestration.paused_lab import is_paused, refusal  # noqa: E402

GOOD = """
monitor_ssh_alias: watcher
servers:
  - {id: one, name: One, zone: production, role: master, state_query: 'up{host="one"}'}
  - {id: two, name: Two, zone: production, state_query: 'up{host="two"}', links: [{to: one, label: copy of}]}
  - {id: box, name: Box, zone: staging}
  - {id: idea, name: Idea, zone: development, planned: true}
"""


def _file(tmp_path, text):
    path = tmp_path / "servers.yml"
    path.write_text(text)
    return path


def _error(call, kind):
    try:
        call()
    except kind as error:
        return str(error)
    raise AssertionError(f"no {kind.__name__}")


def _ssh(monkeypatch, **answer):
    given = {"returncode": 0, "stdout": "", "stderr": "", **answer}
    monkeypatch.setattr(answers.subprocess, "run", lambda *a, **k: SimpleNamespace(**given))


def test_file_is_read_and_mistakes_are_named(tmp_path):
    assert len(rs.read_servers_file(_file(tmp_path, GOOD))["servers"]) == 4
    for right, wrong, said in (("zone: staging", "zone: cellar", "cellar"), ("to: one", "to: nobody", "nobody"),
                               ("id: two", "id: one", "twice"), ("id: box", "id: 'b\"x'", "not usable"),
                               ("label: copy of", "label: a copy?", "line 5")):
        text = _error(lambda: rs.read_servers_file(_file(tmp_path, GOOD.replace(right, wrong, 1))), ValueError)
        assert said in text, text


def test_one_question_asks_only_for_watched_servers(tmp_path):
    question = rs.one_question(rs.read_servers_file(_file(tmp_path, GOOD))["servers"])
    assert question.count("label_replace") == 2 and '"server", "two"' in question and "idea" not in question


def test_states_from_the_answer(monkeypatch):
    result = [{"metric": {"server": "one"}, "value": [1, "1"]}, {"metric": {"server": "two"}, "value": [1, "0"]}]
    _ssh(monkeypatch, stdout=json.dumps({"status": "success", "data": {"result": result}}))
    assert answers.ask_monitor("watcher", "q") == {"one": "up", "two": "down"}
    result.append({"metric": {"server": "two"}, "value": [1, "1"]})
    _ssh(monkeypatch, stdout=json.dumps({"status": "success", "data": {"result": result}}))
    assert answers.ask_monitor("watcher", "q")["two"] == "down"


def test_no_answer_is_an_error_with_its_reason(monkeypatch):
    for answer, said in (({"returncode": 255, "stderr": "refused"}, "refused"), ({"stdout": "<html>"}, "not readable"),
                         ({"stdout": '{"status":"error","error":"bad query"}'}, "bad query")):
        _ssh(monkeypatch, **answer)
        assert said in _error(lambda: answers.ask_monitor("watcher", "q"), RuntimeError)

    def too_slow(*_a, **_k):
        raise subprocess.TimeoutExpired("ssh", 10)
    monkeypatch.setattr(answers.subprocess, "run", too_slow)
    assert "10 seconds" in _error(lambda: answers.ask_monitor("watcher", "q"), RuntimeError)


def test_rows_never_claim_up_without_a_reading(tmp_path):
    servers = rs.read_servers_file(_file(tmp_path, GOOD))["servers"]
    assert [rs.as_row(s, {"one": "up"})["state"] for s in servers] == ["up", "unknown", "not-watched", "planned"]
    assert all(rs.as_row(s, {})["view_only"] for s in servers)


def test_paused_lab_refuses_every_action():
    assert is_paused({"hypervisor_paused": True}) and not is_paused({})
    for method, path in (("POST", "/api/destroy/x"), ("POST", "/api/vm/x/stop"), ("DELETE", "/api/template"),
                         ("POST", "/api/hosts/add"), ("POST", "/api/hosts"), ("GET", "/api/health/x"),
                         ("GET", "/api/template/status"), ("POST", "/api/something/new")):
        assert refusal(method, path, True), path
        assert refusal(method, path, False) is None, path
    assert refusal("GET", "/api/hosts", True) is None and refusal("GET", "/api/jobs/ab12", True) is None


if __name__ == "__main__":
    from tools.testkit import run_module_tests
    sys.exit(run_module_tests(globals()))
