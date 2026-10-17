"""The member app's API, reached by the website through its same-origin /api proxy."""
from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import auth, billing, emails, pipeline, scoring
from ..config import get_settings
from ..db import get_db
from ..models import Account, Inquiry, User, now
from ..ratelimit import limiter

router = APIRouter(prefix="/api", dependencies=[Depends(auth.json_only)])

CATEGORIES = ("photographer", "venue", "dj", "planner")
TONES = ("warm", "relaxed", "polished")


# --------------------------------------------------------------------------- auth

class MagicLinkIn(BaseModel):
    email: str = Field(max_length=320)
    next: str | None = Field(default=None, max_length=200)


@router.post("/auth/magic-link")
def magic_link(body: MagicLinkIn, request: Request, db: Session = Depends(get_db)) -> dict:
    email = auth.normalize_email(body.email)
    if not auth.valid_email(email):
        raise HTTPException(422, "invalid_email")
    ip = request.client.host if request.client else "unknown"
    if not limiter.allow("magic-ip:" + ip, 20, 3600) or not limiter.allow("magic-email:" + email, 5, 3600):
        raise HTTPException(429, "rate_limited")
    token = auth.create_login_token(db, email, body.next or "/dashboard")
    emails.send(db, None, emails.magic_link(email, auth.login_link(token), auth.TOKEN_MINUTES))
    return {"ok": True}


class VerifyIn(BaseModel):
    token: str = Field(max_length=200)


@router.post("/auth/verify")
def verify(body: VerifyIn, response: Response, db: Session = Depends(get_db)) -> dict:
    got = auth.redeem(db, body.token)
    if got is None:
        raise HTTPException(400, "link_expired")
    user, next_path = got
    auth.set_session(response, user)
    pipeline.event(db, "auth.signed_in", None, user_id=user.id)
    db.commit()
    return {"ok": True, "next": next_path}


@router.post("/auth/logout")
def logout(response: Response) -> dict:
    auth.clear_session(response)
    return {"ok": True}


# --------------------------------------------------------------------------- account

def account_view(db: Session, a: Account, user: User) -> dict[str, Any]:
    s = get_settings()
    refund_until = (a.paid_since + timedelta(days=30)) if a.paid_since else None
    return {
        "user": {"email": user.email, "is_admin": user.is_admin},
        "account": {
            "id": a.id, "business_name": a.business_name, "vendor_first_name": a.vendor_first_name, "category": a.category,
            "states": a.states, "tone": a.tone, "packages": a.packages, "sample_replies": a.sample_replies,
            "signoff": a.signoff, "notify_email": a.notify_email or "", "spend": a.spend or {},
            "forwarding_address": emails.forwarding_address(a),
        },
        "billing": {
            "plan": a.plan, "status": a.status, "entitled": a.entitled, "has_customer": bool(a.stripe_customer_id),
            "paid_since": a.paid_since, "refund_window_until": refund_until, "current_period_end": a.current_period_end,
            "cancel_at_period_end": a.cancel_at_period_end, "seats_left": billing.seats_left(db), "cap": s.founding_cap,
        },
        "forwarding": {
            "gmail_code": a.gmail_confirm_code, "gmail_link": a.gmail_confirm_link, "gmail_code_at": a.gmail_confirm_at,
            "inquiries_total": db.scalar(select(func.count(Inquiry.id)).where(Inquiry.account_id == a.id)) or 0,
        },
        "retention_days": s.retain_inquiry_days,
    }


@router.get("/me")
def me(user: User = Depends(auth.current_user), a: Account = Depends(auth.current_account), db: Session = Depends(get_db)) -> dict:
    return account_view(db, a, user)


class SettingsIn(BaseModel):
    business_name: str = Field(default="", max_length=200)
    vendor_first_name: str = Field(default="", max_length=80)
    category: str = "photographer"
    states: str = Field(default="", max_length=200)
    tone: str = "warm"
    packages: str = Field(default="", max_length=8000)
    sample_replies: str = Field(default="", max_length=8000)
    signoff: str = Field(default="", max_length=200)
    notify_email: str = Field(default="", max_length=320)


@router.put("/settings")
def save_settings(body: SettingsIn, user: User = Depends(auth.current_user), a: Account = Depends(auth.current_account),
                  db: Session = Depends(get_db)) -> dict:
    if body.category not in CATEGORIES:
        raise HTTPException(422, "invalid_category")
    if body.tone not in TONES:
        raise HTTPException(422, "invalid_tone")
    notify = auth.normalize_email(body.notify_email)
    if notify and not auth.valid_email(notify):
        raise HTTPException(422, "invalid_notify_email")
    a.business_name, a.vendor_first_name = body.business_name.strip(), body.vendor_first_name.strip()
    a.category, a.tone, a.notify_email = body.category, body.tone, notify
    a.states = ", ".join(scoring.states_list(body.states))
    a.packages, a.sample_replies, a.signoff = body.packages.strip(), body.sample_replies.strip(), body.signoff.strip()
    db.commit()
    pipeline.rescore_account(db, a)  # your name, category and states feed the rubric
    pipeline.event(db, "settings.saved", a.id)
    db.commit()
    return account_view(db, a, user)


class SpendIn(BaseModel):
    spend: dict[str, float | str | None]


@router.put("/spend")
def save_spend(body: SpendIn, a: Account = Depends(auth.current_account), db: Session = Depends(get_db)) -> dict:
    if len(body.spend) > 12:
        raise HTTPException(422, "too_many_platforms")
    a.spend = scoring.clean_spend({k[:60]: v for k, v in body.spend.items()})
    db.commit()
    return {"ok": True, "spend": a.spend}


# --------------------------------------------------------------------------- inquiries

def _month(s: str | None) -> date:
    if s and re.fullmatch(r"\d{4}-\d{2}", s):
        y, m = int(s[:4]), int(s[5:])
        if 1 <= m <= 12 and 2000 < y < 2100:
            return date(y, m, 1)
    return now().date().replace(day=1)


def inquiry_view(q: Inquiry) -> dict[str, Any]:
    r = pipeline.to_result(q)
    r.update(seq=q.seq, inquiry_id=q.id, draft=q.draft, draft_status=q.draft_status, notify_status=q.notify_status,
             first_label=q.first_label, arrived_at=q.created_at, parser=q.parser)
    return r


@router.get("/inquiries")
def inquiries(month: str | None = None, a: Account = Depends(auth.current_account), db: Session = Depends(get_db)) -> dict:
    m = _month(month)
    start, end = pipeline.month_bounds(m)
    qs = list(db.scalars(select(Inquiry).where(Inquiry.account_id == a.id, Inquiry.received_on >= start,
                                                Inquiry.received_on < end).order_by(Inquiry.seq)))
    results = [pipeline.to_result(q) for q in qs]
    spend = scoring.clean_spend(a.spend)
    months = sorted({d.strftime("%Y-%m") for d in db.scalars(select(Inquiry.received_on).where(Inquiry.account_id == a.id))}
                    | {now().strftime("%Y-%m")})
    sm = scoring.summary(results, spend)
    return {
        "month": m.strftime("%Y-%m"), "months": months, "inquiries": [inquiry_view(q) for q in qs],
        "spend": spend, "summary": sm, "platforms": scoring.cost_table(results, spend),
        "display": {"per_real": scoring.money(sm["per_real"]), "per_inquiry": scoring.money(sm["per_inquiry"])},
        "held": sum(1 for q in qs if q.notify_status == "held"),
    }


# --------------------------------------------------------------------------- billing

@router.post("/billing/checkout")
def checkout(user: User = Depends(auth.current_user), a: Account = Depends(auth.current_account), db: Session = Depends(get_db)) -> dict:
    return {"url": billing.create_checkout(db, a, user)}


@router.post("/billing/portal")
def portal(a: Account = Depends(auth.current_account)) -> dict:
    return {"url": billing.portal_url(a)}
