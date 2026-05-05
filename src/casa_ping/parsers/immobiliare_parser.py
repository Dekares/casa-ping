from __future__ import annotations

import re
from dataclasses import replace

from bs4 import BeautifulSoup
from bs4.element import Tag

from casa_ping.models import Listing, RentalEmail
from casa_ping.utils.text import (
    canonicalize_url,
    extract_first_listing_url,
    extract_listing_id,
    extract_listing_urls,
    normalize_text,
    parse_price_eur,
    parse_size_m2,
)


class ImmobiliareEmailParser:
    source = "immobiliare.it"

    def parse(self, rental_email: RentalEmail) -> list[Listing]:
        listings: list[Listing] = []
        if rental_email.html:
            listings.extend(self._parse_html(rental_email.html))
        if rental_email.plain_text:
            listings.extend(self._parse_text(rental_email.plain_text))
        return self._deduplicate(listings)

    def _parse_html(self, html: str) -> list[Listing]:
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style"]):
            tag.decompose()

        listings: list[Listing] = []
        for anchor in soup.find_all("a", href=True):
            if not isinstance(anchor, Tag):
                continue
            href = str(anchor.get("href"))
            container = self._best_container(anchor)
            raw_text = normalize_text(container.get_text(" ", strip=True))
            title = normalize_text(anchor.get_text(" ", strip=True)) or self._guess_title(raw_text)
            url = extract_first_listing_url(href)
            if not url and self._is_listing_tracking_link(href, raw_text, title):
                url = canonicalize_url(href)
            if not url:
                continue
            listings.append(self._listing_from_text(url, raw_text, title=title))

        if not listings:
            listings.extend(self._parse_text(soup.get_text(" ", strip=True)))
        return listings

    def _parse_text(self, text: str) -> list[Listing]:
        normalized = normalize_text(text)
        listings: list[Listing] = []
        for url in extract_listing_urls(normalized):
            context = self._context_around_url(normalized, url)
            listings.append(self._listing_from_text(url, context, title=self._guess_title(context)))
        return listings

    def _listing_from_text(self, url: str, raw_text: str, *, title: str | None) -> Listing:
        clean_title = self._clean_title(title)
        location_text = self._guess_location(raw_text)
        city, zone = self._split_location(location_text)
        return Listing(
            source=self.source,
            title=clean_title or None,
            price_eur=parse_price_eur(raw_text),
            city=city,
            zone=zone,
            location_text=location_text,
            size_m2=parse_size_m2(raw_text),
            rooms=self._guess_rooms(raw_text),
            listing_url=url,
            listing_id=extract_listing_id(url),
            raw_text=raw_text or None,
        )

    @staticmethod
    def _best_container(anchor: Tag) -> Tag:
        current = anchor
        best = anchor
        for _ in range(5):
            parent = current.parent
            if not isinstance(parent, Tag):
                break
            text = normalize_text(parent.get_text(" ", strip=True))
            if 40 <= len(text) <= 1200:
                best = parent
            current = parent
        return best

    @staticmethod
    def _context_around_url(text: str, url: str) -> str:
        idx = text.find(url)
        if idx < 0:
            return text[:1000]
        start = max(0, idx - 500)
        end = min(len(text), idx + len(url) + 500)
        return text[start:end]

    @staticmethod
    def _guess_title(text: str) -> str | None:
        cleaned = normalize_text(text)
        if not cleaned:
            return None
        parts = re.split(r"(?<=[.!?])\s+|\s{2,}", cleaned)
        for part in parts:
            if "immobiliare.it" in part:
                continue
            if 8 <= len(part) <= 110:
                return part
        return cleaned[:110]

    @staticmethod
    def _clean_title(title: str | None) -> str | None:
        cleaned = normalize_text(title)
        if not cleaned:
            return None
        cleaned = re.split(r"\s+(?:€|EUR|\d{2,5}\s*(?:€|EUR|/month))", cleaned, maxsplit=1, flags=re.IGNORECASE)[0]
        cleaned = re.sub(r"\bSEE DETAILS\b.*$", "", cleaned, flags=re.IGNORECASE).strip()
        return cleaned[:140] if cleaned else None

    @staticmethod
    def _guess_location(text: str) -> str | None:
        cleaned = normalize_text(text)
        patterns = [
            r"\b(?:Torino|Milano|Roma|Bologna|Firenze|Napoli|Genova|Padova|Pisa|Venezia)\b\s*[-–,]\s*([^|•\n]+)",
            r"\b(?:zona|quartiere)\s+([^|•,.]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, cleaned, re.IGNORECASE)
            if match:
                city_match = re.search(r"\b(Torino|Milano|Roma|Bologna|Firenze|Napoli|Genova|Padova|Pisa|Venezia)\b", match.group(0), re.IGNORECASE)
                if city_match:
                    return normalize_text(match.group(0))
                return normalize_text(match.group(1))
        return None

    @staticmethod
    def _split_location(location_text: str | None) -> tuple[str | None, str | None]:
        if not location_text:
            return None, None
        match = re.match(r"([A-Za-zÀ-ÿ ]+)\s*[-–,]\s*(.+)", location_text)
        if match:
            return normalize_text(match.group(1)), normalize_text(match.group(2))
        return None, normalize_text(location_text)

    @staticmethod
    def _guess_rooms(text: str) -> str | None:
        match = re.search(r"\b(monolocale|bilocale|trilocale|quadrilocale|[1-9]\s*(?:locali|rooms?))\b", text, re.IGNORECASE)
        return normalize_text(match.group(1)) if match else None

    @staticmethod
    def _is_listing_tracking_link(href: str, raw_text: str, title: str | None) -> bool:
        if "clicks.immobiliare.it" not in href.lower():
            return False
        title_text = normalize_text(title).casefold()
        if title_text in {"see details", "start search", "manage search", "disable search", "cancellation"}:
            return False
        has_listing_shape = parse_price_eur(raw_text) is not None and bool(
            parse_size_m2(raw_text) is not None
            or re.search(r"\b[1-9]\s*(?:room|rooms|locali|bathroom|bathrooms)\b", raw_text, re.IGNORECASE)
        )
        has_title_shape = bool(
            re.search(
                r"\b(flat|apartment|room|studio|house|loft|attic|villa|bilocale|trilocale|monolocale)\b",
                title_text,
                re.IGNORECASE,
            )
        )
        return has_listing_shape and has_title_shape

    @staticmethod
    def _deduplicate(listings: list[Listing]) -> list[Listing]:
        by_url: dict[str, Listing] = {}
        for listing in listings:
            existing = by_url.get(listing.listing_url)
            if existing is None:
                by_url[listing.listing_url] = listing
                continue
            merged = replace(
                existing,
                title=existing.title or listing.title,
                price_eur=existing.price_eur or listing.price_eur,
                city=existing.city or listing.city,
                zone=existing.zone or listing.zone,
                location_text=existing.location_text or listing.location_text,
                size_m2=existing.size_m2 or listing.size_m2,
                rooms=existing.rooms or listing.rooms,
                raw_text=existing.raw_text if len(existing.raw_text or "") >= len(listing.raw_text or "") else listing.raw_text,
            )
            by_url[listing.listing_url] = merged
        return list(by_url.values())
