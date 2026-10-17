from __future__ import annotations

import email
import hashlib
import hmac
import json
import os
import re
import time
from pathlib import Path

import pytest

TEST_PRICE = "price_1URLpmItIqiu5PpOYwDGfd6u"
WEBHOOK_SECRET = "whsec_test_secret"
INBOUND_TOKEN = "test-inbound-token"
FORWARD_DOMAIN = "in.usecull.com"
PG_URL = os.environ.get("CULL_TEST_POSTGRES_URL", "")


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    for k in list(os.environ):
        if k.startswith(("CULL_", "STRIPE_")) or k in ("DATABASE_URL", "ANTHROPIC_API_KEY", "POSTMARK_SERVER_TOKEN", "SESSION_SECRET"):
            monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("CULL_ENV", "test")
    # SQLite by default; set CULL_TEST_POSTGRES_URL to run the whole suite against Postgres (schema "cull")
    monkeypatch.setenv("DATABASE_URL", PG_URL or f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("SESSION_SECRET", "test-secret")
    monkeypatch.setenv("CULL_APP_URL", "http://app.test")
    monkeypatch.setenv("CULL_OUTBOX_DIR", str(tmp_path / "outbox"))
    monkeypatch.setenv("CULL_INBOUND_TOKEN", INBOUND_TOKEN)
    monkeypatch.setenv("CULL_INBOUND_DOMAIN", FORWARD_DOMAIN)
    monkeypatch.setenv("CULL_STRIPE_WEBHOOK_SECRET", WEBHOOK_SECRET)
    monkeypatch.setenv("CULL_STRIPE_PRICE_ID", TEST_PRICE)
    monkeypatch.setenv("CULL_ADMIN_EMAILS", "admin@example.com")
    monkeypatch.setenv("CULL_RUN_WORKER", "0")
    monkeypatch.setenv("CULL_AI_PROVIDER", "stub")
    monkeypatch.setenv("CULL_EMAIL_PROVIDER", "file")
    monkeypatch.setenv("CULL_BUSINESS_ADDRESS", "Cull, PO Box 0000, Columbus, OH 43215")
    from cull import db, emails
    from cull.ai import _stub
    from cull.config import reset_settings
    from cull.db import Base
    from cull.ratelimit import limiter
    reset_settings(None)
    db.reset_engine()
    emails._template.cache_clear()
    if PG_URL:
        from sqlalchemy import text
        with db.engine().begin() as conn:
            conn.execute(text("DROP SCHEMA IF EXISTS cull CASCADE"))
            conn.execute(text("CREATE SCHEMA cull"))
    Base.metadata.create_all(db.engine())
    limiter.reset()
    _stub.fail = False
    yield
    _stub.fail = False
    db.reset_engine()
    reset_settings(None)


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from cull.app import app
    with TestClient(app, base_url="http://app.test") as c:
        yield c


@pytest.fixture
def db():
    from cull.db import session_factory
    s = session_factory()()
    yield s
    s.close()


class FakeGateway:
    def __init__(self):
        self.checkouts: list[dict] = []
        self.portals: list[str] = []
        self.subs: dict[str, dict] = {}

    def checkout(self, params):
        self.checkouts.append(params)
        return "https://checkout.stripe.test/c/" + str(len(self.checkouts))

    def portal(self, customer_id, return_url):
        self.portals.append(customer_id)
        return "https://billing.stripe.test/p/" + customer_id

    def subscription(self, sub_id):
        return self.subs.get(sub_id)


@pytest.fixture
def gateway(monkeypatch):
    from cull import billing
    g = FakeGateway()
    monkeypatch.setattr(billing, "gateway", g)
    return g


# ----------------------------------------------------------------------------- helpers

def outbox() -> list[email.message.Message]:
    from cull.config import get_settings
    d = get_settings().outbox_dir
    if not d.exists():
        return []
    return [email.message_from_bytes(p.read_bytes()) for p in sorted(d.glob("*.eml"))]


def body_of(m: email.message.Message, kind: str = "plain") -> str:
    for part in m.walk():
        if part.get_content_type() == f"text/{kind}":
            return part.get_payload(decode=True).decode()
    return ""


def sign_in(client, address: str, next_path: str = "/dashboard") -> None:
    r = client.post("/cull/api/auth/magic-link", json={"email": address, "next": next_path})
    assert r.status_code == 200, r.text
    mail = [m for m in outbox() if m["To"] == address and m["X-Cull-Kind"] == "magic_link"][-1]
    token = re.search(r"token=([A-Za-z0-9_\-]+)", body_of(mail)).group(1)
    r = client.post("/cull/api/auth/verify", json={"token": token})
    assert r.status_code == 200, r.text


def stripe_fixture(name: str, **subs) -> dict:
    raw = (Path(__file__).parent / "fixtures" / "stripe" / f"{name}.json").read_text()
    for k, v in subs.items():
        raw = raw.replace("{{" + k + "}}", str(v))
    return json.loads(raw)


def post_stripe(client, event: dict, secret: str = WEBHOOK_SECRET):
    payload = json.dumps(event)
    t = int(time.time())
    sig = hmac.new(secret.encode(), f"{t}.{payload}".encode(), hashlib.sha256).hexdigest()
    return client.post("/cull/stripe/webhook", content=payload,
                       headers={"stripe-signature": f"t={t},v1={sig}", "content-type": "application/json"})


def post_inbound(client, payload: dict, token: str = INBOUND_TOKEN):
    return client.post("/cull/inbound/postmark", params={"token": token}, json=payload)


def my_account(client) -> dict:
    return client.get("/cull/api/me").json()


_evt = [0]


def _n() -> str:
    _evt[0] += 1
    return f"test{_evt[0]:04d}"


def checkout_event(*, account_id: str | None, customer: str = "cus_test_1", email: str = "dana@example.com",
                   subscription: str = "sub_test_1", metadata: dict | None = None, payment_link: str | None = None,
                   created: int | None = None) -> dict:
    return stripe_fixture(
        "checkout_session_completed", evt=_n(), created=created or int(time.time()),
        client_reference_id=json.dumps(account_id), customer=customer, email=email, subscription=subscription,
        payment_link=json.dumps(payment_link),
        metadata=json.dumps(metadata if metadata is not None else ({"account_id": account_id, "product": "cull", "plan": "founding"} if account_id else {})))


def subscription_event(action: str, *, status: str = "active", customer: str = "cus_test_1", subscription: str = "sub_test_1",
                       price: str = TEST_PRICE, metadata: dict | None = None, cancel_at_period_end: bool = False,
                       created: int | None = None) -> dict:
    return stripe_fixture(
        "subscription_event", evt=_n(), created=created or int(time.time()), action=action, status=status, customer=customer,
        subscription=subscription, price=price, cancel_at_period_end=json.dumps(cancel_at_period_end),
        metadata=json.dumps(metadata if metadata is not None else {"product": "cull"}))


def payment_failed_event(customer: str = "cus_test_1") -> dict:
    return stripe_fixture("invoice_payment_failed", evt=_n(), created=int(time.time()), customer=customer)


def forwarding_address(client) -> str:
    return my_account(client)["account"]["forwarding_address"]


def become_member(client, customer: str = "cus_test_1", subscription: str = "sub_test_1") -> dict:
    me = my_account(client)
    acc = me["account"]["id"]
    r = post_stripe(client, checkout_event(account_id=acc, customer=customer, subscription=subscription, email=me["user"]["email"]))
    assert r.status_code == 200, r.text
    r = post_stripe(client, subscription_event("created", customer=customer, subscription=subscription,
                                               metadata={"account_id": acc, "product": "cull", "plan": "founding"}))
    assert r.status_code == 200, r.text
    return my_account(client)
