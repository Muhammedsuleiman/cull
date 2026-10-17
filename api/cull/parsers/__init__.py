"""From one inbound email to the inquiries in it.

Order: The Knot / WeddingWire notification parser (detected from the sender, or from the sender of a single
forwarded message), then the generic parser, which is score.py's own parser for pasted text: it handles
keyed fields, Gmail and Outlook forwarding markers, email headers and plain messages."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from .. import scoring
from ..inbound import InboundEmail
from .platform import detect, parse_notification
from .text import body_text, count_forwards, iso_received, split_from, unwrap_forward


@dataclass
class Parsed:
    parser: str  # knot | weddingwire | generic
    platform: str
    rows: list[dict[str, Any]]


GMAIL_CONFIRM_FROM = "forwarding-noreply@google.com"


def gmail_confirmation(e: InboundEmail) -> tuple[str | None, str | None] | None:
    """Gmail's 'confirm forwarding' email: returns (code, link) to relay to the vendor."""
    if e.from_email != GMAIL_CONFIRM_FROM and "gmail forwarding confirmation" not in e.subject.lower():
        return None
    text = body_text(e.text, e.html)
    code = None
    m = re.search(r"\(#(\d{6,12})\)", e.subject) or re.search(r"confirmation code:\s*(\d{6,12})", text, re.I)
    if m:
        code = m.group(1)
    link = None
    m = re.search(r"https://mail(?:-settings)?\.google\.com/mail/\S+", text)
    if m:
        link = m.group(0).rstrip(").,>\"'")
    return code, link


def parse_email(e: InboundEmail, vendor_emails: set[str]) -> Parsed:
    text = body_text(e.text, e.html)
    received = iso_received(e.headers.get("date") or e.date)
    forwards = count_forwards(text)

    # 1. platform notification, sent straight here by a forwarding rule or forwarded by hand (one message)
    spec = detect(e.from_email, e.from_name, e.subject)
    body, subject = text, e.subject
    if spec is None and forwards == 1:
        inner, hdr = unwrap_forward(text)
        name, addr = split_from(hdr.get("from", ""))
        spec = detect(addr, name, hdr.get("subject", ""))
        if spec is not None:
            body, subject = inner, hdr.get("subject", "") or e.subject
            received = iso_received(hdr.get("date") or hdr.get("sent") or "") or received
    if spec is not None and count_forwards(body) == 0:
        row = parse_notification(body, subject, spec)
        if row is not None:
            row.update(source=spec.name, received_at=row.get("received_at") or received)
            done = scoring.finish_row(row, "", labelled=True)
            if done is not None:
                return Parsed("knot" if spec.name == "The Knot" else "weddingwire", spec.name, [done])

    # 2. generic: score.py's parser. A message sent straight here (a forwarding rule on the couple's own email,
    #    or a website form) gets its sender and date as header lines, which score.py reads.
    raw = text
    if forwards == 0 and e.from_email and e.from_email not in vendor_emails:
        head = [f"From: {e.from_name} <{e.from_email}>" if e.from_name else f"From: {e.from_email}"]
        if received:
            head.append(f"Date: {received}")
        if e.subject:
            head.append(f"Subject: {e.subject}")
        raw = "\n".join(head) + "\n\n" + text
    rows = scoring.parse_text(raw)
    for r in rows:
        if not r.get("received_at"):
            r["received_at"] = received
    platform = rows[0]["source"] if rows and len({r["source"] for r in rows}) == 1 else ""
    return Parsed("generic", platform, rows)
