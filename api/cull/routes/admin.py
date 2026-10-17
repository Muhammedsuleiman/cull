"""Subomi's admin view: accounts, recent activity, the review queue and model-call health."""
from __future__ import annotations

from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.orm import Session

from .. import auth, billing, emails, pipeline
from ..db import get_db
from ..models import (Account, EmailLog, Event, Fingerprint, InboundMessage, Inquiry, LlmCall, Membership,
                      RetentionRun, User, now)

router = APIRouter(prefix="/api/admin", dependencies=[Depends(auth.json_only), Depends(auth.require_admin)])


def _owner(db: Session, a: Account) -> str:
    u = db.scalar(select(User.email).join(Membership, Membership.user_id == User.id).where(Membership.account_id == a.id)
                  .order_by(Membership.created_at))
    return u or ""


@router.get("/overview")
def overview(db: Session = Depends(get_db)) -> dict[str, Any]:
    t = now()
    month_start = t.date().replace(day=1)
    accounts = []
    for a in db.scalars(select(Account).order_by(Account.created_at.desc())):
        counts = dict(db.execute(select(Inquiry.label, func.count(Inquiry.id)).where(
            Inquiry.account_id == a.id, Inquiry.received_on >= month_start).group_by(Inquiry.label)).all())
        last = db.scalar(select(func.max(Inquiry.created_at)).where(Inquiry.account_id == a.id))
        accounts.append({
            "id": a.id, "email": _owner(db, a), "business_name": a.business_name, "plan": a.plan, "status": a.status,
            "forwarding_address": emails.forwarding_address(a), "created_at": a.created_at, "paid_since": a.paid_since,
            "in_refund_window": bool(a.paid_since and a.paid_since > t - timedelta(days=30) and a.entitled),
            "cancel_at_period_end": a.cancel_at_period_end, "purge_after": a.purge_after,
            "this_month": {"real": counts.get("Looks real", 0), "unclear": counts.get("Unclear", 0), "fake": counts.get("Likely fake", 0)},
            "last_inquiry_at": last, "stripe_customer_id": a.stripe_customer_id,
        })
    queue: list[dict[str, Any]] = []
    for q in db.scalars(select(Inquiry).where(or_(Inquiry.draft_status == "failed", Inquiry.notify_status == "failed",
                                                   Inquiry.draft_followup_status == "failed")).order_by(Inquiry.created_at.desc()).limit(100)):
        why = []
        if q.draft_status == "failed":
            why.append(f"draft failed ({q.draft_error}, {q.draft_attempts} tries" + (", retrying" if q.draft_next_at else ", gave up") + ")")
        if q.notify_status == "failed":
            why.append(f"verdict email failed ({q.notify_attempts} tries)")
        if q.draft_followup_status == "failed":
            why.append("late-draft email failed")
        queue.append({"type": "inquiry", "id": q.id, "account_id": q.account_id, "frame": q.seq, "label": q.label,
                      "created_at": q.created_at, "why": "; ".join(why)})
    for m in db.scalars(select(InboundMessage).where(or_(InboundMessage.status == "failed",
                                                          InboundMessage.kind.in_(("unreadable", "unrouted"))),
                                                      InboundMessage.created_at > t - timedelta(days=7))
                        .order_by(InboundMessage.created_at.desc()).limit(100)):
        why = f"processing failed ({m.error}, {m.attempts} tries)" if m.status == "failed" else (
            "no inquiry found in it" if m.kind == "unreadable" else "sent to an address with no account")
        queue.append({"type": "inbound", "id": m.id, "account_id": m.account_id, "created_at": m.created_at,
                      "why": why, "subject": m.subject[:120] if m.kind == "unreadable" else None, "recipient": m.recipient})
    queue.sort(key=lambda x: x["created_at"], reverse=True)
    events = [{"at": e.created_at, "kind": e.kind, "level": e.level, "account_id": e.account_id, "data": e.data}
              for e in db.scalars(select(Event).order_by(Event.created_at.desc()).limit(80))]
    day = t - timedelta(days=1)
    llm = db.execute(select(func.count(LlmCall.id), func.sum(LlmCall.input_tokens), func.sum(LlmCall.output_tokens),
                            func.avg(LlmCall.latency_ms)).where(LlmCall.created_at > day)).one()
    llm_failed = db.scalar(select(func.count(LlmCall.id)).where(LlmCall.created_at > day, LlmCall.status != "ok")) or 0
    last_ret = db.scalar(select(RetentionRun).order_by(RetentionRun.ran_at.desc()).limit(1))
    return {
        "accounts": accounts, "queue": queue, "events": events,
        "founding": {"taken": billing.founding_taken(db), "left": billing.seats_left(db)},
        "llm_24h": {"calls": llm[0] or 0, "failed": llm_failed, "input_tokens": int(llm[1] or 0),
                    "output_tokens": int(llm[2] or 0), "avg_latency_ms": round(float(llm[3] or 0))},
        "emails_24h": {
            "sent": db.scalar(select(func.count(EmailLog.id)).where(EmailLog.created_at > day, EmailLog.status == "sent")) or 0,
            "failed": db.scalar(select(func.count(EmailLog.id)).where(EmailLog.created_at > day, EmailLog.status == "failed")) or 0,
        },
        "last_retention": {"ran_at": last_ret.ran_at, "inquiries": last_ret.inquiries_deleted, "inbound": last_ret.inbound_deleted,
                           "fingerprints": last_ret.fingerprints_deleted, "accounts_purged": last_ret.accounts_purged} if last_ret else None,
    }


@router.post("/inquiries/{inquiry_id}/retry")
def retry_inquiry(inquiry_id: str, db: Session = Depends(get_db)) -> dict:
    q = db.get(Inquiry, inquiry_id)
    if q is None:
        raise HTTPException(404, "not_found")
    a = db.get(Account, q.account_id)
    assert a is not None
    ok = True
    if q.draft_status == "failed":
        ok = pipeline.retry_draft(db, a, q)
    if q.notify_status == "failed":
        ok = pipeline.notify(db, a, q) and ok
    if q.draft_followup_status == "failed" and q.draft_status == "ready":
        ok = pipeline.send_followup(db, a, q) and ok
    pipeline.event(db, "admin.retry_inquiry", a.id, inquiry_id=q.id, ok=ok)
    db.commit()
    return {"ok": ok, "draft_status": q.draft_status, "notify_status": q.notify_status}


@router.post("/inbound/{inbound_id}/retry")
def retry_inbound(inbound_id: str, db: Session = Depends(get_db)) -> dict:
    m = db.get(InboundMessage, inbound_id)
    if m is None:
        raise HTTPException(404, "not_found")
    if m.account_id is None:
        a = pipeline.route(db, [m.recipient])
        m.account_id = a.id if a else None
    m.status, m.attempts, m.kind = "received", 0, "pending"
    db.commit()
    pipeline.process_inbound(db, m.id)
    db.refresh(m)
    return {"ok": m.status == "done", "kind": m.kind, "status": m.status}


@router.post("/accounts/{account_id}/purge")
def purge_account_data(account_id: str, db: Session = Depends(get_db)) -> dict:
    """A deletion request: remove every inquiry and raw email for the account now."""
    a = db.get(Account, account_id)
    if a is None:
        raise HTTPException(404, "not_found")
    n = db.execute(delete(Inquiry).where(Inquiry.account_id == a.id)).rowcount or 0
    m = db.execute(delete(InboundMessage).where(InboundMessage.account_id == a.id)).rowcount or 0
    f = db.execute(delete(Fingerprint).where(Fingerprint.account_id == a.id)).rowcount or 0
    db.execute(update(Account).where(Account.id == a.id).values(gmail_confirm_code=None, gmail_confirm_link=None))
    pipeline.event(db, "admin.account_purged", a.id, inquiries=n, inbound=m, fingerprints=f)
    db.commit()
    return {"ok": True, "inquiries": n, "inbound": m, "fingerprints": f}
