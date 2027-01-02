"""Routes: GET /api/hosts, POST /api/hosts/add."""

from __future__ import annotations

from fastapi import APIRouter

from tools.api.routes._hosts_listing import hosts_listing
from tools.api_models import NewHost
from tools.api.jobs import PROJECT_ROOT
from tools.pipeline.orchestration.host_registration import register_host

router = APIRouter()


@router.get("/api/hosts")
def get_hosts():
    """Return the rented servers (view only, #783), KVM hosts + suggested next-available IPs.

    While the hypervisor is paused its VMs are left out and ``view_only`` is true.

    provisioned=True  → VM has 'Baseline' snapshot (Ansible-provisioned)
    provisioned=False → in hosts_map.yml but VM not found on hypervisor
    provisioned=None  → hypervisor unreachable, state unknown
    """
    return hosts_listing()


@router.post("/api/hosts/add")
def add_host(host: NewHost):
    """Append a new KVM host to hosts_map.yml and regenerate inventory."""
    register_host(
        hostname=host.hostname, nickname=host.nickname,
        virbr0_ip=host.virbr0_ip, wg_ip=host.wg_ip,
        hypervisor=host.hypervisor, zone=host.zone, vm_role=host.vm_role,
        backend=host.backend, project_root=str(PROJECT_ROOT),
        emit=lambda _m: None,
    )
    return {"ok": True, "hostname": host.hostname}
