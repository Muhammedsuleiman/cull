"""Parsers for lead-notification emails from The Knot and WeddingWire.

Both platforms send a notification with the couple's details as label/value pairs (one line, "Label: value",
or a label cell and a value cell, which become two lines once the HTML is flattened), the couple's message,
then a footer of links. The two differ in their labels, their subject lines and their boilerplate, which is
what the per-platform tables below hold. Neither platform publishes its format and both change it, so the
parser is deliberately tolerant: it reads any known label in any order, and when it finds too little it
returns None and the generic parser (score.py's own) takes over.

When a vendor forwards a real notification that this misses, add its labels or footer lines here and add the
email to tests/fixtures as a regression case."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

COMMON_LABELS: dict[str, list[str]] = {
    "name": ["name", "names", "couple", "couple name", "couple's name", "couples name", "contact name", "full name",
             "client name", "from", "sender", "your couple"],
    "email": ["email", "e-mail", "email address", "e-mail address", "contact email"],
    "phone": ["phone", "phone number", "mobile", "cell", "telephone", "contact phone"],
    "wedding_date": ["wedding date", "event date", "date", "date of event", "date of wedding", "preferred date",
                     "wedding day"],
    "location": ["location", "wedding location", "event location", "venue", "ceremony location", "wedding venue",
                 "city", "wedding city", "ceremony and reception"],
    "guest_count": ["guest count", "guests", "number of guests", "estimated guests", "guest number",
                    "approximate guest count", "estimated guest count", "approx. guests"],
    "budget": ["budget", "estimated budget", "total budget", "budget range", "their budget"],
    "message": ["message", "their message", "comments", "inquiry", "details", "note", "notes", "additional details",
                "additional information", "message from the couple", "what they wrote"],
}


@dataclass
class PlatformSpec:
    name: str
    domains: tuple[str, ...]
    display_names: tuple[str, ...]
    extra_labels: dict[str, list[str]] = field(default_factory=dict)
    subject_name: tuple[str, ...] = ()
    footer: tuple[str, ...] = ()
    boilerplate: tuple[str, ...] = ()


SUBJECT_NAME = (
    r"(?:new (?:message|inquiry|lead|request|contact)|message|inquiry|lead|request)s? from\s+(?P<n>.+?)"
    r"(?:\s+(?:on|via|through)\s+(?:the knot|weddingwire))?\s*[!.]*$",
    r"^(?:re:\s*)?(?P<n>[^!?:]+?)\s+(?:sent you|has sent you|is interested|wants to|messaged you|reached out)",
)
FOOTER = (
    r"reply(?:\s+(?:to|now|on|in|directly))?\b", r"view (?:the |their |this )?(?:full )?(?:message|inquiry|lead|conversation|details|request)",
    r"respond\b", r"to reply\b", r"log ?in\b", r"sign in\b", r"manage (?:your )?(?:notification|email)", r"you(?:'re| are) receiving",
    r"you received this", r"download (?:the|our) app", r"get the app", r"unsubscribe", r"privacy policy", r"©", r"\(c\) ?\d{4}",
    r"copyright", r"this (?:e-?mail|message) was sent", r"need help", r"contact us", r"questions\? ",
)
BOILERPLATE = (
    r"you have (?:a |an )?new (?:inquiry|message|lead|request)", r"new (?:inquiry|message|lead|request)!?$",
    r"sent you a (?:message|request)", r"is interested in (?:your|working)", r"has sent you", r"here are (?:the|their) details",
    r"(?:inquiry|lead|request) details:?$", r"don'?t keep (?:them|the couple) waiting", r"respond quickly",
)

KNOT = PlatformSpec(
    name="The Knot",
    domains=("theknot.com", "xogrp.com", "theknotww.com", "knotww.com"),
    display_names=("the knot", "theknot", "the knot pro"),
    extra_labels={"wedding_date": ["event date (estimated)"], "guest_count": ["guest count (estimated)"]},
    footer=(r"the knot worldwide", r"the knot pro", r"open in the knot", r"see (?:the )?full conversation"),
    boilerplate=(r"from the knot", r"a couple on the knot",),
)
WEDDINGWIRE = PlatformSpec(
    name="WeddingWire",
    domains=("weddingwire.com", "weddingwire.ca", "weddingpro.com"),
    display_names=("weddingwire", "wedding wire", "weddingpro"),
    extra_labels={"message": ["request"], "wedding_date": ["date of the event"]},
    footer=(r"weddingwire,? inc", r"the knot worldwide", r"weddingpro", r"go to (?:your )?inbox", r"answer (?:now|this request)"),
    boilerplate=(r"a couple on weddingwire", r"you(?:'ve| have) received a new (?:request|message)",),
)
PLATFORMS = (KNOT, WEDDINGWIRE)


def detect(from_email: str, from_name: str, subject: str = "") -> PlatformSpec | None:
    dom = from_email.rsplit("@", 1)[-1].lower() if "@" in from_email else ""
    name = (from_name or "").lower()
    for p in PLATFORMS:
        if any(dom == d or dom.endswith("." + d) for d in p.domains) or any(n in name for n in p.display_names):
            if p is WEDDINGWIRE and dom.endswith("weddingpro.com") and "knot" in (subject + " " + name).lower():
                return KNOT
            return p
    return None


def _norm_label(s: str) -> str:
    s = re.sub(r"[*_#:]+", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def _label_map(p: PlatformSpec) -> dict[str, str]:
    out: dict[str, str] = {}
    for f, names in list(COMMON_LABELS.items()) + list(p.extra_labels.items()):
        for n in names:
            out[_norm_label(n)] = f
    return out


def _any(patterns: tuple[str, ...], line: str) -> bool:
    low = line.strip().lower()
    return any(re.match(pat, low) for pat in patterns)


def parse_notification(text: str, subject: str, p: PlatformSpec) -> dict[str, str] | None:
    labels = _label_map(p)
    footer = FOOTER + p.footer
    boiler = BOILERPLATE + p.boilerplate
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    row: dict[str, str] = {}
    free: list[list[str]] = [[]]
    msg: list[str] | None = None
    i = 0

    def label_of(line: str) -> tuple[str | None, str]:
        m = re.match(r"^\s*([A-Za-z][A-Za-z '()./*_-]{0,40}?)\s*:\s*(.*)$", line)
        if m and _norm_label(m.group(1)) in labels:
            return labels[_norm_label(m.group(1))], m.group(2).strip()
        bare = _norm_label(line)
        if bare in labels and len(line.strip()) <= 45:
            return labels[bare], ""
        return None, ""

    while i < len(lines):
        line = lines[i]
        if msg is not None:
            f, _ = label_of(line)
            if _any(footer, line) or (f and f != "message" and f not in row):
                msg_done = True
            else:
                msg_done = False
            if msg_done:
                row["message"] = "\n".join(msg).strip()
                msg = None
                if not f:
                    break  # footer: the rest is links and legal text
                continue  # re-read this label line below
            msg.append(line)
            i += 1
            continue
        if _any(footer, line):
            if any(row.values()):
                break
            i += 1
            continue
        f, value = label_of(line)
        if f:
            if not value:
                # value on the next non-empty line (label cell / value cell)
                j = i + 1
                while j < len(lines) and not lines[j].strip():
                    j += 1
                nf = label_of(lines[j])[0] if j < len(lines) else None
                if f == "message":
                    msg = []
                    i += 1
                    continue
                if j < len(lines) and not nf and not _any(footer, lines[j]):
                    value = lines[j].strip()
                    i = j
            if f == "message":
                msg = [value] if value else []
            elif value and f not in row:
                row[f] = value
            i += 1
            continue
        if line.strip():
            if not _any(boiler, line):
                free[-1].append(line.strip())
        elif free[-1]:
            free.append([])
        i += 1
    if msg is not None:
        row["message"] = "\n".join(msg).strip()

    if not row.get("message"):
        paras = [" ".join(par) for par in free if par]
        # the couple's message is the longest free paragraph that isn't a greeting to the vendor
        paras = [x for x in paras if len(x.split()) >= 4]
        if paras:
            row["message"] = max(paras, key=len)
    if not row.get("name"):
        for pat in SUBJECT_NAME:
            m = re.search(pat, subject.strip(), re.I)
            if m:
                row["name"] = m.group("n").strip(" \"'")
                break
    fields = [k for k in ("name", "email", "phone", "wedding_date", "location", "guest_count", "budget") if row.get(k)]
    if not row.get("message") and len(fields) < 2:
        return None
    if row.get("message") and not fields:
        return None  # nothing platform-shaped in it; let the generic parser decide
    return row
