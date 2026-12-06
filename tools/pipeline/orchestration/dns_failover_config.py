#!/usr/bin/env python3
"""Tenant config + host facts for the DNS failover switch (#753).

Tenant values (zone, record, targets, token) live only in the SOPS file below:
the public repo never holds them in plaintext. Target addresses come from the
controller's SSH config (``ssh -G <alias>``), like hosts_map's VPS entries.
"""

from __future__ import annotations

import ipaddress
import subprocess
from pathlib import Path

import yaml

SOPS_FILE = Path("config") / "dns_failover.sops.yml"
REQUIRED = ("cloudflare_token", "zone", "record", "ttl", "targets")


def load(project_root: str) -> dict:
    """Decrypt and validate the failover config; raises RuntimeError on any gap."""
    dec = subprocess.run(["sops", "-d", str(Path(project_root) / SOPS_FILE)],
                         capture_output=True, text=True)
    if dec.returncode != 0:
        raise RuntimeError(f"sops decrypt of {SOPS_FILE} failed: {dec.stderr.strip()}")
    cfg = yaml.safe_load(dec.stdout) or {}
    missing = [k for k in REQUIRED if not cfg.get(k)]
    if missing:
        raise RuntimeError(f"{SOPS_FILE} lacks: {', '.join(missing)}")
    return cfg


def target_alias(cfg: dict, name: str) -> str:
    for t in cfg["targets"]:
        if t.get("name") == name:
            return t["ssh_alias"]
    known = ", ".join(t.get("name", "?") for t in cfg["targets"])
    raise RuntimeError(f"unknown target '{name}' (known: {known})")


def alias_ip(alias: str) -> str:
    """The IPv4 address an SSH alias resolves to on this controller."""
    out = subprocess.run(["ssh", "-G", alias], capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"ssh -G {alias} failed: {out.stderr.strip()}")
    host = next((ln.split()[1] for ln in out.stdout.splitlines() if ln.startswith("hostname ")), "")
    try:
        return str(ipaddress.IPv4Address(host))
    except ValueError as exc:
        raise RuntimeError(f"SSH alias '{alias}' has HostName '{host}', not an IPv4 address") from exc


def serves(record: str, ip: str) -> tuple[bool, str]:
    """Does ``ip`` answer HTTPS for ``record`` (valid cert + Frappe ping)?"""
    out = subprocess.run(
        ["curl", "-sS", "--max-time", "15", "--resolve", f"{record}:443:{ip}",
         f"https://{record}/api/method/ping"], capture_output=True, text=True)
    ok = out.returncode == 0 and '"pong"' in out.stdout
    return ok, (out.stdout.strip() or out.stderr.strip())[:200]
