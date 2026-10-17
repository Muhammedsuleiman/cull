from __future__ import annotations

import os
import time
from datetime import timedelta

from conftest import become_member, forwarding_address, post_inbound, post_stripe, sign_in, subscription_event

from cull import retention, simulate
from cull.config import get_settings
from cull.models import Account, Event, Fingerprint, InboundMessage, Inquiry, RetentionRun, now


def _setup(client):
    sign_in(client, "dana@example.com")
    become_member(client)
    addr = forwarding_address(client)
    for n in ("knot_html_table", "knot_text_inline", "weddingwire_whatsapp"):
        post_inbound(client, simulate.fixture(n, addr))
    return addr


def test_inquiries_deleted_after_90_days(client, gateway, db):
    _setup(client)
    old = db.query(Inquiry).order_by(Inquiry.seq).first()
    old.created_at = now() - timedelta(days=91)
    db.query(InboundMessage).filter_by(id=old.inbound_id).one().created_at = now() - timedelta(days=91)
    db.commit()
    r = retention.run(db)
    assert r.inquiries_deleted == 1 and r.inbound_deleted == 1
    assert db.query(Inquiry).count() == 2 and db.query(InboundMessage).count() == 2
    assert db.query(RetentionRun).count() == 1
    assert db.query(Event).filter_by(kind="retention.run").one().data["inquiries"] == 1


def test_fingerprints_deleted_after_180_days(client, gateway, db):
    _setup(client)
    fp = db.query(Fingerprint).first()
    fp.created_at = now() - timedelta(days=181)
    db.commit()
    assert retention.run(db).fingerprints_deleted == 1


def test_everything_deleted_within_7_days_of_membership_ending(client, gateway, db):
    _setup(client)
    post_stripe(client, subscription_event("deleted", status="canceled"))
    a = db.query(Account).one()
    assert retention.run(db).accounts_purged == 0  # not yet
    a.purge_after = now() - timedelta(minutes=1)
    db.commit()
    r = retention.run(db)
    assert r.accounts_purged == 1 and r.inquiries_deleted == 3
    assert db.query(Inquiry).count() == 0 and db.query(InboundMessage).count() == 0
    assert all(fp.account_id is None for fp in db.query(Fingerprint))  # unlinked, text-free hashes age out at 180 days


def test_unrouted_and_gmail_codes_go_after_7_days(client, gateway, db):
    sign_in(client, "dana@example.com")
    post_inbound(client, simulate.fixture("knot_html_table", "nobody-zzzz@in.usecull.com"))
    post_inbound(client, simulate.fixture("gmail_confirmation", forwarding_address(client)))
    for m in db.query(InboundMessage):
        m.created_at = now() - timedelta(days=8)
    a = db.query(Account).one()
    a.gmail_confirm_at = now() - timedelta(days=8)
    db.commit()
    assert retention.run(db).inbound_deleted == 2
    db.expire_all()
    assert db.query(Account).one().gmail_confirm_code is None


def test_dev_outbox_files_are_deleted_too(client, gateway, db):
    _setup(client)
    files = list(get_settings().outbox_dir.glob("*.eml"))
    old = time.time() - 91 * 86400
    os.utime(files[0], (old, old))
    assert retention.run(db).outbox_files_deleted == 1
