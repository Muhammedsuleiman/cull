"""Database schema. One account per business; users join accounts through memberships so teammates
can be added later without a migration of the core tables (no teams UI is built)."""
from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)  # stored as naive UTC everywhere


def new_id() -> str:
    return uuid.uuid4().hex


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    session_version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime)
    memberships: Mapped[list[Membership]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Account(Base):
    __tablename__ = "accounts"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    forward_slug: Mapped[str] = mapped_column(String(64), unique=True, index=True)

    # business details and voice (settings page)
    business_name: Mapped[str] = mapped_column(String(200), default="")
    vendor_first_name: Mapped[str] = mapped_column(String(80), default="")
    category: Mapped[str] = mapped_column(String(20), default="photographer")
    states: Mapped[str] = mapped_column(String(200), default="")
    tone: Mapped[str] = mapped_column(String(20), default="warm")
    packages: Mapped[str] = mapped_column(Text, default="")
    sample_replies: Mapped[str] = mapped_column(Text, default="")
    signoff: Mapped[str] = mapped_column(String(200), default="")
    notify_email: Mapped[str] = mapped_column(String(320), default="")
    spend: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)  # platform -> monthly dollars

    # entitlement, set only by Stripe webhooks
    plan: Mapped[str] = mapped_column(String(20), default="none")  # none | founding
    status: Mapped[str] = mapped_column(String(20), default="none")  # none | active | past_due | canceled
    stripe_customer_id: Mapped[str | None] = mapped_column(String(64), index=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(64), index=True)
    stripe_price_id: Mapped[str | None] = mapped_column(String(64))
    current_period_end: Mapped[datetime | None] = mapped_column(DateTime)
    cancel_at_period_end: Mapped[bool] = mapped_column(Boolean, default=False)
    paid_since: Mapped[datetime | None] = mapped_column(DateTime)
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime)
    purge_after: Mapped[datetime | None] = mapped_column(DateTime)
    welcome_sent_at: Mapped[datetime | None] = mapped_column(DateTime)
    stripe_event_at: Mapped[int] = mapped_column(Integer, default=0)  # created time of the last subscription event applied

    # Gmail forwarding confirmation relayed to the vendor
    gmail_confirm_code: Mapped[str | None] = mapped_column(String(40))
    gmail_confirm_link: Mapped[str | None] = mapped_column(Text)
    gmail_confirm_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_monthly_report: Mapped[str | None] = mapped_column(String(7))  # "YYYY-MM"
    inquiry_seq: Mapped[int] = mapped_column(Integer, default=0)

    memberships: Mapped[list[Membership]] = relationship(back_populates="account", cascade="all, delete-orphan")

    @property
    def entitled(self) -> bool:
        return self.status in ("active", "past_due")


class Membership(Base):
    __tablename__ = "memberships"
    __table_args__ = (UniqueConstraint("user_id", "account_id"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(20), default="owner")  # owner | member (no teams UI yet)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    user: Mapped[User] = relationship(back_populates="memberships")
    account: Mapped[Account] = relationship(back_populates="memberships")


class LoginToken(Base):
    __tablename__ = "login_tokens"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(320), index=True)
    next_path: Mapped[str] = mapped_column(String(200), default="/dashboard")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used_at: Mapped[datetime | None] = mapped_column(DateTime)


class InboundMessage(Base):
    """The raw email as the provider delivered it (attachment bodies dropped), plus its parsed parts."""
    __tablename__ = "inbound_messages"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    provider: Mapped[str] = mapped_column(String(20))
    provider_message_id: Mapped[str] = mapped_column(String(200), unique=True)
    account_id: Mapped[str | None] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    recipient: Mapped[str] = mapped_column(String(320), default="")
    from_email: Mapped[str] = mapped_column(String(320), default="")
    from_name: Mapped[str] = mapped_column(String(320), default="")
    subject: Mapped[str] = mapped_column(Text, default="")
    sent_at: Mapped[str] = mapped_column(String(80), default="")
    text_body: Mapped[str] = mapped_column(Text, default="")
    html_body: Mapped[str] = mapped_column(Text, default="")
    raw: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    kind: Mapped[str] = mapped_column(String(30), default="pending")  # inquiry | gmail_confirmation | unrouted | unreadable | held
    platform: Mapped[str] = mapped_column(String(40), default="")
    parser: Mapped[str] = mapped_column(String(20), default="")
    status: Mapped[str] = mapped_column(String(20), default="received", index=True)  # received | processing | done | failed
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(String(200))


class Inquiry(Base):
    __tablename__ = "inquiries"
    __table_args__ = (UniqueConstraint("account_id", "seq"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    inbound_id: Mapped[str | None] = mapped_column(ForeignKey("inbound_messages.id", ondelete="SET NULL"))
    seq: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    received_on: Mapped[date] = mapped_column(Date, index=True)  # the couple's send date, for monthly figures
    parser: Mapped[str] = mapped_column(String(20), default="")

    # parsed parts, the same fields score.py uses
    received_at: Mapped[str] = mapped_column(String(80), default="")
    source: Mapped[str] = mapped_column(String(80), default="")
    name: Mapped[str] = mapped_column(String(200), default="")
    email: Mapped[str] = mapped_column(String(320), default="")
    phone: Mapped[str] = mapped_column(String(60), default="")
    wedding_date: Mapped[str] = mapped_column(String(80), default="")
    location: Mapped[str] = mapped_column(String(300), default="")
    guest_count: Mapped[str] = mapped_column(String(60), default="")
    budget: Mapped[str] = mapped_column(String(120), default="")
    message: Mapped[str] = mapped_column(Text, default="")
    labelled: Mapped[bool] = mapped_column(Boolean, default=True)

    # verdict
    score: Mapped[int | None] = mapped_column(Integer)
    label: Mapped[str | None] = mapped_column(String(20))
    signals: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    first_label: Mapped[str | None] = mapped_column(String(20))  # the verdict that was emailed
    cross_dup: Mapped[bool] = mapped_column(Boolean, default=False)

    # draft and notification
    draft: Mapped[str | None] = mapped_column(Text)
    draft_status: Mapped[str] = mapped_column(String(20), default="none")  # none | pending | ready | failed | skipped
    draft_attempts: Mapped[int] = mapped_column(Integer, default=0)
    draft_next_at: Mapped[datetime | None] = mapped_column(DateTime)
    draft_error: Mapped[str | None] = mapped_column(String(200))
    notify_status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | sent | failed | held
    notify_attempts: Mapped[int] = mapped_column(Integer, default=0)
    notified_at: Mapped[datetime | None] = mapped_column(DateTime)
    draft_followup_status: Mapped[str] = mapped_column(String(20), default="none")  # none | pending | sent | failed


class Fingerprint(Base):
    """One-way fingerprint of a message's wording for duplicate checks across vendors.
    Keyed HMAC of 3-word shingles and of the sender: cannot be turned back into text without the server secret."""
    __tablename__ = "fingerprints"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    account_id: Mapped[str | None] = mapped_column(ForeignKey("accounts.id", ondelete="SET NULL"), index=True)
    inquiry_id: Mapped[str | None] = mapped_column(ForeignKey("inquiries.id", ondelete="SET NULL"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    hashes: Mapped[list[str]] = mapped_column(JSON, default=list)
    # keyed hash of the sender's email (or name): the same couple writing to several vendors is normal, so a
    # match only counts when the same words come from a different sender
    sender: Mapped[str] = mapped_column(String(16), default="")


class LlmCall(Base):
    """Every model call: prompt version, tokens, latency. Never the prompt or the reply."""
    __tablename__ = "llm_calls"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    account_id: Mapped[str | None] = mapped_column(String(32))
    inquiry_id: Mapped[str | None] = mapped_column(String(32))
    purpose: Mapped[str] = mapped_column(String(40))
    prompt_version: Mapped[str] = mapped_column(String(40))
    model: Mapped[str] = mapped_column(String(60))
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20))  # ok | error | refused
    error_type: Mapped[str | None] = mapped_column(String(80))


class EmailLog(Base):
    """Outbound email record. Kind and recipient only, never the subject or body (they name couples)."""
    __tablename__ = "email_log"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    account_id: Mapped[str | None] = mapped_column(String(32), index=True)
    kind: Mapped[str] = mapped_column(String(40))
    to: Mapped[str] = mapped_column(String(320))
    provider: Mapped[str] = mapped_column(String(20))
    provider_id: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20))
    error: Mapped[str | None] = mapped_column(String(200))


class Event(Base):
    """Activity feed for the admin view. Ids, counts and codes only, never customer text."""
    __tablename__ = "events"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    account_id: Mapped[str | None] = mapped_column(String(32), index=True)
    kind: Mapped[str] = mapped_column(String(60), index=True)
    level: Mapped[str] = mapped_column(String(10), default="info")  # info | warn | error
    data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class StripeEvent(Base):
    """Seen Stripe events (idempotency) and subscription events waiting for their account to be linked."""
    __tablename__ = "stripe_events"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    type: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    stripe_created: Mapped[int] = mapped_column(Integer, default=0)
    customer_id: Mapped[str | None] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(20), default="done")  # done | waiting | ignored
    payload: Mapped[dict[str, Any] | None] = mapped_column(JSON)


class RetentionRun(Base):
    __tablename__ = "retention_runs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    ran_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    inquiries_deleted: Mapped[int] = mapped_column(Integer, default=0)
    inbound_deleted: Mapped[int] = mapped_column(Integer, default=0)
    fingerprints_deleted: Mapped[int] = mapped_column(Integer, default=0)
    accounts_purged: Mapped[int] = mapped_column(Integer, default=0)
    outbox_files_deleted: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[float] = mapped_column(Float, default=0)
