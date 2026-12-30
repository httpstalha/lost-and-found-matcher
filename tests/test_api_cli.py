import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lostfound import api, cli

DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture
def client():
    # Fresh store per test so status changes do not leak between tests.
    from lostfound.sample import sample_reports
    from lostfound.store import ReportStore

    api.store = ReportStore(sample_reports())
    api.claim_sessions.clear()
    return TestClient(api.app)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_list_reports_filter(client):
    assert len(client.get("/reports").json()) == 15
    assert len(client.get("/reports", params={"kind": "lost"}).json()) == 7


def test_get_report_and_404(client):
    assert client.get("/reports/L001").json()["title"] == "Black leather wallet"
    assert client.get("/reports/NOPE").status_code == 404


def test_report_response_hides_secret_hash(client):
    body = client.get("/reports/F001").json()
    assert "secret_answer_hash" not in body
    assert "****" in body["contact_phone"]


def test_create_report(client):
    response = client.post("/reports", json={
        "kind": "lost", "title": "Red school bag",
        "description": "Lal basta, andar kitabein hain",
        "category": "bag", "colour": "red", "location": "cafeteria",
        "contact_name": "Test User",
    })
    assert response.status_code == 201
    assert response.json()["report"]["id"].startswith("L")
    assert "possible_duplicates" in response.json()


def test_create_report_validation(client):
    response = client.post("/reports", json={"kind": "stolen", "title": "x"})
    assert response.status_code == 422


def test_create_found_with_secret_then_claim(client):
    created = client.post("/reports", json={
        "kind": "found", "title": "Silver ring",
        "description": "Chandi ki angoothi mili",
        "category": "jewellery", "colour": "silver", "location": "reception",
        "secret_question": "Angoothi par kya likha hai?",
        "secret_answer": "letter A",
    }).json()["report"]
    wrong = client.post("/claims/verify",
                        json={"found_id": created["id"], "answer": "letter B"})
    assert wrong.json()["verified"] is False
    right = client.post("/claims/verify",
                        json={"found_id": created["id"], "answer": "Letter A"})
    body = right.json()
    assert body["verified"] is True
    assert body["claim_code"].startswith("LF-")
    assert client.get(f"/reports/{created['id']}").json()["status"] == "claimed"


def test_claim_without_secret_question(client):
    response = client.post("/claims/verify",
                           json={"found_id": "F007", "answer": "anything"})
    assert response.status_code == 422


def test_claim_unknown_report(client):
    response = client.post("/claims/verify",
                           json={"found_id": "NOPE", "answer": "x"})
    assert response.status_code == 404


def test_match_endpoint(client):
    body = client.post("/match", json={"lost_id": "L001"}).json()
    assert body["matches"][0]["found_id"] == "F001"
    assert body["matches"][0]["band"] == "strong"
    assert "Assalam o Alaikum" in body["matches"][0]["notification_roman_urdu"]
    assert "good news" in body["matches"][0]["notification_english"]


def test_match_endpoint_errors(client):
    assert client.post("/match", json={"lost_id": "NOPE"}).status_code == 404
    assert client.post("/match", json={"lost_id": "F001"}).status_code == 422


def test_update_status_endpoint(client):
    body = client.patch("/reports/L007/status", json={"status": "closed"}).json()
    assert body["status"] == "closed"
    assert client.patch("/reports/NOPE/status",
                        json={"status": "closed"}).status_code == 404


def test_analytics_and_expire_endpoints(client):
    summary = client.get("/analytics").json()
    assert summary["total_reports"] == 15
    assert client.post("/expire").json()["count"] == 0


def test_cli_demo(capsys):
    assert cli.main(["demo"]) == 0
    payload = json.loads(capsys.readouterr().out)
    wallet = next(m for m in payload["demo_matches"] if m["lost_id"] == "L001")
    assert wallet["top_match"]["found_id"] == "F001"
    assert payload["analytics"]["total_reports"] == 15


def test_cli_match_csv(capsys):
    code = cli.main([
        "match",
        "--lost", str(DATA / "sample_lost.csv"),
        "--found", str(DATA / "sample_found.csv"),
    ])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["matches"][0]["found_id"] == "F001"


def test_cli_analytics_and_export(capsys, tmp_path):
    assert cli.main(["analytics"]) == 0
    assert json.loads(capsys.readouterr().out)["lost"] == 7
    out = tmp_path / "reports.csv"
    assert cli.main(["export", "--output", str(out)]) == 0
    assert out.exists()
