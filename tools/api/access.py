"""Who may use the API, and for what: only our own page, and only to look while the lab is paused (#783).

There is no sign-in yet (#65), so the API must stay on the computer it runs on.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from tools.api.helpers import load_hosts_map
from tools.pipeline.orchestration.paused_lab import is_paused, refusal

OUR_PAGE = ["http://localhost:5173", "http://127.0.0.1:5173"]


async def _refuse_actions_while_paused(request: Request, call_next):
    reason = refusal(request.method, request.url.path, is_paused(load_hosts_map()))
    return JSONResponse(status_code=409, content={"detail": reason}) if reason else await call_next(request)


def limit_access(app: FastAPI) -> None:
    app.middleware("http")(_refuse_actions_while_paused)
    app.add_middleware(CORSMiddleware, allow_origins=OUR_PAGE, allow_methods=["*"], allow_headers=["*"])
