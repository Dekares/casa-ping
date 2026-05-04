from __future__ import annotations

import html
import logging
from typing import Any

import requests

from casa_ping.config import Settings
from casa_ping.models import Listing

logger = logging.getLogger(__name__)


class TelegramError(RuntimeError):
    """Raised when Telegram notification delivery fails."""


class TelegramNotifier:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.api_url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"

    def send_listing(self, listing: Listing) -> None:
        message = self.format_listing(listing)
        self._send(message)

    def send_empty_summary(self, emails_checked: int, listings_found: int) -> None:
        message = (
            "<b>CasaPing summary</b>\n\n"
            f"No matching rentals found.\nEmails checked: {emails_checked}\nListings parsed: {listings_found}"
        )
        self._send(message)

    def format_listing(self, listing: Listing) -> str:
        location = " - ".join(part for part in [listing.city, listing.zone or listing.location_text] if part) or "Location unavailable"
        price = f"{listing.price_eur} EUR/month" if listing.price_eur is not None else "Price unavailable"
        size = f"{listing.size_m2} m²" if listing.size_m2 is not None else "Size unavailable"
        title = listing.title or "New rental match"
        lines = [
            "<b>New rental match</b>",
            "",
            f"<b>{html.escape(title)}</b>",
            f"📍 {html.escape(location)}",
            f"💶 {html.escape(price)}",
            f"📐 {html.escape(size)}",
        ]
        if self.settings.include_score and listing.score is not None:
            lines.append(f"⭐ Score: {listing.score}/100")
        if listing.matched_reasons:
            lines.extend(["", "<b>Why it matched:</b>"])
            lines.extend(f"✅ {html.escape(reason)}" for reason in listing.matched_reasons)
        if listing.warnings:
            lines.extend(["", "<b>Warnings:</b>"])
            lines.extend(f"⚠️ {html.escape(warning)}" for warning in listing.warnings)
        lines.extend(["", "<b>Open listing:</b>", html.escape(listing.listing_url)])
        return "\n".join(lines)

    def _send(self, message: str) -> None:
        if self.settings.dry_run:
            logger.info("DRY_RUN Telegram message", extra={"message_preview": message})
            return

        payload: dict[str, Any] = {
            "chat_id": self.settings.telegram_chat_id,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
        }
        try:
            response = requests.post(self.api_url, json=payload, timeout=20)
        except requests.RequestException as exc:
            logger.debug("Telegram API request failed", extra={"error_type": exc.__class__.__name__})
            raise TelegramError("Telegram API request failed.") from None
        if response.status_code >= 400:
            raise TelegramError(f"Telegram API returned HTTP {response.status_code}: {response.text[:300]}")
        data = response.json()
        if not data.get("ok"):
            raise TelegramError(f"Telegram API rejected message: {data}")
