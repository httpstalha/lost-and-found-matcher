"""Operational analytics for a lost-and-found desk."""
from __future__ import annotations

import statistics
from collections import Counter
from datetime import date

from .matcher import MatchResult
from .models import Report


def _top(counter: Counter, limit: int = 5) -> list[dict]:
    return [{"name": name, "count": count} for name, count in counter.most_common(limit)]


def match_rate(reports: list[Report]) -> float:
    """Share of lost reports that reached matched/claimed status."""
    lost = [r for r in reports if r.kind == "lost"]
    if not lost:
        return 0.0
    resolved = [r for r in lost if r.status in ("matched", "claimed")]
    return round(len(resolved) / len(lost), 4)


def median_days_to_match(pairs: list[tuple[Report, Report]]) -> float | None:
    gaps = [
        (found.reported_on - lost.reported_on).days
        for lost, found in pairs
        if found.reported_on >= lost.reported_on
    ]
    if not gaps:
        return None
    return float(statistics.median(gaps))


def summarise(
    reports: list[Report],
    matches: list[MatchResult] | None = None,
    matched_pairs: list[tuple[Report, Report]] | None = None,
    today: date | None = None,
) -> dict:
    today = today or date.today()
    by_kind = Counter(r.kind for r in reports)
    by_status = Counter(r.status for r in reports)
    bands = Counter(m.band for m in (matches or []))
    open_reports = [r for r in reports if r.status == "open"]
    return {
        "total_reports": len(reports),
        "lost": by_kind.get("lost", 0),
        "found": by_kind.get("found", 0),
        "open": len(open_reports),
        "by_status": dict(by_status),
        "match_rate": match_rate(reports),
        "top_categories": _top(Counter(r.category for r in reports)),
        "top_locations": _top(Counter(r.location for r in reports if r.location)),
        "top_zones": _top(Counter(r.zone for r in reports if r.zone)),
        "median_days_to_match": median_days_to_match(matched_pairs or []),
        "match_bands": {band: bands.get(band, 0) for band in ("strong", "possible", "weak")},
        "average_open_age_days": (
            round(statistics.mean(r.age_days(today) for r in open_reports), 1)
            if open_reports else 0.0
        ),
        "expiring_soon": sum(
            1 for r in open_reports if 0 <= (r.expires_on() - today).days <= 7
        ),
    }
