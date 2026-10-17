from __future__ import annotations


from unittest import mock

from conftest import become_member, body_of, forwarding_address, outbox, post_inbound, sign_in

from cull import jobs, simulate
from cull.models import Account


def test_healthz(client):
    assert client.get("/cull/healthz").json() == {"ok": True, "db": True, "service": "cull-api"}


def test_monthly_report_once(client, gateway, db):
    sign_in(client, "dana@example.com")
    client.put("/cull/api/settings", json={"business_name": "Dana Reyes Photography", "vendor_first_name": "Dana",
                                      "category": "photographer", "states": "OH", "tone": "warm"})
    client.put("/cull/api/spend", json={"spend": {"The Knot": 450, "WeddingWire": 129}})
    become_member(client)
    for p in simulate.sample_emails(forwarding_address(client)):
        post_inbound(client, p)
    with mock.patch("cull.jobs.now") as n:
        from datetime import datetime
        n.return_value = datetime(2026, 10, 2, 9, 0)
        assert jobs.monthly(db) == 1
        assert jobs.monthly(db) == 0
    mail = [m for m in outbox() if m["X-Cull-Kind"] == "monthly_report"]
    assert len(mail) == 1 and mail[0]["Subject"].startswith("Your September 2026 on Cull")
    html = body_of(mail[0], "html")
    assert "per real lead" in html and "{{" not in html and "month=2026-09" in html
    assert db.query(Account).one().last_monthly_report == "2026-09"
