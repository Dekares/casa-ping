from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Listing:
    source: str
    title: str | None
    price_eur: int | None
    city: str | None
    zone: str | None
    location_text: str | None
    size_m2: int | None
    rooms: str | None
    listing_url: str
    listing_id: str | None
    raw_text: str | None
    score: int | None = None
    matched_reasons: list[str] = field(default_factory=list)
    rejected_reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass(slots=True)
class RentalEmail:
    uid: str
    subject: str
    sender: str | None
    plain_text: str | None
    html: str | None
    raw: bytes


@dataclass(slots=True)
class FilterResult:
    accepted: bool
    reasons: list[str] = field(default_factory=list)
    rejected_reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
