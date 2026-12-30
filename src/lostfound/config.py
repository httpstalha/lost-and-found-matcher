"""Optional environment configuration (see .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class Settings:
    project_name: str = "Lost and Found Matcher"
    expiry_days: int = 60
    strong_threshold: float = 0.70
    possible_threshold: float = 0.45
    weak_threshold: float = 0.25
    max_claim_attempts: int = 3
    default_language: str = "roman_urdu"


def load_settings() -> Settings:
    return Settings(
        project_name=os.getenv("LOSTFOUND_PROJECT_NAME", "Lost and Found Matcher"),
        expiry_days=int(os.getenv("LOSTFOUND_EXPIRY_DAYS", "60")),
        strong_threshold=float(os.getenv("LOSTFOUND_STRONG_THRESHOLD", "0.70")),
        possible_threshold=float(os.getenv("LOSTFOUND_POSSIBLE_THRESHOLD", "0.45")),
        weak_threshold=float(os.getenv("LOSTFOUND_WEAK_THRESHOLD", "0.25")),
        max_claim_attempts=int(os.getenv("LOSTFOUND_MAX_CLAIM_ATTEMPTS", "3")),
        default_language=os.getenv("LOSTFOUND_DEFAULT_LANGUAGE", "roman_urdu"),
    )
