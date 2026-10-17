"""Standalone app for local development and tests: mounts cull.router at /cull.
In production Cull runs inside the shared host, which mounts the same router.

    uv run uvicorn cull.app:app --reload
"""
from __future__ import annotations

import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from .logs import log
from .router import router, shutdown, startup


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    await startup()
    yield
    shutdown()


app = FastAPI(title="Cull API (standalone)", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def access_log(request: Request, call_next):  # noqa: ANN001, ANN202
    t0 = time.monotonic()
    resp = await call_next(request)
    # path only: no query strings (tokens) and no bodies (customer text)
    log.info("request", extra={"method": request.method, "path": request.url.path, "status": resp.status_code,
                               "ms": round((time.monotonic() - t0) * 1000, 1)})
    return resp


app.include_router(router)
