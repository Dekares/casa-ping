import pytest

from casa_ping.config import ConfigError, load_settings


def _base_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DRY_RUN", "true")
    monkeypatch.setenv("IMAP_USERNAME", "alerts@example.com")
    monkeypatch.setenv("IMAP_PASSWORD", "app-password")


def test_config_parses_lists_booleans_and_numbers(monkeypatch: pytest.MonkeyPatch) -> None:
    _base_env(monkeypatch)
    monkeypatch.setenv("ONLY_UNREAD", "yes")
    monkeypatch.setenv("MAX_PRICE_EUR", "650")
    monkeypatch.setenv("ALLOWED_ZONES", "San Paolo, Crocetta, Centro")

    settings = load_settings(env_file=None)

    assert settings.dry_run is True
    assert settings.only_unread is True
    assert settings.max_price_eur == 650
    assert settings.allowed_zones == ["San Paolo", "Crocetta", "Centro"]


def test_config_removes_spaces_from_gmail_app_password(monkeypatch: pytest.MonkeyPatch) -> None:
    _base_env(monkeypatch)
    monkeypatch.setenv("IMAP_PASSWORD", "abcd efgh ijkl mnop")

    settings = load_settings(env_file=None)

    assert settings.imap_password == "abcdefghijklmnop"


def test_config_requires_imap_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DRY_RUN", "true")
    monkeypatch.delenv("IMAP_USERNAME", raising=False)
    monkeypatch.delenv("IMAP_PASSWORD", raising=False)

    with pytest.raises(ConfigError, match="IMAP_USERNAME"):
        load_settings(env_file=None)


def test_config_requires_telegram_unless_dry_run(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DRY_RUN", "false")
    monkeypatch.setenv("IMAP_USERNAME", "alerts@example.com")
    monkeypatch.setenv("IMAP_PASSWORD", "app-password")
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)

    with pytest.raises(ConfigError, match="TELEGRAM_BOT_TOKEN"):
        load_settings(env_file=None)
