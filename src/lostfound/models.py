"""Core data model: one lost or found report."""
from __future__ import annotations

import itertools
import re
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta

KINDS = ("lost", "found")
STATUSES = ("open", "matched", "claimed", "expired", "closed")

CATEGORIES = (
    "mobile_phone", "wallet", "keys", "bag", "documents", "laptop",
    "headphones", "watch", "jewellery", "clothing", "books",
    "umbrella", "glasses", "charger", "other",
)

# Common places where things get lost/found, grouped into zones so that
# "nearby" places (same zone) score higher than far-apart ones.
ZONES: dict[str, tuple[str, ...]] = {
    "campus": ("library", "cafeteria", "lecture_hall", "hostel", "admin_block", "parking"),
    "terminal": ("waiting_area", "ticket_counter", "platform", "bus", "rickshaw_stand"),
    "office": ("reception", "meeting_room", "desk_area", "lift_lobby", "canteen"),
    "market": ("main_bazaar", "food_street", "mall_entrance", "car_park"),
}

LOCATION_ZONE: dict[str, str] = {
    place: zone for zone, places in ZONES.items() for place in places
}

DEFAULT_EXPIRY_DAYS = 60
_counter = itertools.count(1)


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", (text or "").strip().lower()).strip("_")
    return slug or "other"


@dataclass
class Report:
    """A single lost or found item report."""

    kind: str
    title: str
    description: str = ""
    category: str = "other"
    colour: str = ""
    brand: str = ""
    location: str = ""
    reported_on: date = field(default_factory=date.today)
    contact_name: str = ""
    contact_phone: str = ""
    status: str = "open"
    id: str = ""
    secret_question: str = ""
    secret_answer_hash: str = ""

    def __post_init__(self) -> None:
        self.kind = (self.kind or "").strip().lower()
        if self.kind not in KINDS:
            raise ValueError(f"kind must be one of {KINDS}, got {self.kind!r}")
        if not (self.title or "").strip():
            raise ValueError("title is required")
        self.title = self.title.strip()
        self.description = (self.description or "").strip()
        self.category = slugify(self.category)
        if self.category not in CATEGORIES:
            self.category = "other"
        self.colour = slugify(self.colour) if self.colour else ""
        self.brand = (self.brand or "").strip().lower()
        self.location = slugify(self.location) if self.location else ""
        if isinstance(self.reported_on, str):
            self.reported_on = date.fromisoformat(self.reported_on)
        self.status = (self.status or "open").strip().lower()
        if self.status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}, got {self.status!r}")
        if not self.id:
            prefix = "L" if self.kind == "lost" else "F"
            self.id = f"{prefix}{next(_counter):04d}"

    @property
    def zone(self) -> str:
        return LOCATION_ZONE.get(self.location, "")

    @property
    def text(self) -> str:
        """Text used for TF-IDF: title repeated so it weighs more."""
        return f"{self.title} {self.title} {self.description} {self.brand} {self.colour}"

    def expires_on(self, expiry_days: int = DEFAULT_EXPIRY_DAYS) -> date:
        return self.reported_on + timedelta(days=expiry_days)

    def is_expired(self, today: date | None = None, expiry_days: int = DEFAULT_EXPIRY_DAYS) -> bool:
        today = today or date.today()
        return self.status == "open" and today > self.expires_on(expiry_days)

    def age_days(self, today: date | None = None) -> int:
        return ((today or date.today()) - self.reported_on).days

    def to_dict(self) -> dict:
        data = asdict(self)
        data["reported_on"] = self.reported_on.isoformat()
        data["zone"] = self.zone
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Report":
        allowed = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        clean = {k: v for k, v in dict(data).items() if k in allowed}
        return cls(**clean)

    def public_dict(self) -> dict:
        """Safe view: never expose the secret answer hash or full phone."""
        data = self.to_dict()
        data.pop("secret_answer_hash", None)
        phone = data.get("contact_phone") or ""
        if len(phone) > 4:
            data["contact_phone"] = phone[:4] + "****" + phone[-2:]
        return data
