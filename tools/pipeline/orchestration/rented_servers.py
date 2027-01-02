"""The rented servers on the control plane's page, view only (ESACP#783).

Which servers there are is written in a file of the tenant's private repo, so no name or address of theirs is in
this public one. Whether each answers is asked of the tenant's monitoring server, in one request over SSH.
A server without a reading is "unknown", never "up".
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import yaml

ZONES = ("console", "development", "staging", "production")
ASK_PROMETHEUS = "curl -sS --max-time 8 -G http://127.0.0.1:9090/api/v1/query --data-urlencode query@-"


def read_servers_file(path: Path) -> dict:
    """The file's content; ValueError says what is wrong in it."""
    try:
        layout = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise ValueError(f"{path.name}: {error}") from None
    ids = [server["id"] for server in layout["servers"]]
    for server in layout["servers"]:
        if not re.fullmatch(r"[a-z][a-z0-9-]*", server["id"]) or ids.count(server["id"]) > 1:
            raise ValueError(f"{path.name}: '{server['id']}' is not usable as an id, or is there twice")
        if server["zone"] not in ZONES:
            raise ValueError(f"{path.name}: {server['id']} has the unknown zone '{server['zone']}'")
        for link in server.get("links", []):
            if link["to"] not in ids:
                raise ValueError(f"{path.name}: {server['id']} leads to the unknown '{link['to']}'")
    return layout


def one_question(servers: list[dict]) -> str:
    """Every server's state_query in one PromQL query; the label "server" tells the answers apart."""
    return " or ".join(
        f'label_replace({s["state_query"]}, "server", "{s["id"]}", "", "")' for s in servers if s.get("state_query"))


def ask_monitor(ssh_alias: str, question: str) -> dict[str, str]:
    """{server id: "up" | "down"}; RuntimeError with the reason when the monitoring server gives no answer."""
    try:
        run = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", ssh_alias, ASK_PROMETHEUS],
                             input=question, capture_output=True, text=True, timeout=20)
    except subprocess.TimeoutExpired:
        raise RuntimeError("the monitoring server did not answer within 20 seconds") from None
    if run.returncode != 0:
        raise RuntimeError(f"the monitoring server could not be asked: {run.stderr.strip()}")
    try:
        answer = json.loads(run.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"the monitoring server's answer is not readable: {run.stdout[:200]!r}") from None
    if answer.get("status") != "success":
        raise RuntimeError(f"the monitoring server refused the question: {answer.get('error')}")
    return {r["metric"]["server"]: "up" if float(r["value"][1]) == 1 else "down" for r in answer["data"]["result"]}


def as_row(server: dict, states: dict[str, str]) -> dict:
    """One row of /api/hosts. state: up, down, unknown (no reading), planned, or not-watched."""
    if server.get("planned"):
        state = "planned"
    elif not server.get("state_query"):
        state = "not-watched"
    else:
        state = states.get(server["id"], "unknown")
    shown = {key: server.get(key) for key in ("name", "line", "zone", "kind", "address", "x", "y")}
    return {**shown, "id": server["id"], "hostname": server["id"], "view_only": True, "state": state,
            "vm_role": server.get("role", "unspecified"), "about": server.get("about", []),
            "links": server.get("links", [])}
