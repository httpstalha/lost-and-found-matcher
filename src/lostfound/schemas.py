"""Pydantic request/response schemas for the FastAPI layer."""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class ReportIn(BaseModel):
    kind: str = Field(pattern="^(lost|found)$")
    title: str = Field(min_length=2, max_length=200)
    description: str = ""
    category: str = "other"
    colour: str = ""
    brand: str = ""
    location: str = ""
    reported_on: date | None = None
    contact_name: str = ""
    contact_phone: str = ""
    secret_question: str = ""
    secret_answer: str = ""


class MatchIn(BaseModel):
    lost_id: str
    min_score: float = Field(default=0.25, ge=0.0, le=1.0)
    limit: int = Field(default=10, ge=1, le=50)


class ClaimIn(BaseModel):
    found_id: str
    answer: str = Field(min_length=1)


class StatusIn(BaseModel):
    status: str = Field(pattern="^(open|matched|claimed|expired|closed)$")
