"""Model clients for reply drafts. The Anthropic client is used in production; the stub is used in tests
and offline development. Tests never call the real API."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from ..config import get_settings


@dataclass
class Completion:
    text: str
    input_tokens: int
    output_tokens: int
    model: str


class DraftError(Exception):
    """A model call failed after the SDK's own retries. code is safe to log (no customer text)."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


class ModelClient(Protocol):
    name: str

    def complete(self, system: str, user: str, max_tokens: int) -> Completion: ...


class StubClient:
    """Deterministic offline drafts. Set STUB_FAIL=1 (or stub.fail = True in tests) to simulate an outage."""
    name = "stub"
    fail = False

    def complete(self, system: str, user: str, max_tokens: int) -> Completion:
        import os
        if self.fail or os.environ.get("STUB_FAIL") == "1":
            raise DraftError("stub_unavailable")
        fields = {}
        for line in user.split("\n"):
            k, _, v = line.partition(":")
            if v and k.strip() in ("Couple", "Sign-off", "Wedding date", "Location"):
                fields[k.strip()] = v.strip()
        first = (fields.get("Couple") or "there").split()[0]
        when = fields.get("Wedding date") or ""
        where = (fields.get("Location") or "").split(",")[0]
        bits = " about your " + when + " wedding" if when else ""
        bits += " at " + where if where and when else ""
        text = (f"Hi {first},\n\nThank you so much for reaching out{bits}. [Check the date is open.] "
                "I'd love to hear more about what you have in mind. Would a 15 minute call this week suit you?\n\n"
                + (fields.get("Sign-off") or "Talk soon"))
        return Completion(text=text, input_tokens=len(system + user) // 4, output_tokens=len(text) // 4, model="stub")


_stub = StubClient()


def get_client() -> ModelClient:
    s = get_settings()
    if s.ai == "anthropic":
        from .anthropic_client import AnthropicClient
        return AnthropicClient()
    return _stub
