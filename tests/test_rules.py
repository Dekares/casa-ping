from dataclasses import replace

from casa_ping.config import Settings
from casa_ping.filters.rules import RuleEngine
from casa_ping.models import Listing


def settings(**overrides: object) -> Settings:
    base = Settings(
        dry_run=True,
        log_level="INFO",
        email_provider="imap",
        imap_host="imap.gmail.com",
        imap_port=993,
        imap_username="alerts@example.com",
        imap_password="app-password",
        imap_folder="INBOX",
        imap_search_from="immobiliare",
        only_unread=True,
        mark_as_read_after_processing=True,
        max_emails_per_run=20,
        telegram_bot_token="",
        telegram_chat_id="",
        city="Torino",
        min_price_eur=0,
        max_price_eur=650,
        min_size_m2=20,
        allowed_zones=["San Paolo", "Crocetta"],
        blocked_zones=[],
        required_keywords=[],
        blocked_keywords=["asta", "vendita"],
        send_summary_when_empty=False,
        include_score=True,
        log_parse_failure_details=False,
        parse_failure_preview_chars=0,
    )
    return replace(base, **overrides)


def listing(**overrides: object) -> Listing:
    base = Listing(
        source="immobiliare.it",
        title="Bilocale in affitto",
        price_eur=620,
        city="Torino",
        zone="San Paolo",
        location_text="Torino - San Paolo",
        size_m2=38,
        rooms="bilocale",
        listing_url="https://www.immobiliare.it/annunci/123456789/",
        listing_id="123456789",
        raw_text="Bilocale in affitto Torino San Paolo €620 38 m²",
    )
    return replace(base, **overrides)


def test_rejects_listing_above_max_price() -> None:
    result = RuleEngine(settings()).evaluate(listing(price_eur=900))
    assert not result.accepted
    assert any("Price above max" in reason for reason in result.rejected_reasons)


def test_accepts_listing_in_allowed_zone() -> None:
    result = RuleEngine(settings()).evaluate(listing())
    assert result.accepted
    assert "Allowed zone detected" in result.reasons


def test_rejects_blocked_keywords() -> None:
    result = RuleEngine(settings()).evaluate(listing(raw_text="Torino San Paolo vendita €620 38 m²"))
    assert not result.accepted
    assert any("Blocked keyword" in reason for reason in result.rejected_reasons)


def test_missing_price_warns_but_does_not_reject() -> None:
    result = RuleEngine(settings()).evaluate(listing(price_eur=None))
    assert result.accepted
    assert any("Price missing" in warning for warning in result.warnings)
