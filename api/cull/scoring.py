"""The rubric. There is one implementation: demo/score.py, loaded here as a module, so the API, the
hand-audit script and (through demo/parity.mjs) web/lib/scorer.ts always agree.

The product adds one thing score.py cannot see from a single batch: a duplicate check across vendors,
from one-way fingerprints. It reuses score.py's own duplicate signal, weight and thresholds."""
from __future__ import annotations

import hashlib
import hmac
import importlib.util
import re
import sys
from functools import lru_cache
from types import ModuleType
from typing import Any

from .config import get_settings

CROSS_DUP_DETAIL = "matches an inquiry another vendor received"


@lru_cache(maxsize=1)
def sp() -> ModuleType:
    """score.py as a module."""
    path = get_settings().scorer_path
    spec = importlib.util.spec_from_file_location("cull_score_py", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"scorer not found at {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["cull_score_py"] = mod
    spec.loader.exec_module(mod)
    return mod


def parse_text(raw: str, force_csv: bool = False) -> list[dict[str, Any]]:
    return sp().parse_inquiries(raw, force_csv=force_csv)


def finish_row(row: dict[str, Any], context: str = "", labelled: bool = True) -> dict[str, Any] | None:
    return sp().finish_row(dict(row), context, labelled=labelled)


def states_list(s: str) -> list[str]:
    out: list[str] = []
    for p in re.split(r"[\s,;/]+", (s or "").upper()):
        if re.fullmatch(r"[A-Z]{2}", p) and p not in out:
            out.append(p)
    return out


def score_rows(rows: list[dict[str, Any]], vendor_name: str, category: str, states: list[str]) -> list[dict[str, Any]]:
    return sp().score_all(rows, vendor_name or "", category or "", states)


def label_for(score: int) -> str:
    m = sp()
    if score >= m.FAKE_AT:
        return "Likely fake"
    if score <= m.REAL_AT:
        return "Looks real"
    return "Unclear"


def add_cross_dup(result: dict[str, Any]) -> dict[str, Any]:
    """Add score.py's duplicate signal for a match in another vendor's inbox, unless the batch already found one."""
    if any(s["signal"] == "duplicate_text" for s in result["signals"]):
        return result
    m = sp()
    sig = {"signal": "duplicate_text", "weight": m.WEIGHTS["duplicate_text"], "label": m.LABELS["duplicate_text"],
           "detail": CROSS_DUP_DETAIL}
    # keep score.py's signal order: duplicate_text sits after software_request / numeric_email
    order = [k for k, *_ in m.RUBRIC]
    signals = result["signals"] + [sig]
    signals.sort(key=lambda s: order.index(s["signal"]))
    score = sum(s["weight"] for s in signals)
    return {**result, "signals": signals, "score": score, "label": label_for(score)}


def fingerprint(message: str) -> list[str]:
    key = ("fingerprint:" + get_settings().secret_key).encode()
    return sorted({hmac.new(key, s.encode(), hashlib.sha256).hexdigest()[:16] for s in sp().shingles(message)})


def sender_key(email: str, name: str) -> str:
    who = (email or name or "").strip().lower()
    if not who:
        return ""
    key = ("sender:" + get_settings().secret_key).encode()
    return hmac.new(key, who.encode(), hashlib.sha256).hexdigest()[:16]


def jaccard(a: list[str] | set[str], b: list[str] | set[str]) -> float:
    return sp().jaccard(set(a), set(b))


def is_duplicate(a: list[str], b: list[str]) -> bool:
    return jaccard(a, b) >= 0.5


def summary(results: list[dict[str, Any]], spend: dict[str, float]) -> dict[str, Any]:
    return sp().summary(results, spend)


def cost_table(results: list[dict[str, Any]], spend: dict[str, float]) -> list[dict[str, Any]]:
    return sp().cost_table(results, spend)


def money(x: float | None) -> str:
    return sp().money(x)


def canon_source(s: str) -> str:
    return sp().canon_source(s)


def clean_spend(spend: dict[str, Any]) -> dict[str, float]:
    out: dict[str, float] = {}
    for k, v in (spend or {}).items():
        if v is None or v == "":
            continue
        try:
            n = float(str(v).replace("$", "").replace(",", "").strip())
        except ValueError:
            continue
        if n >= 0:
            out[canon_source(k) or "Unknown"] = n
    return out
