"""Emails render with no placeholder left, and no em dashes reach any user-facing copy."""
from __future__ import annotations

import re

from cull import emails
from cull.ai.drafting import clean, load_prompt
from cull.config import KIT_DIR, get_settings


def test_templates_have_no_em_dashes_or_launch_date():
    for f in (KIT_DIR / "web" / "emails").glob("*.html"):
        s = f.read_text()
        assert "—" not in s, f.name
        assert "LAUNCH_DATE" not in s or f.name == "audit-ready.html", f.name


def test_kit_and_web_welcome_match():
    assert (KIT_DIR / "web/emails/welcome.html").read_text() == (KIT_DIR / "email/welcome.html").read_text()


def test_render_fills_everything():
    out = emails.render("magic-link.html", {"sign_in_link": "https://x", "minutes": "30"})
    assert "{{" not in out and "https://x" in out and get_settings().contact_email in out
    assert "Cull:" not in out  # the instructions comment is dropped


def test_draft_cleanup_removes_em_dashes():
    assert "—" not in clean("Hi Sam — thanks!")


def test_prompt_is_versioned_and_has_both_parts():
    system, user = load_prompt("draft_reply", "v1")
    assert "Never use em dashes" in system and "{{message}}" in user


def test_site_copy_has_no_em_dashes():
    for f in list((KIT_DIR / "web" / "app").rglob("*.tsx")) + list((KIT_DIR / "web" / "components").rglob("*.tsx")):
        assert "—" not in f.read_text(), f
