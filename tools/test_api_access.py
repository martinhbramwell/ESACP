#!/usr/bin/env python3
"""Tests: the API's door, with requests as the web server hands them over (#783)."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.api_access import Door  # noqa: E402


def _ask(method, path, host=b"localhost:8088", paused=True, headers=None, kind="http"):
    """"passed", or the status with which the door refused."""
    sent = []

    async def app(scope, receive, send):
        sent.append("passed")

    async def send(message):
        sent.append(message.get("status", message.get("code")))
    scope = {"type": kind, "path": path, "headers": headers if headers is not None else [(b"host", host)]}
    if kind == "http":
        scope["method"] = method
    asyncio.run(Door(app, lambda: paused)(scope, None, send))
    return sent[0]


def test_looking_passes_and_acting_is_refused_while_paused():
    assert _ask("GET", "/api/hosts") == "passed" and _ask("GET", "/api/hosts", b"127.0.0.1:5173") == "passed"
    assert _ask("POST", "/api/destroy/x") == 409
    assert _ask("POST", "/api/destroy/x", paused=False) == "passed"


def test_a_forged_host_gets_nowhere_paused_or_not():
    for host in (b"localhost?x=", b"localhost#", b"localhost:1?", b"localhost/api/hosts?", b"localhost\n", b"",
                 b"attacker.example", b"localhost.attacker.example", b"x@localhost"):
        for paused in (True, False):
            assert _ask("POST", "/api/destroy/x", host, paused) == 403, host
            assert _ask("GET", "/api/hosts", host, paused) == 403, host


def test_no_host_or_two_hosts_are_refused():
    assert _ask("GET", "/api/hosts", headers=[]) == 403
    assert _ask("GET", "/api/hosts", headers=[(b"host", b"localhost"), (b"Host", b"attacker.example")]) == 403


def test_websockets_go_through_the_door_too():
    assert _ask("", "/api/anything", kind="websocket") == 1008


if __name__ == "__main__":
    from tools.testkit import run_module_tests
    sys.exit(run_module_tests(globals()))
