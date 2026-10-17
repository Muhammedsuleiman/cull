#!/usr/bin/env python3
"""
Cull lead audit scorer for wedding vendors.

Reads a CSV export or pasted text of inquiries, applies a transparent rubric of
warning signs, and writes an HTML lead audit in the Cull "Contact Sheet" style
(and optionally JSON, and the audit-ready email).

Standard library only. No network calls, no paid APIs.

The same rubric and parser run in the browser on site/index.html. The two must
give identical results: run `node demo/parity.mjs` after changing either one.

Usage:
    python3 score.py sample_inquiries.csv --vendor-name Dana --category photographer \
        --states OH --spend "The Knot=450" --spend "WeddingWire=129" \
        --period "30 days" --sample -o audit_report.html
"""

import argparse
import html
import json
import os
import re
import sys
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

# ---------------------------------------------------------------------------
# Rubric. Every signal, its weight and its plain-English reason lives here.
# Positive weight = more likely fake. Negative weight = more likely real.
# Keep in step with RUBRIC in site/index.html.
# ---------------------------------------------------------------------------

RUBRIC = [
    # key, weight, short label, explanation
    ("disposable_email", 3, "Throwaway email address",
     "The email uses a known disposable inbox service (for example mailinator or yopmail)."),
    ("phone_in_words", 3, "Phone number spelled out in words",
     "A phone number written as words is a common way to dodge platform filters."),
    ("payment_scam", 3, "Payment or personal-details request",
     "Mentions cheques, overpayment, paying another vendor from your fee, or asks for your bank or home details."),
    ("off_platform", 3, "Pushes the chat off the platform",
     "Asks to move to WhatsApp, Telegram or a text thread before any real detail is shared."),
    ("software_request", 3, "Asks you to install software",
     "Asks you to download an app or a 'secure meeting' tool, a known way to get malware onto vendors' computers."),
    ("duplicate_text", 3, "Same text as another inquiry",
     "The message is nearly identical to another inquiry in this batch under a different name."),
    ("wrong_category", 2, "Asks for services you don't offer",
     "Asks about things another kind of vendor provides (for example catering or 'your venue' sent to a photographer)."),
    ("date_in_past", 2, "Wedding date already passed",
     "The wedding date is before the date the inquiry arrived. Sometimes a typo, so check before discarding."),
    ("date_mismatch", 2, "Dates don't match",
     "The month in the message is different from the date in the form."),
    ("money_bait", 2, "Money is 'no object'",
     "Says budget is no issue or offers to pay everything up front before asking anything about you."),
    ("no_contact", 2, "No way to contact them",
     "No email and no phone number."),
    ("missing_most", 2, "Missing most details",
     "Three or more of date, location, guest count and budget are blank."),
    ("missing_some", 1, "Missing some details",
     "Two of date, location, guest count and budget are blank."),
    ("generic_greeting", 1, "Generic greeting",
     "Opens with 'Hello Photographer', 'Dear vendor', 'Hello dear', 'Greetings' or similar."),
    ("template_phrasing", 1, "Template phrasing",
     "Uses stock phrases common in mass inquiries, such as 'kindly get back to me with your price' or 'reply me'."),
    ("numeric_email", 1, "Email with a long number string",
     "The email address contains four or more digits in a row, common in accounts created in bulk. Plenty of real people have these too, so it is a light signal."),
    ("very_short", 1, "Very short",
     "Fewer than 15 words."),
    ("out_of_area", 1, "Outside your service area",
     "The wedding location is outside the states you serve. Destination weddings are real, so this is a light signal."),
    ("names_vendor", -2, "Uses your name",
     "Addresses you by name, which bulk senders rarely do."),
    ("specific_reference", -1, "Specific, checkable detail",
     "Names a venue, mentions your blog, gallery or Instagram, or says who referred them."),
    ("complete_details", -1, "All the basics filled in",
     "Date, location, guest count and budget are all present."),
]
WEIGHTS = {k: w for k, w, _, _ in RUBRIC}
LABELS = {k: l for k, _, l, _ in RUBRIC}

FAKE_AT = 4      # score >= 4  -> Likely fake
REAL_AT = 0      # score <= 0  -> Looks real; in between -> Unclear

DISPOSABLE_DOMAINS = {
    "mailinator.com", "yopmail.com", "guerrillamail.com", "guerrillamail.net",
    "sharklasers.com", "grr.la", "10minutemail.com", "temp-mail.org",
    "tempmail.com", "tempmail.net", "throwawaymail.com", "getnada.com",
    "dispostable.com", "maildrop.cc", "trashmail.com", "fakeinbox.com",
    "mintemail.com", "emailondeck.com", "mohmal.com", "burnermail.io",
    "spamgourmet.com", "mailnesia.com", "mytemp.email", "tempr.email",
    "discard.email", "moakt.com", "inboxkitten.com",
}

NUMBER_WORDS = r"(zero|oh|one|two|three|four|five|six|seven|eight|nine)"
PHONE_IN_WORDS = re.compile(r"\b" + NUMBER_WORDS + r"(?:[\s,\-]+" + NUMBER_WORDS + r"\b){6,}", re.I | re.A)

GENERIC_OPENERS = [
    "hello photographer", "hi photographer", "dear photographer", "hello vendor",
    "dear vendor", "dear sir", "dear madam", "hello dear", "hi dear", "greetings",
    "good day", "hello dj", "dear dj", "hello planner", "dear planner",
]
TEMPLATE_PHRASES = [
    "kindly", "reply me", "get back to me with your price", "your service for",
    "how much is your service", "need your service",
]
MONEY_BAIT = [
    "money is not a problem", "money is no object", "budget is not an issue",
    "budget is no issue", "price is not a problem", "cost is not an issue",
    "pay everything up front", "pay everything upfront", "pay in full up front",
    "pay in full upfront", "no budget limit",
]
PAYMENT_SCAM = [
    "certified check", "cashier's check", "cashiers check", "certified cheque",
    "pay the florist", "plus the florist", "plus extra", "bank details",
    "routing number", "account number", "western union", "money order",
    "send your full name, address", "your home address",
]
OFF_PLATFORM = [
    "whatsapp", "whats app", "telegram", "text me on", "text me at",
    "google hangouts", "signal app", "wechat",
]
SOFTWARE_REQUEST = [
    "download the app", "download our app", "install the app", "secure meeting",
    "download this software", "install this software", "special version of zoom",
]
SPECIFIC_REFERENCES = [
    "blog", "gallery", "instagram", "your site", "your website", "portfolio",
    "recommended", "referred", "saw your", "your work at",
]
OTHER_CATEGORY_WORDS = {
    "photographer": ["your venue", "catering", "menu", "per plate", "florals",
                     "flowers", "tables and chairs", "cake", "bartend", "dj "],
    "venue": ["your photos", "photo package", "engagement session", "dj package",
              "your playlist", "florals"],
    "dj": ["your venue", "catering", "per plate", "photo package",
           "engagement session", "florals"],
    "planner": ["photo package", "engagement session", "per plate", "dj package"],
}

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
MONTH_NUM = {m.lower(): i for i, m in enumerate(MONTHS, start=1)}
MONTH_NUM.update({m[:3].lower(): i for i, m in enumerate(MONTHS, start=1)})
MONTH_NUM["sept"] = 9


# ---------------------------------------------------------------------------
# Dates. Explicit patterns, mirrored exactly in the browser version.
# ---------------------------------------------------------------------------

WEEKDAY = re.compile(r"^(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?,?\s+", re.I | re.A)
D_ISO = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", re.A)
D_US = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})$", re.A)
D_MDY = re.compile(r"^([A-Za-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})$", re.I | re.A)
D_DMY = re.compile(r"^(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\.?,?\s+(\d{4})$", re.I | re.A)
D_TIME = re.compile(r"^(.*?)(?:,?\s+(?:at\s+)?|T)(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(?:[ap]\.?m\.?)?(?:\s+(?:[A-Za-z]{2,5}|[+\-]\d{2}:?\d{2}|\([^)]*\)))*$", re.I | re.A)


def _ymd(y, m, d):
    try:
        return date(y, m, d)
    except ValueError:
        return None


def parse_date(s):
    s = WEEKDAY.sub("", (s or "").strip(), count=1)
    if not s:
        return None
    m = D_ISO.match(s)
    if m:
        return _ymd(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = D_US.match(s)
    if m:
        y = int(m.group(3))
        if len(m.group(3)) == 2:
            y += 2000 if y < 69 else 1900
        return _ymd(y, int(m.group(1)), int(m.group(2)))
    m = D_MDY.match(s)
    if m and m.group(1).lower() in MONTH_NUM:
        return _ymd(int(m.group(3)), MONTH_NUM[m.group(1).lower()], int(m.group(2)))
    m = D_DMY.match(s)
    if m and m.group(2).lower() in MONTH_NUM:
        return _ymd(int(m.group(3)), MONTH_NUM[m.group(2).lower()], int(m.group(1)))
    return None


def parse_received(s):
    """The date part of a received timestamp (only the day is ever compared)."""
    s = (s or "").strip()
    m = D_TIME.match(s)
    return parse_date(m.group(1) if m else s)


def months_mentioned(text):
    found = set()
    for i, m in enumerate(MONTHS, start=1):
        if m == "May":
            # "may" is also a verb; only count "May" followed by a day number
            if re.search(r"\bMay\s+\d{1,2}\b", text, re.A):
                found.add(i)
        elif re.search(r"\b" + m + r"\b", text, re.I | re.A):
            found.add(i)
    return found


def shingles(text, n=3):
    words = re.findall(r"[a-z']+", text.lower())
    return {" ".join(words[i:i + n]) for i in range(max(0, len(words) - n + 1))}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


# ---------------------------------------------------------------------------
# Input. One parser for CSV exports, spreadsheet pastes (tabs) and pasted text.
# Mirrored exactly in site/index.html (CullScorer.parse).
# ---------------------------------------------------------------------------

FIELDS = ["id", "received_at", "source", "name", "email", "phone",
          "wedding_date", "location", "guest_count", "budget", "message"]
KEY_ALIASES = {
    "id": "id", "received at": "received_at", "received": "received_at",
    "date received": "received_at", "received date": "received_at", "sent": "received_at",
    "sent at": "received_at", "submitted": "received_at", "submitted at": "received_at",
    "inquiry date": "received_at", "created": "received_at", "created at": "received_at",
    "source": "source", "platform": "source", "lead source": "source", "via": "source",
    "name": "name", "from": "name", "full name": "name", "couple": "name",
    "contact name": "name", "client name": "name", "client": "name",
    "first name": "_first", "last name": "_last",
    "email": "email", "email address": "email", "e mail": "email",
    "phone": "phone", "phone number": "phone", "mobile": "phone", "cell": "phone",
    "tel": "phone", "telephone": "phone",
    "wedding date": "wedding_date", "date": "wedding_date", "event date": "wedding_date",
    "location": "location", "venue": "location", "city": "location",
    "wedding location": "location", "event location": "location",
    "guest count": "guest_count", "guests": "guest_count", "number of guests": "guest_count",
    "estimated guests": "guest_count", "headcount": "guest_count",
    "budget": "budget", "estimated budget": "budget",
    "message": "message", "inquiry": "message", "comments": "message", "notes": "message",
    "details": "message", "body": "message",
}
START_FIELDS = {"id", "received_at", "source", "name"}

SEPARATOR = re.compile(r"^\s*(?:-{3,}|={3,}|\*{3,}|_{3,}|-*\s*(?:forwarded message|original message)\s*-*|begin forwarded message:?)\s*$", re.I)
FORWARD = re.compile(r"forwarded message|original message", re.I)
PLATFORMS = {"The Knot", "WeddingWire", "Zola", "Here Comes The Guide", "Thumbtack"}
KEYLINE = re.compile(r"^\s*([A-Za-z][A-Za-z _\-]{0,30}?)\s*:\s*(.*)$")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", re.A)
PHONE_RE = re.compile(r"(?:^|[^\d])((?:\+?1[\s.\-]?)?\(?\d{3}\)?[\s.\-]?\d{3}[\s.\-]?\d{4})(?!\d)", re.A)


def normalize(raw):
    raw = raw.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    for ch in ("\u200b", "\u200c", "\u200d", "\ufeff"):
        raw = raw.replace(ch, "")
    # quoted replies ("> text") lose their quote markers
    return re.sub(r"(?m)^[ \t]*>+[ \t]?", "", raw)


def canon_key(key):
    k = re.sub(r"[_\-]+", " ", key.lower())
    return re.sub(r"\s+", " ", k).strip()


def field_for(key):
    k = canon_key(key)
    if k in KEY_ALIASES:
        return KEY_ALIASES[k]
    if k.replace(" ", "_") in FIELDS:
        return k.replace(" ", "_")
    return None


def canon_source(s):
    s = (s or "").strip()
    k = re.sub(r"[^a-z0-9]", "", s.lower())
    if not k:
        return ""
    if "theknot" in k or k == "knot":
        return "The Knot"
    if "weddingwire" in k:
        return "WeddingWire"
    if "zola" in k:
        return "Zola"
    if "herecomestheguide" in k:
        return "Here Comes The Guide"
    if "thumbtack" in k:
        return "Thumbtack"
    if "website" in k or "contactform" in k or k in ("site", "form", "webform"):
        return "Website form"
    return s


def finish_row(row, context, labelled=True):
    """Shared clean-up for every parsed inquiry. Returns None to skip it.
    labelled=False marks a plain pasted message with no form fields: the missing-details
    and no-contact checks are skipped for it, because the paste never had those fields."""
    first, last = row.pop("_first", ""), row.pop("_last", "")
    row = {k: (row.get(k) or "").strip() for k in FIELDS}
    if not row["name"] and (first or last):
        row["name"] = (first.strip() + " " + last.strip()).strip()
    if not row["message"] and not any(row[k] for k in FIELDS if k != "id"):
        return None
    hay = row["message"] + "\n" + context
    if not row["email"]:
        m = EMAIL_RE.search(hay)
        if m:
            row["email"] = m.group(0)
    if not row["phone"]:
        m = PHONE_RE.search(hay)
        if m:
            row["phone"] = m.group(1).strip()
    row["source"] = canon_source(row["source"])
    if not row["source"]:
        low = hay.lower()
        if "the knot" in low or "theknot" in low:
            row["source"] = "The Knot"
        elif "weddingwire" in low:
            row["source"] = "WeddingWire"
    row["labelled"] = labelled
    return row


def parse_csv_records(text, delim):
    records, field, rec, i, q = [], "", [], 0, False
    n = len(text)
    while i < n:
        c = text[i]
        if q:
            if c == '"':
                if i + 1 < n and text[i + 1] == '"':
                    field += '"'
                    i += 1
                else:
                    q = False
            else:
                field += c
        elif c == '"' and field == "":
            q = True
        elif c == delim:
            rec.append(field)
            field = ""
        elif c == "\n":
            rec.append(field)
            records.append(rec)
            field, rec = "", []
        else:
            field += c
        i += 1
    if field != "" or rec:
        rec.append(field)
        records.append(rec)
    return [r for r in records if any(x.strip() for x in r)]


def csv_delimiter(text):
    """Return ',' or '\\t' if the first line is a header with a message column."""
    first = next((ln for ln in text.split("\n") if ln.strip()), "")
    for d in ("\t", ","):
        if d in first:
            cells = parse_csv_records(first, d)
            if cells and any(field_for(c) == "message" for c in cells[0]):
                return d
    return None


def load_csv_text(text, delim=","):
    records = parse_csv_records(text, delim)
    if not records:
        return []
    keys = [field_for(h) or "" for h in records[0]]
    rows = []
    for rec in records[1:]:
        raw = {}
        for k, v in zip(keys, rec):
            if k and not raw.get(k):
                raw[k] = v
        row = finish_row(raw, "")
        if row is None:
            continue
        row["id"] = row["id"] or str(len(rows) + 1)
        rows.append(row)
    return rows


def header_kind(key, value):
    """Email header lines inside pasted or forwarded emails (From, Date, Sent, Subject, To, Cc)."""
    k = canon_key(key)
    if k == "from":
        return "from" if "@" in value else None
    if k == "date":
        return "date" if D_TIME.match(value.strip()) else None
    if k in ("sent", "subject", "to", "cc", "bcc", "reply to"):
        return k
    return None


def _new_cur():
    return {"row": {}, "msg": None, "text": [], "hdr": {}, "subj": []}


def _parse_block(lines):
    out = []
    cur = _new_cur()

    def flush():
        row = dict(cur["row"])
        if cur["msg"] is not None:
            row["message"] = "\n".join(cur["msg"]).strip()
            context = "\n".join(cur["text"])
        else:
            row["message"] = "\n".join(cur["text"]).strip()
            context = ""
        if not any(v for v in row.values()):
            return  # only email headers, no inquiry
        for f in ("received_at", "name", "email", "source"):
            if not row.get(f) and cur["hdr"].get(f):
                row[f] = cur["hdr"][f]
        done = finish_row(row, "\n".join([context] + cur["subj"]), labelled=bool(cur["row"]))
        if done is not None:
            out.append(done)

    for line in lines:
        m = KEYLINE.match(line)
        in_msg = cur["msg"] is not None
        hk = header_kind(m.group(1), m.group(2)) if m else None
        if hk and (not in_msg or hk in ("from", "date", "sent", "subject")):
            started = bool(cur["row"]) or any(t.strip() for t in cur["text"])
            if in_msg or (hk == "from" and started):
                flush()
                cur = _new_cur()
            v = m.group(2).strip()
            if hk == "from":
                addr = EMAIL_RE.search(v)
                display = v.split("<")[0].strip().strip("\"'").strip()
                plat = canon_source(display) if display else ""
                if plat not in PLATFORMS and addr:
                    plat = canon_source(addr.group(0).split("@")[-1])
                if plat in PLATFORMS:
                    cur["hdr"]["source"] = plat
                else:
                    if display and "@" not in display:
                        cur["hdr"]["name"] = display
                    if addr:
                        cur["hdr"]["email"] = addr.group(0)
            elif hk in ("date", "sent"):
                cur["hdr"]["received_at"] = v
            elif hk == "subject":
                cur["subj"].append(v)
            continue
        f = field_for(m.group(1)) if m else None
        if f and ((f in START_FIELDS and (in_msg or cur["row"].get(f))) or (f == "message" and in_msg)):
            flush()
            cur = _new_cur()
            in_msg = False
        if f == "message":
            cur["msg"] = [m.group(2)]
        elif in_msg:
            cur["msg"].append(line)
        elif f:
            cur["row"][f] = m.group(2).strip()
        else:
            cur["text"].append(line)
    flush()
    return out


def load_text_text(raw):
    lines = raw.split("\n")
    blocks, has_sep, first_sep = [[]], False, None
    for line in lines:
        if SEPARATOR.match(line):
            blocks.append([])
            has_sep = True
            first_sep = line if first_sep is None else first_sep
        else:
            blocks[-1].append(line)
    if first_sep is not None and FORWARD.search(first_sep):
        # a cover note above the first forwarded email ("FYI, three more") is not an inquiry
        keyed = False
        for line in blocks[0]:
            m = KEYLINE.match(line)
            if m and (field_for(m.group(1)) or header_kind(m.group(1), m.group(2))):
                keyed = True
                break
        if not keyed:
            blocks = blocks[1:]
    any_key = False
    for line in lines:
        m = KEYLINE.match(line)
        if m and field_for(m.group(1)):
            any_key = True
            break
    if not has_sep and not any_key:
        # Plain messages with no labels: one inquiry per blank-line-separated paragraph.
        blocks, chunk = [], []
        for line in lines:
            if line.strip():
                chunk.append(line)
            elif chunk:
                blocks.append(chunk)
                chunk = []
        if chunk:
            blocks.append(chunk)
    rows = []
    for b in blocks:
        for row in _parse_block(b):
            row["id"] = row["id"] or str(len(rows) + 1)
            rows.append(row)
    return rows


def parse_inquiries(raw, force_csv=False):
    raw = normalize(raw)
    delim = csv_delimiter(raw)
    if delim or force_csv:
        return load_csv_text(raw, delim or ",")
    return load_text_text(raw)


def load_file(path):
    with open(path, encoding="utf-8-sig") as f:
        raw = f.read()
    return parse_inquiries(raw, force_csv=path.lower().endswith(".csv"))


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def state_of(location):
    m = re.search(r",\s*([A-Z]{2})\s*$", location or "")
    return m.group(1) if m else None


def score_all(rows, vendor_name, category, states):
    sh = [shingles(r["message"]) for r in rows]
    vendor_re = None
    if vendor_name.strip():
        vendor_re = re.compile(r"(^|[^A-Za-z0-9_])" + re.escape(vendor_name.strip()) + r"(?![A-Za-z0-9_])", re.I)
    results = []
    for idx, r in enumerate(rows):
        msg = r["message"]
        low = msg.lower()
        hits = []

        email = r["email"].lower()
        domain = email.split("@")[-1] if "@" in email else ""
        if domain in DISPOSABLE_DOMAINS:
            hits.append(("disposable_email", domain))
        if PHONE_IN_WORDS.search(msg):
            hits.append(("phone_in_words", None))
        if any(p in low for p in PAYMENT_SCAM):
            hits.append(("payment_scam", next(p for p in PAYMENT_SCAM if p in low)))
        if any(p in low for p in OFF_PLATFORM):
            hits.append(("off_platform", next(p for p in OFF_PLATFORM if p in low)))

        if any(p in low for p in SOFTWARE_REQUEST):
            hits.append(("software_request", next(p for p in SOFTWARE_REQUEST if p in low)))
        local = email.split("@")[0] if "@" in email else ""
        if re.search(r"\d{4,}", local, re.A):
            hits.append(("numeric_email", None))

        dups = [rows[j]["id"] for j in range(len(rows))
                if j != idx and jaccard(sh[idx], sh[j]) >= 0.5]
        if dups:
            hits.append(("duplicate_text", "matches #" + ", #".join(dups)))

        other = OTHER_CATEGORY_WORDS.get(category, [])
        wrong = [w.strip() for w in other if w in low + " "]
        if wrong:
            hits.append(("wrong_category", ", ".join(wrong)))

        wd = parse_date(r["wedding_date"])
        rcv = parse_received(r["received_at"])
        if wd and rcv and wd < rcv:
            hits.append(("date_in_past", r["wedding_date"]))
        if wd:
            mentioned = months_mentioned(msg)
            if mentioned and wd.month not in mentioned:
                hits.append(("date_mismatch", "form says " + MONTHS[wd.month - 1]
                             + ", message says " + "/".join(MONTHS[m - 1] for m in sorted(mentioned))))

        budget_low = r["budget"].lower()
        if any(p in low for p in MONEY_BAIT) or budget_low in ("no limit", "unlimited", "no budget"):
            hits.append(("money_bait", None))

        labelled = r.get("labelled", True)
        if labelled and not r["email"] and not r["phone"]:
            hits.append(("no_contact", None))

        basics = ["wedding_date", "location", "guest_count", "budget"]
        missing = [b for b in basics if not r[b]]
        if not labelled:
            pass  # plain pasted message: the form fields were never there to check
        elif len(missing) >= 3:
            hits.append(("missing_most", ", ".join(m.replace("_", " ") for m in missing)))
        elif len(missing) == 2:
            hits.append(("missing_some", ", ".join(m.replace("_", " ") for m in missing)))
        elif not missing:
            hits.append(("complete_details", None))

        opener = low.strip()[:40]
        if any(opener.startswith(g) for g in GENERIC_OPENERS):
            hits.append(("generic_greeting", None))
        if any(p in low for p in TEMPLATE_PHRASES):
            hits.append(("template_phrasing", next(p for p in TEMPLATE_PHRASES if p in low)))

        if len(re.findall(r"\S+", msg)) < 15:
            hits.append(("very_short", None))

        st = state_of(r["location"])
        if states and st and st not in states:
            hits.append(("out_of_area", st))

        if vendor_re and vendor_re.search(msg):
            hits.append(("names_vendor", None))
        named_place = (r["location"] or "").count(",") >= 2
        if named_place or any(p in low for p in SPECIFIC_REFERENCES):
            hits.append(("specific_reference", None))

        score = sum(WEIGHTS[k] for k, _ in hits)
        if score >= FAKE_AT:
            label = "Likely fake"
        elif score <= REAL_AT:
            label = "Looks real"
        else:
            label = "Unclear"
        results.append({**r, "score": score, "label": label,
                        "signals": [{"signal": k, "weight": WEIGHTS[k], "label": LABELS[k], "detail": d}
                                    for k, d in hits]})
    return results


# ---------------------------------------------------------------------------
# Costs and reply drafts
# ---------------------------------------------------------------------------

def parse_spend(items):
    spend = {}
    for it in items or []:
        if "=" not in it:
            sys.exit("--spend must look like 'The Knot=450'")
        k, v = it.split("=", 1)
        spend[canon_source(k) or "Unknown"] = float(v.strip().replace("$", "").replace(",", ""))
    return spend


def src_key(r):
    return r["source"] or "Unknown"


def summary(results, spend):
    """Headline numbers. Mirrors CullScorer.summary in site/index.html."""
    real = sum(r["label"] == "Looks real" for r in results)
    unclear = sum(r["label"] == "Unclear" for r in results)
    fake = sum(r["label"] == "Likely fake" for r in results)
    total_spend = sum(spend.values()) if spend else None
    paid = [r for r in results if src_key(r) in spend]
    paid_real = sum(r["label"] == "Looks real" for r in paid)
    paid_unclear = sum(r["label"] == "Unclear" for r in paid)
    return {
        "total": len(results), "real": real, "unclear": unclear, "fake": fake,
        "spend": total_spend, "paid": len(paid), "paid_real": paid_real,
        "per_inquiry": (total_spend / len(paid)) if total_spend is not None and paid else None,
        "per_real": (total_spend / paid_real) if total_spend is not None and paid_real else None,
        "per_real_if_unclear_real": (total_spend / (paid_real + paid_unclear))
        if total_spend is not None and paid_unclear else None,
    }


def cost_table(results, spend):
    rows = []
    for source in sorted({src_key(r) for r in results} | set(spend)):
        rs = [r for r in results if src_key(r) == source]
        real = sum(r["label"] == "Looks real" for r in rs)
        unclear = sum(r["label"] == "Unclear" for r in rs)
        fake = sum(r["label"] == "Likely fake" for r in rs)
        cost = spend.get(source)
        rows.append({
            "source": source, "total": len(rs), "real": real, "unclear": unclear, "fake": fake,
            "spend": cost,
            "per_inquiry": (cost / len(rs)) if cost is not None and rs else None,
            "per_real": (cost / real) if cost is not None and real else None,
            "per_real_if_unclear_real": (cost / (real + unclear)) if cost is not None and (real + unclear) else None,
        })
    return rows


def money(x):
    if x is None:
        return "n/a"
    q = Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return "${:,.2f}".format(q)


def money0(x):
    """Whole dollars when the amount is whole ($579), cents otherwise."""
    if x is None:
        return "n/a"
    return "${:,.0f}".format(x) if float(x).is_integer() else money(x)


def nice_date(s):
    d = parse_date(s)
    return "{} {}, {}".format(MONTHS[d.month - 1], d.day, d.year) if d else None


def short_date(s):
    d = parse_date(s)
    return "{} {}, {}".format(MONTHS[d.month - 1][:3], d.day, d.year) if d else None


def draft_reply(r, vendor_name):
    first = re.split(r"\s+", r["name"].strip())[0] if r["name"].strip() else "there"
    when = nice_date(r["wedding_date"])
    place = r["location"].split(",")[0].strip() if r["location"] else ""
    lines = ["Hi " + first + ","]
    opener = "Thanks for reaching out"
    if when and place:
        opener += " about your " + when + " wedding at " + place + "."
    elif when:
        opener += " about your " + when + " wedding."
    else:
        opener += "."
    lines.append(opener + " [Check your calendar and say whether the date is open.]")
    if r["guest_count"]:
        lines.append("With around " + r["guest_count"] + " guests, [one line on the coverage you'd suggest].")
    lines.append("I'd love to hear a little more about what you two have in mind. Would a 15 minute call this week suit you? "
                 "[Add two times that work for you.]")
    lines.append("Talk soon,\n" + (vendor_name or "[Your name]"))
    return "\n\n".join(lines)


# ---------------------------------------------------------------------------
# HTML report in the Contact Sheet style (design/DESIGN.md).
# The in-browser audit on site/index.html renders the same markup.
# ---------------------------------------------------------------------------

def e(s):
    return html.escape(str(s if s is not None else ""))


VERDICT = {"Looks real": "real", "Unclear": "check", "Likely fake": "fake"}
GROUP_TITLE = {"Looks real": "Circled: looks real", "Unclear": "Question mark: unclear",
               "Likely fake": "Crossed out: likely fake"}
GROUP_NOTE = {"Looks real": "Reply to these first.",
              "Unclear": "Worth a quick personal check before you spend time on a reply.",
              "Likely fake": "Each one shows the signs that put it here. A real couple can trip a sign, so skim before you delete."}

MARK = {
    "real": '<svg class="mark" viewBox="0 0 100 70" preserveAspectRatio="none" aria-hidden="true" focusable="false"><path d="M14 40 C 8 18, 36 5, 60 6 C 86 8, 98 24, 94 42 C 89 60, 56 68, 30 63 C 10 58, 3 44, 10 28 C 14 20, 22 14, 30 11" vector-effect="non-scaling-stroke"/></svg>',
    "fake": '<svg class="mark" viewBox="0 0 100 70" preserveAspectRatio="none" aria-hidden="true" focusable="false"><path d="M10 8 C 35 26, 62 46, 92 64 M 90 6 C 62 26, 36 46, 8 63" vector-effect="non-scaling-stroke"/></svg>',
    "check": '<svg class="mark" viewBox="0 0 100 70" preserveAspectRatio="none" aria-hidden="true" focusable="false"><path d="M78 20 C 78 10, 94 8, 94 19 C 94 27, 86 28, 86 35 M 86 43 L 86 44" vector-effect="non-scaling-stroke"/></svg>',
}
ICON = {
    "real": '<svg class="ico" viewBox="0 0 26 22" aria-hidden="true" focusable="false"><ellipse cx="13" cy="11" rx="11" ry="8.5" transform="rotate(-8 13 11)"/></svg>',
    "check": '<svg class="ico" viewBox="0 0 26 22" aria-hidden="true" focusable="false"><path d="M8 7 C 8 2, 18 1, 18 7 C 18 11, 13 11, 13 15 M13 19.5 L13 20"/></svg>',
    "fake": '<svg class="ico" viewBox="0 0 26 22" aria-hidden="true" focusable="false"><path d="M4 3 L 22 19 M 22 3 L 4 19"/></svg>',
}
STRIKE = '<svg class="strike" viewBox="0 0 100 20" preserveAspectRatio="none" aria-hidden="true" focusable="false"><path d="M2 14 C 30 9, 60 7, 98 4" vector-effect="non-scaling-stroke"/></svg>'
RING_BIG = '<svg class="ring" viewBox="0 0 100 70" preserveAspectRatio="none" aria-hidden="true" focusable="false"><path d="M14 40 C 8 18, 36 5, 60 6 C 86 8, 98 24, 94 42 C 89 60, 56 68, 30 63 C 10 58, 3 44, 10 28 C 14 20, 22 14, 30 11" vector-effect="non-scaling-stroke"/></svg>'
LOGO_RING = '<svg viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true" focusable="false"><path d="M8 22 C 6 8, 40 3, 64 4 C 88 6, 98 14, 94 26 C 88 36, 50 39, 24 35 C 8 32, 4 24, 12 14" vector-effect="non-scaling-stroke"/></svg>'

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..800'
         '&family=DM+Mono:wght@400;500&family=Permanent+Marker&display=swap">')

# Report styles. The same rules (same class names) live in site/index.html.
REPORT_CSS = r"""
:root{color-scheme:light dark;--bg:#F3EFE6;--card:#FBF9F4;--ink:#17140F;--ink2:#5B554A;--rule:#D6CFBF;--film:#1A1815;--frame:#FBF9F4;--edge:#E3A33F;--hole:#F3EFE6;--mark:#C8321E;--btn:#17140F;--btn-ink:#FBF9F4;
--sans:'Archivo',system-ui,-apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;--mono:'DM Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;--gut:clamp(16px,4vw,56px)}
@media (prefers-color-scheme:dark){:root{--bg:#11100E;--card:#221F1A;--ink:#EEE8DC;--ink2:#A69E90;--rule:#38332C;--film:#030303;--frame:#34302A;--edge:#E8A845;--hole:#4A443B;--mark:#FF6B50;--btn:#EEE8DC;--btn-ink:#11100E}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:400 16px/1.6 var(--sans);overflow-x:hidden}
a{color:inherit;text-decoration-color:var(--mark);text-decoration-thickness:1.5px;text-underline-offset:3px}
:focus-visible{outline:2px solid var(--mark);outline-offset:3px}
.sr{position:absolute!important;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
.wrap{max-width:1200px;margin:0 auto;padding:0 var(--gut)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:48px;font:500 13px/1 var(--mono);letter-spacing:.06em;text-transform:uppercase;background:var(--btn);color:var(--btn-ink);border:1.5px solid var(--btn);border-radius:2px;padding:14px 18px;text-decoration:none;cursor:pointer;white-space:nowrap}
.btn.ghost{background:transparent;color:var(--ink);border-color:var(--ink)}
.btn.sm{min-height:40px;padding:10px 12px;font-size:12px}
.kick{font:500 12px/1.4 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--ink2);margin:0 0 12px}
.bar{border-bottom:1px solid var(--rule)}
.topbar{display:flex;align-items:center;justify-content:space-between;gap:16px;padding-top:16px;padding-bottom:16px}
.logo{font-weight:800;font-stretch:118%;font-size:22px;letter-spacing:-.01em;position:relative;padding:2px 8px;text-decoration:none;color:var(--ink)}
.logo svg{position:absolute;inset:-6px -8px;width:calc(100% + 16px);height:calc(100% + 12px);overflow:visible;fill:none;stroke:var(--mark);stroke-width:2.2;stroke-linecap:round}
.au{padding:clamp(20px,4vw,48px) 0 48px}
.au h1{font-weight:800;font-stretch:112%;font-size:clamp(30px,4.4vw,52px);line-height:1;letter-spacing:-.025em;margin:20px 0 6px}
.au-meta{color:var(--ink2);margin:0 0 4px}
.au-head{background:var(--film);color:var(--edge);font:500 11px/1.4 var(--mono);letter-spacing:.12em;text-transform:uppercase;padding:10px 14px;display:flex;justify-content:space-between;gap:6px 16px;flex-wrap:wrap;border-radius:2px}
.sample{font:400 13px/1.55 var(--mono);color:var(--ink2);border:1px dashed var(--ink2);padding:10px 12px;margin:16px 0 0}
.big{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.25fr) minmax(0,1fr);gap:clamp(16px,3vw,40px);margin:32px 0 8px;align-items:end}
.big.nospend{grid-template-columns:minmax(0,1fr)}
.au-note{font-size:14px;line-height:1.5;color:var(--ink2);margin:16px 0 0;max-width:72ch}
.num{position:relative;min-width:0}
.num .k{font:500 12px/1.4 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--ink2);display:block;margin-bottom:10px}
.num .v{font-weight:800;font-stretch:115%;font-size:clamp(46px,6.6vw,88px);line-height:.95;letter-spacing:-.035em;position:relative;display:inline-block;font-variant-numeric:tabular-nums}
.num .v.dim{color:var(--ink2)}
.num .v.empty{color:var(--ink2);font-size:clamp(28px,3.2vw,40px);letter-spacing:-.01em}
.num .s{font-size:14px;line-height:1.5;color:var(--ink2);display:block;margin-top:12px}
.strike{position:absolute;left:-4%;top:44%;width:108%;height:24px;overflow:visible;fill:none;stroke:var(--mark);stroke-width:3;stroke-linecap:round}
.ring{position:absolute;left:-26px;top:-16px;width:calc(100% + 48px);height:calc(100% + 30px);overflow:visible;fill:none;stroke:var(--mark);stroke-width:2.6;stroke-linecap:round;pointer-events:none}
.count{display:grid;gap:10px;margin:0;padding:0;list-style:none}
.count li{display:grid;grid-template-columns:30px 44px 1fr;align-items:center;gap:8px;font-size:15px}
.count b{font-weight:800;font-stretch:112%;font-size:26px;font-variant-numeric:tabular-nums}
.ico{width:26px;height:22px;overflow:visible;fill:none;stroke:var(--mark);stroke-width:2.4;stroke-linecap:round}
.sheet{background:var(--film);padding:22px 12px;position:relative;border-radius:2px;margin:32px 0 0}
.sheet::before,.sheet::after{content:"";position:absolute;left:10px;right:10px;height:7px;background:repeating-linear-gradient(90deg,var(--hole) 0 9px,transparent 9px 20px);opacity:.92}
.sheet::before{top:7px}.sheet::after{bottom:7px}
.edge{font:500 10px/1.3 var(--mono);letter-spacing:.12em;color:var(--edge);text-transform:uppercase;display:flex;justify-content:space-between;gap:12px;padding:0 4px;margin:0 0 8px;white-space:nowrap;overflow:hidden}
.edge span{overflow:hidden;text-overflow:ellipsis}
.edge.b{margin:4px 0 0}
.frames{list-style:none;margin:0;padding:6px 4px 22px;display:grid;grid-template-columns:repeat(auto-fill,minmax(100px,1fr));gap:24px 10px}
.fr{position:relative;background:var(--frame);color:var(--ink);aspect-ratio:3/2.4;padding:7px 8px 6px;display:flex;flex-direction:column;min-width:0}
.fr a{position:absolute;inset:0;z-index:1}
.fr .who{font:500 10px/1.2 var(--mono);letter-spacing:.04em;text-transform:uppercase;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fr .nm{font:600 12.5px/1.15 var(--sans);margin-top:auto;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.fr .dt{font:400 10px/1.3 var(--mono);color:var(--ink2);margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fr .no{position:absolute;bottom:-18px;left:0;font:500 10px/1 var(--mono);color:var(--edge);letter-spacing:.08em}
.mark{position:absolute;inset:-6px;width:calc(100% + 12px);height:calc(100% + 12px);overflow:visible;pointer-events:none;fill:none;stroke:var(--mark);stroke-width:2.6;stroke-linecap:round}
.plat-wrap{overflow-x:auto;margin-top:32px}
.plat{width:100%;border-collapse:collapse;font-size:15px;min-width:300px}
.plat caption{text-align:left;font:500 12px/1.4 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--ink2);padding-bottom:8px}
.plat th{font:500 11px/1.3 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--ink2);text-align:left;padding:8px 10px 8px 0;border-bottom:1.5px solid var(--ink);vertical-align:bottom}
.plat tbody th{font:inherit;text-transform:none;letter-spacing:0;color:inherit;border-bottom:1px solid var(--rule);padding:11px 10px 11px 0;font-weight:600;vertical-align:top}
.plat td{padding:11px 10px 11px 0;border-bottom:1px solid var(--rule);font-variant-numeric:tabular-nums;vertical-align:top}
.plat .r{text-align:right}
.plat td b{font-weight:700}
.plat small{display:block;color:var(--ink2);font-size:12.5px}
.group{margin-top:48px}
.group h2{display:flex;align-items:center;gap:10px;font-weight:800;font-stretch:112%;font-size:clamp(24px,2.8vw,34px);line-height:1.05;letter-spacing:-.02em;margin:0 0 6px}
.group > p{color:var(--ink2);margin:0 0 16px;max-width:70ch}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px}
.nt{border:1px solid var(--rule);background:var(--card);padding:14px 16px;min-width:0;scroll-margin-top:24px}
.nt:target{outline:2px solid var(--mark);outline-offset:2px}
.nt .h{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font:500 11px/1.4 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--ink2)}
.nt .h b{color:var(--mark);font-weight:500;white-space:nowrap}
.nt h3{font-weight:700;font-stretch:106%;font-size:18px;line-height:1.2;margin:6px 0 2px;overflow-wrap:anywhere}
.nt .m{font-size:13.5px;color:var(--ink2);margin:0 0 10px}
.nt ul{margin:0;padding:0;list-style:none;display:grid;gap:5px}
.nt li{font:400 12.5px/1.45 var(--mono);display:grid;grid-template-columns:30px 1fr;gap:4px}
.nt li .w{color:var(--mark);font-weight:500}
.nt li .w.neg{color:var(--ink2)}
.nt li span{overflow-wrap:anywhere}
.nt details{margin-top:10px;font-size:14px}
.nt summary{cursor:pointer;font:500 11px/1.4 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--ink2);padding:4px 0}
.nt blockquote{margin:6px 0 0;padding:0 0 0 10px;border-left:2px solid var(--rule);white-space:pre-wrap;overflow-wrap:anywhere}
.drafts{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px;margin-top:16px}
.mailbox{background:var(--card);border:1.5px solid var(--ink);padding:16px 18px;font-size:15px;line-height:1.55;min-width:0}
.mailbox .meta{font:500 11px/1.4 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--ink2);border-bottom:1px solid var(--rule);padding-bottom:8px;margin-bottom:12px;display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}
.mailbox p{margin:0 0 10px;white-space:pre-wrap;overflow-wrap:anywhere}
.rubric-wrap{overflow-x:auto}
.rubric{width:100%;border-collapse:collapse;font-size:14.5px;margin-top:12px}
.rubric th{font:500 11px/1.3 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--ink2);text-align:left;padding:8px 12px 8px 0;border-bottom:1.5px solid var(--ink)}
.rubric td{padding:9px 12px 9px 0;border-bottom:1px solid var(--rule);vertical-align:top}
.rubric td.p{font:500 13px var(--mono);color:var(--mark);white-space:nowrap}
.rubric td.p.neg{color:var(--ink2)}
.fine{font:400 12.5px/1.6 var(--mono);color:var(--ink2);margin-top:40px;border-top:1px solid var(--rule);padding-top:16px}
.fine ul{margin:0;padding-left:18px}
.foot{padding-top:20px;padding-bottom:28px;border-top:1px solid var(--rule);font:400 12px/1.5 var(--mono);color:var(--ink2);display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
@media (max-width:760px){.big{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.big .count{grid-column:1/-1}}
@media (max-width:480px){.big{grid-template-columns:minmax(0,1fr)}.ring{left:-10px;top:-12px;width:calc(100% + 24px);height:calc(100% + 24px)}.au-head span:nth-child(2),.sheet>.edge:first-child span:nth-child(2),.plat .hide{display:none}.plat{min-width:0}.frames{grid-template-columns:repeat(3,minmax(0,1fr));gap:24px 8px}.fr .nm{font-size:12px}}
@media print{:root{--bg:#fff;--card:#fff;--frame:#fff;--film:#1A1815}body{background:#fff}.topbar .btn,.no-print{display:none!important}.nt details{display:none}.nt,.mailbox{break-inside:avoid}}
"""


def platform_short(source):
    return {"The Knot": "Knot", "WeddingWire": "WeddingWire", "Website form": "Website", "Unknown": "Not given",
            "Here Comes The Guide": "HCTG"}.get(source or "Unknown", source or "Not given")


def platform_name(source):
    return "Platform not given" if (source or "Unknown") == "Unknown" else source


def short_name(n):
    n = (n or "").strip()
    if not n:
        return "No name"
    p = n.split()
    if len(p) > 2:
        return " ".join(n.replace(" and ", " & ").split()[:3])
    if len(p) == 2:
        return p[0] + " " + p[1][0] + "."
    return p[0]


def frame_no(r, i):
    rid = str(r["id"])
    return rid if len(rid) <= 4 else str(i + 1)


def reason_items(r):
    out = []
    for s in r["signals"]:
        w = ("+" if s["weight"] > 0 else "−") + str(abs(s["weight"]))
        out.append('<li><span class="w' + ("" if s["weight"] > 0 else " neg") + '">' + w + '</span><span>'
                   + e(s["label"]) + (": " + e(s["detail"]) if s["detail"] else "") + "</span></li>")
    return "".join(out) or '<li><span class="w neg">0</span><span>No warning signs</span></li>'


def group_order(results, label):
    group = [(i, r) for i, r in enumerate(results) if r["label"] == label]
    rev = label == "Likely fake"
    return sorted(group, key=lambda t: ((-t[1]["score"]) if rev else t[1]["score"], t[1]["received_at"]))


def render_report_body(results, spend, opts):
    """The report itself (no <html> shell). opts: title, vendor_label, category, states, period, sample, drafts, vendor_name."""
    s = summary(results, spend)
    out = []
    w = out.append
    states = ", ".join(sorted(opts.get("states") or [])) or "all areas"
    w('<div class="au-head"><span>Roll ' + str(s["total"]) + " · " + e(opts["title"]) + "</span><span>"
      + e(opts["vendor_label"]) + " · " + e(opts["category"]) + " · " + e(states) + "</span><span>"
      + e(opts["period"]) + "</span></div>")
    if opts.get("sample"):
        w('<p class="sample">Sample report. Every inquiry, name, email and phone number below is invented to show what an audit '
          "looks like. Emails use reserved example domains and phones use the 555-01xx range set aside for fiction, except the "
          "throwaway-inbox examples. The vendor is fictional too.</p>")
    w('<h1>' + e(opts["title"]) + "</h1>")
    w('<p class="au-meta">' + e(opts["vendor_label"]) + " · " + e(opts["category"]) + " · " + e(opts["period"]) + " · "
      + str(s["total"]) + " inquiries reviewed</p>")

    counts = ('<ul class="count" aria-label="Results">'
              + "<li>" + ICON["real"] + "<b>" + str(s["real"]) + "</b><span>look real</span></li>"
              + "<li>" + ICON["check"] + "<b>" + str(s["unclear"]) + "</b><span>unclear, worth a quick check</span></li>"
              + "<li>" + ICON["fake"] + "<b>" + str(s["fake"]) + "</b><span>likely fake</span></li></ul>")
    if spend:
        alt = (" (" + money(s["per_real_if_unclear_real"]) + " if every unclear one is real)") if s["per_real_if_unclear_real"] is not None else ""
        w('<div class="big">'
          '<div class="num"><span class="k">What the platforms quote</span><span class="v dim">' + money(s["per_inquiry"]) + STRIKE
          + '</span><span class="s">per inquiry: ' + money0(s["spend"]) + " ÷ " + str(s["paid"]) + "</span></div>"
          '<div class="num"><span class="k">What a real lead cost you</span><span class="v">' + money(s["per_real"])
          + (RING_BIG if s["per_real"] is not None else "") + '</span><span class="s">per real lead: ' + money0(s["spend"]) + " ÷ "
          + str(s["paid_real"]) + alt + "</span></div>" + counts + "</div>")
    else:
        w('<div class="big nospend">' + counts + "</div>")

    unl = sum(1 for r in results if not r.get("labelled", True))
    if unl:
        w('<p class="au-note">' + (str(unl) + " of these were" if unl > 1 else "One of these was")
          + " pasted as a plain message with no form fields, so the missing-details and no-contact checks were skipped for "
          + ("them" if unl > 1 else "it") + ".</p>")

    # contact sheet
    w('<figure class="sheet" aria-labelledby="sheet-cap"><div class="edge"><span id="sheet-cap">All '
      + str(s["total"]) + ' inquiries, in order of arrival</span><span aria-hidden="true">Cull ' + str(s["total"])
      + '</span></div><ol class="frames">')
    for i, r in enumerate(results):
        v = VERDICT[r["label"]]
        no = frame_no(r, i)
        w('<li class="fr"><a href="#q' + e(no) + '"><span class="sr">Frame ' + e(no) + ", " + e(r["name"] or "no name")
          + ": " + e(r["label"]) + '</span></a><span class="who" aria-hidden="true">' + e(platform_short(r["source"]))
          + '</span><span class="nm" aria-hidden="true">' + e(short_name(r["name"])) + '</span><span class="dt" aria-hidden="true">'
          + e(short_date(r["wedding_date"]) or "No date") + "</span>" + MARK[v] + '<span class="no" aria-hidden="true">' + e(no)
          + "A</span></li>")
    w('</ol><div class="edge b" aria-hidden="true"><span>&#9675; looks real</span><span>? unclear</span><span>&#10005; likely fake</span></div></figure>')

    # by platform
    w('<div class="plat-wrap" role="region" aria-label="By platform" tabindex="0"><table class="plat"><caption>By platform</caption><thead><tr><th scope="col">Platform</th>'
      '<th scope="col" class="r">Inquiries</th><th scope="col" class="r">Real</th><th scope="col" class="r' + (' hide' if spend else '') + '">Unclear</th>'
      '<th scope="col" class="r' + (' hide' if spend else '') + '">Likely fake</th>')
    if spend:
        w('<th scope="col" class="r hide">Spend</th><th scope="col" class="r hide">Per inquiry</th><th scope="col" class="r">Per real lead</th>')
    hide = ' hide' if spend else ''
    w("</tr></thead><tbody>")
    for c in cost_table(results, spend):
        w('<tr><th scope="row">'
          + e(platform_name(c["source"])) + '</th><td class="r">' + str(c["total"]) + '</td><td class="r">' + str(c["real"])
          + '</td><td class="r' + hide + '">' + str(c["unclear"]) + '</td><td class="r' + hide + '">' + str(c["fake"]) + "</td>")
        if spend:
            per_real = "<b>" + money(c["per_real"]) + "</b>"
            if c["unclear"] and c["per_real_if_unclear_real"] is not None and c["spend"] is not None:
                per_real += "<small>" + money(c["per_real_if_unclear_real"]) + " if unclear are real</small>"
            w('<td class="r hide">' + money(c["spend"]) + '</td><td class="r hide">' + money(c["per_inquiry"]) + '</td><td class="r">'
              + per_real + "</td>")
        w("</tr>")
    w("</tbody></table></div>")

    # groups
    for label in ("Looks real", "Unclear", "Likely fake"):
        group = group_order(results, label)
        if not group:
            continue
        v = VERDICT[label]
        w('<section class="group" aria-labelledby="g-' + v + '"><h2 id="g-' + v + '">' + ICON[v] + e(GROUP_TITLE[label])
          + " (" + str(len(group)) + ")</h2><p>" + e(GROUP_NOTE[label]) + '</p><div class="cards">')
        for i, r in group:
            no = frame_no(r, i)
            meta = [platform_name(r["source"]), "wedding " + (short_date(r["wedding_date"]) or r["wedding_date"] or "date not given")]
            if r["received_at"]:
                meta.append("received " + r["received_at"])
            w('<article class="nt" id="q' + e(no) + '"><div class="h"><span>Frame ' + e(no) + "A · score "
              + ("+" if r["score"] > 0 else "") + str(r["score"]) + "</span><b>" + e(r["label"]) + "</b></div><h3>"
              + e(r["name"] or "No name given") + '</h3><p class="m">' + e(" · ".join(meta)) + "</p><ul>" + reason_items(r)
              + "</ul><details><summary>Read the message</summary><blockquote>" + e(r["message"] or "(no message)")
              + "</blockquote></details></article>")
        w("</div></section>")

    real = [r for r in results if r["label"] == "Looks real"]
    if real and opts.get("drafts"):
        w('<section class="group" aria-labelledby="g-drafts"><h2 id="g-drafts">First-reply drafts for real leads</h2>'
          "<p>In the paid version these are written in your voice from your packages and come back to you to edit and send. "
          "This report uses a simple template so you can see the shape. Text in [brackets] is for you to fill in.</p>"
          '<div class="drafts">')
        for r in sorted(real, key=lambda r: r["received_at"])[: opts["drafts"]]:
            paras = draft_reply(r, opts.get("vendor_name")).split("\n\n")
            w('<div class="mailbox"><div class="meta"><span>To ' + e(r["name"] or "the couple") + " · via "
              + e(platform_name(r["source"])) + "</span><span>Draft</span></div>"
              + "".join("<p>" + e(p) + "</p>" for p in paras) + "</div>")
        w("</div></section>")

    w('<section class="group" aria-labelledby="g-how"><h2 id="g-how">How the score works</h2><p>Each warning sign adds points and '
      "each sign of a genuine couple takes points away. A score of " + str(FAKE_AT) + " or more is marked likely fake, "
      + str(REAL_AT) + " or less looks real, and anything in between is unclear.</p>"
      '<div class="rubric-wrap" role="region" aria-label="Scoring rules" tabindex="0"><table class="rubric"><thead><tr><th scope="col">Signal</th><th scope="col">Points</th>'
      '<th scope="col">What it means</th></tr></thead><tbody>')
    for k, wt, lab, expl in RUBRIC:
        w("<tr><td>" + e(lab) + '</td><td class="p' + ("" if wt > 0 else " neg") + '">' + ("+" if wt > 0 else "−")
          + str(abs(wt)) + "</td><td>" + e(expl) + "</td></tr>")
    w("</tbody></table></div></section>")
    w('<div class="fine"><ul>'
      "<li>This is a screening score built from public warning signs. It is not proof that any inquiry is fake, and a real couple can trip a sign.</li>"
      "<li>If you ask a platform for credit, describe the problem in the platform's own terms (duplicate, unreachable contact, wrong service, outside your area). Don't call a person a fake.</li>"
      "<li>Cost per real lead counts only the paid platforms entered. It does not tell you how many leads became bookings.</li>"
      "</ul></div>")
    return "\n".join(out)


def render_html(results, spend, args):
    opts = {"title": args.title, "vendor_label": args.vendor_label, "category": args.category,
            "states": args.states_set, "period": args.period, "sample": args.sample, "drafts": args.drafts,
            "vendor_name": args.vendor_name}
    desc = "A lead audit: every inquiry marked looks real, unclear or likely fake, with the reasons, and the cost per real lead."
    out = ["<!doctype html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           '<meta name="color-scheme" content="light dark">',
           "<title>" + e(args.title) + " · Cull</title>",
           '<meta name="description" content="' + e(desc) + '">',
           '<meta name="robots" content="' + ("index" if args.sample else "noindex") + '">',
           '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 64 64%22%3E%3Crect width=%2264%22 height=%2264%22 rx=%228%22 fill=%22%231A1815%22/%3E%3Cpath d=%22M44 20a16 16 0 1 0 0 24%22 fill=%22none%22 stroke=%22%23FBF9F4%22 stroke-width=%227%22 stroke-linecap=%22round%22/%3E%3Cellipse cx=%2232%22 cy=%2232%22 rx=%2226%22 ry=%2221%22 fill=%22none%22 stroke=%22%23E0472F%22 stroke-width=%223.5%22 transform=%22rotate(-10 32 32)%22/%3E%3C/svg%3E">',
           FONTS, "<style>" + REPORT_CSS + "</style>", "</head>", "<body>"]
    if args.site_chrome:
        out.append('<header class="bar"><div class="wrap topbar"><a class="logo" href="./">Cull' + LOGO_RING
                   + '<span class="sr"> home</span></a><a class="btn sm" href="./#audit">Run your own audit, free</a></div></header>')
    out.append('<main class="wrap au">')
    out.append(render_report_body(results, spend, opts))
    out.append("</main>")
    out.append('<footer class="wrap foot"><span>Cull · independent lead audits for wedding pros</span>'
               "<span>Not affiliated with The Knot, WeddingWire or any lead platform</span></footer>")
    out.append("</body></html>")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Audit-ready email (fills email/audit-ready.html)
# ---------------------------------------------------------------------------

EMAIL_GLYPH = {"real": "&#9675;", "check": "?", "fake": "&#10005;"}


def email_strip(results, dark=False):
    """Table rows of small frames, 10 per row, for the audit-ready email."""
    cells = []
    for i, r in enumerate(results):
        v = VERDICT[r["label"]]
        no = frame_no(r, i)
        cells.append('<td class="cs-cell" width="10%" align="center" valign="top" style="padding:0 2px 6px 2px;">'
                     '<div class="cs-frame" style="background-color:#FBF9F4;color:#C8321E;font-family:Arial,Helvetica,sans-serif;'
                     'font-size:16px;line-height:26px;height:26px;font-weight:bold;" title="' + e(r["label"]) + '">'
                     + EMAIL_GLYPH[v] + '</div><div style="font-family:\'Courier New\',Courier,monospace;font-size:9px;'
                     'line-height:12px;color:#E3A33F;padding-top:2px;">' + e(no) + "A</div></td>")
    while len(cells) % 10:
        cells.append('<td width="10%" style="padding:0 2px 6px 2px;">&nbsp;</td>')
    rows = ["<tr>" + "".join(cells[i:i + 10]) + "</tr>" for i in range(0, len(cells), 10)]
    return "\n".join(rows)


def render_email(template, results, spend, args):
    s = summary(results, spend)
    if spend and s["per_real"] is not None:
        cost_line = (money(s["per_real"]) + " per real lead, against " + money(s["per_inquiry"])
                     + " per inquiry, the number the platforms quote")
    elif spend:
        cost_line = "No inquiries from the paid platforms looked real this period"
    else:
        cost_line = ""
    vals = {
        "first_name": e(args.email_first_name or args.vendor_name or "there"),
        "vendor_label": e(args.vendor_label), "period": e(args.period),
        "total": str(s["total"]), "real": str(s["real"]), "unclear": str(s["unclear"]), "fake": str(s["fake"]),
        "cost_per_real": money(s["per_real"]), "cost_per_inquiry": money(s["per_inquiry"]),
        "total_spend": money0(s["spend"]), "cost_line": e(cost_line),
        "contact_strip": email_strip(results),
        "report_link": e(args.report_link or "{{report_link}}"),
    }
    out = re.sub(r"<!--\s*Cull:.*?-->\n?", "", template, count=1, flags=re.S)  # drop the instructions comment
    if not cost_line:
        out = re.sub(r"<!--IF:spend-->.*?<!--END:spend-->", "", out, flags=re.S)
    out = out.replace("<!--IF:spend-->", "").replace("<!--END:spend-->", "")
    for k, v in vals.items():
        out = out.replace("{{" + k + "}}", v)
    return out


def main():
    ap = argparse.ArgumentParser(description="Score wedding inquiries and write a Cull lead audit (HTML).")
    ap.add_argument("input", help="CSV export, or a .txt of pasted inquiries")
    ap.add_argument("-o", "--output", default="audit_report.html")
    ap.add_argument("--json", help="also write the scored inquiries to this JSON file")
    ap.add_argument("--vendor-name", default="", help="the first name couples would use, e.g. Dana")
    ap.add_argument("--vendor-label", default="", help="business name shown on the report")
    ap.add_argument("--category", default="photographer", choices=sorted(OTHER_CATEGORY_WORDS))
    ap.add_argument("--states", default="", help="comma-separated two-letter states you serve, e.g. OH,KY")
    ap.add_argument("--spend", action="append", help="platform spend for the period, e.g. 'The Knot=450' (repeatable)")
    ap.add_argument("--period", default="last 30 days")
    ap.add_argument("--title", default="Lead audit")
    ap.add_argument("--drafts", type=int, default=3, help="how many first-reply drafts to show")
    ap.add_argument("--sample", action="store_true", help="add the SAMPLE banner")
    ap.add_argument("--site-chrome", action="store_true", help="add the Cull top bar (for the copy on the website)")
    ap.add_argument("--email-out", help="also fill email/audit-ready.html with these results and write it here")
    ap.add_argument("--email-template", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "email", "audit-ready.html"))
    ap.add_argument("--email-first-name", default="", help="greeting name for the email (defaults to --vendor-name)")
    ap.add_argument("--report-link", default="", help="where the vendor can open the full report (for the email)")
    args = ap.parse_args()
    args.vendor_label = args.vendor_label or args.vendor_name or "Your business"

    rows = load_file(args.input)
    if not rows:
        sys.exit("No inquiries found in " + args.input)
    args.states_set = {s.strip().upper() for s in args.states.split(",") if s.strip()}
    results = score_all(rows, args.vendor_name, args.category.lower(), args.states_set)
    spend = parse_spend(args.spend)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(render_html(results, spend, args))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            sm = summary(results, spend)
            json.dump({"results": results, "summary": sm, "platforms": cost_table(results, spend),
                       "display": {k: money(sm[k]) for k in ("per_inquiry", "per_real", "per_real_if_unclear_real")}},
                      f, indent=2)
    if args.email_out:
        with open(args.email_template, encoding="utf-8") as f:
            tpl = f.read()
        with open(args.email_out, "w", encoding="utf-8") as f:
            f.write(render_email(tpl, results, spend, args))

    s = summary(results, spend)
    print("Scored {} inquiries: {} look real, {} unclear, {} likely fake. Report: {}".format(
        s["total"], s["real"], s["unclear"], s["fake"], args.output))


if __name__ == "__main__":
    main()
