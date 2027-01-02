"""Asks the tenant's monitoring server, over SSH, which rented servers are up (ESACP#783).

Its Prometheus listens only on the server itself, so the question goes through SSH and is sent on stdin.
"""

from __future__ import annotations

import json
import subprocess

ASK_PROMETHEUS = "curl -sS --max-time 5 -G http://127.0.0.1:9090/api/v1/query --data-urlencode query@-"


def ask_monitor(ssh_alias: str, question: str) -> dict[str, str]:
    """{server id: "up" | "down"}; RuntimeError with the reason when the monitoring server gives no answer."""
    try:
        run = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=4", ssh_alias, ASK_PROMETHEUS],
                             input=question, capture_output=True, text=True, timeout=10)
    except subprocess.TimeoutExpired:
        raise RuntimeError("the monitoring server did not answer within 10 seconds") from None
    if run.returncode != 0:
        raise RuntimeError(f"the monitoring server could not be asked: {run.stderr.strip()}")
    try:
        answer = json.loads(run.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"the monitoring server's answer is not readable: {run.stdout[:200]!r}") from None
    if answer.get("status") != "success":
        raise RuntimeError(f"the monitoring server refused the question: {answer.get('error')}")
    states: dict[str, str] = {}
    for r in answer["data"]["result"]:   # several readings for one server: one bad one counts
        bad = float(r["value"][1]) != 1 or states.get(r["metric"]["server"]) == "down"
        states[r["metric"]["server"]] = "down" if bad else "up"
    return states
