#!/usr/bin/env python3
"""Operator-triggered DNS failover of the tenant ERP record (#753).

``status`` shows where the record points; ``point`` moves it to a named target,
but only if that target already serves HTTPS for the record. Output via emit.
"""

from __future__ import annotations

import json
import time
import urllib.request

from tools.pipeline.orchestration import cf_dns_api as cf
from tools.pipeline.orchestration import dns_failover_config as fc
from tools.pipeline.stages.common.types import Emit, TaskResult

DOH = "https://cloudflare-dns.com/dns-query?type=A&name="


def public_answer(record: str) -> list[str]:
    """A records a public resolver (Cloudflare DoH) currently returns."""
    req = urllib.request.Request(DOH + record, headers={"accept": "application/dns-json"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return [a["data"] for a in json.loads(resp.read()).get("Answer", []) if a.get("type") == 1]


def _current(cfg: dict) -> tuple[str, dict]:
    zid = cf.zone_id(cfg["cloudflare_token"], cfg["zone"])
    return zid, cf.a_record(cfg["cloudflare_token"], zid, cfg["record"])


def status(cfg: dict, emit: Emit) -> TaskResult:
    _, rec = _current(cfg)
    by_ip = {fc.alias_ip(t["ssh_alias"]): t["name"] for t in cfg["targets"]}
    who = by_ip.get(rec["content"], "NO known target")
    emit(f"{cfg['record']} -> {rec['content']} ({who}); ttl {rec['ttl']}; proxied {rec['proxied']}")
    return TaskResult(True, False, who)


def point(cfg: dict, to: str, emit: Emit, wait_s: int = 300) -> TaskResult:
    ip = fc.alias_ip(fc.target_alias(cfg, to))
    ok, detail = fc.serves(cfg["record"], ip)
    if not ok:
        return TaskResult(False, False, f"refused: {to} ({ip}) does not serve "
                                        f"https://{cfg['record']}: {detail}")
    emit(f"{to} ({ip}) serves {cfg['record']}")
    zid, rec = _current(cfg)
    ttl = int(cfg["ttl"])
    if rec["content"] == ip and rec["ttl"] == ttl:
        return TaskResult(True, False, f"{cfg['record']} already -> {to}, ttl {ttl}")
    emit(f"changing {cfg['record']}: {rec['content']} ttl {rec['ttl']} -> {ip} ttl {ttl}")
    new = cf.patch_record(cfg["cloudflare_token"], zid, rec["id"], ip, ttl)
    if new["content"] != ip:
        return TaskResult(False, True, f"Cloudflare kept {new['content']}, not {ip}")
    for _ in range(max(wait_s // 10, 1)):
        if public_answer(cfg["record"]) == [ip]:
            return TaskResult(True, True, f"{cfg['record']} -> {to} ({ip}), seen by public DNS")
        time.sleep(10)
    return TaskResult(False, True, f"record changed, but public DNS not showing {ip} after {wait_s}s")
