"""TF-IDF vectoriser and cosine similarity, implemented from scratch.

No scikit-learn, no numpy: plain dicts and math, so the matching core runs
anywhere Python runs and every number can be explained in the README.
"""
from __future__ import annotations

import math
from collections import Counter

from .textnorm import tokenize


class TfidfVectorizer:
    """Fit IDF weights on a corpus, then turn texts into sparse vectors."""

    def __init__(self) -> None:
        self.idf: dict[str, float] = {}
        self.doc_count: int = 0

    def fit(self, documents: list[str]) -> "TfidfVectorizer":
        self.doc_count = len(documents)
        doc_freq: Counter[str] = Counter()
        for doc in documents:
            for token in set(tokenize(doc)):
                doc_freq[token] += 1
        n = max(self.doc_count, 1)
        # Smoothed IDF, always positive: log((1 + N) / (1 + df)) + 1
        self.idf = {
            token: math.log((1 + n) / (1 + df)) + 1.0
            for token, df in doc_freq.items()
        }
        return self

    def transform(self, text: str) -> dict[str, float]:
        tokens = tokenize(text)
        if not tokens:
            return {}
        counts = Counter(tokens)
        total = len(tokens)
        default_idf = math.log(1 + max(self.doc_count, 1)) + 1.0
        vector = {
            token: (count / total) * self.idf.get(token, default_idf)
            for token, count in counts.items()
        }
        norm = math.sqrt(sum(v * v for v in vector.values()))
        if norm == 0:
            return {}
        return {token: value / norm for token, value in vector.items()}

    def fit_transform(self, documents: list[str]) -> list[dict[str, float]]:
        self.fit(documents)
        return [self.transform(doc) for doc in documents]


def cosine_similarity(a: dict[str, float], b: dict[str, float]) -> float:
    """Cosine of two L2-normalised sparse vectors (their dot product)."""
    if not a or not b:
        return 0.0
    if len(a) > len(b):
        a, b = b, a
    score = sum(value * b.get(token, 0.0) for token, value in a.items())
    return max(0.0, min(1.0, score))


def text_similarity(text_a: str, text_b: str, corpus: list[str] | None = None) -> float:
    """TF-IDF cosine between two texts, IDF fitted on corpus + both texts."""
    docs = list(corpus or []) + [text_a, text_b]
    vectorizer = TfidfVectorizer().fit(docs)
    return cosine_similarity(
        vectorizer.transform(text_a), vectorizer.transform(text_b)
    )
