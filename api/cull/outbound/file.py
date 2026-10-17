from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime
from email.message import EmailMessage
from email.utils import format_datetime, make_msgid

from ..config import get_settings
from . import OutboundEmail


class FileMailer:
    """Writes each email as an .eml file you can open in any mail app. Never sends anything."""
    name = "file"

    def send(self, msg: OutboundEmail) -> str:
        s = get_settings()
        s.outbox_dir.mkdir(parents=True, exist_ok=True)
        m = EmailMessage()
        m["From"] = s.email_from
        m["To"] = msg.to
        m["Subject"] = msg.subject
        m["Date"] = format_datetime(datetime.now(UTC))
        m["Message-ID"] = make_msgid(domain="cull.local")
        m["X-Cull-Kind"] = msg.kind
        if msg.reply_to:
            m["Reply-To"] = msg.reply_to
        m.set_content(msg.text)
        m.add_alternative(msg.html, subtype="html")
        mid = uuid.uuid4().hex[:12]
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
        to = re.sub(r"[^a-z0-9]+", "-", msg.to.lower()).strip("-")[:40]
        (s.outbox_dir / f"{stamp}-{msg.kind}-{to}-{mid}.eml").write_bytes(bytes(m))
        return "file-" + mid
