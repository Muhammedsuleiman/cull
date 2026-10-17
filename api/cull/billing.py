"""Stripe: Checkout Sessions created by the API (so the subscription is tied to the account), a billing-portal
link for cancelling, and webhooks that set the account's entitlement.

The founding offer (site and BRIEF.md): $39 a month, every platform, price locked while the subscription
lasts, month to month, 30-day refund on request, capped at FOUNDING_CAP (20) paying members. The cap is
enforced when a Checkout Session is created. The public Payment Link can't be capped by this code, so
deactivate it in Stripe once twenty members have joined (DEPLOY.md).

The Stripe account also sells other products, and every event on it reaches this endpoint, so each event
is checked as Cull's (metadata product=cull, the Cull price, or an account we already linked) before it
changes anything."""
from __future__ import annotations

import json
from typing import Any

import stripe
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import emails, pipeline
from .auth import get_or_create_user, normalize_email, valid_email
from .config import get_settings
from .models import Account, StripeEvent, User, now

ENTITLED = ("active", "past_due")
STATUS_MAP = {"active": "active", "trialing": "active", "past_due": "past_due", "unpaid": "canceled",
              "canceled": "canceled", "incomplete_expired": "canceled", "paused": "canceled"}


class StripeGateway:
    """The two outgoing Stripe calls, plus a subscription lookup. Tests replace this with a fake."""

    def _client(self) -> stripe.StripeClient:
        key = get_settings().stripe_secret_key
        if not key:
            raise HTTPException(503, "billing_not_configured")
        return stripe.StripeClient(key)

    def checkout(self, params: dict[str, Any]) -> str:
        return self._client().v1.checkout.sessions.create(params=params).url  # type: ignore[arg-type,return-value]

    def portal(self, customer_id: str, return_url: str) -> str:
        return self._client().v1.billing_portal.sessions.create(
            params={"customer": customer_id, "return_url": return_url}).url

    def subscription(self, sub_id: str) -> dict[str, Any] | None:
        try:
            return self._client().v1.subscriptions.retrieve(sub_id).to_dict()
        except (stripe.StripeError, HTTPException):
            return None


gateway = StripeGateway()


def founding_taken(db: Session) -> int:
    return db.scalar(select(func.count(Account.id)).where(Account.plan == "founding", Account.status.in_(ENTITLED))) or 0


def seats_left(db: Session) -> int:
    return max(0, get_settings().founding_cap - founding_taken(db))


def create_checkout(db: Session, a: Account, user: User) -> str:
    s = get_settings()
    if a.entitled:
        raise HTTPException(409, "already_member")
    if not s.stripe_price_id:
        raise HTTPException(503, "billing_not_configured")
    if seats_left(db) <= 0:
        raise HTTPException(409, "founding_full")
    meta = {"account_id": a.id, "product": s.stripe_product_tag, "plan": "founding"}
    params: dict[str, Any] = {
        "mode": "subscription",
        "line_items": [{"price": s.stripe_price_id, "quantity": 1}],
        "client_reference_id": a.id,
        "metadata": meta,
        "subscription_data": {"metadata": meta},
        "success_url": f"{s.app_url}/dashboard?welcome=1",
        "cancel_url": f"{s.app_url}/dashboard?checkout=cancelled",
    }
    if a.stripe_customer_id:
        params["customer"] = a.stripe_customer_id
    else:
        params["customer_email"] = user.email
    url = gateway.checkout(params)
    pipeline.event(db, "billing.checkout_started", a.id)
    db.commit()
    return url


def portal_url(a: Account) -> str:
    if not a.stripe_customer_id:
        raise HTTPException(409, "no_billing_account")
    return gateway.portal(a.stripe_customer_id, f"{get_settings().app_url}/settings")


# --------------------------------------------------------------------------- webhooks

def verify(payload: bytes, sig: str | None) -> dict[str, Any]:
    secret = get_settings().stripe_webhook_secret
    if not secret:
        raise HTTPException(503, "webhook_not_configured")
    try:
        stripe.Webhook.construct_event(payload, sig, secret)
    except (ValueError, stripe.SignatureVerificationError):
        raise HTTPException(400, "bad_signature") from None
    return json.loads(payload)


def _meta(obj: dict[str, Any]) -> dict[str, Any]:
    return obj.get("metadata") or {}


def _price_ids(sub: dict[str, Any]) -> list[str]:
    items = ((sub.get("items") or {}).get("data")) or []
    return [((i.get("price") or {}).get("id") or "") for i in items]


def _account_for(db: Session, obj: dict[str, Any], sub_id: str | None, customer: str | None) -> Account | None:
    acc_id = _meta(obj).get("account_id") or obj.get("client_reference_id")
    if acc_id:
        a = db.get(Account, acc_id)
        if a:
            return a
    if sub_id:
        a = db.scalar(select(Account).where(Account.stripe_subscription_id == sub_id))
        if a:
            return a
    if customer:
        return db.scalar(select(Account).where(Account.stripe_customer_id == customer))
    return None


def _is_ours_sub(sub: dict[str, Any]) -> bool:
    s = get_settings()
    return _meta(sub).get("product") == s.stripe_product_tag or (bool(s.stripe_price_id) and s.stripe_price_id in _price_ids(sub))


def handle(db: Session, ev: dict[str, Any]) -> str:
    """Apply one verified event. Returns what happened (for the response body and tests)."""
    if db.get(StripeEvent, ev["id"]):
        return "duplicate"
    t, obj = ev["type"], ev["data"]["object"]
    rec = StripeEvent(id=ev["id"], type=t, stripe_created=int(ev.get("created") or 0),
                      customer_id=obj.get("customer") if isinstance(obj.get("customer"), str) else None)
    db.add(rec)
    if t == "checkout.session.completed":
        rec.status = _checkout_completed(db, obj)
    elif t in ("customer.subscription.created", "customer.subscription.updated", "customer.subscription.deleted"):
        rec.status = _subscription(db, ev, obj, rec)
    elif t == "invoice.payment_failed":
        rec.status = _payment_failed(db, obj)
    else:
        rec.status = "ignored"
    db.commit()
    return rec.status


def _checkout_completed(db: Session, sess: dict[str, Any]) -> str:
    s = get_settings()
    if sess.get("mode") != "subscription":
        return "ignored"
    sub_id, customer = sess.get("subscription"), sess.get("customer")
    a = _account_for(db, sess, sub_id, customer)
    ours = a is not None or _meta(sess).get("product") == s.stripe_product_tag
    sub_obj = None
    if not ours and sub_id:
        waiting = db.scalars(select(StripeEvent).where(StripeEvent.status == "waiting", StripeEvent.customer_id == customer))
        ours = any(_is_ours_sub(w.payload or {}) for w in waiting)
        if not ours:
            sub_obj = gateway.subscription(sub_id)
            ours = bool(sub_obj and _is_ours_sub(sub_obj))
    if not ours:
        return "ignored"
    if a is None:
        # Payment Link checkout: no account yet. Create one, or link the existing one, by the buyer's email.
        email = normalize_email((sess.get("customer_details") or {}).get("email") or sess.get("customer_email") or "")
        if not valid_email(email):
            pipeline.event(db, "billing.checkout_no_email", None, level="error", session=sess.get("id"))
            return "failed"
        _, a = get_or_create_user(db, email)
        pipeline.event(db, "billing.linked_by_email", a.id, via="payment_link" if sess.get("payment_link") else "checkout")
    a.stripe_customer_id = customer or a.stripe_customer_id
    a.stripe_subscription_id = sub_id or a.stripe_subscription_id
    a.plan = "founding"
    if s.stripe_price_id:
        a.stripe_price_id = a.stripe_price_id or s.stripe_price_id
    db.commit()
    if sess.get("payment_status") in ("paid", "no_payment_required"):
        _set_status(db, a, "active")
    pipeline.event(db, "billing.checkout_completed", a.id, payment_status=sess.get("payment_status"))
    db.commit()
    # subscription events that arrived before this one could be matched to the account
    if customer:
        waiting = list(db.scalars(select(StripeEvent).where(StripeEvent.status == "waiting", StripeEvent.customer_id == customer)
                                  .order_by(StripeEvent.stripe_created)))
        for w in waiting:
            _apply_subscription(db, a, w.payload or {}, w.type.endswith("deleted"), w.stripe_created)
            w.status = "done"
        db.commit()
    if sub_obj:
        _apply_subscription(db, a, sub_obj, False, 0)
    return "done"


def _subscription(db: Session, ev: dict[str, Any], sub: dict[str, Any], rec: StripeEvent) -> str:
    a = _account_for(db, sub, sub.get("id"), sub.get("customer"))
    if a is None:
        if not _is_ours_sub(sub):
            return "ignored"
        rec.payload = sub  # wait for checkout.session.completed to link the customer
        return "waiting"
    _apply_subscription(db, a, sub, ev["type"].endswith("deleted"), int(ev.get("created") or 0))
    return "done"


def _apply_subscription(db: Session, a: Account, sub: dict[str, Any], deleted: bool, created: int) -> None:
    if created and created < a.stripe_event_at:
        pipeline.event(db, "billing.stale_event_skipped", a.id)
        return
    a.stripe_event_at = max(a.stripe_event_at, created)
    a.stripe_subscription_id = sub.get("id") or a.stripe_subscription_id
    if isinstance(sub.get("customer"), str):
        a.stripe_customer_id = sub["customer"]
    prices = _price_ids(sub)
    if prices and prices[0]:
        a.stripe_price_id = prices[0]
    a.plan = "founding"
    items = ((sub.get("items") or {}).get("data")) or [{}]
    end = sub.get("current_period_end") or items[0].get("current_period_end")
    if end:
        from datetime import UTC, datetime
        a.current_period_end = datetime.fromtimestamp(int(end), UTC).replace(tzinfo=None)
    a.cancel_at_period_end = bool(sub.get("cancel_at_period_end"))
    status = "canceled" if deleted else STATUS_MAP.get(sub.get("status") or "", a.status)
    db.commit()
    _set_status(db, a, status)


def _set_status(db: Session, a: Account, status: str) -> None:
    s = get_settings()
    was = a.status
    if was == status:
        return
    a.status = status
    if status in ENTITLED:
        if was not in ENTITLED and (a.paid_since is None or a.canceled_at is not None):
            a.paid_since = now()  # a returning member starts a new 30-day refund window
        a.canceled_at, a.purge_after = None, None
    elif status == "canceled":
        a.canceled_at = now()
        from datetime import timedelta
        a.purge_after = now() + timedelta(days=s.purge_after_cancel_days)
    pipeline.event(db, "billing.status_changed", a.id, was=was, now=status)
    db.commit()
    if status in ENTITLED and was not in ENTITLED:
        if founding_taken(db) > s.founding_cap:
            pipeline.event(db, "billing.founding_over_cap", a.id, level="warn", taken=founding_taken(db))
            db.commit()
        if a.welcome_sent_at is None:
            if emails.send(db, a.id, emails.welcome(db, a)):
                a.welcome_sent_at = now()
                db.commit()
        pipeline.release_held(db, a)


def _payment_failed(db: Session, inv: dict[str, Any]) -> str:
    customer = inv.get("customer")
    a = db.scalar(select(Account).where(Account.stripe_customer_id == customer)) if customer else None
    if a is None:
        return "ignored"
    pipeline.event(db, "billing.payment_failed", a.id, level="warn", attempt=inv.get("attempt_count"))
    if a.status == "active":
        _set_status(db, a, "past_due")
    db.commit()
    s = get_settings()
    emails.send(db, a.id, emails.notice(
        db, a, "payment_failed", strip="Cull · payment", heading="Your Cull payment didn't go through",
        body="Stripe couldn't take this month's $39. Your inquiries are still being checked while Stripe tries again "
             "over the next few days. To update your card, open Billing in your settings.",
        button_link=f"{s.app_url}/settings", button_label="Update your card"))
    return "done"
