"""Every setting, read from the environment in one place. See api/.env.example and api/README.md.

Cull runs inside a shared host with other products, so its own settings are prefixed CULL_ (CULL_ENV,
CULL_STRIPE_WEBHOOK_SECRET, CULL_INBOUND_TOKEN, ...). Four are shared by every product and stay unprefixed:
DATABASE_URL, ANTHROPIC_API_KEY, POSTMARK_SERVER_TOKEN and SESSION_SECRET. In this file the names are
written without the prefix; _env adds it."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

API_DIR = Path(__file__).resolve().parent.parent
KIT_DIR = API_DIR.parent


SHARED = {"DATABASE_URL", "ANTHROPIC_API_KEY", "POSTMARK_SERVER_TOKEN", "SESSION_SECRET"}
# shared Stripe account: CULL_STRIPE_SECRET_KEY wins, the host-wide STRIPE_SECRET_KEY is the fallback
FALLBACK = {"STRIPE_SECRET_KEY"}


def _env(name: str, default: str = "") -> str:
    """Product settings are CULL_<NAME>; the four shared host settings are unprefixed."""
    if name in SHARED:
        return os.environ.get(name, default).strip()
    v = os.environ.get("CULL_" + name)
    if v is None and name in FALLBACK:
        v = os.environ.get(name)
    return (v if v is not None else default).strip()


def _int(name: str, default: int) -> int:
    v = _env(name)
    return int(v) if v else default


def _bool(name: str, default: bool) -> bool:
    v = _env(name).lower()
    if not v:
        return default
    return v in ("1", "true", "yes", "on")


def _path(name: str, default: Path) -> Path:
    v = _env(name)
    return Path(v) if v else default


@dataclass
class Settings:
    env: str = field(default_factory=lambda: _env("ENV", "development"))
    database_url: str = field(default_factory=lambda: _env("DATABASE_URL", "sqlite:///" + str(API_DIR / "cull-dev.db")))
    secret_key: str = field(default_factory=lambda: _env("SESSION_SECRET"))
    app_url: str = field(default_factory=lambda: _env("APP_URL", "http://localhost:3000").rstrip("/"))
    admin_emails: list[str] = field(default_factory=lambda: [e.strip().lower() for e in _env("ADMIN_EMAILS").split(",") if e.strip()])

    # inbound
    inbound_domain: str = field(default_factory=lambda: _env("INBOUND_DOMAIN", "in.usecull.com").lower())
    inbound_token: str = field(default_factory=lambda: _env("INBOUND_TOKEN"))
    inbound_basic_user: str = field(default_factory=lambda: _env("INBOUND_BASIC_USER"))
    inbound_basic_pass: str = field(default_factory=lambda: _env("INBOUND_BASIC_PASS"))
    inbound_max_bytes: int = field(default_factory=lambda: _int("INBOUND_MAX_BYTES", 5 * 1024 * 1024))
    inbound_rate_per_minute: int = field(default_factory=lambda: _int("INBOUND_RATE_PER_MINUTE", 120))
    inbound_rate_per_account_hour: int = field(default_factory=lambda: _int("INBOUND_RATE_PER_ACCOUNT_HOUR", 200))

    # outbound
    email_provider: str = field(default_factory=lambda: _env("EMAIL_PROVIDER", "file"))  # file | postmark
    postmark_server_token: str = field(default_factory=lambda: _env("POSTMARK_SERVER_TOKEN"))
    postmark_message_stream: str = field(default_factory=lambda: _env("POSTMARK_MESSAGE_STREAM", "outbound"))
    email_from: str = field(default_factory=lambda: _env("EMAIL_FROM", "Subomi at Cull <hello@usecull.com>"))
    contact_email: str = field(default_factory=lambda: _env("CONTACT_EMAIL", "hello@usecull.com"))
    business_address: str = field(default_factory=lambda: _env("BUSINESS_ADDRESS"))
    outbox_dir: Path = field(default_factory=lambda: _path("OUTBOX_DIR", API_DIR / "outbox"))
    email_templates_dir: Path = field(default_factory=lambda: _path("EMAIL_TEMPLATES_DIR", KIT_DIR / "web" / "emails"))

    # scorer (the one shared implementation, demo/score.py)
    scorer_path: Path = field(default_factory=lambda: _path("SCORER_PATH", KIT_DIR / "demo" / "score.py"))

    # AI
    ai_provider: str = field(default_factory=lambda: _env("AI_PROVIDER"))  # anthropic | stub (default: anthropic if a key is set)
    anthropic_api_key: str = field(default_factory=lambda: _env("ANTHROPIC_API_KEY"))
    anthropic_model: str = field(default_factory=lambda: _env("ANTHROPIC_MODEL", "claude-sonnet-5-5"))
    anthropic_effort: str = field(default_factory=lambda: _env("ANTHROPIC_EFFORT", "low"))
    anthropic_timeout: float = field(default_factory=lambda: float(_env("ANTHROPIC_TIMEOUT", "45")))
    anthropic_max_retries: int = field(default_factory=lambda: _int("ANTHROPIC_MAX_RETRIES", 2))
    anthropic_fallbacks: bool = field(default_factory=lambda: _bool("ANTHROPIC_FALLBACKS", True))
    draft_max_attempts: int = field(default_factory=lambda: _int("DRAFT_MAX_ATTEMPTS", 4))

    # Stripe
    stripe_secret_key: str = field(default_factory=lambda: _env("STRIPE_SECRET_KEY"))
    stripe_webhook_secret: str = field(default_factory=lambda: _env("STRIPE_WEBHOOK_SECRET"))
    stripe_price_id: str = field(default_factory=lambda: _env("STRIPE_PRICE_ID"))
    stripe_product_tag: str = field(default_factory=lambda: _env("STRIPE_PRODUCT_TAG", "cull"))
    founding_cap: int = field(default_factory=lambda: _int("FOUNDING_CAP", 20))

    # retention (the promises in web/app/_components/Legal.tsx and BRIEF.md)
    retain_inquiry_days: int = field(default_factory=lambda: _int("RETAIN_INQUIRY_DAYS", 90))
    retain_fingerprint_days: int = field(default_factory=lambda: _int("RETAIN_FINGERPRINT_DAYS", 180))
    retain_unrouted_days: int = field(default_factory=lambda: _int("RETAIN_UNROUTED_DAYS", 7))
    purge_after_cancel_days: int = field(default_factory=lambda: _int("PURGE_AFTER_CANCEL_DAYS", 6))

    # worker
    run_worker: bool = field(default_factory=lambda: _bool("RUN_WORKER", True))
    worker_interval_seconds: int = field(default_factory=lambda: _int("WORKER_INTERVAL_SECONDS", 30))
    session_days: int = field(default_factory=lambda: _int("SESSION_DAYS", 30))

    @property
    def is_production(self) -> bool:
        return self.env == "production"

    @property
    def ai(self) -> str:
        return self.ai_provider or ("anthropic" if self.anthropic_api_key else "stub")

    def problems(self) -> list[str]:
        """Settings that must be present before running in production."""
        if not self.is_production:
            return []
        need = {
            "SESSION_SECRET": self.secret_key, "DATABASE_URL": self.database_url, "APP_URL": self.app_url,
            "POSTMARK_SERVER_TOKEN": self.postmark_server_token, "ANTHROPIC_API_KEY": self.anthropic_api_key,
            "STRIPE_SECRET_KEY": self.stripe_secret_key, "STRIPE_WEBHOOK_SECRET": self.stripe_webhook_secret,
            "STRIPE_PRICE_ID": self.stripe_price_id, "BUSINESS_ADDRESS": self.business_address,
        }
        out = [k for k, v in need.items() if not v]
        out = [k if k in SHARED else "CULL_" + k for k in out]
        if not (self.inbound_token or (self.inbound_basic_user and self.inbound_basic_pass)):
            out.append("CULL_INBOUND_TOKEN or CULL_INBOUND_BASIC_USER/CULL_INBOUND_BASIC_PASS")
        if self.email_provider != "postmark":
            out.append("CULL_EMAIL_PROVIDER=postmark")
        if self.ai != "anthropic":
            out.append("CULL_AI_PROVIDER=anthropic")
        return out


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
        if not _settings.secret_key:
            if _settings.is_production:
                raise RuntimeError("SESSION_SECRET must be set in production")
            _settings.secret_key = "dev-only-secret-change-me"
    return _settings


def reset_settings(s: Settings | None = None) -> None:
    """Tests swap settings in and out."""
    global _settings
    _settings = s
