"""The answer of GET /api/hosts: the rented servers, then the lab's VMs unless the lab is paused (#783)."""

from __future__ import annotations

from tools.api.helpers import kvm_hosts, load_erp_user, load_hosts_map
from tools.api.rented_servers_view import rented_rows
from tools.api.routes._hosts_row import build_host_row
from tools.pipeline.orchestration.ip_suggestions import suggest_next_ips
from tools.pipeline.orchestration.paused_lab import is_paused
from tools.pipeline.orchestration.vm_state_query import query_provisioned


def _lab_rows(hosts_cfg: dict) -> list[dict]:
    erp_user = load_erp_user()
    hypervisors = {h.get("hypervisor") or None for h in hosts_cfg.values()}
    vm_cache = {hv: query_provisioned(hv) for hv in hypervisors}
    return [build_host_row(name, h, vm_cache, erp_user) for name, h in hosts_cfg.items()]


def hosts_listing() -> dict:
    """``view_only``: the lab is paused, nothing can be done. ``problem``: a sentence for the page, or empty."""
    rented, problem = rented_rows()
    paused = is_paused(load_hosts_map())
    hosts_cfg = {} if paused else kvm_hosts()
    return {"hosts": rented + _lab_rows(hosts_cfg), "suggestions": suggest_next_ips(hosts_cfg),
            "view_only": paused, "problem": problem}
