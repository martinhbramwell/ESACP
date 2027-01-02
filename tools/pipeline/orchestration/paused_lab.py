"""While the lab's hypervisor is paused the API only shows; it refuses every action (ESACP#783).

Everything is refused but what is listed, so an endpoint added later is refused too until somebody lists it.
"""

from __future__ import annotations

REASON = ("The lab's hypervisor is paused (hypervisor_paused in hosts_map.yml), "
          "so this page only shows; nothing can be made, changed or removed.")


def is_paused(hosts_map: dict) -> bool:
    return hosts_map.get("hypervisor_paused") is True


def refusal(method: str, path: str, paused: bool) -> str | None:
    """Why this request is refused, or None when it may pass."""
    if not paused or not path.startswith("/api/"):
        return None
    shows_only = method == "GET" and (path == "/api/hosts" or path == "/api/jobs" or path.startswith("/api/jobs/"))
    return None if shows_only else REASON
