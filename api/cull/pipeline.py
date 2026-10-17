"""The whole flow for one forwarded email:

    stored raw  ->  routed to an account  ->  parsed into inquiries  ->  scored (score.py, plus the duplicate
    check across vendors)  ->  real and unclear ones drafted  ->  the vendor emailed the verdict and the draft.

Every step records its state on the row, so a crash or an outage leaves work the worker picks up again
(jobs.sweep), and nothing fails silently: a failed step is marked failed, raised in the admin review queue,
and the vendor is told when their draft is late."""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from . import emails, scoring
from .ai import DraftError
from .ai.drafting import draft_reply
from .config import get_settings
from .inbound import InboundEmail
from .logs import log
from .models import Account, Event, Fingerprint, InboundMessage, Inquiry, Membership, User, now
from .parsers import gmail_confirmation, parse_email

FIELDS = ["received_at", "source", "name", "email", "phone", "wedding_date", "location", "guest_count", "budget", "message"]
MIN_SHINGLES_CROSS = 8
INBOUND_MAX_ATTEMPTS = 5
NOTIFY_MAX_ATTEMPTS = 5
DRAFT_BACKOFF_MIN = [2, 10, 30, 60, 120]


def event(db: Session, kind: str, account_id: str | None = None, level: str = "info", **data: Any) -> None:
    db.add(Event(kind=kind, account_id=account_id, level=level, data=data))
    log.log(40 if level == "error" else 30 if level == "warn" else 20, kind, extra={"account_id": account_id, **data})


# --------------------------------------------------------------------------- intake

def store_inbound(db: Session, em: InboundEmail) -> tuple[InboundMessage, bool]:
    """Store the raw message. Returns (row, created). Provider retries of the same message are no-ops."""
    existing = db.scalar(select(InboundMessage).where(InboundMessage.provider_message_id == f"{em.provider}:{em.message_id}"))
    if existing:
        return existing, False
    acct = route(db, em.recipients)
    row = InboundMessage(
        provider=em.provider, provider_message_id=f"{em.provider}:{em.message_id}", account_id=acct.id if acct else None,
        recipient=next((r for r in em.recipients if r.endswith("@" + get_settings().inbound_domain)), em.recipients[0] if em.recipients else ""),
        from_email=em.from_email, from_name=em.from_name, subject=em.subject, sent_at=em.date,
        text_body=em.text, html_body=em.html, raw=em.raw,
    )
    db.add(row)
    db.commit()
    event(db, "inbound.received", row.account_id, inbound_id=row.id, provider=em.provider, routed=bool(acct))
    db.commit()
    return row, True


def route(db: Session, recipients: list[str]) -> Account | None:
    dom = "@" + get_settings().inbound_domain
    for r in recipients:
        if r.endswith(dom):
            slug = r[: -len(dom)].split("+", 1)[0]
            a = db.scalar(select(Account).where(Account.forward_slug == slug))
            if a:
                return a
    return None


def _email_from_row(m: InboundMessage) -> InboundEmail:
    raw = m.raw or {}
    headers = {}
    for h in raw.get("Headers") or []:
        n = (h.get("Name") or "").lower()
        if n and n not in headers:
            headers[n] = h.get("Value") or ""
    return InboundEmail(provider=m.provider, message_id=m.provider_message_id, from_email=m.from_email, from_name=m.from_name,
                        recipients=[m.recipient], subject=m.subject, date=m.sent_at, text=m.text_body, html=m.html_body,
                        headers=headers, raw=raw)


def vendor_emails(db: Session, a: Account) -> set[str]:
    rows = db.scalars(select(User.email).join(Membership, Membership.user_id == User.id).where(Membership.account_id == a.id))
    out = {x.lower() for x in rows}
    if a.notify_email:
        out.add(a.notify_email.lower())
    return out


def _our_domain() -> str:
    m = re.search(r"@([A-Za-z0-9.-]+)", get_settings().email_from)
    return m.group(1).lower() if m else ""


def claim_inbound(db: Session, inbound_id: str) -> bool:
    res = db.execute(update(InboundMessage)
                     .where(InboundMessage.id == inbound_id, InboundMessage.status.in_(("received", "failed")),
                            InboundMessage.attempts < INBOUND_MAX_ATTEMPTS)
                     .values(status="processing", attempts=InboundMessage.attempts + 1))
    db.commit()
    return res.rowcount == 1


def process_inbound(db: Session, inbound_id: str) -> None:
    if not claim_inbound(db, inbound_id):
        return
    m = db.get(InboundMessage, inbound_id)
    assert m is not None
    try:
        _process(db, m)
        m.status, m.error = "done", None
        db.commit()
    except Exception as ex:  # noqa: BLE001 - any failure is recorded and retried by the worker, never swallowed
        db.rollback()
        m = db.get(InboundMessage, inbound_id)
        assert m is not None
        m.status, m.error = "failed", type(ex).__name__
        event(db, "inbound.failed", m.account_id, level="error", inbound_id=m.id, error=type(ex).__name__, attempts=m.attempts)
        db.commit()
        log.exception("inbound_failed", extra={"inbound_id": inbound_id})


def _process(db: Session, m: InboundMessage) -> None:
    em = _email_from_row(m)
    a = db.get(Account, m.account_id) if m.account_id else None
    if a is None:
        m.kind = "unrouted"
        event(db, "inbound.unrouted", None, level="warn", inbound_id=m.id)
        return
    if em.from_email.endswith("@" + _our_domain()) and _our_domain():
        m.kind = "ignored"  # our own email came back (a forwarding rule caught it): never loop
        event(db, "inbound.ignored_loop", a.id, level="warn", inbound_id=m.id)
        return

    gm = gmail_confirmation(em)
    if gm is not None:
        code, link = gm
        a.gmail_confirm_code, a.gmail_confirm_link, a.gmail_confirm_at = code, link, now()
        m.kind = "gmail_confirmation"
        db.commit()
        msg = emails.notice(
            db, a, "gmail_code", strip="Cull · Gmail forwarding", heading="Your Gmail confirmation code",
            body="Gmail sent a confirmation to your Cull address. Type this code into Gmail's forwarding settings "
                 "(Settings, See all settings, Forwarding and POP/IMAP) to finish setting up forwarding.",
            fact_label="Gmail confirmation code", fact=code or "see the link below",
            button_link=link or "", button_label="Or confirm with Gmail's link" if link else "")
        emails.send(db, a.id, msg)
        event(db, "forwarding.gmail_code_relayed", a.id, inbound_id=m.id)
        return

    parsed = parse_email(em, vendor_emails(db, a))
    m.parser, m.platform = parsed.parser, parsed.platform
    if not parsed.rows:
        m.kind = "unreadable"
        event(db, "inbound.unreadable", a.id, level="warn", inbound_id=m.id)
        db.commit()
        if a.entitled:
            emails.send(db, a.id, emails.notice(
                db, a, "unreadable", strip="Cull · couldn't read one", heading="One forwarded email couldn't be read",
                body="Something arrived at your Cull address but I couldn't find an inquiry in it. I've flagged it and "
                     "will look at it by hand. If it was an inquiry, nothing is lost: it's still in your own inbox."))
        return

    new = create_inquiries(db, a, m, parsed.rows, parsed.parser)
    m.kind = "inquiry" if a.entitled else "held"
    db.commit()
    rescore_account(db, a)
    for q in new:
        q.first_label = q.label
        if a.entitled:
            q.draft_status = "pending" if q.label in ("Looks real", "Unclear") else "skipped"
        else:
            q.draft_status, q.notify_status = "none", "held"
    db.commit()
    event(db, "inbound.parsed", a.id, inbound_id=m.id, parser=parsed.parser, inquiries=len(new),
          labels=[q.label for q in new], held=not a.entitled)
    db.commit()
    for q in new:
        if a.entitled:
            draft_and_notify(db, a, q)


def create_inquiries(db: Session, a: Account, m: InboundMessage | None, rows: list[dict[str, Any]], parser: str) -> list[Inquiry]:
    s = get_settings()
    out = []
    a = db.scalar(select(Account).where(Account.id == a.id).with_for_update()) or a
    for r in rows:
        a.inquiry_seq += 1
        rcv = scoring.sp().parse_received(r.get("received_at", ""))
        q = Inquiry(account_id=a.id, inbound_id=m.id if m else None, seq=a.inquiry_seq, parser=parser,
                    received_on=rcv or now().date(), labelled=bool(r.get("labelled", True)),
                    **{f: _fit(f, r.get(f)) for f in FIELDS})
        db.add(q)
        db.flush()
        hashes = scoring.fingerprint(q.message)
        sender = scoring.sender_key(q.email, q.name)
        if len(hashes) >= MIN_SHINGLES_CROSS:
            cutoff = now() - timedelta(days=s.retain_fingerprint_days)
            others = db.scalars(select(Fingerprint).where(Fingerprint.account_id != a.id, Fingerprint.created_at >= cutoff))
            touched: set[str] = set()
            for fp in others:
                same_couple = bool(sender) and sender == fp.sender  # one couple writing to several vendors is normal
                if not same_couple and scoring.is_duplicate(hashes, fp.hashes):
                    q.cross_dup = True
                    if fp.inquiry_id:
                        other = db.get(Inquiry, fp.inquiry_id)
                        if other and not other.cross_dup:
                            other.cross_dup = True
                            touched.add(other.account_id)
            db.add(Fingerprint(account_id=a.id, inquiry_id=q.id, hashes=hashes, sender=sender))
            db.flush()
            for acc_id in touched:
                other_acc = db.get(Account, acc_id)
                if other_acc:
                    rescore_account(db, other_acc)
            if q.cross_dup:
                event(db, "inquiry.cross_vendor_duplicate", a.id, inquiry_id=q.id)
        out.append(q)
    db.commit()
    return out


def _fit(field: str, value: Any) -> str:
    v = str(value or "")
    n = getattr(Inquiry.__table__.c[field].type, "length", None)
    return v[:n] if n else v[:50000]


def to_row(q: Inquiry) -> dict[str, Any]:
    r = {f: getattr(q, f) or "" for f in FIELDS}
    r["id"] = str(q.seq)
    r["labelled"] = bool(q.labelled)
    return r


def to_result(q: Inquiry) -> dict[str, Any]:
    r = to_row(q)
    r.update(score=q.score, label=q.label, signals=q.signals or [])
    return r


def rescore_account(db: Session, a: Account) -> None:
    """Score every retained inquiry of the account as one batch, exactly as score.py scores an audit, so the
    duplicate check sees the whole inbox and the dashboard matches a hand audit of the same inquiries."""
    qs = list(db.scalars(select(Inquiry).where(Inquiry.account_id == a.id).order_by(Inquiry.seq)))
    if not qs:
        return
    results = scoring.score_rows([to_row(q) for q in qs], a.vendor_first_name, a.category, scoring.states_list(a.states))
    for q, r in zip(qs, results, strict=True):
        if q.cross_dup:
            r = scoring.add_cross_dup(r)
        q.score, q.label, q.signals = r["score"], r["label"], r["signals"]
    db.commit()


# --------------------------------------------------------------------------- draft and notify

def _backoff(attempts: int) -> datetime:
    i = min(attempts - 1, len(DRAFT_BACKOFF_MIN) - 1)
    return now() + timedelta(minutes=DRAFT_BACKOFF_MIN[max(i, 0)])


def run_draft(db: Session, a: Account, q: Inquiry) -> bool:
    q.draft_attempts += 1
    try:
        q.draft = draft_reply(db, a, q)
        q.draft_status, q.draft_error, q.draft_next_at = "ready", None, None
        db.commit()
        return True
    except DraftError as ex:
        q.draft_status, q.draft_error = "failed", ex.code
        q.draft_next_at = _backoff(q.draft_attempts) if q.draft_attempts < get_settings().draft_max_attempts else None
        event(db, "draft.failed", a.id, level="error", inquiry_id=q.id, error=ex.code, attempts=q.draft_attempts,
              will_retry=q.draft_next_at is not None)
        db.commit()
        return False


def notify(db: Session, a: Account, q: Inquiry) -> bool:
    if q.notify_status not in ("pending", "failed"):
        return True
    msg = emails.fake_note(db, a, q) if q.label == "Likely fake" else emails.inquiry_email(db, a, q)
    q.notify_attempts += 1
    ok = emails.send(db, a.id, msg)
    if ok:
        q.notify_status, q.notified_at = "sent", now()
        if q.draft_status == "failed" or q.draft_status == "pending":
            q.draft_followup_status = "pending"
    else:
        q.notify_status = "failed"
        event(db, "notify.failed", a.id, level="error", inquiry_id=q.id, attempts=q.notify_attempts)
    db.commit()
    return ok


def send_followup(db: Session, a: Account, q: Inquiry) -> bool:
    ok = emails.send(db, a.id, emails.inquiry_email(db, a, q, followup=True))
    q.draft_followup_status = "sent" if ok else "failed"
    if not ok:
        event(db, "notify.followup_failed", a.id, level="error", inquiry_id=q.id)
    db.commit()
    return ok


def draft_and_notify(db: Session, a: Account, q: Inquiry) -> None:
    if q.draft_status == "pending":
        run_draft(db, a, q)
    notify(db, a, q)


def retry_draft(db: Session, a: Account, q: Inquiry) -> bool:
    """Worker and admin retry. Sends the late draft if the verdict email has already gone."""
    if not run_draft(db, a, q):
        return False
    if q.notify_status == "sent" and q.draft_followup_status in ("pending", "failed"):
        send_followup(db, a, q)
    elif q.notify_status in ("pending", "failed"):
        notify(db, a, q)
    return True


def release_held(db: Session, a: Account, max_age_days: int = 14) -> int:
    """When an account becomes paid, check the inquiries that arrived before payment (recent ones only)."""
    cutoff = now() - timedelta(days=max_age_days)
    held = list(db.scalars(select(Inquiry).where(Inquiry.account_id == a.id, Inquiry.notify_status == "held")
                           .order_by(Inquiry.seq)))
    n = 0
    for q in held:
        if q.created_at < cutoff:
            q.notify_status = "skipped"
            continue
        q.draft_status = "pending" if q.label in ("Looks real", "Unclear") else "skipped"
        q.notify_status = "pending"
        n += 1
    db.commit()
    for q in held:
        if q.notify_status == "pending":
            draft_and_notify(db, a, q)
    if n:
        event(db, "inquiry.released_held", a.id, count=n)
        db.commit()
    return n


# --------------------------------------------------------------------------- monthly figures

def month_bounds(month: date) -> tuple[date, date]:
    start = month.replace(day=1)
    nxt = (start + timedelta(days=32)).replace(day=1)
    return start, nxt


def month_results(db: Session, a: Account, month: date) -> list[dict[str, Any]]:
    start, end = month_bounds(month)
    qs = db.scalars(select(Inquiry).where(Inquiry.account_id == a.id, Inquiry.received_on >= start, Inquiry.received_on < end)
                    .order_by(Inquiry.seq))
    return [to_result(q) for q in qs]
