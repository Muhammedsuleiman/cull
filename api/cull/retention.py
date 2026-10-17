"""Retention, matching the promises on the site (web/app/_components/Legal.tsx) and in BRIEF.md:

- Members' inquiries, and the raw emails they came in, are deleted 90 days after they arrive.
- When a membership ends, its inquiries are deleted within 7 days (PURGE_AFTER_CANCEL_DAYS=6, and this job
  runs hourly).
- Message fingerprints (keyed one-way hashes, no text) are deleted after 180 days.
- Emails that reached no account, Gmail confirmation emails and relayed confirmation codes go after 7 days.

Every run deletes rows for real (no soft delete), records the counts in retention_runs and an event, and
writes no customer text to the logs."""
from __future__ import annotations

import time
from datetime import timedelta

from sqlalchemy import delete, or_, select, update
from sqlalchemy.orm import Session

from .config import get_settings
from .logs import log
from .models import (Account, EmailLog, Event, Fingerprint, InboundMessage, Inquiry, LlmCall, LoginToken,
                     RetentionRun, now)


def run(db: Session) -> RetentionRun:
    s = get_settings()
    t0 = time.monotonic()
    t = now()
    r = RetentionRun(inquiries_deleted=0, inbound_deleted=0, fingerprints_deleted=0, accounts_purged=0, outbox_files_deleted=0)

    # accounts whose membership ended: everything they forwarded
    purged = list(db.scalars(select(Account).where(Account.purge_after.is_not(None), Account.purge_after <= t,
                                                   Account.status.not_in(("active", "past_due")))))
    for a in purged:
        r.inquiries_deleted += db.execute(delete(Inquiry).where(Inquiry.account_id == a.id)).rowcount or 0
        r.inbound_deleted += db.execute(delete(InboundMessage).where(InboundMessage.account_id == a.id)).rowcount or 0
        db.execute(update(Fingerprint).where(Fingerprint.account_id == a.id).values(account_id=None))
        a.gmail_confirm_code = a.gmail_confirm_link = None
        a.purge_after = None
        db.add(Event(kind="retention.account_purged", account_id=a.id, data={}))
    r.accounts_purged = len(purged)

    cutoff = t - timedelta(days=s.retain_inquiry_days)
    r.inquiries_deleted += db.execute(delete(Inquiry).where(Inquiry.created_at < cutoff)).rowcount or 0
    short = t - timedelta(days=s.retain_unrouted_days)
    r.inbound_deleted += db.execute(delete(InboundMessage).where(or_(
        InboundMessage.created_at < cutoff,
        (InboundMessage.created_at < short) & (or_(InboundMessage.account_id.is_(None),
                                                   InboundMessage.kind.in_(("gmail_confirmation", "ignored", "unrouted"))))
    ))).rowcount or 0
    r.fingerprints_deleted = db.execute(delete(Fingerprint).where(
        Fingerprint.created_at < t - timedelta(days=s.retain_fingerprint_days))).rowcount or 0
    db.execute(update(Account).where(Account.gmail_confirm_at < short)
               .values(gmail_confirm_code=None, gmail_confirm_link=None, gmail_confirm_at=None))
    db.execute(delete(LoginToken).where(LoginToken.expires_at < t - timedelta(days=1)))
    year = t - timedelta(days=365)
    db.execute(delete(LlmCall).where(LlmCall.created_at < year))
    db.execute(delete(EmailLog).where(EmailLog.created_at < year))

    # development outbox: the .eml files hold inquiry text too
    if s.email_provider == "file" and s.outbox_dir.exists():
        limit = time.time() - s.retain_inquiry_days * 86400
        for f in s.outbox_dir.glob("*.eml"):
            if f.stat().st_mtime < limit:
                f.unlink()
                r.outbox_files_deleted += 1

    r.duration_ms = round((time.monotonic() - t0) * 1000, 1)
    db.add(r)
    db.add(Event(kind="retention.run", data={
        "inquiries": r.inquiries_deleted, "inbound": r.inbound_deleted, "fingerprints": r.fingerprints_deleted,
        "accounts_purged": r.accounts_purged, "outbox_files": r.outbox_files_deleted}))
    db.commit()
    log.info("retention_run", extra={"inquiries_deleted": r.inquiries_deleted, "inbound_deleted": r.inbound_deleted,
                                     "fingerprints_deleted": r.fingerprints_deleted, "accounts_purged": r.accounts_purged,
                                     "outbox_files_deleted": r.outbox_files_deleted, "duration_ms": r.duration_ms})
    return r
