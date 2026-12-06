#!/usr/bin/env python3
"""Minimal Cloudflare DNS REST client (#753): find a zone and an A record, patch it.

Stdlib only. Every call raises CloudflareError with Cloudflare's own message on failure.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.cloudflare.com/client/v4"


class CloudflareError(RuntimeError):
    """A Cloudflare API call failed; the message carries Cloudflare's errors."""


def call(token: str, method: str, path: str, body: dict | None = None) -> dict | list:
    """One API request; returns the ``result`` member of the response."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        f"{API}{path}", data=data, method=method,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        raise CloudflareError(f"{method} {path}: HTTP {exc.code} {exc.read().decode()}") from exc
    except urllib.error.URLError as exc:
        raise CloudflareError(f"{method} {path}: {exc.reason}") from exc
    if not payload.get("success"):
        raise CloudflareError(f"{method} {path}: {payload.get('errors')}")
    return payload["result"]


def zone_id(token: str, zone: str) -> str:
    result = call(token, "GET", f"/zones?name={urllib.parse.quote(zone)}")
    if not result:
        raise CloudflareError(f"zone '{zone}' not visible to this token")
    return result[0]["id"]


def a_record(token: str, zid: str, name: str) -> dict:
    """The single A record named ``name``; refuses zero or several."""
    result = call(token, "GET", f"/zones/{zid}/dns_records?type=A&name={urllib.parse.quote(name)}")
    if len(result) != 1:
        raise CloudflareError(f"expected exactly one A record '{name}', found {len(result)}")
    return result[0]


def patch_record(token: str, zid: str, rid: str, content: str, ttl: int) -> dict:
    """Set address + TTL only; every other attribute (proxied, comment) is kept."""
    return call(token, "PATCH", f"/zones/{zid}/dns_records/{rid}", {"content": content, "ttl": ttl})
