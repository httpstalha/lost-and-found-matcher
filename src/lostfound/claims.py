"""Claim verification: the finder sets a secret-detail question.

Example: "Wallet ke andar kis bank ka card hai?" The claimant must answer
before staff hand the item over. Only a salted hash of the normalised
answer is stored, answers are compared fuzzily (typos, Roman Urdu/English
mix), and repeated wrong answers lock the claim.
"""
from __future__ import annotations

import difflib
import hashlib
import secrets
from dataclasses import dataclass, field

from .models import Report
from .textnorm import normalize_text  # noqa: F401  (re-exported for callers)

_SALT = "lostfound-claim-v1"


def normalize_answer(answer: str) -> str:
    # Keep single characters ("letter A" vs "letter B" must differ), unlike
    # description tokenising where they are noise.
    import re

    from .textnorm import SYNONYMS, normalize_text

    tokens = re.findall(r"[a-z0-9]+", normalize_text(answer or ""))
    return " ".join(SYNONYMS.get(t, t) for t in tokens)


def _token_hash(token: str, salt: str = _SALT) -> str:
    return hashlib.sha256(f"{salt}:{token}".encode()).hexdigest()[:16]


def hash_answer(answer: str, salt: str = _SALT) -> str:
    """Salted hash per answer token, joined with dots.

    Storing per-token hashes (never the plain answer) lets verification
    accept answers with extra/missing words or a different word order,
    while the stored value still does not reveal the answer at a glance.
    """
    tokens = normalize_answer(answer).split()
    return ".".join(_token_hash(t, salt) for t in tokens)


def set_secret(report: Report, question: str, answer: str) -> Report:
    if not question.strip():
        raise ValueError("secret question is required")
    if not normalize_answer(answer):
        raise ValueError("secret answer is required")
    report.secret_question = question.strip()
    report.secret_answer_hash = hash_answer(answer)
    return report


def answer_similarity(expected_hash: str, given: str, *, known_answer: str = "") -> float:
    """1.0 for an exact (normalised) answer; fuzzy score when the plain
    answer is available in-process (e.g. right after the finder sets it)."""
    if hash_answer(given) == expected_hash:
        return 1.0
    expected_tokens = set(expected_hash.split(".")) if expected_hash else set()
    given_tokens = set(hash_answer(given).split(".")) if normalize_answer(given) else set()
    overlap = (
        len(expected_tokens & given_tokens) / len(expected_tokens)
        if expected_tokens else 0.0
    )
    if overlap:
        return overlap
    if known_answer:
        a, b = normalize_answer(known_answer), normalize_answer(given)
        if not a or not b:
            return 0.0
        ratio = difflib.SequenceMatcher(None, a, b).ratio()
        tokens_a, tokens_b = set(a.split()), set(b.split())
        overlap = len(tokens_a & tokens_b) / max(len(tokens_a), 1)
        return max(ratio, overlap)
    return 0.0


def verify_answer(
    report: Report,
    given: str,
    *,
    known_answer: str = "",
    threshold: float = 0.8,
) -> bool:
    if not report.secret_answer_hash:
        return False
    return answer_similarity(
        report.secret_answer_hash, given, known_answer=known_answer
    ) >= threshold


@dataclass
class ClaimSession:
    """Tracks claim attempts for one found report and locks after failures."""

    report_id: str
    max_attempts: int = 3
    attempts: int = 0
    locked: bool = False
    verified: bool = False
    history: list[bool] = field(default_factory=list)

    @property
    def attempts_left(self) -> int:
        return max(0, self.max_attempts - self.attempts)

    def try_answer(
        self, report: Report, given: str, *, known_answer: str = ""
    ) -> dict:
        if report.id != self.report_id:
            raise ValueError("claim session is for a different report")
        if self.verified:
            return {"verified": True, "locked": False, "attempts_left": self.attempts_left,
                    "message": "already verified"}
        if self.locked:
            return {"verified": False, "locked": True, "attempts_left": 0,
                    "message": "claim locked after too many wrong answers; see staff"}
        ok = verify_answer(report, given, known_answer=known_answer)
        self.attempts += 1
        self.history.append(ok)
        if ok:
            self.verified = True
            return {"verified": True, "locked": False,
                    "attempts_left": self.attempts_left,
                    "message": "answer matched; item can be handed over"}
        if self.attempts >= self.max_attempts:
            self.locked = True
        return {"verified": False, "locked": self.locked,
                "attempts_left": self.attempts_left,
                "message": "answer did not match"}


def make_claim_code() -> str:
    """Short code staff can quote when handing an item over."""
    return "LF-" + secrets.token_hex(3).upper()
