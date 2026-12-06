#!/usr/bin/env python3
"""Colocated tests for the DNS failover switch (#753). No network: all I/O is faked."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from tools.pipeline.orchestration import dns_failover as df  # noqa: E402
from tools.pipeline.orchestration import dns_failover_config as fc  # noqa: E402

CFG = {"cloudflare_token": "t", "zone": "example.test", "record": "erp.example.test", "ttl": 60,
       "targets": [{"name": "prim", "ssh_alias": "a-prim"}, {"name": "stby", "ssh_alias": "a-stby"}]}
IPS = {"a-prim": "192.0.2.1", "a-stby": "192.0.2.2"}


class FakeCF:
    def __init__(self, content, ttl):
        self.rec = {"id": "r1", "content": content, "ttl": ttl, "proxied": False}
        self.patches = []

    def install(self, mp):
        mp.setattr(df.cf, "zone_id", lambda tok, zone: "z1")
        mp.setattr(df.cf, "a_record", lambda tok, zid, name: dict(self.rec))
        mp.setattr(df.cf, "patch_record", self._patch)

    def _patch(self, tok, zid, rid, content, ttl):
        self.patches.append((content, ttl))
        self.rec.update(content=content, ttl=ttl)
        return dict(self.rec)


def _setup(mp, content, ttl, serving, dns=None):
    cf = FakeCF(content, ttl)
    cf.install(mp)
    mp.setattr(fc, "alias_ip", lambda alias: IPS[alias])
    mp.setattr(fc, "serves", lambda rec, ip: (ip in serving, "pong" if ip in serving else "refused"))
    mp.setattr(df, "public_answer", dns or (lambda rec: [cf.rec["content"]]))
    mp.setattr(df.time, "sleep", lambda s: None)
    return cf


def test_refuses_target_that_does_not_serve(monkeypatch):
    cf = _setup(monkeypatch, "192.0.2.1", 60, serving={"192.0.2.1"})
    r = df.point(CFG, "stby", emit=lambda m: None)
    assert not r.success and "refused" in r.message and cf.patches == []


def test_switches_and_sets_ttl(monkeypatch):
    cf = _setup(monkeypatch, "192.0.2.1", 300, serving={"192.0.2.2"})
    r = df.point(CFG, "stby", emit=lambda m: None)
    assert r.success and r.changed and cf.patches == [("192.0.2.2", 60)]


def test_current_target_only_normalises_ttl(monkeypatch):
    cf = _setup(monkeypatch, "192.0.2.1", 300, serving={"192.0.2.1"})
    assert df.point(CFG, "prim", emit=lambda m: None).success
    assert cf.patches == [("192.0.2.1", 60)]


def test_noop_when_already_there(monkeypatch):
    cf = _setup(monkeypatch, "192.0.2.1", 60, serving={"192.0.2.1"})
    r = df.point(CFG, "prim", emit=lambda m: None)
    assert r.success and not r.changed and cf.patches == []


def test_reports_public_dns_lag_as_failure(monkeypatch):
    _setup(monkeypatch, "192.0.2.1", 60, serving={"192.0.2.2"}, dns=lambda rec: ["192.0.2.1"])
    r = df.point(CFG, "stby", emit=lambda m: None, wait_s=20)
    assert not r.success and r.changed and "public DNS" in r.message


def test_status_names_the_target(monkeypatch):
    _setup(monkeypatch, "192.0.2.2", 60, serving=set())
    out = []
    assert df.status(CFG, emit=out.append).message == "stby"
    assert "stby" in out[0]


def test_unknown_target_rejected():
    try:
        fc.target_alias(CFG, "nope")
    except RuntimeError as exc:
        assert "prim, stby" in str(exc)
    else:
        raise AssertionError("unknown target accepted")


if __name__ == "__main__":
    from tools.testkit import run_module_tests
    raise SystemExit(run_module_tests(globals()))
