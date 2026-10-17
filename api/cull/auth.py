"""Passwordless magic-link login. The session is an httpOnly cookie signed with SECRET_KEY.

The emailed link opens a page on the website (/login/verify) with a "Sign in" button that POSTs the token,
so mail scanners that fetch every link (Outlook Safe Links and others) can't use up the token."""
from __future__ import annotations

import hashlib
import re
import secrets
from datetime import timedelta

from fastapi import Depends, HTTPException, Request, Response
from itsdangerous import BadSignature, URLSafeTimedSerializer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_db
from .models import Account, LoginToken, Membership, User, now

COOKIE = "cull_session"
TOKEN_MINUTES = 30
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
SLUG_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


def normalize_email(s: str) -> str:
    return (s or "").strip().lower()


def valid_email(s: str) -> bool:
    return bool(EMAIL_RE.match(s)) and len(s) <= 320


def safe_next(path: str | None) -> str:
    p = (path or "").strip()
    if not p.startswith("/") or p.startswith("//") or "\\" in p or len(p) > 200:
        return "/dashboard"
    return p


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_login_token(db: Session, email: str, next_path: str = "/dashboard") -> str:
    token = secrets.token_urlsafe(32)
    db.add(LoginToken(token_hash=hash_token(token), email=email, next_path=safe_next(next_path),
                      expires_at=now() + timedelta(minutes=TOKEN_MINUTES)))
    db.commit()
    return token


def login_link(token: str) -> str:
    return f"{get_settings().app_url}/login/verify?token={token}"


def new_slug(db: Session, hint: str) -> str:
    base = re.sub(r"[^a-z]", "", hint.lower())[:12] or "vendor"
    while True:
        slug = base + "-" + "".join(secrets.choice(SLUG_ALPHABET) for _ in range(4))
        if not db.scalar(select(Account.id).where(Account.forward_slug == slug)):
            return slug


def get_or_create_user(db: Session, email: str) -> tuple[User, Account]:
    """The user for this email and their account. A new email gets a new account (one per business)."""
    s = get_settings()
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email)
        db.add(user)
        db.flush()
    user.is_admin = email in s.admin_emails
    m = db.scalar(select(Membership).where(Membership.user_id == user.id).order_by(Membership.created_at))
    if m is None:
        acct = Account(forward_slug=new_slug(db, email.split("@")[0]), notify_email="")
        db.add(acct)
        db.flush()
        db.add(Membership(user_id=user.id, account_id=acct.id, role="owner"))
        db.flush()
    else:
        acct = m.account
    db.commit()
    return user, acct


def redeem(db: Session, token: str) -> tuple[User, str] | None:
    row = db.scalar(select(LoginToken).where(LoginToken.token_hash == hash_token(token or "")))
    if row is None or row.used_at is not None or row.expires_at < now():
        return None
    row.used_at = now()
    db.commit()
    user, _ = get_or_create_user(db, row.email)
    user.last_login_at = now()
    db.commit()
    return user, row.next_path


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(get_settings().secret_key, salt="cull-session")


def set_session(resp: Response, user: User) -> None:
    s = get_settings()
    resp.set_cookie(COOKIE, _serializer().dumps({"u": user.id, "v": user.session_version}),
                    max_age=s.session_days * 86400, httponly=True, secure=s.is_production, samesite="lax", path="/")


def clear_session(resp: Response) -> None:
    resp.delete_cookie(COOKIE, path="/")


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    raw = request.cookies.get(COOKIE)
    if not raw:
        raise HTTPException(401, "not_signed_in")
    try:
        data = _serializer().loads(raw, max_age=get_settings().session_days * 86400)
    except BadSignature:
        raise HTTPException(401, "not_signed_in") from None
    user = db.get(User, data.get("u"))
    if user is None or user.session_version != data.get("v"):
        raise HTTPException(401, "not_signed_in")
    return user


def current_account(user: User = Depends(current_user), db: Session = Depends(get_db)) -> Account:
    m = db.scalar(select(Membership).where(Membership.user_id == user.id).order_by(Membership.created_at))
    if m is None:
        raise HTTPException(403, "no_account")
    return m.account


def require_admin(user: User = Depends(current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(403, "admin_only")
    return user


def json_only(request: Request) -> None:
    """CSRF guard for cookie-authenticated writes: a cross-site form can't send application/json without a
    CORS preflight, which this API never grants. Together with SameSite=Lax cookies."""
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        if not request.headers.get("content-type", "").startswith("application/json"):
            raise HTTPException(415, "json_required")
