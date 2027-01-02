"""What /api/hosts adds for the rented servers: their rows, and what went wrong if something did (ESACP#783)."""

from __future__ import annotations

import time

from tools.bespoke_root import BESPOKE_ROOT
from tools.pipeline.orchestration import monitoring_server_answers, rented_servers

SERVERS_FILE = BESPOKE_ROOT / "LogiSoluKnowBase" / "internal_docs" / "servers_drawing" / "control_plane_servers.yml"
ASK_AGAIN_AFTER = 55   # seconds: the page asks every 30, the monitoring server is not asked more often than it has news

_last = {"asked": 0.0, "question": "", "states": {}, "problem": ""}


def _states(layout: dict) -> tuple[dict, str]:
    question = rented_servers.one_question(layout["servers"])
    if _last["question"] != question or time.monotonic() - _last["asked"] > ASK_AGAIN_AFTER:
        try:
            states, problem = monitoring_server_answers.ask_monitor(layout["monitor_ssh_alias"], question), ""
        except RuntimeError as error:
            states, problem = {}, str(error)   # shown on the page; every state becomes "unknown"
        _last.update(asked=time.monotonic(), question=question, states=states, problem=problem)
    return _last["states"], _last["problem"]


def rented_rows() -> tuple[list[dict], str]:
    """(rows, problem); the problem is a sentence for the page, empty when all is well."""
    try:
        layout = rented_servers.read_servers_file(SERVERS_FILE)
    except FileNotFoundError:
        return [], f"the file of the rented servers is not there: {SERVERS_FILE}"
    except (ValueError, KeyError, TypeError) as error:
        return [], f"the file of the rented servers cannot be used: {type(error).__name__}: {error}"
    states, problem = _states(layout)
    return [rented_servers.as_row(server, states) for server in layout["servers"]], problem
