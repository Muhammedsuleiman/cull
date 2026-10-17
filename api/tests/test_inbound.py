from __future__ import annotations

import base64

from conftest import become_member, forwarding_address, my_account, outbox, post_inbound, sign_in

from cull import simulate
from cull.models import Account, InboundMessage, Inquiry


def test_token_required(client):
    p = simulate.fixture("knot_html_table", "x@in.usecull.com")
    assert client.post("/cull/inbound/postmark", json=p).status_code == 401
    assert post_inbound(client, p, token="wrong").status_code == 401


def test_basic_auth(client, monkeypatch):
    monkeypatch.setenv("CULL_INBOUND_BASIC_USER", "postmark")
    monkeypatch.setenv("CULL_INBOUND_BASIC_PASS", "s3cret")
    monkeypatch.delenv("CULL_INBOUND_TOKEN")
    from cull.config import reset_settings
    reset_settings(None)
    p = simulate.fixture("knot_html_table", "x@in.usecull.com")
    good = "Basic " + base64.b64encode(b"postmark:s3cret").decode()
    bad = "Basic " + base64.b64encode(b"postmark:nope").decode()
    assert client.post("/cull/inbound/postmark", json=p, headers={"authorization": bad}).status_code == 401
    assert client.post("/cull/inbound/postmark", json=p, headers={"authorization": good}).status_code == 200


def test_size_limit(client, monkeypatch):
    monkeypatch.setenv("CULL_INBOUND_MAX_BYTES", "2000")
    from cull.config import reset_settings
    reset_settings(None)
    p = simulate.fixture("knot_html_table", "x@in.usecull.com")
    p["TextBody"] = "x" * 5000
    assert post_inbound(client, p).status_code == 413


def test_rate_limit(client, monkeypatch):
    monkeypatch.setenv("CULL_INBOUND_RATE_PER_MINUTE", "3")
    from cull.config import reset_settings
    reset_settings(None)
    codes = [post_inbound(client, simulate.fixture("empty_email", "x@in.usecull.com")).status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]


def test_bad_payload(client):
    assert client.post("/cull/inbound/postmark", params={"token": "test-inbound-token"}, content=b"not json",
                       headers={"content-type": "application/json"}).status_code == 400


def test_unrouted_mail_is_kept_briefly_and_flagged(client, db):
    post_inbound(client, simulate.fixture("knot_html_table", "nobody-zzzz@in.usecull.com"))
    m = db.query(InboundMessage).one()
    assert m.account_id is None and m.kind == "unrouted"


def test_raw_message_and_parsed_parts_are_stored(client, gateway, db):
    sign_in(client, "dana@example.com")
    become_member(client)
    p = simulate.fixture("knot_html_table", forwarding_address(client))
    p["Attachments"] = [{"Name": "a.png", "Content": "QUJD", "ContentType": "image/png", "ContentLength": 3}]
    post_inbound(client, p)
    m = db.query(InboundMessage).one()
    assert m.raw["Subject"] == p["Subject"] and m.raw["Attachments"] == [{"Name": "a.png", "ContentType": "image/png", "ContentLength": 3}]
    assert m.parser == "knot" and m.platform == "The Knot" and m.kind == "inquiry"
    q = db.query(Inquiry).one()
    assert (q.name, q.source, q.guest_count, q.location) == ("Olivia Bennett", "The Knot", "120", "Brookside Barn, Granville, OH")


def test_gmail_confirmation_code_is_relayed(client, gateway, db):
    sign_in(client, "dana@example.com")
    post_inbound(client, simulate.fixture("gmail_confirmation", forwarding_address(client)))
    me = my_account(client)
    assert me["forwarding"]["gmail_code"] == "123456789"
    assert me["forwarding"]["gmail_link"].startswith("https://mail-settings.google.com/")
    mail = [m for m in outbox() if m["X-Cull-Kind"] == "gmail_code"]
    assert mail and "123456789" in mail[0].get_payload()[0].get_payload(decode=True).decode()
    assert db.query(Inquiry).count() == 0


def test_every_fixture_processes(client, gateway, db):
    sign_in(client, "dana@example.com")
    become_member(client)
    addr = forwarding_address(client)
    for name in simulate.fixture_names():
        assert post_inbound(client, simulate.fixture(name, addr)).status_code == 200
    assert all(m.status == "done" for m in db.query(InboundMessage))
    assert db.query(InboundMessage).filter_by(kind="gmail_confirmation").count() == 1
    assert db.query(InboundMessage).filter_by(kind="unreadable").count() == 1  # the empty email
    assert db.query(Inquiry).count() == 11  # one per inquiry email, 4 in the hand-forwarded batch
    labels = {q.name: q.label for q in db.query(Inquiry)}
    assert labels["Grace Lee"] == "Likely fake"
    assert labels["Olivia Bennett"] == "Looks real" and labels["Ella Martin"] == "Looks real"


def test_our_own_emails_never_loop(client, gateway, db):
    sign_in(client, "dana@example.com")
    become_member(client)
    p = simulate.fixture("direct_couple_email", forwarding_address(client))
    p["From"] = p["FromFull"]["Email"] = "hello@usecull.com"
    post_inbound(client, p)
    assert db.query(InboundMessage).one().kind == "ignored"
    assert db.query(Inquiry).count() == 0


def test_account_rate_limit(client, gateway, db, monkeypatch):
    monkeypatch.setenv("CULL_INBOUND_RATE_PER_ACCOUNT_HOUR", "2")
    from cull.config import reset_settings
    reset_settings(None)
    sign_in(client, "dana@example.com")
    addr = forwarding_address(client)
    codes = [post_inbound(client, simulate.fixture("direct_couple_email", addr)).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_dedupe_across_accounts_by_fingerprint(client, gateway, db):
    sign_in(client, "a@example.com")
    become_member(client, customer="cus_a", subscription="sub_a")
    addr_a = forwarding_address(client)
    client.cookies.clear()
    sign_in(client, "b@example.com")
    become_member(client, customer="cus_b", subscription="sub_b")
    addr_b = forwarding_address(client)
    p = simulate.fixture("knot_text_inline", addr_a)
    post_inbound(client, p)
    first = db.query(Inquiry).one()
    assert first.label == "Looks real"
    p2 = simulate.fixture("knot_text_inline", addr_b)
    p2["TextBody"] = p2["TextBody"].replace("Marcus Hill & Jordan Ruiz", "Pat Doe").replace("marcus.hill", "pat.doe")
    post_inbound(client, p2)
    db.expire_all()
    qs = db.query(Inquiry).order_by(Inquiry.created_at).all()
    assert all(q.cross_dup for q in qs)
    for q in qs:
        dup = [s for s in q.signals if s["signal"] == "duplicate_text"]
        assert dup and dup[0]["detail"] == "matches an inquiry another vendor received"
    # fingerprints hold no text
    from cull.models import Fingerprint
    for fp in db.query(Fingerprint):
        assert all(len(h) == 16 and all(c in "0123456789abcdef" for c in h) for h in fp.hashes)
    assert db.query(Account).count() == 2


def test_same_couple_writing_to_several_vendors_is_not_a_duplicate(client, gateway, db):
    """Real couples paste one message to many vendors. That only counts against an inquiry when the same words
    come from a different sender."""
    addrs = []
    for i in range(2):
        client.cookies.clear()
        sign_in(client, f"v{i}@example.com")
        become_member(client, customer=f"cus_{i}", subscription=f"sub_{i}")
        addrs.append(forwarding_address(client))
    for addr in addrs:
        post_inbound(client, simulate.fixture("knot_text_inline", addr))
    qs = db.query(Inquiry).all()
    assert len(qs) == 2 and not any(q.cross_dup for q in qs)
    assert all(q.label == "Looks real" for q in qs)
