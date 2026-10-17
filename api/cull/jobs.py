"""Background work: retries, monthly reports and retention.

The API process runs this loop in a thread (CULL_RUN_WORKER=1, the default). Each step is also a plain
function for the shared host's cron job (run_retention, run_sweep, run_monthly) and a command:

    python -m cull.jobs sweep       # retry stuck emails, late drafts, unsent notifications
    python -m cull.jobs monthly     # send last month's report to members who haven't had it
    python -m cull.jobs retention   # delete what the privacy promises say must go
    python -m cull.jobs worker      # all of the above on a loop (for a separate worker service)
"""
from __future__ import annotations

import sys
import threading
import time
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import emails, pipeline, retention
from .config import get_settings
from .db import session_factory
from .logs import log, setup_logging
from .models import Account, InboundMessage, Inquiry, now


def sweep(db: Session) -> dict[str, int]:
    t = now()
    out = {"inbound": 0, "drafts": 0, "notify": 0, "followups": 0}
    stuck = db.scalars(select(InboundMessage.id).where(
        ((InboundMessage.status == "received") & (InboundMessage.created_at < t - timedelta(seconds=60)))
        | ((InboundMessage.status == "failed") & (InboundMessage.attempts < pipeline.INBOUND_MAX_ATTEMPTS)
           & (InboundMessage.created_at > t - timedelta(days=1)))
        | ((InboundMessage.status == "processing") & (InboundMessage.created_at < t - timedelta(minutes=15))
           & (InboundMessage.attempts < pipeline.INBOUND_MAX_ATTEMPTS))))
    for mid in list(stuck):
        m = db.get(InboundMessage, mid)
        if m and m.status == "processing":
            m.status = "failed"  # a crash mid-way: let it be claimed again
            db.commit()
        pipeline.process_inbound(db, mid)
        out["inbound"] += 1

    for q in list(db.scalars(select(Inquiry).where(Inquiry.draft_status == "failed", Inquiry.draft_next_at.is_not(None),
                                                    Inquiry.draft_next_at <= t))):
        a = db.get(Account, q.account_id)
        if a and a.entitled:
            pipeline.retry_draft(db, a, q)
            out["drafts"] += 1

    for q in list(db.scalars(select(Inquiry).where(Inquiry.notify_status.in_(("pending", "failed")),
                                                    Inquiry.notify_attempts < pipeline.NOTIFY_MAX_ATTEMPTS,
                                                    Inquiry.created_at < t - timedelta(seconds=60),
                                                    Inquiry.created_at > t - timedelta(days=2)))):
        a = db.get(Account, q.account_id)
        if a and a.entitled and q.draft_status != "pending":
            pipeline.notify(db, a, q)
            out["notify"] += 1

    for q in list(db.scalars(select(Inquiry).where(Inquiry.draft_followup_status.in_(("pending", "failed")),
                                                    Inquiry.draft_status == "ready", Inquiry.notify_status == "sent"))):
        a = db.get(Account, q.account_id)
        if a:
            pipeline.send_followup(db, a, q)
            out["followups"] += 1
    return out


def monthly(db: Session) -> int:
    today = now().date()
    prev = (today.replace(day=1) - timedelta(days=1)).replace(day=1)
    key = prev.strftime("%Y-%m")
    sent = 0
    for a in list(db.scalars(select(Account).where(Account.status.in_(("active", "past_due"))))):
        if a.last_monthly_report == key:
            continue
        results = pipeline.month_results(db, a, prev)
        if results:
            from . import scoring
            if not emails.send(db, a.id, emails.monthly_report(db, a, prev, results, scoring.clean_spend(a.spend))):
                continue
            sent += 1
        a.last_monthly_report = key
        db.commit()
    return sent


def _with_session(fn):  # noqa: ANN001, ANN202
    db = session_factory()()
    try:
        return fn(db)
    finally:
        db.close()


def run_retention() -> dict[str, int]:
    """The retention deletion, as one call for the shared host's cron job."""
    r = _with_session(retention.run)
    return {"inquiries": r.inquiries_deleted, "inbound": r.inbound_deleted, "fingerprints": r.fingerprints_deleted,
            "accounts_purged": r.accounts_purged, "outbox_files": r.outbox_files_deleted}


def run_sweep() -> dict[str, int]:
    """Retries (stuck emails, late drafts, unsent notifications). The worker thread runs this every 30 s."""
    return _with_session(sweep)


def run_monthly() -> int:
    """Last month's reports, once per member. Safe to call as often as you like."""
    return _with_session(monthly)


def _tick(state: dict[str, float]) -> None:
    db = session_factory()()
    try:
        sweep(db)
        t = time.time()
        if t - state.get("retention", 0) > 3600:
            retention.run(db)
            state["retention"] = t
        if t - state.get("monthly", 0) > 6 * 3600:
            monthly(db)
            state["monthly"] = t
    except Exception:  # noqa: BLE001 - the loop must survive; the error is logged with its type only
        log.exception("worker_tick_failed")
        db.rollback()
    finally:
        db.close()


def start_worker_thread() -> threading.Event:
    stop = threading.Event()
    interval = get_settings().worker_interval_seconds

    def loop() -> None:
        state: dict[str, float] = {}
        while not stop.wait(interval):
            _tick(state)

    threading.Thread(target=loop, name="cull-worker", daemon=True).start()
    return stop


def main(argv: list[str]) -> int:
    setup_logging()
    cmd = argv[1] if len(argv) > 1 else ""
    db = session_factory()()
    try:
        if cmd == "sweep":
            print(sweep(db))
        elif cmd == "monthly":
            print({"sent": monthly(db)})
        elif cmd == "retention":
            print(run_retention())
        elif cmd == "worker":
            state: dict[str, float] = {}
            while True:
                _tick(state)
                time.sleep(get_settings().worker_interval_seconds)
        else:
            print(__doc__)
            return 2
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
