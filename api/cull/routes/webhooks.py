"""Provider webhooks. These are called by Postmark and Stripe directly, never through the website."""
from __future__ import annotations

import json

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .. import billing, pipeline
from ..config import get_settings
from ..db import get_db, session_factory
from ..inbound import InboundError
from ..inbound.postmark import PostmarkAdapter
from ..ratelimit import limiter

router = APIRouter()
postmark = PostmarkAdapter()


def _process_later(inbound_id: str) -> None:
    db = session_factory()()
    try:
        pipeline.process_inbound(db, inbound_id)
    finally:
        db.close()


async def _body(request: Request, limit: int) -> bytes:
    cl = request.headers.get("content-length")
    if cl and cl.isdigit() and int(cl) > limit:
        raise HTTPException(413, "too_large")
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            raise HTTPException(413, "too_large")
    return body


@router.post("/inbound/postmark")
async def postmark_inbound(request: Request, background: BackgroundTasks, db: Session = Depends(get_db)) -> dict:
    s = get_settings()
    ip = request.client.host if request.client else "unknown"
    try:
        postmark.authenticate({k.lower(): v for k, v in request.headers.items()}, dict(request.query_params))
    except InboundError as ex:
        raise HTTPException(ex.status, ex.code) from None
    if not limiter.allow("inbound-ip:" + ip, s.inbound_rate_per_minute, 60):
        raise HTTPException(429, "rate_limited")
    body = await _body(request, s.inbound_max_bytes)
    try:
        email = postmark.parse(json.loads(body))
    except (ValueError, InboundError):
        raise HTTPException(400, "bad_payload") from None
    acct = pipeline.route(db, email.recipients)
    if acct and not limiter.allow("inbound-acct:" + acct.id, s.inbound_rate_per_account_hour, 3600):
        pipeline.event(db, "inbound.rate_limited", acct.id, level="warn")
        db.commit()
        raise HTTPException(429, "rate_limited")  # Postmark retries later
    row, created = pipeline.store_inbound(db, email)
    if created:
        background.add_task(_process_later, row.id)
    return {"ok": True, "id": row.id, "duplicate": not created}


@router.post("/stripe/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)) -> dict:
    body = await _body(request, 1024 * 1024)
    ev = billing.verify(body, request.headers.get("stripe-signature"))
    return {"ok": True, "result": billing.handle(db, ev)}
