from __future__ import annotations

from functools import lru_cache

import anthropic

from ..config import get_settings
from . import Completion, DraftError


@lru_cache(maxsize=1)
def _sdk() -> anthropic.Anthropic:
    s = get_settings()
    # The SDK retries connection errors, 408, 409, 429 and 5xx with backoff; timeout is per attempt.
    return anthropic.Anthropic(api_key=s.anthropic_api_key, timeout=s.anthropic_timeout, max_retries=s.anthropic_max_retries)


class AnthropicClient:
    name = "anthropic"

    def complete(self, system: str, user: str, max_tokens: int) -> Completion:
        s = get_settings()
        kwargs: dict = dict(
            model=s.anthropic_model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": s.anthropic_effort},
        )
        try:
            if s.anthropic_fallbacks:
                # on a safety-classifier decline, the API retries on Anthropic's recommended fallback model
                resp = _sdk().beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
            else:
                resp = _sdk().messages.create(**kwargs)
        except anthropic.APITimeoutError:
            raise DraftError("timeout") from None
        except anthropic.RateLimitError:
            raise DraftError("rate_limited") from None
        except anthropic.AuthenticationError:
            raise DraftError("auth") from None
        except anthropic.BadRequestError:
            raise DraftError("bad_request") from None
        except anthropic.APIStatusError as ex:
            raise DraftError(f"api_{ex.status_code}") from None
        except anthropic.APIConnectionError:
            raise DraftError("connection") from None
        if resp.stop_reason == "refusal":
            raise DraftError("refusal")
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
        if not text:
            raise DraftError("empty")
        if resp.stop_reason == "max_tokens":
            raise DraftError("max_tokens")
        return Completion(text=text, input_tokens=resp.usage.input_tokens, output_tokens=resp.usage.output_tokens,
                          model=getattr(resp, "model", s.anthropic_model))
