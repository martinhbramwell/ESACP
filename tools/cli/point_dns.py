"""CLI: show or switch the tenant ERP DNS record between failover targets (#753)."""

from __future__ import annotations

from pathlib import Path

from tools.cli._common import banner
from tools.pipeline.orchestration import dns_failover, dns_failover_config
from tools.pipeline.orchestration.cf_dns_api import CloudflareError

ROOT = Path(__file__).resolve().parents[2]


def add_subparser(sub) -> None:
    p = sub.add_parser("pointDNS", help="Show, or switch (--to), the ERP DNS record (failover)")
    p.add_argument("--to", metavar="TARGET", help="target name from config/dns_failover.sops.yml")


def run(args, config: dict) -> int:
    banner("ERP DNS record" if not args.to else f"Point ERP DNS record at {args.to}")
    try:
        cfg = dns_failover_config.load(str(ROOT))
        if args.to:
            result = dns_failover.point(cfg, args.to, emit=print)
        else:
            result = dns_failover.status(cfg, emit=print)
    except (RuntimeError, CloudflareError, OSError) as exc:
        print(f"  ERROR: {exc}")
        return 1
    if args.to:
        print(f"  {'OK' if result.success else 'FAILED'}: {result.message}")
    return 0 if result.success else 1
