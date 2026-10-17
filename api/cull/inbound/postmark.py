"""Postmark inbound webhook (JSON). https://postmarkapp.com/developer/webhooks/inbound-webhook

Authentication: Postmark sends the credentials you put in the webhook URL, either as basic auth
(https://user:pass@HOST/cull/inbound/postmark) or as a token in the query string
(...?token=...). Both are checked in constant time."""
from __future__ import annotations

import base64
import hmac
from email.utils import getaddresses
from typing import Any

from ..config import get_settings
from . import InboundEmail, InboundError


def _eq(a: str, b: str) -> bool:
    return bool(a) and bool(b) and hmac.compare_digest(a.encode(), b.encode())


class PostmarkAdapter:
    name = "postmark"

    def authenticate(self, headers: dict[str, str], query: dict[str, str]) -> None:
        s = get_settings()
        if s.inbound_basic_user and s.inbound_basic_pass:
            auth = headers.get("authorization", "")
            if auth.lower().startswith("basic "):
                try:
                    user, _, pw = base64.b64decode(auth[6:]).decode().partition(":")
                except (ValueError, UnicodeDecodeError):
                    user, pw = "", ""
                if _eq(user, s.inbound_basic_user) and _eq(pw, s.inbound_basic_pass):
                    return
        if s.inbound_token and _eq(query.get("token", ""), s.inbound_token):
            return
        raise InboundError(401, "unauthorized")

    def parse(self, p: dict[str, Any]) -> InboundEmail:
        if not isinstance(p, dict) or not p.get("MessageID"):
            raise InboundError(400, "not_a_postmark_inbound_payload")
        recips: list[str] = []

        def add(addr: str | None) -> None:
            a = (addr or "").strip().lower()
            if a and a not in recips:
                recips.append(a)

        add(p.get("OriginalRecipient"))
        for key in ("ToFull", "CcFull", "BccFull"):
            for r in p.get(key) or []:
                add(r.get("Email"))
        for key in ("To", "Cc", "Bcc"):
            for _, a in getaddresses([p.get(key) or ""]):
                add(a)
        frm = p.get("FromFull") or {}
        headers = {}
        for h in p.get("Headers") or []:
            n = (h.get("Name") or "").lower()
            if n and n not in headers:
                headers[n] = h.get("Value") or ""
        raw = dict(p)
        # keep attachment names and sizes, drop their bodies
        raw["Attachments"] = [{k: v for k, v in a.items() if k != "Content"} for a in p.get("Attachments") or []]
        return InboundEmail(
            provider=self.name,
            message_id=str(p["MessageID"]),
            from_email=(frm.get("Email") or p.get("From") or "").strip().lower(),
            from_name=(frm.get("Name") or p.get("FromName") or "").strip(),
            recipients=recips,
            subject=p.get("Subject") or "",
            date=p.get("Date") or "",
            text=p.get("TextBody") or "",
            html=p.get("HtmlBody") or "",
            headers=headers,
            raw=raw,
        )
