"""Send signed Stripe webhook events to a running Cull API, so payment can be tested offline.

    uv run python scripts/simulate_stripe.py --email dana@example.com            # Payment Link style: by email
    uv run python scripts/simulate_stripe.py --email dana@example.com --cancel   # then end the membership

The events are fixture payloads (tests/fixtures/stripe) signed with CULL_STRIPE_WEBHOOK_SECRET (default
whsec_dev), exactly as Stripe signs them. Nothing is sent to Stripe."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import sys
import time
from pathlib import Path

import httpx

FIX = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "stripe"


def fill(name: str, **v) -> dict:
    raw = (FIX / f"{name}.json").read_text()
    for k, val in v.items():
        raw = raw.replace("{{" + k + "}}", str(val))
    return json.loads(raw)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--api", default=os.environ.get("CULL_API", "http://localhost:8000"))
    ap.add_argument("--secret", default=os.environ.get("CULL_STRIPE_WEBHOOK_SECRET", "whsec_dev"))
    ap.add_argument("--email", required=True, help="the member's email (an account is created or linked by it)")
    ap.add_argument("--cancel", action="store_true", help="send customer.subscription.deleted instead")
    a = ap.parse_args()
    run = hex(int(time.time()))[2:]
    customer, sub, now = "cus_local_" + a.email.split("@")[0], "sub_local_" + a.email.split("@")[0], int(time.time())
    price = os.environ.get("CULL_STRIPE_PRICE_ID", "price_1URLpmItIqiu5PpOYwDGfd6u")
    if a.cancel:
        events = [fill("subscription_event", evt="local_del_" + run, created=now, action="deleted", status="canceled",
                       customer=customer, subscription=sub, price=price, cancel_at_period_end="false",
                       metadata=json.dumps({"product": "cull"}))]
    else:
        events = [
            fill("checkout_session_completed", evt="local_cs_" + run, created=now, client_reference_id="null",
                 customer=customer, email=a.email, subscription=sub, payment_link=json.dumps("plink_local"),
                 metadata=json.dumps({"product": "cull"})),
            fill("subscription_event", evt="local_sub_" + run, created=now + 1, action="created", status="active",
                 customer=customer, subscription=sub, price=price, cancel_at_period_end="false",
                 metadata=json.dumps({"product": "cull"})),
        ]
    for ev in events:
        body = json.dumps(ev)
        t = int(time.time())
        sig = hmac.new(a.secret.encode(), f"{t}.{body}".encode(), hashlib.sha256).hexdigest()
        r = httpx.post(a.api.rstrip("/") + "/cull/stripe/webhook", content=body,
                       headers={"content-type": "application/json", "stripe-signature": f"t={t},v1={sig}"})
        print(r.status_code, ev["type"], r.text)
        if r.status_code >= 400:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
