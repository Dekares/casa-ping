from __future__ import annotations

import logging
import re
from dataclasses import replace
from urllib.parse import urlsplit

from casa_ping.config import ConfigError, load_settings
from casa_ping.email_clients.imap_client import ImapClientError, ImapEmailClient
from casa_ping.filters.rules import RuleEngine
from casa_ping.filters.scoring import score_listing
from casa_ping.logging_config import configure_logging
from casa_ping.notifiers.telegram import TelegramError, TelegramNotifier
from casa_ping.parsers.immobiliare_parser import ImmobiliareEmailParser
from casa_ping.utils.text import normalize_text

logger = logging.getLogger(__name__)


def run() -> int:
    try:
        settings = load_settings()
    except ConfigError as exc:
        configure_logging("INFO")
        logger.error("Configuration error: %s", exc)
        return 2

    configure_logging(settings.log_level)
    parser = ImmobiliareEmailParser()
    rules = RuleEngine(settings)
    notifier = TelegramNotifier(settings)

    stats = {
        "emails_checked": 0,
        "listings_found": 0,
        "listings_accepted": 0,
        "listings_rejected": 0,
        "notifications_sent": 0,
    }

    try:
        with ImapEmailClient(settings) as email_client:
            emails = email_client.fetch_emails()
            stats["emails_checked"] = len(emails)
            if not emails:
                logger.info("No unread Immobiliare emails found.")

            for rental_email in emails:
                email_ok = True
                listings = parser.parse(rental_email)
                stats["listings_found"] += len(listings)
                if not listings:
                    logger.warning("Email contained no parseable listings", extra={"email_uid": rental_email.uid})
                    if settings.log_parse_failure_details:
                        logger.info(
                            "Parse failure diagnostics",
                            extra=_parse_failure_diagnostics(
                                rental_email,
                                preview_chars=settings.parse_failure_preview_chars,
                            ),
                        )
                    email_ok = False

                for listing in listings:
                    result = rules.evaluate(listing)
                    if not result.accepted:
                        stats["listings_rejected"] += 1
                        logger.info(
                            "Listing rejected",
                            extra={"listing_url": listing.listing_url, "rejected_reasons": result.rejected_reasons},
                        )
                        continue

                    scored_listing = replace(
                        listing,
                        score=score_listing(listing, settings),
                        matched_reasons=result.reasons,
                        warnings=result.warnings,
                    )
                    try:
                        notifier.send_listing(scored_listing)
                    except TelegramError:
                        logger.exception("Failed to send Telegram notification", extra={"listing_url": listing.listing_url})
                        email_ok = False
                        continue
                    stats["listings_accepted"] += 1
                    stats["notifications_sent"] += 1

                if (
                    email_ok
                    and settings.mark_as_read_after_processing
                    and not settings.dry_run
                ):
                    email_client.mark_as_read(rental_email.uid)
                    logger.info("Marked email as read", extra={"email_uid": rental_email.uid})

    except (ImapClientError, TelegramError) as exc:
        logger.error("Runtime error: %s", exc)
        return 1
    except Exception:
        logger.exception("Unexpected runtime failure")
        return 1

    if (
        stats["listings_accepted"] == 0
        and settings.send_summary_when_empty
        and stats["emails_checked"] > 0
    ):
        try:
            notifier.send_empty_summary(stats["emails_checked"], stats["listings_found"])
            stats["notifications_sent"] += 1
        except TelegramError:
            logger.exception("Failed to send empty summary")
            return 1

    logger.info("CasaPing run complete", extra=stats)
    return 0


def main() -> None:
    raise SystemExit(run())


def _parse_failure_diagnostics(rental_email: object, *, preview_chars: int) -> dict[str, object]:
    html = getattr(rental_email, "html", None) or ""
    plain_text = getattr(rental_email, "plain_text", None) or ""
    body = f"{html}\n{plain_text}"
    urls = re.findall(r"https?://[^\s<>\"']+", body)
    domains = sorted({urlsplit(url).netloc.lower() for url in urls if urlsplit(url).netloc})[:20]
    payload: dict[str, object] = {
        "email_uid": getattr(rental_email, "uid", None),
        "subject": getattr(rental_email, "subject", "")[:200],
        "sender_domain": _sender_domain(getattr(rental_email, "sender", None)),
        "html_length": len(html),
        "text_length": len(plain_text),
        "url_count": len(urls),
        "url_domains": domains,
        "contains_immobiliare": "immobiliare" in body.lower(),
        "contains_annunci": "annunci" in body.lower(),
    }
    if preview_chars > 0:
        payload["body_preview"] = _sanitize_preview(body, preview_chars)
    return payload


def _sender_domain(sender: str | None) -> str | None:
    if not sender or "@" not in sender:
        return sender
    return sender.rsplit("@", 1)[1].lower()


def _sanitize_preview(text: str, max_chars: int) -> str:
    preview = normalize_text(text)[:max_chars]
    preview = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[email]", preview)
    preview = re.sub(r"\b(?:\+?\d[\d\s().-]{7,}\d)\b", "[phone]", preview)
    return preview


if __name__ == "__main__":
    main()
