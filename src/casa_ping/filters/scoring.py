from __future__ import annotations

from casa_ping.config import Settings
from casa_ping.models import Listing
from casa_ping.utils.text import normalize_for_match


def score_listing(listing: Listing, settings: Settings) -> int:
    score = 50
    text = normalize_for_match(" ".join(filter(None, [listing.title, listing.zone, listing.location_text, listing.raw_text])))

    if listing.price_eur is None:
        score -= 12
    elif settings.max_price_eur is not None:
        budget_room = settings.max_price_eur - listing.price_eur
        if budget_room >= 150:
            score += 18
        elif budget_room >= 50:
            score += 10
        elif budget_room >= 0:
            score += 5

    if settings.allowed_zones and any(normalize_for_match(zone) in text for zone in settings.allowed_zones):
        score += 15

    if listing.size_m2 is None:
        score -= 8
    elif listing.size_m2 >= settings.min_size_m2 + 15:
        score += 12
    elif listing.size_m2 >= settings.min_size_m2:
        score += 6

    suspicious_keywords = ["asta", "vendita", "nuda proprieta", "diritto di superficie"]
    if any(keyword in text for keyword in suspicious_keywords):
        score -= 20

    return max(0, min(100, score))
