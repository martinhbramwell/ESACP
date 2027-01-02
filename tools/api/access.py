"""Who may use the API: only our own page, on this computer; there is no sign-in yet (#65, #783)."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from tools.api.helpers import load_hosts_map
from tools.api_access import Door
from tools.pipeline.orchestration.paused_lab import is_paused

OUR_PAGE = ["http://localhost:5173", "http://127.0.0.1:5173"]


def limit_access(app: FastAPI) -> None:
    app.add_middleware(CORSMiddleware, allow_origins=OUR_PAGE, allow_methods=["*"], allow_headers=["*"])
    app.add_middleware(Door, lab_is_paused=lambda: is_paused(load_hosts_map()))   # added last, so it is asked first
