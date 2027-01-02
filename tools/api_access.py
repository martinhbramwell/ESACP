"""The API's door: only requests addressed to this computer, and only looking while the lab is paused (#783).

Plain ASGI without FastAPI, and outside the package tools.api, so that its test runs in CI, which has no FastAPI.
It judges scope["path"], the path by which the request is routed. request.url is built from the caller's own Host
header, and a forged one ("localhost?x=") hid the real path from an earlier version of this check.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable

from tools.pipeline.orchestration.paused_lab import refusal

OUR_NAMES = re.compile(rb"(localhost|127\.0\.0\.1)(:\d{1,5})?")
NOT_OURS = "This API answers only when it is addressed as localhost."


class Door:
    """ASGI middleware; lab_is_paused is asked anew for every request."""

    def __init__(self, app, lab_is_paused: Callable[[], bool]) -> None:
        self.app, self.lab_is_paused = app, lab_is_paused

    def _refused(self, scope) -> tuple[int, str] | None:
        hosts = [value for name, value in scope["headers"] if name.lower() == b"host"]
        if len(hosts) != 1 or not OUR_NAMES.fullmatch(hosts[0]):
            return 403, NOT_OURS   # a page elsewhere whose name was made to lead here (DNS rebinding)
        reason = refusal(scope.get("method", "WEBSOCKET"), scope["path"], self.lab_is_paused())
        return (409, reason) if reason else None

    async def __call__(self, scope, receive, send) -> None:
        refused = None if scope["type"] == "lifespan" else self._refused(scope)
        if not refused:
            await self.app(scope, receive, send)
        elif scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
        else:
            status, reason = refused
            await send({"type": "http.response.start", "status": status,
                        "headers": [(b"content-type", b"application/json")]})
            await send({"type": "http.response.body", "body": json.dumps({"detail": reason}).encode()})
