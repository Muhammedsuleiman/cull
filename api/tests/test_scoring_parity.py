"""The API scores with demo/score.py itself, and must agree with web/lib/scorer.ts on every demo fixture
(the same cases as demo/parity.mjs)."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from cull import scoring
from cull.config import KIT_DIR

DEMO = KIT_DIR / "demo"
CASES = [
    ("sample_inquiries.csv", "Dana", "photographer", "OH", {"The Knot": 450, "WeddingWire": 129}),
    ("sample_paste.txt", "Dana", "photographer", "", {}),
    ("fixtures/messy_forwarded.txt", "Dana", "photographer", "OH", {"The Knot": 450}),
    ("fixtures/messy_sheet_paste.txt", "Dana", "photographer", "OH", {"The Knot": 300, "WeddingWire": 129}),
    ("fixtures/messy_paragraphs.txt", "Dana", "photographer", "OH", {}),
    ("fixtures/messy_keyed_noseps.txt", "", "venue", "OH,KY", {"weddingwire": 125.50}),
    ("fixtures/platform_export.csv", "Dana", "dj", "OH", {"The Knot": 1200, "WeddingWire": 0.125}),
]


def api_score(raw: str, force_csv: bool, name: str, cat: str, states: str, spend: dict):
    rows = scoring.parse_text(raw, force_csv)
    results = scoring.score_rows(rows, name, cat, scoring.states_list(states))
    sp = scoring.clean_spend(spend)
    return results, scoring.summary(results, sp), scoring.cost_table(results, sp)


def test_api_uses_score_py_itself():
    assert Path(scoring.sp().__file__).resolve() == (DEMO / "score.py").resolve()


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_parity_with_web_scorer(case):
    file, name, cat, states, spend = case
    raw = (DEMO / file).read_text(encoding="utf-8-sig")
    force = file.endswith(".csv")
    results, summary, platforms = api_score(raw, force, name, cat, states, spend)
    job = {"raw": raw, "forceCsv": force, "name": name, "category": cat, "states": scoring.states_list(states), "spend": spend}
    out = subprocess.run(["node", str(Path(__file__).parent / "scorer_ts.mjs")], input=json.dumps(job), capture_output=True,
                         text=True, check=True, cwd=Path(__file__).parent)
    ts = json.loads(out.stdout)
    assert len(results) == len(ts["results"])
    for p, j in zip(results, ts["results"], strict=True):
        for k in scoring.sp().FIELDS + ["labelled", "score", "label", "signals"]:
            assert p[k] == j[k], (file, p["id"], k)
    for k, v in summary.items():
        assert v == pytest.approx(ts["summary"][k]) if isinstance(v, float) else v == ts["summary"][k], (file, k)
    assert [r["source"] for r in platforms] == [r["source"] for r in ts["platforms"]]
    assert scoring.money(summary["per_real"]) == ts["money"]


def test_sample_numbers_match_the_published_audit():
    raw = (DEMO / "sample_inquiries.csv").read_text(encoding="utf-8-sig")
    results, s, _ = api_score(raw, True, "Dana", "photographer", "OH", {"The Knot": 450, "WeddingWire": 129})
    assert (s["real"], s["unclear"], s["fake"]) == (13, 4, 13)
    assert scoring.money(s["per_inquiry"]) == "$19.30"
    assert scoring.money(s["per_real"]) == "$44.54"


def test_cross_vendor_duplicate_uses_score_py_weights():
    r = {"signals": [{"signal": "names_vendor", "weight": -2, "label": "Uses your name", "detail": None}], "score": -2, "label": "Looks real"}
    out = scoring.add_cross_dup(r)
    assert out["score"] == 1 and out["label"] == "Unclear"
    assert [s["signal"] for s in out["signals"]] == ["duplicate_text", "names_vendor"]
    assert scoring.add_cross_dup(out)["score"] == 1  # never twice
