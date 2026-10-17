"""The whole flow, offline: sign up by magic link, pay through Checkout (Stripe webhooks from fixture payloads),
forward inquiries (simulated Postmark webhooks), score, draft, email the vendor (.eml files), dashboard."""
from __future__ import annotations

import logging

from conftest import (TEST_PRICE, become_member, body_of, forwarding_address, my_account, outbox, post_inbound,
                      sign_in)

from cull import simulate


def test_full_flow(client, gateway, caplog):
    caplog.set_level(logging.INFO)
    # 1. sign up (magic link) and set up the business
    sign_in(client, "dana@example.com")
    me = my_account(client)
    assert me["billing"]["entitled"] is False
    assert me["billing"]["seats_left"] == 20
    addr = me["account"]["forwarding_address"]
    assert addr.endswith("@in.usecull.com") and addr.startswith("dana-")
    r = client.put("/cull/api/settings", json={
        "business_name": "Dana Reyes Photography", "vendor_first_name": "Dana", "category": "photographer", "states": "oh",
        "tone": "warm", "packages": "Full day, 8 hours: $3,800. Engagement session: $450.",
        "sample_replies": "Hi Sam! Thank you so much for writing...", "signoff": "Talk soon,\nDana"})
    assert r.status_code == 200 and r.json()["account"]["states"] == "OH"
    assert client.put("/cull/api/spend", json={"spend": {"The Knot": "450", "WeddingWire": 129}}).json()["spend"] == {"The Knot": 450.0, "WeddingWire": 129.0}

    # 2. an inquiry forwarded before paying is held: stored and scored, nothing drafted or emailed
    held = simulate.sample_emails(addr)[0]
    assert post_inbound(client, held).status_code == 200
    d = client.get("/cull/api/inquiries", params={"month": "2026-09"}).json()
    assert d["held"] == 1 and d["inquiries"][0]["notify_status"] == "held"
    assert not [m for m in outbox() if m["X-Cull-Kind"] in ("inquiry", "fake_note")]

    # 3. pay: Checkout Session from the API, then the Stripe webhooks unlock the account
    r = client.post("/cull/api/billing/checkout", json={})
    assert r.status_code == 200 and r.json()["url"].startswith("https://checkout.stripe.test/")
    params = gateway.checkouts[-1]
    assert params["line_items"] == [{"price": TEST_PRICE, "quantity": 1}]
    assert params["client_reference_id"] == me["account"]["id"]
    assert params["subscription_data"]["metadata"]["product"] == "cull"
    assert "automatic_tax" not in params
    me = become_member(client)
    assert me["billing"]["entitled"] is True and me["billing"]["plan"] == "founding"
    assert me["billing"]["seats_left"] == 19
    welcome = [m for m in outbox() if m["X-Cull-Kind"] == "welcome"]
    assert len(welcome) == 1 and addr in body_of(welcome[0], "html")
    assert "LAUNCH_DATE" not in body_of(welcome[0], "html")
    # the held inquiry was released: checked and emailed now
    assert len([m for m in outbox() if m["X-Cull-Kind"] == "inquiry"]) == 1

    # 4. the other 29 sample inquiries arrive as The Knot / WeddingWire notification emails
    for p in simulate.sample_emails(addr)[1:]:
        r = post_inbound(client, p)
        assert r.status_code == 200, r.text
    # a provider retry of the same message is a no-op
    assert post_inbound(client, simulate.sample_emails(addr)[5]).json()["duplicate"] is True

    # 5. the dashboard matches the published sample audit exactly. The sample runs 17 Sep to 16 Oct, so it
    #    spans two calendar months; together they are the audit, label for label.
    from cull import scoring
    sep = client.get("/cull/api/inquiries", params={"month": "2026-09"}).json()
    octo = client.get("/cull/api/inquiries", params={"month": "2026-10"}).json()
    allq = sep["inquiries"] + octo["inquiries"]
    assert [q["seq"] for q in allq] == list(range(1, 31))  # arrival order
    raw = (simulate.SAMPLE_CSV).read_text(encoding="utf-8-sig")
    audit = scoring.score_rows(scoring.parse_text(raw, True), "Dana", "photographer", ["OH"])
    assert [(q["name"], q["label"], q["score"], q["signals"]) for q in allq] == \
        [(r["name"], r["label"], r["score"], r["signals"]) for r in audit]
    s = scoring.summary(allq, {"The Knot": 450, "WeddingWire": 129})
    assert (s["total"], s["real"], s["unclear"], s["fake"]) == (30, 13, 4, 13)
    assert scoring.money(s["per_real"]) == "$44.54" and scoring.money(s["per_inquiry"]) == "$19.30"
    for d in (sep, octo):  # each month's figure uses the monthly spend the vendor entered
        assert d["spend"] == {"The Knot": 450.0, "WeddingWire": 129.0}
        assert d["display"]["per_real"] == scoring.money(579 / d["summary"]["paid_real"])
    assert "2026-09" in sep["months"] and "2026-10" in sep["months"]
    real_or_unclear = [q for q in allq if q["label"] in ("Looks real", "Unclear")]
    assert all(q["draft_status"] == "ready" and q["draft"] for q in real_or_unclear)
    assert all(q["draft_status"] == "skipped" and not q["draft"] for q in allq if q["label"] == "Likely fake")
    assert {p["source"] for p in sep["platforms"]} == {"The Knot", "WeddingWire"}

    # 6. the vendor got one email per inquiry: verdict, reasons and draft, or a one-line note for likely fakes
    mails = [m for m in outbox() if m["X-Cull-Kind"] in ("inquiry", "fake_note")]
    assert len(mails) == 30
    assert all(m["To"] == "dana@example.com" for m in mails)  # only ever the vendor
    real_mail = next(m for m in mails if m["Subject"].startswith("Looks real: Megan Alvarez"))
    html = body_of(real_mail, "html")
    assert "Your first reply, ready to edit" in html and "Nothing has been sent to the couple" in html
    assert "Uses your name" in html
    fake_mail = next(m for m in mails if m["Subject"].startswith("Likely fake: Ashley Brown"))
    assert "throwaway email address" in body_of(fake_mail)
    assert "Your first reply" not in body_of(fake_mail, "html")
    for m in mails:
        assert "{{" not in body_of(m, "html")

    # 7. every model call logged with prompt version and tokens, without customer text
    from cull.db import session_factory
    from cull.models import LlmCall
    db = session_factory()()
    calls = db.query(LlmCall).all()
    assert len(calls) == 17 and {c.prompt_version for c in calls} == {"draft_reply@v1"}
    assert all(c.input_tokens > 0 and c.status == "ok" for c in calls)
    db.close()

    # 8. no customer text in the application logs
    logs = "\n".join(r.getMessage() + " " + str(vars(r)) for r in caplog.records)
    for secret in ("Megan", "Alvarez", "megan.alvarez@example.com", "Franklin Park", "Kindly get back to me", "555-0142"):
        assert secret not in logs, secret


def test_sign_in_link_is_single_use_and_signed_cookie(client):
    sign_in(client, "solo@example.com")
    assert client.get("/cull/api/me").status_code == 200
    client.cookies.set("cull_session", "forged.value.here")
    assert client.get("/cull/api/me").status_code == 401
    assert client.post("/cull/api/auth/verify", json={"token": "nope"}).status_code == 400


def test_writes_need_json(client):
    sign_in(client, "csrf@example.com")
    r = client.put("/cull/api/spend", content="spend=1", headers={"content-type": "application/x-www-form-urlencoded"})
    assert r.status_code == 415


def test_unclear_inquiry_gets_a_draft_and_a_check_note(client, gateway):
    sign_in(client, "dana@example.com")
    client.put("/cull/api/settings", json={"vendor_first_name": "Dana", "category": "photographer", "states": "OH", "tone": "warm"})
    become_member(client)
    addr = forwarding_address(client)
    unclear = [p for p in simulate.sample_emails(addr) if "Sarah Miller" in p["Subject"]][0]
    post_inbound(client, unclear)
    q = client.get("/cull/api/inquiries", params={"month": "2026-09"}).json()["inquiries"][0]
    assert q["label"] == "Unclear" and q["draft_status"] == "ready"
    m = [m for m in outbox() if m["X-Cull-Kind"] == "inquiry"][-1]
    assert m["Subject"].startswith("Unclear: Sarah Miller")
    assert "Worth a quick personal check" in body_of(m, "html")
