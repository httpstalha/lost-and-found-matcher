"""FastAPI service over the matching core.

Run: uvicorn lostfound.api:app --reload
State is in-memory and seeded with the sample dataset; swap ReportStore
for a database-backed store in production.
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException

from . import analytics, messages
from .claims import ClaimSession, make_claim_code, set_secret
from .config import load_settings
from .matcher import find_matches
from .models import Report
from .sample import sample_reports
from .schemas import ClaimIn, MatchIn, ReportIn, StatusIn
from .store import ReportStore

settings = load_settings()
store = ReportStore(sample_reports())
claim_sessions: dict[str, ClaimSession] = {}

app = FastAPI(title=settings.project_name, version="0.1.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "project": settings.project_name,
            "reports": len(store)}


@app.get("/reports")
def list_reports(kind: str | None = None, status: str | None = None) -> list[dict]:
    return [r.public_dict() for r in store.list(kind=kind, status=status)]


@app.post("/reports", status_code=201)
def create_report(payload: ReportIn) -> dict:
    data = payload.model_dump(exclude={"secret_question", "secret_answer"})
    if data["reported_on"] is None:
        data.pop("reported_on")
    report = Report(**data)
    if payload.secret_question and payload.secret_answer:
        set_secret(report, payload.secret_question, payload.secret_answer)
    duplicates = []
    from .matcher import find_duplicates

    duplicates = [
        {"id": other.id, "similarity": score}
        for other, score in find_duplicates(report, store.list())
    ]
    store.add(report)
    return {"report": report.public_dict(), "possible_duplicates": duplicates}


@app.get("/reports/{report_id}")
def get_report(report_id: str) -> dict:
    try:
        return store.get(report_id).public_dict()
    except KeyError:
        raise HTTPException(status_code=404, detail="report not found") from None


@app.patch("/reports/{report_id}/status")
def update_status(report_id: str, payload: StatusIn) -> dict:
    try:
        return store.update_status(report_id, payload.status).public_dict()
    except KeyError:
        raise HTTPException(status_code=404, detail="report not found") from None


@app.post("/match")
def match(payload: MatchIn) -> dict:
    try:
        lost = store.get(payload.lost_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="lost report not found") from None
    if lost.kind != "lost":
        raise HTTPException(status_code=422, detail="report is not a lost report")
    results = find_matches(
        lost, store.list(kind="found"),
        min_score=payload.min_score, limit=payload.limit,
    )
    enriched = []
    for result in results:
        found = store.get(result.found_id)
        item = result.to_dict()
        item["found_title"] = found.title
        item["notification_roman_urdu"] = messages.match_notification(lost, found, result)
        item["notification_english"] = messages.match_notification(
            lost, found, result, language="english"
        )
        enriched.append(item)
    return {"lost_id": lost.id, "matches": enriched}


@app.post("/claims/verify")
def verify_claim(payload: ClaimIn) -> dict:
    try:
        found = store.get(payload.found_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="found report not found") from None
    if not found.secret_answer_hash:
        raise HTTPException(status_code=422, detail="no secret question set for this item")
    session = claim_sessions.setdefault(
        found.id,
        ClaimSession(report_id=found.id, max_attempts=settings.max_claim_attempts),
    )
    result = session.try_answer(found, payload.answer)
    if result["verified"]:
        code = make_claim_code()
        store.update_status(found.id, "claimed")
        result["claim_code"] = code
        result["message_roman_urdu"] = messages.claim_confirmation(found, code)
    return result


@app.post("/expire")
def expire() -> dict:
    expired = store.expire_old(expiry_days=settings.expiry_days)
    return {"expired": [r.id for r in expired], "count": len(expired)}


@app.get("/analytics")
def get_analytics() -> dict:
    return analytics.summarise(store.list())
