from __future__ import annotations

from conftest import (TEST_PRICE, become_member, checkout_event, my_account, outbox, payment_failed_event, post_stripe,
                      sign_in, subscription_event)

from cull.models import Account, StripeEvent, User


def test_bad_signature_rejected(client):
    ev = subscription_event("created")
    assert post_stripe(client, ev, secret="whsec_wrong").status_code == 400


def test_checkout_then_subscription_events(client, gateway, db):
    sign_in(client, "dana@example.com")
    me = become_member(client)
    assert me["billing"]["status"] == "active"
    a = db.get(Account, me["account"]["id"])
    assert a.stripe_customer_id == "cus_test_1" and a.stripe_price_id == TEST_PRICE and a.current_period_end is not None

    # cancel at period end: still a member until Stripe deletes the subscription
    post_stripe(client, subscription_event("updated", cancel_at_period_end=True))
    assert my_account(client)["billing"]["cancel_at_period_end"] is True
    assert my_account(client)["billing"]["entitled"] is True

    r = post_stripe(client, subscription_event("deleted", status="canceled"))
    assert r.json()["result"] == "done"
    db.expire_all()
    a = db.get(Account, a.id)
    assert a.status == "canceled" and a.purge_after is not None
    assert (a.purge_after - a.canceled_at).days == 6  # deleted within 7 days (retention job runs hourly)
    assert my_account(client)["billing"]["seats_left"] == 20


def test_duplicate_event_is_ignored(client, gateway):
    sign_in(client, "dana@example.com")
    ev = checkout_event(account_id=my_account(client)["account"]["id"])
    assert post_stripe(client, ev).json()["result"] == "done"
    assert post_stripe(client, ev).json()["result"] == "duplicate"
    assert len([m for m in outbox() if m["X-Cull-Kind"] == "welcome"]) == 1


def test_payment_link_checkout_creates_account_by_email(client, gateway, db):
    """Coordinator: a checkout.session.completed with metadata product=cull and no account yet creates or links
    an account by email (the public Payment Link)."""
    ev = checkout_event(account_id=None, email="New.Vendor@Example.com", customer="cus_pl_1", subscription="sub_pl_1",
                        metadata={"product": "cull"}, payment_link="plink_test_1")
    assert post_stripe(client, ev).json()["result"] == "done"
    u = db.query(User).filter_by(email="new.vendor@example.com").one()
    a = u.memberships[0].account
    assert a.status == "active" and a.stripe_customer_id == "cus_pl_1" and a.plan == "founding"
    welcome = [m for m in outbox() if m["X-Cull-Kind"] == "welcome"]
    assert welcome and welcome[0]["To"] == "new.vendor@example.com"
    # later subscription events land on the same account
    post_stripe(client, subscription_event("updated", customer="cus_pl_1", subscription="sub_pl_1", status="past_due"))
    db.expire_all()
    assert db.get(Account, a.id).status == "past_due"
    # signing in with that email reaches the paid account
    sign_in(client, "new.vendor@example.com")
    assert my_account(client)["account"]["id"] == a.id


def test_payment_link_links_existing_account(client, gateway, db):
    sign_in(client, "dana@example.com")
    acc = my_account(client)["account"]["id"]
    post_stripe(client, checkout_event(account_id=None, email="dana@example.com", metadata={"product": "cull"}))
    assert my_account(client)["account"]["id"] == acc and my_account(client)["billing"]["entitled"]


def test_subscription_event_before_checkout_waits_then_applies(client, gateway, db):
    early = subscription_event("created", customer="cus_early", subscription="sub_early", metadata={"product": "cull"})
    assert post_stripe(client, early).json()["result"] == "waiting"
    late_cancel_flag = subscription_event("updated", customer="cus_early", subscription="sub_early", cancel_at_period_end=True)
    assert post_stripe(client, late_cancel_flag).json()["result"] == "waiting"
    post_stripe(client, checkout_event(account_id=None, email="early@example.com", customer="cus_early",
                                       subscription="sub_early", metadata={}, payment_link="plink_x"))
    a = db.query(Account).filter_by(stripe_customer_id="cus_early").one()
    assert a.status == "active" and a.cancel_at_period_end is True
    assert {e.status for e in db.query(StripeEvent).filter_by(customer_id="cus_early")} == {"done"}


def test_payment_link_without_metadata_is_checked_with_stripe(client, gateway, db):
    gateway.subs["sub_lookup"] = {"id": "sub_lookup", "customer": "cus_lookup", "status": "active", "metadata": {},
                                  "items": {"data": [{"price": {"id": TEST_PRICE}, "current_period_end": 1794878400}]}}
    ev = checkout_event(account_id=None, email="lookup@example.com", customer="cus_lookup", subscription="sub_lookup", metadata={})
    assert post_stripe(client, ev).json()["result"] == "done"
    assert db.query(Account).filter_by(stripe_customer_id="cus_lookup").one().status == "active"


def test_other_products_on_the_same_stripe_account_are_ignored(client, gateway, db):
    stip = subscription_event("created", customer="cus_stip", subscription="sub_stip", price="price_1URLprItIqiu5PpOewXljkED",
                              metadata={"product": "stip"})
    assert post_stripe(client, stip).json()["result"] == "ignored"
    ev = checkout_event(account_id=None, email="appraiser@example.com", customer="cus_stip", subscription="sub_stip",
                        metadata={"product": "stip"})
    assert post_stripe(client, ev).json()["result"] == "ignored"
    assert db.query(User).filter_by(email="appraiser@example.com").count() == 0


def test_payment_failed_marks_past_due_and_tells_the_vendor(client, gateway, db):
    sign_in(client, "dana@example.com")
    become_member(client)
    assert post_stripe(client, payment_failed_event()).json()["result"] == "done"
    assert my_account(client)["billing"]["status"] == "past_due"
    assert my_account(client)["billing"]["entitled"] is True  # still checked while Stripe retries
    assert [m for m in outbox() if m["X-Cull-Kind"] == "payment_failed"]


def test_stale_event_does_not_reactivate(client, gateway, db):
    sign_in(client, "dana@example.com")
    become_member(client)
    import time
    t = int(time.time())
    post_stripe(client, subscription_event("deleted", status="canceled", created=t + 100))
    post_stripe(client, subscription_event("updated", status="active", created=t + 50))
    assert my_account(client)["billing"]["status"] == "canceled"


def test_founding_cap(client, gateway, db, monkeypatch):
    monkeypatch.setenv("CULL_FOUNDING_CAP", "1")
    from cull.config import reset_settings
    reset_settings(None)
    sign_in(client, "first@example.com")
    become_member(client, customer="cus_a", subscription="sub_a")
    client.cookies.clear()
    sign_in(client, "second@example.com")
    assert my_account(client)["billing"]["seats_left"] == 0
    r = client.post("/cull/api/billing/checkout", json={})
    assert r.status_code == 409 and r.json()["detail"] == "founding_full"


def test_portal_link(client, gateway):
    sign_in(client, "dana@example.com")
    assert client.post("/cull/api/billing/portal", json={}).status_code == 409
    become_member(client)
    r = client.post("/cull/api/billing/portal", json={})
    assert r.json()["url"].endswith("cus_test_1")


def test_already_member_cannot_check_out_again(client, gateway):
    sign_in(client, "dana@example.com")
    become_member(client)
    assert client.post("/cull/api/billing/checkout", json={}).status_code == 409
