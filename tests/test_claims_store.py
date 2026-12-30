import pytest

from conftest import BASE, make_report
from lostfound.claims import (
    ClaimSession,
    answer_similarity,
    hash_answer,
    make_claim_code,
    normalize_answer,
    set_secret,
    verify_answer,
)
from lostfound.store import ReportStore


def found_with_secret():
    report = make_report("found", id="F500")
    set_secret(report, "Wallet ke andar kis bank ka card hai?", "Meezan Bank")
    return report


def test_set_secret_stores_hash_not_plain():
    report = found_with_secret()
    assert report.secret_question.startswith("Wallet")
    assert "meezan" not in report.secret_answer_hash.lower()
    assert report.secret_answer_hash


@pytest.mark.parametrize("question,answer", [("", "x"), ("Q?", ""), ("Q?", "   ")])
def test_set_secret_validation(question, answer):
    with pytest.raises(ValueError):
        set_secret(make_report("found"), question, answer)


@pytest.mark.parametrize("given", [
    "Meezan Bank", "meezan bank", "MEEZAN BANK!", "bank meezan",
    "Meezan Bank ka card hai",
])
def test_verify_answer_accepts_variants(given):
    assert verify_answer(found_with_secret(), given)


@pytest.mark.parametrize("given", ["HBL", "Allied Bank", "", "cash"])
def test_verify_answer_rejects_wrong(given):
    assert not verify_answer(found_with_secret(), given)


def test_verify_without_secret_is_false():
    assert not verify_answer(make_report("found"), "anything")


def test_hash_is_deterministic_and_salted():
    assert hash_answer("Meezan Bank") == hash_answer("meezan bank")
    assert hash_answer("Meezan Bank") != hash_answer("Meezan Bank", salt="other")


def test_normalize_answer():
    assert normalize_answer("  Meezan   BANK! ") == "meezan bank"


def test_answer_similarity_partial():
    report = found_with_secret()
    assert answer_similarity(report.secret_answer_hash, "Meezan") == 0.5
    assert answer_similarity(report.secret_answer_hash, "Meezan Bank") == 1.0


def test_claim_session_success():
    report = found_with_secret()
    session = ClaimSession(report_id=report.id)
    result = session.try_answer(report, "Meezan Bank")
    assert result["verified"] is True
    assert session.verified
    again = session.try_answer(report, "wrong")
    assert again["verified"] is True  # already verified stays verified


def test_claim_session_locks_after_three_wrong():
    report = found_with_secret()
    session = ClaimSession(report_id=report.id, max_attempts=3)
    for _ in range(3):
        result = session.try_answer(report, "HBL")
    assert result["locked"] is True
    assert result["attempts_left"] == 0
    # Even the right answer is refused once locked; staff must intervene.
    assert session.try_answer(report, "Meezan Bank")["verified"] is False


def test_claim_session_attempts_left_counts_down():
    report = found_with_secret()
    session = ClaimSession(report_id=report.id)
    assert session.try_answer(report, "HBL")["attempts_left"] == 2
    assert session.try_answer(report, "UBL")["attempts_left"] == 1


def test_claim_session_wrong_report():
    session = ClaimSession(report_id="F999")
    with pytest.raises(ValueError):
        session.try_answer(found_with_secret(), "Meezan Bank")


def test_claim_code_format():
    code = make_claim_code()
    assert code.startswith("LF-")
    assert len(code) == 9
    assert make_claim_code() != make_claim_code()


def test_store_add_get_list_filters(store):
    assert len(store) == 15
    assert store.get("L001").kind == "lost"
    assert len(store.list(kind="found")) == 8
    assert len(store.list(kind="lost", status="open")) == 7
    assert len(store.list(category="wallet")) == 2
    assert "L001" in store


def test_store_duplicate_id_rejected(store):
    with pytest.raises(ValueError):
        store.add(make_report(id="L001"))


def test_store_missing_id(store):
    with pytest.raises(KeyError):
        store.get("NOPE")


def test_store_remove_and_status(store):
    store.update_status("L001", "matched")
    assert store.get("L001").status == "matched"
    with pytest.raises(ValueError):
        store.update_status("L001", "pending")
    removed = store.remove("L001")
    assert removed.id == "L001"
    assert "L001" not in store


def test_store_duplicate_check_on_add():
    store = ReportStore([make_report(id="L100")])
    near_copy = make_report(id="L101", title="Black wallet lost",
                            description="Kala batwa andar CNIC hai")
    with pytest.raises(ValueError, match="duplicate"):
        store.add(near_copy, check_duplicates=True)
    store.add(near_copy)  # without the check it is accepted
    assert len(store) == 2


def test_store_expire_old():
    store = ReportStore([
        make_report(id="L100", days_ago=90),
        make_report(id="L101", days_ago=5),
        make_report("found", id="F100", days_ago=90, status="claimed"),
    ])
    expired = store.expire_old(today=BASE)
    assert [r.id for r in expired] == ["L100"]
    assert store.get("L100").status == "expired"
    assert store.get("F100").status == "claimed"


def test_store_json_round_trip(store, tmp_path):
    path = store.save_json(tmp_path / "reports.json")
    loaded = ReportStore.load_json(path)
    assert len(loaded) == len(store)
    assert loaded.get("F001").secret_question == store.get("F001").secret_question
    assert loaded.get("L002").brand == "samsung"
