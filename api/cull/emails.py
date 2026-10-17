"""Transactional emails, rendered from the kit's templates in web/emails/ (DESIGN.md section 9).

Every email goes to the vendor. Nothing is ever sent to a couple."""
from __future__ import annotations

import html
import re
from datetime import date
from functools import lru_cache
from typing import Any

from sqlalchemy.orm import Session

from . import scoring
from .config import get_settings
from .logs import log
from .models import Account, EmailLog, Inquiry, User
from .outbound import OutboundEmail, SendError, get_mailer

GLYPH_HTML = {"Looks real": "&#9675;", "Unclear": "?", "Likely fake": "&#10005;"}
GLYPH_TEXT = {"Looks real": "○", "Unclear": "?", "Likely fake": "✕"}
WORD = {"Looks real": "Looks real", "Unclear": "Unclear", "Likely fake": "Likely fake"}


def e(s: Any) -> str:
    return html.escape(str(s if s is not None else ""))


def br(s: str) -> str:
    return e(s).replace("\n", "<br>")


@lru_cache(maxsize=16)
def _template(name: str) -> str:
    return (get_settings().email_templates_dir / name).read_text(encoding="utf-8")


def render(name: str, values: dict[str, str], blocks: dict[str, bool] | None = None) -> str:
    """values are HTML-ready (escape before passing). blocks switch <!--IF:x-->...<!--END:x--> sections."""
    s = get_settings()
    out = re.sub(r"<!--\s*\n\s*Cull:.*?-->\n?", "", _template(name), count=1, flags=re.S)
    for k, on in (blocks or {}).items():
        if on:
            out = out.replace(f"<!--IF:{k}-->", "").replace(f"<!--END:{k}-->", "")
        else:
            out = re.sub(rf"<!--IF:{k}-->.*?<!--END:{k}-->", "", out, flags=re.S)
    vals = {"CONTACT_EMAIL": e(s.contact_email), "BUSINESS_ADDRESS": e(s.business_address or "Cull"), **values}
    for k, v in vals.items():
        out = out.replace("{{" + k + "}}", v)
    left = re.findall(r"\{\{[A-Za-z_]+\}\}", out)
    if left:
        raise ValueError(f"{name}: unfilled placeholders {sorted(set(left))}")
    return out


def _footer_text() -> str:
    s = get_settings()
    return ("\n\n--\nCull is independent and not connected to The Knot, WeddingWire or any lead platform.\n"
            f"{s.business_address or 'Cull'} · {s.contact_email}")


def recipient(db: Session, account: Account) -> str:
    if account.notify_email:
        return account.notify_email
    owner = (db.query(User).join(User.memberships).filter_by(account_id=account.id)
             .order_by(User.created_at).first())
    return owner.email if owner else ""


def first_name(account: Account) -> str:
    return account.vendor_first_name or "there"


def send(db: Session, account_id: str | None, msg: OutboundEmail) -> bool:
    """Send one email and record it (kind and address only). Returns False on failure, never raises."""
    mailer = get_mailer()
    row = EmailLog(account_id=account_id, kind=msg.kind, to=msg.to, provider=mailer.name, status="sent")
    try:
        row.provider_id = mailer.send(msg)
        ok = True
    except SendError as ex:
        row.status, row.error, ok = "failed", str(ex)[:200], False
        log.warning("email_failed", extra={"kind": msg.kind, "account_id": account_id, "error": str(ex)[:200]})
    db.add(row)
    db.commit()
    return ok


# --------------------------------------------------------------------------- builders

def magic_link(to: str, link: str, minutes: int) -> OutboundEmail:
    h = render("magic-link.html", {"sign_in_link": e(link), "minutes": str(minutes)})
    t = f"Here is your link to sign in to Cull. It works once, for the next {minutes} minutes:\n\n{link}\n\nIf you didn't ask for this, ignore it." + _footer_text()
    return OutboundEmail(to=to, subject="Your Cull sign-in link", html=h, text=t, kind="magic_link")


def welcome(db: Session, a: Account) -> OutboundEmail:
    s = get_settings()
    addr = forwarding_address(a)
    h = render("welcome.html", {
        "first_name": e(first_name(a)), "forwarding_address": e(addr),
        "settings_link": e(s.app_url + "/settings"), "dashboard_link": e(s.app_url + "/dashboard"),
    })
    t = (f"Hi {first_name(a)},\n\nThank you for joining Cull as a founding member.\n\nYour forwarding address: {addr}\n\n"
         f"Set-up steps for Gmail and Outlook: {s.app_url}/setup\nYour settings (packages, past replies, tone): {s.app_url}/settings\n\n"
         "Each forwarded inquiry is checked as it arrives and comes back to you within a few minutes. Nothing is ever sent to a couple.\n\n"
         "$39 a month for every platform, locked for as long as you stay. Month to month. Full refund in your first 30 days if it isn't worth it.\n\nSubomi"
         + _footer_text())
    return OutboundEmail(to=recipient(db, a), subject="Welcome to Cull, here's your forwarding address", html=h, text=t,
                         kind="welcome", reply_to=s.contact_email)


def forwarding_address(a: Account) -> str:
    return f"{a.forward_slug}@{get_settings().inbound_domain}"


def _signed(w: int) -> str:
    return ("+" if w > 0 else "−") + str(abs(w))


def _reasons_rows(signals: list[dict[str, Any]]) -> tuple[str, str]:
    rows, text = [], []
    items = signals or [{"weight": 0, "label": "No warning signs", "detail": None}]
    for s in items:
        w = s["weight"]
        label = s["label"] + (": " + s["detail"] if s.get("detail") else "")
        colour = ' class="red" style="color:#C8321E;' if w > 0 else ' class="ink2" style="color:#5B554A;'
        rows.append(
            '      <tr><td width="40" valign="top"' + colour + "font-family:'Courier New',Courier,monospace;font-size:14px;"
            'line-height:22px;font-weight:bold;">' + (e(_signed(w)) if w else "0") + "</td>"
            '<td class="ink" valign="top" style="font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:22px;'
            'color:#17140F;padding-bottom:4px;">' + e(label) + "</td></tr>")
        text.append(f"  {_signed(w) if w else '0'}  {label}")
    return "\n".join(rows), "\n".join(text)


def short_date(s: str) -> str | None:
    return scoring.sp().short_date(s)


def _meta(q: Inquiry) -> str:
    parts = [("Wedding " + (short_date(q.wedding_date) or q.wedding_date)) if q.wedding_date else "No wedding date given"]
    for v, suffix in ((q.location, ""), (q.guest_count, " guests"), (q.budget, " budget")):
        if v:
            parts.append(v + suffix)
    parts.append("via " + (q.source or "platform not given"))
    return " · ".join(parts)


def _reply_where(q: Inquiry) -> str:
    if q.source in ("The Knot", "WeddingWire", "Zola", "Thumbtack", "Here Comes The Guide"):
        return "through " + q.source
    if q.email:
        return "to " + q.email
    return "from your own inbox"


def _subject(q: Inquiry) -> str:
    name = q.name or "no name given"
    bits = [name]
    d = short_date(q.wedding_date)
    if d and q.label != "Likely fake":
        bits.append(d)
    return f"{WORD[q.label or 'Unclear']}: {', '.join(bits)} ({q.source or 'platform not given'})"


def inquiry_email(db: Session, a: Account, q: Inquiry, followup: bool = False) -> OutboundEmail:
    s = get_settings()
    label = q.label or "Unclear"
    has_draft = q.draft_status == "ready" and bool(q.draft)
    delayed = q.draft_status in ("pending", "failed") and not followup
    if followup:
        intro = "Here's the reply draft that was running late. The verdict is the same as in my first email."
    elif label == "Looks real":
        intro = "A new inquiry came in and it looks real. Here's why, and a first reply you can edit and send."
    else:
        intro = "A new inquiry came in and it's unclear: it shows a sign or two, but it could well be a real couple."
    contact = " · ".join(x for x in (q.email, q.phone) if x)
    rows_html, rows_text = _reasons_rows(q.signals)
    score = (q.score or 0)
    vals = {
        "first_name": e(first_name(a)), "intro": e(intro), "frame": str(q.seq), "platform": e(q.source or "Platform not given"),
        "verdict_glyph": GLYPH_HTML[label], "verdict_word": e(WORD[label]), "score": e(("+" if score > 0 else "") + str(score)),
        "couple": e(q.name or "No name given"), "meta": e(_meta(q)), "contact": e(contact),
        "reasons_rows": rows_html, "draft": br(q.draft or ""), "reply_where": e(_reply_where(q)),
        "message": br(q.message or "(no message)"), "dashboard_link": e(f"{s.app_url}/dashboard#q{q.seq}"),
        "preheader": e("Reply draft inside." if has_draft else "The reasons are inside."),
    }
    h = render("inquiry.html", vals, {"draft": has_draft, "delayed": delayed, "unclear": label == "Unclear" and not followup,
                                       "contact": bool(contact), "message": True})
    t = [f"Hi {first_name(a)},", "", intro, "",
         f"{GLYPH_TEXT[label]} {WORD[label]} (score {vals['score']}): {q.name or 'No name given'}", _meta(q)]
    if contact:
        t.append(contact)
    t += ["", "Why:", rows_text]
    if has_draft:
        t += ["", "Your first reply, ready to edit:", "", q.draft or "", "",
              f"Copy it, change anything that isn't right, and send it yourself {_reply_where(q)}. Nothing has been sent to the couple."]
    elif delayed:
        t += ["", "The reply draft for this one is running late. I'll email it as soon as it's ready."]
    t += ["", "Their message:", q.message or "(no message)", "", f"Your contact sheet: {s.app_url}/dashboard#q{q.seq}"]
    subject = _subject(q) if not followup else "Reply draft: " + (q.name or "no name given") + f" ({q.source or 'platform not given'})"
    return OutboundEmail(to=recipient(db, a), subject=subject, html=h, text="\n".join(t) + _footer_text(),
                         kind="inquiry_followup" if followup else "inquiry", reply_to=s.contact_email)


def notice(db: Session, a: Account, kind: str, *, strip: str, heading: str, body: str, preheader: str = "",
           fact_label: str = "", fact: str = "", button_link: str = "", button_label: str = "", subject: str = "") -> OutboundEmail:
    s = get_settings()
    h = render("notice.html", {
        "strip": e(strip), "heading": e(heading), "body": e(body), "preheader": e(preheader or heading),
        "fact_label": e(fact_label), "fact": e(fact), "button_link": e(button_link), "button_label": e(button_label),
    }, {"fact": bool(fact), "button": bool(button_link)})
    t = body + (f"\n\n{fact_label}: {fact}" if fact else "") + (f"\n\n{button_label}: {button_link}" if button_link else "")
    return OutboundEmail(to=recipient(db, a), subject=subject or heading, html=h, text=t + _footer_text(), kind=kind,
                         reply_to=s.contact_email)


def fake_note(db: Session, a: Account, q: Inquiry) -> OutboundEmail:
    s = get_settings()
    reasons = ", ".join(sig["label"].lower() for sig in q.signals if sig["weight"] > 0) or "several warning signs"
    body = (f"✕ Likely fake: {q.name or 'no name given'} via {q.source or 'an unknown platform'} ({reasons}). "
            "It's on your contact sheet if you want to skim it before deleting.")
    return notice(db, a, "fake_note", strip=f"Cull · frame {q.seq}A · likely fake", heading=_subject(q), body=body,
                  button_link=f"{s.app_url}/dashboard#q{q.seq}", button_label="Open your contact sheet")


def monthly_report(db: Session, a: Account, month: date, results: list[dict[str, Any]], spend: dict[str, float]) -> OutboundEmail:
    s = get_settings()
    m = scoring.sp()
    sm = m.summary(results, spend)
    if spend and sm["per_real"] is not None:
        cost_line = (m.money(sm["per_real"]) + " per real lead, against " + m.money(sm["per_inquiry"])
                     + " per inquiry, the number the platforms quote")
    elif spend:
        cost_line = "No inquiries from the paid platforms looked real this month"
    else:
        cost_line = ""
    period = month.strftime("%B %Y")
    vals = {
        "first_name": e(first_name(a)), "vendor_label": e(a.business_name or "Your business"), "period": e(period),
        "total": str(sm["total"]), "real": str(sm["real"]), "unclear": str(sm["unclear"]), "fake": str(sm["fake"]),
        "cost_line": e(cost_line), "contact_strip": m.email_strip(results),
        "report_link": e(f"{s.app_url}/dashboard?month={month.strftime('%Y-%m')}"),
    }
    h = render("monthly-report.html", vals, {"spend": bool(cost_line)})
    t = (f"Hi {first_name(a)},\n\nYour month on Cull, {period}: {sm['total']} inquiries. {sm['real']} look real, "
         f"{sm['unclear']} unclear, {sm['fake']} likely fake.\n" + (cost_line + ".\n" if cost_line else "")
         + f"\nYour contact sheet: {s.app_url}/dashboard?month={month.strftime('%Y-%m')}")
    return OutboundEmail(to=recipient(db, a), subject=f"Your {period} on Cull: {sm['real']} real of {sm['total']}",
                         html=h, text=t + _footer_text(), kind="monthly_report", reply_to=s.contact_email)
