import pytest

from lostfound.textnorm import (
    jaccard,
    normalize_brand,
    normalize_colour,
    tokenize,
)
from lostfound.tfidf import TfidfVectorizer, cosine_similarity, text_similarity


@pytest.mark.parametrize("raw,expected", [
    ("kala", "black"), ("Kali", "black"), ("safed", "white"),
    ("neela", "blue"), ("lal", "red"), ("hara", "green"),
    ("peela", "yellow"), ("gulabi", "pink"), ("grey", "gray"),
    ("black", "black"), ("", ""),
])
def test_normalize_colour(raw, expected):
    assert normalize_colour(raw) == expected


@pytest.mark.parametrize("text,expected_token", [
    ("mera batwa gum ho gaya", "wallet"),
    ("my phone is lost", "mobile"),
    ("chabiyan kho gayi", "keys"),
    ("chashma library mein", "glasses"),
    ("kala basta", "bag"),
    ("ghari canteen mein", "watch"),
    ("chhatri reh gayi", "umbrella"),
    ("earbuds case", "headphones"),
    ("CNIC card", "id"),
])
def test_synonyms_in_tokenize(text, expected_token):
    assert expected_token in tokenize(text)


def test_stopwords_removed_english_and_roman_urdu():
    tokens = tokenize("mera kala batwa gum ho gaya hai")
    assert "mera" not in tokens
    assert "gaya" not in tokens
    assert "wallet" in tokens and "black" in tokens


def test_tokenize_lowercases_and_strips_punctuation():
    assert tokenize("Black, WALLET!") == ["black", "wallet"]


def test_tokenize_empty():
    assert tokenize("") == []
    assert tokenize(None) == []


def test_normalize_brand():
    assert normalize_brand("Samsung") == "samsung"
    assert normalize_brand("") == ""


def test_jaccard_identical_and_disjoint():
    assert jaccard("black wallet", "black wallet") == 1.0
    assert jaccard("black wallet", "pink bottle") == 0.0
    assert 0 < jaccard("black wallet card", "black wallet") < 1


def test_tfidf_identical_texts_cosine_one():
    assert text_similarity("black wallet with card", "black wallet with card") == pytest.approx(1.0)


def test_tfidf_unrelated_texts_low():
    assert text_similarity("black wallet card", "pink water bottle") < 0.1


def test_tfidf_roman_urdu_matches_english():
    sim = text_similarity("mera kala batwa gum ho gaya", "black wallet found")
    assert sim > 0.5


def test_tfidf_rare_word_weighs_more():
    corpus = ["black wallet", "black bag", "black umbrella", "black leather wallet"]
    vec = TfidfVectorizer().fit(corpus)
    assert vec.idf["leather"] > vec.idf["black"]


def test_vector_is_unit_length():
    vec = TfidfVectorizer().fit(["black wallet card", "blue phone"])
    vector = vec.transform("black wallet")
    assert sum(v * v for v in vector.values()) == pytest.approx(1.0)


def test_transform_empty_text():
    vec = TfidfVectorizer().fit(["black wallet"])
    assert vec.transform("") == {}
    assert vec.transform("mera hai gaya") == {}


def test_cosine_with_empty_vector():
    assert cosine_similarity({}, {"a": 1.0}) == 0.0
    assert cosine_similarity({"a": 1.0}, {}) == 0.0


def test_cosine_bounds():
    vec = TfidfVectorizer().fit(["a b c", "b c d", "x y z"])
    a, b = vec.transform("a b c"), vec.transform("b c d")
    assert 0.0 <= cosine_similarity(a, b) <= 1.0
