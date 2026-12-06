#!/usr/bin/env python3
"""Colocated tests for generate_inventory.py (ESACP#747).

A host with no WireGuard fields (an external VPS, ansible_managed: false)
must neither crash the peer summary nor enter the KVM inventory.
"""

import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.generate_inventory import (  # noqa: E402
    build_inventory,
    load_hosts_map,
    wireguard_peer_summary,
)

_VPS = {"hostname": "vps1", "ansible_managed": False, "backend": "vps"}
_PEER = {"hostname": "peer1", "wg_ip": "10.10.0.99", "wg_role": "spoke",
         "ansible_managed": False}


def _summary(data: dict) -> str:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        wireguard_peer_summary(data)
    return buf.getvalue()


def test_summary_skips_host_without_wg_ip():
    out = _summary({"groups": {"vps": {"vps1": _VPS}, "mobile": {"peer1": _PEER}}})
    assert "peer1" in out
    assert "vps1" not in out


def test_non_wg_vps_excluded_from_inventory():
    inv = build_inventory({"groups": {"vps": {"vps1": _VPS}}})
    assert "vps1" not in str(inv)


def test_real_hosts_map_summary_runs():
    _summary(load_hosts_map())


if __name__ == "__main__":
    from tools.testkit import run_module_tests
    raise SystemExit(run_module_tests(globals()))
