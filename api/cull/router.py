"""Cull as a mountable package for the shared host.

    from cull.router import router, startup, shutdown
    app.include_router(router)          # every route is under /cull
    # in the host's lifespan:  await startup()  ...  shutdown()
    # in the host's cron job:  from cull.jobs import run_retention; run_retention()

Routes:
    GET  /cull/healthz
    POST /cull/inbound/postmark      Postmark inbound webhook (token or basic auth in the URL)
    POST /cull/stripe/webhook        Stripe webhook (signature checked with CULL_STRIPE_WEBHOOK_SECRET)
    /cull/api/...                    the member app, reached by the website's same-origin /api proxy
    /cull/api/admin/...              the admin view
"""
from __future__ import annotations

import threading

from fastapi import APIRouter

from .config import get_settings
from .logs import log, setup_logging
from .routes import admin, health, member, webhooks

router = APIRouter(prefix="/cull")
router.include_router(health.router)
router.include_router(webhooks.router)
router.include_router(member.router)
router.include_router(admin.router)

_stop: threading.Event | None = None


async def startup() -> None:
    """Check settings and start the in-process worker (retries, late drafts, monthly reports)."""
    global _stop
    setup_logging()
    s = get_settings()
    problems = s.problems()
    if problems:
        raise RuntimeError("Cull: missing production settings: " + ", ".join(problems))
    if s.run_worker and _stop is None:
        from .jobs import start_worker_thread
        _stop = start_worker_thread()
    log.info("cull_startup", extra={"env": s.env, "email_provider": s.email_provider, "ai": s.ai, "worker": s.run_worker})


def shutdown() -> None:
    global _stop
    if _stop is not None:
        _stop.set()
        _stop = None
