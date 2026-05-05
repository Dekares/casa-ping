from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


class ConfigError(ValueError):
    """Raised when environment configuration is invalid."""


def _parse_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    value = raw.strip().casefold()
    if value in {"1", "true", "yes", "y", "on"}:
        return True
    if value in {"0", "false", "no", "n", "off"}:
        return False
    raise ConfigError(f"{name} must be a boolean value, got {raw!r}.")


def _parse_int(name: str, default: int | None = None, *, required: bool = False) -> int | None:
    raw = os.getenv(name)
    if raw is None or raw == "":
        if required:
            raise ConfigError(f"{name} is required.")
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer, got {raw!r}.") from exc


def _parse_list(name: str) -> list[str]:
    raw = os.getenv(name, "")
    return [part.strip() for part in raw.split(",") if part.strip()]


def _required(name: str) -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        raise ConfigError(f"{name} is required. Set it in the environment or .env file.")
    return value.strip()


def _gmail_app_password(name: str) -> str:
    # Google displays app passwords as spaced groups. IMAP expects the raw 16-character token.
    return "".join(_required(name).split())


@dataclass(frozen=True, slots=True)
class Settings:
    dry_run: bool
    log_level: str
    email_provider: str
    imap_host: str
    imap_port: int
    imap_username: str
    imap_password: str
    imap_folder: str
    imap_search_from: str
    only_unread: bool
    mark_as_read_after_processing: bool
    max_emails_per_run: int
    telegram_bot_token: str
    telegram_chat_id: str
    city: str | None
    min_price_eur: int
    max_price_eur: int | None
    min_size_m2: int
    allowed_zones: list[str]
    blocked_zones: list[str]
    required_keywords: list[str]
    blocked_keywords: list[str]
    send_summary_when_empty: bool
    include_score: bool
    log_parse_failure_details: bool
    parse_failure_preview_chars: int


def load_settings(env_file: str | Path | None = ".env") -> Settings:
    if env_file:
        load_dotenv(env_file, override=False)

    email_provider = os.getenv("EMAIL_PROVIDER", "imap").strip().casefold()
    if email_provider != "imap":
        raise ConfigError("EMAIL_PROVIDER must be 'imap' for the MVP.")

    dry_run = _parse_bool("DRY_RUN", False)
    telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not dry_run:
        if not telegram_bot_token:
            raise ConfigError("TELEGRAM_BOT_TOKEN is required unless DRY_RUN=true.")
        if not telegram_chat_id:
            raise ConfigError("TELEGRAM_CHAT_ID is required unless DRY_RUN=true.")

    port = _parse_int("IMAP_PORT", 993)
    max_emails = _parse_int("MAX_EMAILS_PER_RUN", 20)
    min_price = _parse_int("MIN_PRICE_EUR", 0)
    max_price = _parse_int("MAX_PRICE_EUR", None)
    min_size = _parse_int("MIN_SIZE_M2", 0)
    if port is None or max_emails is None or min_price is None or min_size is None:
        raise ConfigError("Numeric configuration defaults are invalid.")
    if max_emails < 1:
        raise ConfigError("MAX_EMAILS_PER_RUN must be at least 1.")
    preview_chars = _parse_int("PARSE_FAILURE_PREVIEW_CHARS", 0)
    if preview_chars is None or preview_chars < 0:
        raise ConfigError("PARSE_FAILURE_PREVIEW_CHARS must be 0 or greater.")

    return Settings(
        dry_run=dry_run,
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
        email_provider=email_provider,
        imap_host=os.getenv("IMAP_HOST", "imap.gmail.com").strip(),
        imap_port=port,
        imap_username=_required("IMAP_USERNAME"),
        imap_password=_gmail_app_password("IMAP_PASSWORD"),
        imap_folder=os.getenv("IMAP_FOLDER", "INBOX").strip(),
        imap_search_from=os.getenv("IMAP_SEARCH_FROM", "immobiliare").strip(),
        only_unread=_parse_bool("ONLY_UNREAD", True),
        mark_as_read_after_processing=_parse_bool("MARK_AS_READ_AFTER_PROCESSING", True),
        max_emails_per_run=max_emails,
        telegram_bot_token=telegram_bot_token,
        telegram_chat_id=telegram_chat_id,
        city=os.getenv("CITY", "").strip() or None,
        min_price_eur=min_price,
        max_price_eur=max_price,
        min_size_m2=min_size,
        allowed_zones=_parse_list("ALLOWED_ZONES"),
        blocked_zones=_parse_list("BLOCKED_ZONES"),
        required_keywords=_parse_list("REQUIRED_KEYWORDS"),
        blocked_keywords=_parse_list("BLOCKED_KEYWORDS"),
        send_summary_when_empty=_parse_bool("SEND_SUMMARY_WHEN_EMPTY", False),
        include_score=_parse_bool("INCLUDE_SCORE", True),
        log_parse_failure_details=_parse_bool("LOG_PARSE_FAILURE_DETAILS", False),
        parse_failure_preview_chars=preview_chars,
    )
