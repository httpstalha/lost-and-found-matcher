"""Match scoring: text + category + colour + brand + location + date.

Every component is a 0..1 score; the total is a weighted sum whose weights
add to 1.0, so a total can always be explained line by line to staff.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from .models import Report
from .textnorm import jaccard, normalize_brand, normalize_colour
from .tfidf import TfidfVectorizer, cosine_similarity

WEIGHTS = {
    "text": 0.45,
    "category": 0.15,
    "colour": 0.10,
    "brand": 0.10,
    "location": 0.10,
    "date": 0.10,
}

STRONG, POSSIBLE, WEAK = 0.70, 0.45, 0.25


def confidence_band(score: float) -> str:
    if score >= STRONG:
        return "strong"
    if score >= POSSIBLE:
        return "possible"
    if score >= WEAK:
        return "weak"
    return "none"


def category_score(a: Report, b: Report) -> float:
    if a.category == b.category:
        return 1.0
    if "other" in (a.category, b.category):
        return 0.4
    return 0.0


def colour_score(a: Report, b: Report) -> float:
    ca, cb = normalize_colour(a.colour), normalize_colour(b.colour)
    if not ca or not cb:
        return 0.5  # unknown colour neither confirms nor rules out
    return 1.0 if ca == cb else 0.0


def brand_score(a: Report, b: Report) -> float:
    ba, bb = normalize_brand(a.brand), normalize_brand(b.brand)
    if not ba or not bb:
        return 0.5
    if ba == bb:
        return 1.0
    return jaccard(ba, bb)


def location_score(a: Report, b: Report) -> float:
    if not a.location or not b.location:
        return 0.5
    if a.location == b.location:
        return 1.0
    if a.zone and a.zone == b.zone:
        return 0.6  # nearby places in the same zone
    return 0.1


def date_score(lost: Report, found: Report) -> float:
    """Found on/soon after the loss scores high; found *before* the loss
    cannot be the same item and scores zero."""
    gap = (found.reported_on - lost.reported_on).days
    if gap < 0:
        return 0.0
    if gap == 0:
        return 1.0
    if gap <= 2:
        return 0.9
    if gap <= 7:
        return 0.75
    if gap <= 14:
        return 0.55
    if gap <= 30:
        return 0.35
    if gap <= 60:
        return 0.2
    return 0.1


@dataclass
class MatchResult:
    lost_id: str
    found_id: str
    score: float
    band: str
    components: dict[str, float] = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "lost_id": self.lost_id,
            "found_id": self.found_id,
            "score": round(self.score, 4),
            "band": self.band,
            "components": {k: round(v, 4) for k, v in self.components.items()},
            "reasons": self.reasons,
        }


def _reasons(lost: Report, found: Report, comp: dict[str, float]) -> list[str]:
    reasons = []
    if comp["text"] >= 0.5:
        reasons.append("descriptions are very similar")
    elif comp["text"] >= 0.25:
        reasons.append("descriptions share key words")
    if comp["category"] == 1.0:
        reasons.append(f"same category ({lost.category})")
    if comp["colour"] == 1.0 and lost.colour:
        reasons.append(f"same colour ({normalize_colour(lost.colour)})")
    if comp["brand"] == 1.0 and lost.brand:
        reasons.append(f"same brand ({lost.brand})")
    if comp["location"] == 1.0 and lost.location:
        reasons.append(f"same place ({lost.location.replace('_', ' ')})")
    elif comp["location"] == 0.6:
        reasons.append("nearby places in the same zone")
    gap = (found.reported_on - lost.reported_on).days
    if 0 <= gap <= 2:
        reasons.append("found within two days of the loss")
    if gap < 0:
        reasons.append("found before it was reported lost")
    return reasons


def score_pair(
    lost: Report,
    found: Report,
    corpus: list[str] | None = None,
    vectorizer: TfidfVectorizer | None = None,
) -> MatchResult:
    if lost.kind != "lost" or found.kind != "found":
        raise ValueError("score_pair expects (lost, found) reports")
    if vectorizer is None:
        docs = list(corpus or []) + [lost.text, found.text]
        vectorizer = TfidfVectorizer().fit(docs)
    components = {
        "text": cosine_similarity(
            vectorizer.transform(lost.text), vectorizer.transform(found.text)
        ),
        "category": category_score(lost, found),
        "colour": colour_score(lost, found),
        "brand": brand_score(lost, found),
        "location": location_score(lost, found),
        "date": date_score(lost, found),
    }
    total = sum(WEIGHTS[name] * value for name, value in components.items())
    return MatchResult(
        lost_id=lost.id,
        found_id=found.id,
        score=round(total, 4),
        band=confidence_band(total),
        components=components,
        reasons=_reasons(lost, found, components),
    )


def find_matches(
    lost: Report,
    found_reports: list[Report],
    *,
    min_score: float = WEAK,
    limit: int = 10,
    today: date | None = None,
) -> list[MatchResult]:
    """Rank open found reports against one lost report, best first."""
    candidates = [r for r in found_reports if r.kind == "found" and r.status == "open"]
    corpus = [lost.text] + [r.text for r in candidates]
    vectorizer = TfidfVectorizer().fit(corpus)
    results = [score_pair(lost, r, vectorizer=vectorizer) for r in candidates]
    results = [r for r in results if r.score >= min_score]
    results.sort(key=lambda r: r.score, reverse=True)
    return results[:limit]


def find_matches_for_found(
    found: Report,
    lost_reports: list[Report],
    *,
    min_score: float = WEAK,
    limit: int = 10,
) -> list[MatchResult]:
    candidates = [r for r in lost_reports if r.kind == "lost" and r.status == "open"]
    corpus = [found.text] + [r.text for r in candidates]
    vectorizer = TfidfVectorizer().fit(corpus)
    results = [score_pair(r, found, vectorizer=vectorizer) for r in candidates]
    results = [r for r in results if r.score >= min_score]
    results.sort(key=lambda r: r.score, reverse=True)
    return results[:limit]


def duplicate_score(a: Report, b: Report) -> float:
    """Same-kind similarity used to flag duplicate reports of one item."""
    if a.kind != b.kind:
        return 0.0
    vectorizer = TfidfVectorizer().fit([a.text, b.text])
    text = cosine_similarity(vectorizer.transform(a.text), vectorizer.transform(b.text))
    parts = [
        (0.5, text),
        (0.15, category_score(a, b)),
        (0.1, colour_score(a, b)),
        (0.1, brand_score(a, b)),
        (0.1, location_score(a, b)),
        (0.05, 1.0 if abs((a.reported_on - b.reported_on).days) <= 3 else 0.3),
    ]
    return round(sum(w * v for w, v in parts), 4)


def find_duplicates(
    report: Report, others: list[Report], *, threshold: float = 0.75
) -> list[tuple[Report, float]]:
    scored = [
        (other, duplicate_score(report, other))
        for other in others
        if other.id != report.id and other.kind == report.kind and other.status == "open"
    ]
    return sorted(
        [(o, s) for o, s in scored if s >= threshold],
        key=lambda pair: pair[1],
        reverse=True,
    )
