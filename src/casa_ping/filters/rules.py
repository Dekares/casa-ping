from __future__ import annotations

from casa_ping.config import Settings
from casa_ping.models import FilterResult, Listing
from casa_ping.utils.text import normalize_for_match


class RuleEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def evaluate(self, listing: Listing) -> FilterResult:
        reasons: list[str] = []
        rejected: list[str] = []
        warnings: list[str] = []
        text = self._listing_text(listing)

        if listing.price_eur is None:
            warnings.append("Price missing; verify manually")
        else:
            if self.settings.max_price_eur is not None and listing.price_eur > self.settings.max_price_eur:
                rejected.append(f"Price above max budget ({listing.price_eur} > {self.settings.max_price_eur})")
            elif self.settings.max_price_eur is not None:
                reasons.append("Under your max budget")
            if listing.price_eur < self.settings.min_price_eur:
                rejected.append(f"Price below minimum ({listing.price_eur} < {self.settings.min_price_eur})")
            if self._is_suspiciously_cheap(listing):
                warnings.append("Suspiciously low price; verify conditions carefully")

        if listing.size_m2 is None:
            warnings.append("Size missing; verify manually")
        elif listing.size_m2 < self.settings.min_size_m2:
            rejected.append(f"Size below minimum ({listing.size_m2} < {self.settings.min_size_m2})")
        else:
            reasons.append("Size above minimum")

        if self.settings.city:
            wanted_city = normalize_for_match(self.settings.city)
            listing_city = normalize_for_match(listing.city)
            if listing_city and wanted_city != listing_city:
                rejected.append(f"Different city detected ({listing.city})")
            elif wanted_city in text:
                reasons.append(f"City matched: {self.settings.city}")

        allowed = [normalize_for_match(zone) for zone in self.settings.allowed_zones]
        if allowed:
            if any(zone and zone in text for zone in allowed):
                reasons.append("Allowed zone detected")
            else:
                rejected.append("No allowed zone detected")

        for zone in self.settings.blocked_zones:
            if normalize_for_match(zone) in text:
                rejected.append(f"Blocked zone detected: {zone}")

        for keyword in self.settings.blocked_keywords:
            if normalize_for_match(keyword) in text:
                rejected.append(f"Blocked keyword detected: {keyword}")

        required = [normalize_for_match(keyword) for keyword in self.settings.required_keywords]
        if required and not any(keyword in text for keyword in required):
            rejected.append("No required keyword detected")
        elif required:
            reasons.append("Required keyword detected")

        return FilterResult(accepted=not rejected, reasons=reasons, rejected_reasons=rejected, warnings=warnings)

    @staticmethod
    def _listing_text(listing: Listing) -> str:
        return normalize_for_match(
            " ".join(
                part
                for part in [
                    listing.title,
                    listing.city,
                    listing.zone,
                    listing.location_text,
                    listing.rooms,
                    listing.raw_text,
                ]
                if part
            )
        )

    def _is_suspiciously_cheap(self, listing: Listing) -> bool:
        if listing.price_eur is None:
            return False
        city = normalize_for_match(self.settings.city or listing.city)
        if city == "torino":
            return listing.price_eur < 300
        return listing.price_eur < 250
