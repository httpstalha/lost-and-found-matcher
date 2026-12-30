"""Notification messages in Roman Urdu and English.

Written to be pasted into WhatsApp/SMS: short, no sensitive detail, and the
secret claim question is mentioned without revealing its answer.
"""
from __future__ import annotations

from .matcher import MatchResult
from .models import Report

LANGUAGES = ("roman_urdu", "english")


def _check(language: str) -> str:
    language = (language or "roman_urdu").strip().lower()
    if language not in LANGUAGES:
        raise ValueError(f"language must be one of {LANGUAGES}")
    return language


def mask_phone(phone: str) -> str:
    phone = (phone or "").strip()
    if len(phone) <= 4:
        return phone
    return phone[:4] + "****" + phone[-2:]


def _band_text(band: str, language: str) -> str:
    if language == "english":
        return {"strong": "a strong match", "possible": "a possible match",
                "weak": "a weak possible match"}.get(band, "a possible match")
    return {"strong": "bohat mazboot match", "possible": "mumkina match",
            "weak": "kamzor mumkina match"}.get(band, "mumkina match")


def match_notification(
    lost: Report, found: Report, match: MatchResult, language: str = "roman_urdu"
) -> str:
    language = _check(language)
    place = found.location.replace("_", " ") or "lost and found desk"
    percent = round(match.score * 100)
    if language == "english":
        lines = [
            f"Assalam o Alaikum {lost.contact_name or 'there'}, good news!",
            f"We found {_band_text(match.band, language)} ({percent}%) for your "
            f"lost item: {lost.title}.",
            f"A similar item ({found.title}) was handed in at {place}.",
        ]
        if found.secret_question:
            lines.append(
                "To claim it, please answer the verification question at the desk: "
                f"\"{found.secret_question}\""
            )
        lines.append("Please bring your student/office ID card when you come.")
        return "\n".join(lines)
    lines = [
        f"Assalam o Alaikum {lost.contact_name or 'janab'}, khushkhabri hai!",
        f"Aap ki gumshuda cheez ({lost.title}) ka {_band_text(match.band, language)} "
        f"mil gaya hai ({percent}%).",
        f"Isi jaisi cheez ({found.title}) {place} par jama karwayi gayi hai.",
    ]
    if found.secret_question:
        lines.append(
            "Cheez lene ke liye desk par is sawal ka jawab dena hoga: "
            f"\"{found.secret_question}\""
        )
    lines.append("Aate waqt apna student/office ID card zaroor le aayein.")
    return "\n".join(lines)


def claim_confirmation(report: Report, claim_code: str, language: str = "roman_urdu") -> str:
    language = _check(language)
    if language == "english":
        return (
            f"Your claim for \"{report.title}\" is verified. "
            f"Please quote code {claim_code} at the lost and found desk to collect it."
        )
    return (
        f"Aap ka \"{report.title}\" ka claim verify ho gaya hai. "
        f"Desk par code {claim_code} bata kar cheez wasool kar lein."
    )


def expiry_notice(report: Report, language: str = "roman_urdu") -> str:
    language = _check(language)
    if language == "english":
        return (
            f"Your {report.kind} report \"{report.title}\" has expired without a "
            "confirmed match. You can file a fresh report if the item is still missing."
        )
    kind = "gumshudgi" if report.kind == "lost" else "milne"
    return (
        f"Aap ki {kind} ki report \"{report.title}\" muddat khatam honay par band "
        "kar di gayi hai. Agar cheez abhi tak nahi mili to nayi report darj karwa dein."
    )


def finder_thank_you(report: Report, language: str = "roman_urdu") -> str:
    language = _check(language)
    if language == "english":
        return (
            f"JazakAllah khairan for handing in \"{report.title}\" at the desk. "
            "We will try our best to return it to its owner."
        )
    return (
        f"JazakAllah khairan, aap ne \"{report.title}\" desk par jama karwayi. "
        "Hum poori koshish karein ge ke ye asal malik tak pohnch jaye."
    )
