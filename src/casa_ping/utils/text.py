from __future__ import annotations

import re
import unicodedata
from html import unescape
from urllib.parse import unquote, urlsplit, urlunsplit


IMMOBILIARE_URL_RE = re.compile(
    r"https?://(?:www\.)?immobiliare\.it/(?:[a-z]{2}/)?annunci/\d+/?(?:[^\s<>'\"]*)?",
    re.IGNORECASE,
)


def normalize_text(text: str | None) -> str:
    if not text:
        return ""
    decoded = unescape(text)
    decoded = unicodedata.normalize("NFKC", decoded)
    decoded = decoded.replace("\ufeff", "").replace("\u200b", "")
    return re.sub(r"\s+", " ", decoded).strip()


def normalize_for_match(text: str | None) -> str:
    normalized = normalize_text(text).casefold()
    return "".join(
        char for char in unicodedata.normalize("NFKD", normalized) if not unicodedata.combining(char)
    )


def parse_price_eur(text: str | None) -> int | None:
    haystack = normalize_text(text)
    if not haystack:
        return None
    patterns = [
        r"€\s*([0-9]{1,3}(?:[.\s][0-9]{3})*|[0-9]+)",
        r"([0-9]{1,3}(?:[.\s][0-9]{3})*|[0-9]+)\s*€",
    ]
    for pattern in patterns:
        match = re.search(pattern, haystack, re.IGNORECASE)
        if match:
            value = re.sub(r"[.\s]", "", match.group(1))
            try:
                return int(value)
            except ValueError:
                return None
    return None


def parse_size_m2(text: str | None) -> int | None:
    haystack = normalize_text(text)
    if not haystack:
        return None
    match = re.search(r"\b([0-9]{1,4})\s*(?:m²|mq|m2|metri\s+quadri)\b", haystack, re.IGNORECASE)
    if not match:
        return None
    try:
        return int(match.group(1))
    except ValueError:
        return None


def extract_listing_id(url: str | None) -> str | None:
    if not url:
        return None
    match = re.search(r"/annunci/(\d+)/?", url)
    return match.group(1) if match else None


def canonicalize_url(url: str) -> str:
    clean = normalize_text(url).rstrip(").,;")
    split = urlsplit(clean)
    path = split.path
    if not path.endswith("/"):
        path = f"{path}/"
    return urlunsplit((split.scheme.lower(), split.netloc.lower(), path, "", ""))


def extract_listing_urls(text: str | None) -> list[str]:
    seen: set[str] = set()
    urls: list[str] = []
    haystacks = [text or "", unquote(text or "")]
    for haystack in haystacks:
        for match in IMMOBILIARE_URL_RE.finditer(unescape(haystack)):
            url = canonicalize_url(match.group(0))
            if url not in seen:
                seen.add(url)
                urls.append(url)
    return urls


def extract_first_listing_url(text: str | None) -> str | None:
    urls = extract_listing_urls(text)
    return urls[0] if urls else None
