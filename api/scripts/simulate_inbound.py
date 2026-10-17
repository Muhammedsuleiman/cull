"""Post sample emails to a running Cull API, as Postmark would, so the whole flow runs offline.

    uv run python scripts/simulate_inbound.py --to dana-7k2q@in.usecull.com --sample      # the 30 sample inquiries
    uv run python scripts/simulate_inbound.py --to dana-7k2q@in.usecull.com --fixture knot_html_table
    uv run python scripts/simulate_inbound.py --list

The forwarding address is on the member's dashboard (or in the admin view). With EMAIL_PROVIDER=file the
verdict emails land as .eml files in api/outbox/, and AI_PROVIDER=stub (the default without a key) writes the
drafts, so nothing leaves the machine."""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cull import simulate  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--api", default=os.environ.get("CULL_API", "http://localhost:8000"))
    ap.add_argument("--token", default=os.environ.get("CULL_INBOUND_TOKEN", "dev-inbound-token"))
    ap.add_argument("--to", help="the member's forwarding address")
    ap.add_argument("--sample", action="store_true", help="send the 30 sample inquiries")
    ap.add_argument("--limit", type=int, default=0, help="only the first N sample inquiries")
    ap.add_argument("--fixture", action="append", default=[], help="send scripts/fixtures/NAME.json (repeatable)")
    ap.add_argument("--list", action="store_true", help="list the fixtures")
    ap.add_argument("--delay", type=float, default=0.0, help="seconds between emails")
    a = ap.parse_args()
    if a.list:
        print("\n".join(simulate.fixture_names()))
        return 0
    if not a.to or not (a.sample or a.fixture):
        ap.error("--to and one of --sample / --fixture are required")
    emails = []
    if a.sample:
        emails += simulate.sample_emails(a.to)[: a.limit or None]
    emails += [simulate.fixture(n, a.to) for n in a.fixture]
    url = a.api.rstrip("/") + "/cull/inbound/postmark"
    with httpx.Client(timeout=60) as c:
        for p in emails:
            r = c.post(url, params={"token": a.token}, json=p)
            print(r.status_code, p["Subject"][:70], r.text[:120])
            if r.status_code >= 400:
                return 1
            time.sleep(a.delay)
    print(f"\nPosted {len(emails)} email(s). Verdict emails: api/outbox/ (EMAIL_PROVIDER=file).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
