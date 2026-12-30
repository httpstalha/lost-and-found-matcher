from datetime import timedelta

import pytest

from conftest import BASE, make_report
from lostfound.matcher import (
    WEIGHTS,
    brand_score,
    category_score,
    colour_score,
    confidence_band,
    date_score,
    duplicate_score,
    find_duplicates,
    find_matches,
    find_matches_for_found,
    location_score,
    score_pair,
)
from lostfound.models import Report


def test_report_defaults_and_id_prefix():
    lost = make_report("lost")
    found = make_report("found")
    assert lost.id.startswith("L")
    assert found.id.startswith("F")
    assert lost.status == "open"


@pytest.mark.parametrize("kwargs", [
    {"kind": "stolen"},
    {"kind": "lost", "title": "  "},
    {"kind": "lost", "status": "pending"},
])
def test_report_validation(kwargs):
    kwargs.setdefault("title", "Wallet")
    with pytest.raises(ValueError):
        Report(**kwargs)


def test_unknown_category_becomes_other():
    assert make_report(category="spaceship").category == "other"


def test_category_and_location_slugified():
    report = make_report(category="Mobile Phone", location="Lecture Hall")
    assert report.category == "mobile_phone"
    assert report.location == "lecture_hall"
    assert report.zone == "campus"


def test_zone_lookup():
    assert make_report(location="waiting_area").zone == "terminal"
    assert make_report(location="nowhere").zone == ""


def test_expiry():
    report = make_report(days_ago=61)
    assert report.is_expired(today=BASE)
    assert not make_report(days_ago=10).is_expired(today=BASE)
    claimed = make_report(days_ago=100, status="claimed")
    assert not claimed.is_expired(today=BASE)


def test_public_dict_hides_hash_and_masks_phone():
    report = make_report()
    report.secret_answer_hash = "abc123"
    public = report.public_dict()
    assert "secret_answer_hash" not in public
    assert public["contact_phone"] == "0300****67"


def test_to_dict_round_trip():
    report = make_report(id="L999")
    clone = Report.from_dict(report.to_dict())
    assert clone.id == "L999"
    assert clone.reported_on == report.reported_on
    assert clone.title == report.title


@pytest.mark.parametrize("score,band", [
    (0.95, "strong"), (0.70, "strong"), (0.69, "possible"),
    (0.45, "possible"), (0.44, "weak"), (0.25, "weak"), (0.24, "none"),
    (0.0, "none"),
])
def test_confidence_bands(score, band):
    assert confidence_band(score) == band


def test_weights_sum_to_one():
    assert sum(WEIGHTS.values()) == pytest.approx(1.0)


def test_category_score():
    assert category_score(make_report(), make_report("found")) == 1.0
    assert category_score(make_report(), make_report("found", category="keys")) == 0.0
    assert category_score(make_report(category="other"), make_report("found")) == 0.4


def test_colour_score_roman_urdu():
    assert colour_score(make_report(colour="black"), make_report("found", colour="kala")) == 1.0
    assert colour_score(make_report(colour="black"), make_report("found", colour="red")) == 0.0
    assert colour_score(make_report(colour=""), make_report("found")) == 0.5


def test_brand_score():
    assert brand_score(make_report(brand="Samsung"), make_report("found", brand="samsung")) == 1.0
    assert brand_score(make_report(brand=""), make_report("found", brand="Dell")) == 0.5
    assert brand_score(make_report(brand="Samsung"), make_report("found", brand="Apple")) == 0.0


def test_location_score_same_nearby_far_unknown():
    assert location_score(make_report(), make_report("found")) == 1.0
    nearby = make_report("found", location="library")  # same campus zone
    assert location_score(make_report(), nearby) == 0.6
    far = make_report("found", location="waiting_area")
    assert location_score(make_report(), far) == 0.1
    assert location_score(make_report(location=""), make_report("found")) == 0.5


@pytest.mark.parametrize("lost_days_ago,found_days_ago,expected", [
    (3, 3, 1.0), (3, 2, 0.9), (7, 0, 0.75), (14, 0, 0.55),
    (30, 0, 0.35), (90, 0, 0.1), (1, 5, 0.0),  # found before lost
])
def test_date_score(lost_days_ago, found_days_ago, expected):
    lost = make_report(days_ago=lost_days_ago)
    found = make_report("found", days_ago=found_days_ago)
    assert date_score(lost, found) == expected


def test_score_pair_strong_for_true_match(reports):
    by_id = {r.id: r for r in reports}
    result = score_pair(by_id["L001"], by_id["F001"])
    assert result.band == "strong"
    assert result.score >= 0.7
    assert result.reasons


def test_score_pair_rejects_wrong_kinds(reports):
    by_id = {r.id: r for r in reports}
    with pytest.raises(ValueError):
        score_pair(by_id["F001"], by_id["L001"])


def test_score_pair_components_present(reports):
    by_id = {r.id: r for r in reports}
    result = score_pair(by_id["L002"], by_id["F002"])
    assert set(result.components) == set(WEIGHTS)
    assert all(0.0 <= v <= 1.0 for v in result.components.values())


def test_find_matches_ranks_true_match_first(reports):
    by_id = {r.id: r for r in reports}
    found = [r for r in reports if r.kind == "found"]
    for lost_id, found_id in [("L001", "F001"), ("L004", "F004"), ("L006", "F006")]:
        results = find_matches(by_id[lost_id], found)
        assert results[0].found_id == found_id


def test_find_matches_respects_min_score_and_limit(reports):
    by_id = {r.id: r for r in reports}
    found = [r for r in reports if r.kind == "found"]
    assert find_matches(by_id["L001"], found, min_score=0.99) == []
    assert len(find_matches(by_id["L001"], found, min_score=0.0, limit=2)) == 2


def test_find_matches_ignores_non_open(reports):
    by_id = {r.id: r for r in reports}
    by_id["F001"].status = "claimed"
    results = find_matches(by_id["L001"], [r for r in reports if r.kind == "found"])
    assert all(r.found_id != "F001" for r in results)


def test_find_matches_for_found(reports):
    by_id = {r.id: r for r in reports}
    results = find_matches_for_found(by_id["F003"], [r for r in reports if r.kind == "lost"])
    assert results[0].lost_id == "L003"


def test_duplicate_detection():
    original = make_report(id="L100")
    copy = make_report(id="L101", title="Black wallet lost",
                       description="Kala batwa andar CNIC hai")
    different = make_report(id="L102", title="Pink bottle", category="other",
                            colour="pink", location="library",
                            description="Gulabi bottle")
    assert duplicate_score(original, copy) > duplicate_score(original, different)
    dupes = find_duplicates(original, [copy, different])
    assert [d[0].id for d in dupes] == ["L101"]


def test_duplicate_score_cross_kind_is_zero():
    assert duplicate_score(make_report(), make_report("found")) == 0.0


def test_unmatched_lost_has_no_strong_match(reports):
    by_id = {r.id: r for r in reports}
    results = find_matches(by_id["L007"], [r for r in reports if r.kind == "found"])
    assert all(r.band != "strong" for r in results)


def test_age_days():
    assert make_report(days_ago=5).age_days(today=BASE) == 5
    assert make_report(days_ago=0).expires_on() == BASE + timedelta(days=60)
