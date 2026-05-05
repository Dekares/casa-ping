# Configuration

CasaPing is configured entirely with environment variables.

## Runtime

- `DRY_RUN`: when true, logs Telegram messages instead of sending them and does not mark emails as read.
- `LOG_LEVEL`: standard Python log level, usually `INFO` or `DEBUG`.
- `LOG_PARSE_FAILURE_DETAILS`: when true, logs safe diagnostics for emails that contain no parseable listings.
- `PARSE_FAILURE_PREVIEW_CHARS`: optional sanitized body preview length for parser debugging. Keep `0` unless actively diagnosing a parser issue.

## Gmail IMAP

- `IMAP_HOST`: default `imap.gmail.com`.
- `IMAP_PORT`: default `993`.
- `IMAP_USERNAME`: dedicated Gmail address.
- `IMAP_PASSWORD`: Google App Password.
- `IMAP_FOLDER`: default `INBOX`.
- `IMAP_SEARCH_FROM`: sender filter text, default `immobiliare`.
- `ONLY_UNREAD`: reads only unread emails by default.
- `MARK_AS_READ_AFTER_PROCESSING`: marks emails read after successful notification delivery.
- `MAX_EMAILS_PER_RUN`: limits work per cron run.

## Telegram

- `TELEGRAM_BOT_TOKEN`: bot token from BotFather.
- `TELEGRAM_CHAT_ID`: destination chat ID.

## Rental Filters

Comma-separated variables are trimmed and normalized by the app.

- `CITY`: expected city, for example `Torino`.
- `MIN_PRICE_EUR`: minimum accepted rent.
- `MAX_PRICE_EUR`: maximum accepted rent.
- `MIN_SIZE_M2`: minimum accepted size.
- `ALLOWED_ZONES`: listing must mention at least one zone when this is set.
- `BLOCKED_ZONES`: listing is rejected if any blocked zone appears.
- `REQUIRED_KEYWORDS`: listing must mention at least one keyword when this is set.
- `BLOCKED_KEYWORDS`: listing is rejected if any blocked keyword appears.

Missing price or size creates a warning, not an automatic rejection.
