"""The real client's request shape and error handling, against a fake SDK object. No network."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from cull.ai import DraftError
from cull.ai import anthropic_client as ac


class FakeMessages:
    def __init__(self, resp=None, exc=None):
        self.resp, self.exc, self.calls = resp, exc, []

    def create(self, **kw):
        self.calls.append(kw)
        if self.exc:
            raise self.exc
        return self.resp


def _resp(text="Hi Megan,\n\nThanks!", stop="end_turn"):
    return SimpleNamespace(stop_reason=stop, model="claude-sonnet-5-5", content=[SimpleNamespace(type="text", text=text)],
                           usage=SimpleNamespace(input_tokens=900, output_tokens=120))


@pytest.fixture
def fake(monkeypatch):
    msgs = FakeMessages(_resp())
    sdk = SimpleNamespace(messages=msgs, beta=SimpleNamespace(messages=msgs))
    monkeypatch.setattr(ac, "_sdk", lambda: sdk)
    return msgs


def test_request_shape(fake):
    c = ac.AnthropicClient().complete("sys", "user", 2000)
    assert c.text.startswith("Hi Megan") and c.input_tokens == 900
    kw = fake.calls[0]
    assert kw["model"] == "claude-sonnet-5-5" and kw["output_config"] == {"effort": "low"}
    assert kw["fallbacks"] == "default" and kw["betas"] == ["server-side-fallback-2026-07-01"]
    assert "thinking" not in kw and "temperature" not in kw


def test_refusal_is_a_failure(fake):
    fake.resp = _resp(text="", stop="refusal")
    with pytest.raises(DraftError) as e:
        ac.AnthropicClient().complete("s", "u", 100)
    assert e.value.code == "refusal"


def test_timeout_maps_to_code(fake):
    import anthropic
    import httpx2
    fake.exc = anthropic.APITimeoutError(request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages"))
    with pytest.raises(DraftError) as e:
        ac.AnthropicClient().complete("s", "u", 100)
    assert e.value.code == "timeout"
