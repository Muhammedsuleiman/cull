"""Sample inbound emails in Postmark's webhook format, for scripts/simulate_inbound.py and the tests.

Every person, address and phone number is invented (reserved example domains, 555-01xx numbers), the same
rule as demo/sample_inquiries.csv. The notification layouts follow the shape of The Knot's and WeddingWire's
lead emails (details as label and value, the couple's message, then a footer of links); see
cull/parsers/platform.py for what the parser accepts."""
from __future__ import annotations

import csv
import html
import json
import uuid
from datetime import datetime
from email.utils import format_datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from .config import KIT_DIR

FIXTURES = Path(__file__).resolve().parent.parent / "scripts" / "fixtures"
SAMPLE_CSV = KIT_DIR / "demo" / "sample_inquiries.csv"
LABELS = [("wedding_date", "Wedding date"), ("guest_count", "Guest count"), ("budget", "Budget"),
          ("location", "Location"), ("phone", "Phone"), ("email", "Email")]


def rfc_date(received_at: str) -> str:
    d = datetime.strptime(received_at, "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("America/New_York"))
    return format_datetime(d)


def payload(to: str, *, from_email: str, from_name: str, subject: str, date: str, text: str = "", html_body: str = "",
            message_id: str | None = None) -> dict[str, Any]:
    return {
        "FromName": from_name, "From": from_email, "FromFull": {"Email": from_email, "Name": from_name, "MailboxHash": ""},
        "To": to, "ToFull": [{"Email": to, "Name": "", "MailboxHash": ""}], "Cc": "", "CcFull": [], "Bcc": "", "BccFull": [],
        "OriginalRecipient": to, "Subject": subject, "MessageID": message_id or str(uuid.uuid4()), "ReplyTo": "",
        "MailboxHash": "", "Date": date, "TextBody": text, "HtmlBody": html_body, "StrippedTextReply": "", "Tag": "",
        "Headers": [{"Name": "Date", "Value": date}, {"Name": "X-Spam-Status", "Value": "No"}], "Attachments": [],
    }


def knot_email(to: str, row: dict[str, str]) -> dict[str, Any]:
    """The Knot style: an HTML table of label and value cells, no plain-text part."""
    first = (row["name"].split() or ["the couple"])[0]
    cells = "".join(
        f'<tr><td style="color:#666">{label}</td><td><b>{html.escape(row[k])}</b></td></tr>' for k, label in LABELS if row.get(k))
    body = f"""<html><body><table width="600"><tr><td>
<h1>You have a new inquiry!</h1>
<p>{html.escape(row['name'])} is interested in your services.</p>
<table>{cells}</table>
<h2>Message</h2>
<p>{html.escape(row['message'])}</p>
<p><a href="https://example.com/reply">Reply to {html.escape(first)}</a></p>
<p>Respond quickly: couples often book the first vendor who replies.</p>
<p>You're receiving this email because you have a storefront on The Knot.<br>&copy; 2026 The Knot Worldwide Inc.</p>
</td></tr></table></body></html>"""
    return payload(to, from_email="leads@member.theknot.com", from_name="The Knot", subject=f"New message from {row['name']}",
                   date=rfc_date(row["received_at"]), html_body=body)


def weddingwire_email(to: str, row: dict[str, str]) -> dict[str, Any]:
    """WeddingWire style: plain text, 'Label: value' lines, message after a label, then the footer."""
    lines = ["You've received a new request", "", f"Name: {row['name']}"]
    for k, label in (("email", "Email"), ("phone", "Phone"), ("wedding_date", "Event date"), ("guest_count", "Guests"),
                     ("location", "Location"), ("budget", "Budget")):
        if row.get(k):
            lines.append(f"{label}: {row[k]}")
    lines += ["", "Message:", row["message"], "", "Answer now: https://example.com/inbox",
              "Need help? Visit our help center.", "© 2026 WeddingWire, Inc. All rights reserved."]
    return payload(to, from_email="noreply@weddingwire.com", from_name="WeddingWire",
                   subject=f"{row['name']} sent you a request", date=rfc_date(row["received_at"]), text="\n".join(lines))


def sample_rows() -> list[dict[str, str]]:
    with open(SAMPLE_CSV, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def sample_emails(to: str) -> list[dict[str, Any]]:
    """The 30 sample inquiries as the notification emails a vendor's forwarding rule would send on."""
    out = []
    for r in sample_rows():
        p = knot_email(to, r) if r["source"] == "The Knot" else weddingwire_email(to, r)
        p["MessageID"] = f"sample-{r['id']}-{to}"
        out.append(p)
    return out


def fixture(name: str, to: str) -> dict[str, Any]:
    p = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
    p["To"] = p["OriginalRecipient"] = to
    p["ToFull"] = [{"Email": to, "Name": "", "MailboxHash": ""}]
    p["MessageID"] = f"{name}-{uuid.uuid4()}"
    return p


def fixture_names() -> list[str]:
    return sorted(f.stem for f in FIXTURES.glob("*.json"))
