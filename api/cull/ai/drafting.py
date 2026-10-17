"""First-reply drafts. Prompts are versioned files; every call is logged with the prompt version, model,
tokens and latency, and never with the prompt or the reply."""
from __future__ import annotations

import re
import time
from functools import lru_cache
from pathlib import Path

from sqlalchemy.orm import Session

from ..logs import log
from ..models import Account, Inquiry, LlmCall
from . import Completion, DraftError, get_client

DRAFT_PROMPT = "draft_reply"
DRAFT_PROMPT_VERSION = "v1"
PROMPTS = Path(__file__).parent / "prompts"
TONES = {
    "warm": "warm and personal",
    "relaxed": "relaxed and friendly, a little casual",
    "polished": "polished and professional, still friendly",
}
CATEGORIES = {"photographer": "wedding photographer", "venue": "wedding venue", "dj": "wedding DJ", "planner": "wedding planner"}


@lru_cache(maxsize=8)
def load_prompt(name: str, version: str) -> tuple[str, str]:
    raw = (PROMPTS / f"{name}.{version}.md").read_text(encoding="utf-8")
    raw = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
    _, _, rest = raw.partition("## system")
    system, _, user = rest.partition("## user")
    return system.strip(), user.strip()


def build_prompt(a: Account, q: Inquiry) -> tuple[str, str]:
    system, user = load_prompt(DRAFT_PROMPT, DRAFT_PROMPT_VERSION)
    reasons = "; ".join(s["label"] + (": " + s["detail"] if s.get("detail") else "") for s in q.signals if s["weight"] > 0)
    vals = {
        "business_name": a.business_name or "(not given)", "category": CATEGORIES.get(a.category, a.category),
        "vendor_first_name": a.vendor_first_name or "(not given)", "tone": TONES.get(a.tone, TONES["warm"]),
        "signoff": a.signoff or (a.vendor_first_name or "[your name]"),
        "packages": a.packages.strip() or "(none given: put prices and packages in [brackets] for the vendor to fill in)",
        "sample_replies": a.sample_replies.strip() or "(none given)",
        "verdict": q.label or "Unclear", "source": q.source or "not given", "name": q.name or "not given",
        "wedding_date": q.wedding_date or "not given", "location": q.location or "not given",
        "guest_count": q.guest_count or "not given", "budget": q.budget or "not given",
        "reasons": reasons or "none", "message": q.message or "(no message)",
    }
    for k, v in vals.items():
        user = user.replace("{{" + k + "}}", v.replace("{{", "{ {"))
    return system, user


def clean(text: str) -> str:
    text = text.replace("\u2014", ", ").replace(" , ", ", ")  # house style: no em dashes
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def draft_reply(db: Session, a: Account, q: Inquiry) -> str:
    """Return the draft or raise DraftError. Records an LlmCall either way."""
    client = get_client()
    system, user = build_prompt(a, q)
    t0 = time.monotonic()
    call = LlmCall(account_id=a.id, inquiry_id=q.id, purpose="draft_reply",
                   prompt_version=f"{DRAFT_PROMPT}@{DRAFT_PROMPT_VERSION}", model="", status="ok")
    try:
        c: Completion = client.complete(system, user, max_tokens=2000)
        call.model, call.input_tokens, call.output_tokens = c.model, c.input_tokens, c.output_tokens
        return clean(c.text)
    except DraftError as ex:
        call.status = "refused" if ex.code == "refusal" else "error"
        call.error_type = ex.code
        raise
    finally:
        call.latency_ms = int((time.monotonic() - t0) * 1000)
        if not call.model:
            from ..config import get_settings
            call.model = get_settings().anthropic_model if client.name == "anthropic" else client.name
        db.add(call)
        db.commit()
        log.info("llm_call", extra={"purpose": call.purpose, "prompt_version": call.prompt_version, "model": call.model,
                                    "status": call.status, "error_type": call.error_type, "input_tokens": call.input_tokens,
                                    "output_tokens": call.output_tokens, "latency_ms": call.latency_ms,
                                    "account_id": a.id, "inquiry_id": q.id})
