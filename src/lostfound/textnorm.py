"""Text normalisation for English + Roman Urdu lost/found descriptions.

People describe the same item in different words and languages:
"mera kala batwa gum ho gaya" vs "black wallet found". Tokenising with
stopword removal and a synonym map brings those descriptions together
before TF-IDF compares them.
"""
from __future__ import annotations

import re
import unicodedata

STOPWORDS_EN = frozenset(
    "a an the and or of in on at near to from with without is was were are "
    "i my me it this that there here please found lost item thing one some "
    "any has have had been be for by".split()
)

# Roman Urdu function words that carry no item information.
STOPWORDS_ROMAN_URDU = frozenset(
    "mera meri mere hai hain tha thi gaya gayi gaye ho hua hui ka ki ke ko "
    "mein par se aur ya bhi nahi ek ye woh is us ne na kar karke wala wali "
    "mil mila mili gum kho gaya hai ji bhai sahab please koi kis kisi".split()
)

STOPWORDS = STOPWORDS_EN | STOPWORDS_ROMAN_URDU

# Variant -> canonical token. Covers Roman Urdu item names and common
# English synonyms so both sides of a match speak the same vocabulary.
SYNONYMS: dict[str, str] = {
    "phone": "mobile", "cellphone": "mobile", "cell": "mobile",
    "smartphone": "mobile", "mobail": "mobile",
    "batwa": "wallet", "batawa": "wallet", "purse": "wallet",
    "chabi": "keys", "chabiyan": "keys", "key": "keys", "keychain": "keys",
    "chashma": "glasses", "spectacles": "glasses", "aink": "glasses",
    "basta": "bag", "backpack": "bag", "handbag": "bag", "jhola": "bag",
    "ghari": "watch", "wristwatch": "watch",
    "kitab": "book", "kitabein": "book", "books": "book", "notebook": "book",
    "chhatri": "umbrella", "chatri": "umbrella",
    "kala": "black", "kali": "black", "safed": "white", "lal": "red",
    "neela": "blue", "neeli": "blue", "hara": "green", "hari": "green",
    "peela": "yellow", "bhoora": "brown", "gulabi": "pink",
    "sunehri": "golden", "gold": "golden", "chandi": "silver",
    "kalaa": "black", "grey": "gray", "slate": "gray",
    "earbuds": "headphones", "airpods": "headphones", "earphones": "headphones",
    "shanakhti": "id", "cnic": "id", "nic": "id",
    "card": "card", "atm": "card",
    "kapray": "clothing", "jacket": "clothing", "shawl": "clothing",
    "angoothi": "ring", "zevar": "jewellery", "jewelry": "jewellery",
    "laptop": "laptop", "notebook_pc": "laptop",
    "charger": "charger", "cable": "charger",
    "paisay": "cash", "paise": "cash", "rupees": "cash", "rupay": "cash",
}

COLOUR_SYNONYMS = {
    k: v for k, v in SYNONYMS.items()
    if v in {"black", "white", "red", "blue", "green", "yellow", "brown",
             "pink", "golden", "silver", "gray"}
}

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.lower()


def tokenize(text: str, *, drop_stopwords: bool = True) -> list[str]:
    tokens = []
    for raw in _TOKEN_RE.findall(normalize_text(text)):
        token = SYNONYMS.get(raw, raw)
        if drop_stopwords and (raw in STOPWORDS or token in STOPWORDS):
            continue
        if len(token) == 1 and not token.isdigit():
            continue
        tokens.append(token)
    return tokens


def normalize_colour(colour: str) -> str:
    tokens = tokenize(colour or "", drop_stopwords=True)
    if not tokens:
        return ""
    return COLOUR_SYNONYMS.get(tokens[0], tokens[0])


def normalize_brand(brand: str) -> str:
    return " ".join(tokenize(brand or "", drop_stopwords=False))


def token_set(text: str) -> set[str]:
    return set(tokenize(text))


def jaccard(a: str, b: str) -> float:
    sa, sb = token_set(a), token_set(b)
    if not sa and not sb:
        return 1.0
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)
