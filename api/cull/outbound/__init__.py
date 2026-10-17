"""Outbound email adapters. Development writes .eml files to OUTBOX_DIR and never sends.
Production sends through Postmark. Only ever to the vendor: nothing is sent to couples."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from ..config import get_settings


@dataclass
class OutboundEmail:
    to: str
    subject: str
    html: str
    text: str
    kind: str
    reply_to: str = ""


class SendError(Exception):
    pass


class Mailer(Protocol):
    name: str

    def send(self, msg: OutboundEmail) -> str:
        """Send and return the provider's message id. Raise SendError on failure."""


def get_mailer() -> Mailer:
    s = get_settings()
    if s.email_provider == "postmark":
        from .postmark import PostmarkMailer
        return PostmarkMailer()
    from .file import FileMailer
    return FileMailer()
