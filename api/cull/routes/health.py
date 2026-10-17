from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

from ..db import session_factory

router = APIRouter()


@router.get("/healthz")
def healthz() -> JSONResponse:
    db = session_factory()()
    try:
        db.execute(text("select 1"))
        ok = True
    except Exception:  # noqa: BLE001
        ok = False
    finally:
        db.close()
    return JSONResponse({"ok": ok, "db": ok, "service": "cull-api"}, status_code=200 if ok else 503)
