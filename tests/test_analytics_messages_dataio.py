from pathlib import Path

import pytest

from conftest import BASE, make_report
from lostfound import analytics, messages
from lostfound.dataio import export_csv, import_csv, parse_csv, reports_to_csv
from lostfound.matcher import find_matches
from lostfound.sample import sample_pairs, sample_reports

DATA = Path(__file__).resolve().parents[1] / "data"


def test_sample_dataset_shape(reports):
    assert len([r for r in reports if r.kind == "lost"]) == 7
    assert len([r for r in reports if r.kind == "found"]) == 8
    ids = {r.id for r in reports}
    for lost_id, found_id in sample_pairs():
        assert lost_id in ids and found_id in ids


def test_match_rate():
    reports = [
        make_report(id="L1", status="claimed"),
        make_report(id="L2", status="matched"),
        make_report(id="L3"),
        make_report(id="L4"),
        make_report("found", id="F1"),
    ]
    assert analytics.match_rate(reports) == 0.5
    assert analytics.match_rate([]) == 0.0


def test_median_days_to_match(reports):
    by_id = {r.id: r for r in reports}
    pairs = [(by_id[l], by_id[f]) for l, f in sample_pairs()]
    median = analytics.median_days_to_match(pairs)
    assert median is not None and 0 <= median <= 2
    assert analytics.median_days_to_match([]) is None


def test_summarise(reports):
    summary = analytics.summarise(reports, today=BASE)
    assert summary["total_reports"] == 15
    assert summary["lost"] == 7 and summary["found"] == 8
    assert summary["top_categories"]
    assert summary["top_locations"]
    assert summary["top_zones"][0]["name"] == "campus"
    assert set(summary["match_bands"]) == {"strong", "possible", "weak"}


def _top_match(reports, lost_id="L001"):
    by_id = {r.id: r for r in reports}
    lost = by_id[lost_id]
    result = find_matches(lost, [r for r in reports if r.kind == "found"])[0]
    return lost, by_id[result.found_id], result


def test_match_notification_roman_urdu(reports):
    lost, found, result = _top_match(reports)
    text = messages.match_notification(lost, found, result)
    assert "Assalam o Alaikum" in text
    assert "Ahmed Raza" in text
    assert "kis bank ka card" in text  # secret question quoted
    assert "Meezan" not in text  # answer never revealed


def test_match_notification_english(reports):
    lost, found, result = _top_match(reports)
    text = messages.match_notification(lost, found, result, language="english")
    assert "good news" in text
    assert "strong match" in text


def test_message_language_validation(reports):
    lost, found, result = _top_match(reports)
    with pytest.raises(ValueError):
        messages.match_notification(lost, found, result, language="urdu_script")


def test_claim_confirmation_both_languages():
    report = make_report("found")
    assert "LF-ABC123" in messages.claim_confirmation(report, "LF-ABC123")
    assert "verified" in messages.claim_confirmation(
        report, "LF-ABC123", language="english")


def test_expiry_and_thank_you_messages():
    assert "report" in messages.expiry_notice(make_report())
    assert "expired" in messages.expiry_notice(make_report(), language="english")
    assert "JazakAllah" in messages.finder_thank_you(make_report("found"))
    assert "JazakAllah" in messages.finder_thank_you(
        make_report("found"), language="english")


def test_mask_phone():
    assert messages.mask_phone("03001234567") == "0300****67"
    assert messages.mask_phone("123") == "123"
    assert messages.mask_phone("") == ""


def test_csv_round_trip(reports):
    text = reports_to_csv(reports)
    parsed, errors = parse_csv(text)
    assert errors == []
    assert len(parsed) == len(reports)
    assert {r.id for r in parsed} == {r.id for r in reports}


def test_csv_import_sample_files():
    lost, lost_errors = import_csv(DATA / "sample_lost.csv", default_kind="lost")
    found, found_errors = import_csv(DATA / "sample_found.csv", default_kind="found")
    assert lost_errors == [] and found_errors == []
    assert len(lost) == 7 and len(found) == 8
    results = find_matches(lost[0], found)
    assert results[0].found_id == "F001"


def test_csv_bad_rows_reported_not_fatal():
    text = (
        "id,kind,title,category,reported_on\n"
        "L1,lost,Black wallet,wallet,2026-01-10\n"
        "L2,stolen,Bad row,wallet,2026-01-10\n"
        "L3,lost,,wallet,2026-01-10\n"
    )
    parsed, errors = parse_csv(text)
    assert [r.id for r in parsed] == ["L1"]
    assert len(errors) == 2


def test_csv_empty():
    parsed, errors = parse_csv("")
    assert parsed == [] and errors


def test_csv_secret_question_imported_as_hash():
    text = (
        "id,kind,title,reported_on,secret_question,secret_answer\n"
        "F1,found,Black wallet,2026-01-10,Kis bank ka card?,Meezan Bank\n"
    )
    parsed, errors = parse_csv(text)
    assert errors == []
    assert parsed[0].secret_question.startswith("Kis bank")
    assert "meezan" not in parsed[0].secret_answer_hash.lower()


def test_export_csv_file(reports, tmp_path):
    path = export_csv(reports, tmp_path / "out.csv")
    parsed, errors = import_csv(path)
    assert errors == [] and len(parsed) == 15


def test_config_defaults_and_env(monkeypatch):
    from lostfound.config import load_settings

    settings = load_settings()
    assert settings.expiry_days == 60
    monkeypatch.setenv("LOSTFOUND_EXPIRY_DAYS", "30")
    assert load_settings().expiry_days == 30
