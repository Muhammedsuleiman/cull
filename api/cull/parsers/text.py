"""Text helpers shared by the parsers: HTML to text, forwarded-message unwrapping, dates."""
from __future__ import annotations

import re
from email.utils import getaddresses, parsedate_to_datetime
from html.parser import HTMLParser

BLOCK = {"br", "p", "div", "tr", "td", "th", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "blockquote", "section", "hr"}
SKIP = {"script", "style", "head", "title"}


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs) -> None:  # noqa: ANN001
        if tag in SKIP:
            self.skip += 1
        elif tag in BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag in BLOCK:
            self.out.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.out.append(data)


def html_to_text(html: str) -> str:
    p = _Text()
    p.feed(html or "")
    p.close()
    lines = [re.sub(r"[ \t ]+", " ", ln).strip() for ln in "".join(p.out).split("\n")]
    text = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def body_text(text: str, html: str) -> str:
    t = (text or "").strip()
    if len(t) >= 20 or not html:
        return text or ""
    return html_to_text(html)


FORWARD_LINE = re.compile(
    r"^\s*(?:-{2,}\s*(?:forwarded message|original message)\s*-{2,}|-*\s*(?:forwarded message|original message)\s*-*|begin forwarded message:?)\s*$",
    re.I)
HEADER_LINE = re.compile(r"^\s*(from|date|sent|subject|to|cc|reply-to)\s*:\s*(.*)$", re.I)


def count_forwards(text: str) -> int:
    return sum(1 for ln in text.split("\n") if FORWARD_LINE.match(ln))


def unwrap_forward(text: str) -> tuple[str, dict[str, str]]:
    """If the text holds one forwarded email, return its body and its header lines (lowercased keys)."""
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        if FORWARD_LINE.match(ln):
            hdr: dict[str, str] = {}
            j = i + 1
            while j < len(lines):
                m = HEADER_LINE.match(lines[j])
                if m:
                    hdr.setdefault(m.group(1).lower(), m.group(2).strip())
                elif lines[j].strip() and hdr:
                    break
                elif lines[j].strip() and not hdr:
                    break
                j += 1
            return "\n".join(lines[j:]), hdr
    return text, {}


def split_from(value: str) -> tuple[str, str]:
    """'The Knot <leads@theknot.com>' -> ('The Knot', 'leads@theknot.com')."""
    pairs = getaddresses([value or ""])
    if not pairs:
        return "", ""
    name, addr = pairs[0]
    return name.strip().strip("\"'"), addr.strip().lower()


def iso_received(value: str) -> str:
    """An RFC 2822 date as 'YYYY-MM-DD HH:MM' in the sender's own zone; anything else unchanged
    (score.py reads Gmail and Outlook forward dates itself)."""
    v = (value or "").strip()
    if not v:
        return ""
    try:
        d = parsedate_to_datetime(v)
    except (TypeError, ValueError, IndexError):
        return v
    if d is None:
        return v
    return d.strftime("%Y-%m-%d %H:%M")
