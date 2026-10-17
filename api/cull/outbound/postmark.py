from __future__ import annotations

import httpx

from ..config import get_settings
from . import OutboundEmail, SendError

API = "https://api.postmarkapp.com/email"


class PostmarkMailer:
    name = "postmark"

    def send(self, msg: OutboundEmail) -> str:
        s = get_settings()
        body = {
            "From": s.email_from, "To": msg.to, "Subject": msg.subject,
            "HtmlBody": msg.html, "TextBody": msg.text, "MessageStream": s.postmark_message_stream,
            "Tag": msg.kind, "TrackOpens": False, "TrackLinks": "None",
        }
        if msg.reply_to:
            body["ReplyTo"] = msg.reply_to
        try:
            r = httpx.post(API, json=body, timeout=15.0, headers={
                "Accept": "application/json", "X-Postmark-Server-Token": s.postmark_server_token})
        except httpx.HTTPError as e:
            raise SendError("postmark_unreachable:" + type(e).__name__) from None
        if r.status_code != 200:
            code = ""
            try:
                code = str(r.json().get("ErrorCode", ""))
            except ValueError:
                pass
            raise SendError(f"postmark_{r.status_code}_{code}")
        return str(r.json().get("MessageID", ""))
