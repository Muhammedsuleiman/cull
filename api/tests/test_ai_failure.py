"""On a model failure: mark the item failed, raise it in the admin view, tell the vendor the draft is late,
retry later, and send the draft when it arrives. Never silent."""
from __future__ import annotations

from datetime import timedelta

from conftest import become_member, body_of, forwarding_address, outbox, post_inbound, sign_in

from cull import jobs, simulate
from cull.ai import _stub
from cull.models import Event, Inquiry, LlmCall, now


def _admin(client):
    client.cookies.clear()
    sign_in(client, "admin@example.com")


def test_draft_failure_is_never_silent(client, gateway, db):
    sign_in(client, "dana@example.com")
    become_member(client)
    _stub.fail = True
    post_inbound(client, simulate.fixture("knot_html_table", forwarding_address(client)))
    q = db.query(Inquiry).one()
    assert q.label == "Looks real" and q.draft_status == "failed" and q.draft_error == "stub_unavailable"
    assert q.notify_status == "sent" and q.draft_followup_status == "pending"
    # the vendor still got the verdict, told the draft is late
    mail = [m for m in outbox() if m["X-Cull-Kind"] == "inquiry"][-1]
    assert "running late" in body_of(mail, "html") and "Your first reply, ready to edit" not in body_of(mail, "html")
    # logged as a failed call, raised as an error event
    assert db.query(LlmCall).one().status == "error"
    assert db.query(Event).filter_by(kind="draft.failed", level="error").count() == 1
    # the admin view's review queue shows it
    _admin(client)
    ov = client.get("/cull/api/admin/overview").json()
    assert any(i["type"] == "inquiry" and "draft failed" in i["why"] for i in ov["queue"])
    assert ov["llm_24h"]["failed"] == 1

    # the worker retries after the backoff; the model is back, so the late draft goes out
    _stub.fail = False
    db.expire_all()
    q = db.get(Inquiry, q.id)
    q.draft_next_at = now() - timedelta(seconds=1)
    db.commit()
    out = jobs.sweep(db)
    assert out["drafts"] == 1
    db.expire_all()
    q = db.get(Inquiry, q.id)
    assert q.draft_status == "ready" and q.draft_followup_status == "sent"
    follow = [m for m in outbox() if m["X-Cull-Kind"] == "inquiry_followup"]
    assert len(follow) == 1 and "Your first reply, ready to edit" in body_of(follow[0], "html")
    assert client.get("/cull/api/admin/overview").json()["queue"] == []


def test_admin_retry(client, gateway, db):
    sign_in(client, "dana@example.com")
    become_member(client)
    _stub.fail = True
    post_inbound(client, simulate.fixture("knot_html_table", forwarding_address(client)))
    _stub.fail = False
    q = db.query(Inquiry).one()
    _admin(client)
    r = client.post(f"/cull/api/admin/inquiries/{q.id}/retry", json={})
    assert r.json() == {"ok": True, "draft_status": "ready", "notify_status": "sent"}


def test_gives_up_after_max_attempts_and_stays_in_queue(client, gateway, db, monkeypatch):
    monkeypatch.setenv("CULL_DRAFT_MAX_ATTEMPTS", "2")
    from cull.config import reset_settings
    reset_settings(None)
    sign_in(client, "dana@example.com")
    become_member(client)
    _stub.fail = True
    post_inbound(client, simulate.fixture("knot_html_table", forwarding_address(client)))
    q = db.query(Inquiry).one()
    q.draft_next_at = now() - timedelta(seconds=1)
    db.commit()
    jobs.sweep(db)
    db.expire_all()
    q = db.get(Inquiry, q.id)
    assert q.draft_attempts == 2 and q.draft_next_at is None and q.draft_status == "failed"
    _admin(client)
    assert any("gave up" in i["why"] for i in client.get("/cull/api/admin/overview").json()["queue"])


def test_email_outage_is_retried(client, gateway, db, monkeypatch):
    sign_in(client, "dana@example.com")
    become_member(client)
    from cull.outbound import SendError
    from cull.outbound import file as file_mod
    real = file_mod.FileMailer.send

    def boom(self, msg):
        if msg.kind == "inquiry":
            raise SendError("postmark_500_")
        return real(self, msg)
    monkeypatch.setattr(file_mod.FileMailer, "send", boom)
    post_inbound(client, simulate.fixture("knot_html_table", forwarding_address(client)))
    q = db.query(Inquiry).one()
    assert q.notify_status == "failed"
    monkeypatch.setattr(file_mod.FileMailer, "send", real)
    q.created_at = now() - timedelta(minutes=2)
    db.commit()
    assert jobs.sweep(db)["notify"] == 1
    db.expire_all()
    assert db.get(Inquiry, q.id).notify_status == "sent"
