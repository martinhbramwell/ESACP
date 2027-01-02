"""The rented servers on the control plane's page, view only (ESACP#783).

Which servers there are is written in a file of the tenant's private repo, so no name or address of theirs is in
this public one. Whether each answers is asked in one request (monitoring_server_answers.py).
A server without a reading is "unknown", never "up".
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ZONES = ("console", "development", "staging", "production")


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
