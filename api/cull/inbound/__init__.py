"""Inbound email adapters. Each provider turns its webhook into an InboundEmail; everything after that is
provider-neutral. Postmark is implemented (postmark.py). To add Mailgun or Cloudflare Email Workers,
write another adapter with the same two methods and mount it in routes/webhooks.py."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class InboundEmail:
    provider: str
    message_id: str
    from_email: str
    from_name: str
    recipients: list[str]
    subject: str
    date: str
    text: str
    html: str
    headers: dict[str, str] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)


class InboundError(Exception):
    def __init__(self, status: int, code: str):
        super().__init__(code)
        self.status = status
        self.code = code


class InboundAdapter(Protocol):
    name: str

    def authenticate(self, headers: dict[str, str], query: dict[str, str]) -> None:
        """Raise InboundError(401) unless the request carries the configured credentials."""

    def parse(self, payload: dict[str, Any]) -> InboundEmail:
        """Turn the provider's JSON into an InboundEmail. Raise InboundError(400) if it is malformed."""
