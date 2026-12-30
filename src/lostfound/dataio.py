"""CSV import/export for lost and found reports."""
from __future__ import annotations

import csv
import io
from pathlib import Path

from .claims import set_secret
from .models import Report

FIELDS = [
    "id", "kind", "title", "description", "category", "colour", "brand",
    "location", "reported_on", "contact_name", "contact_phone", "status",
]


def reports_to_csv(reports: list[Report]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for report in reports:
        data = report.to_dict()
        writer.writerow({field: data.get(field, "") for field in FIELDS})
    return buffer.getvalue()


def export_csv(reports: list[Report], path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(reports_to_csv(reports), encoding="utf-8")
    return path


def parse_csv(text: str, *, default_kind: str | None = None) -> tuple[list[Report], list[str]]:
    """Parse CSV text; returns (reports, row errors). Bad rows are skipped
    and reported instead of aborting the whole import."""
    reports: list[Report] = []
    errors: list[str] = []
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        return [], ["empty CSV: header row missing"]
    for line_no, row in enumerate(reader, start=2):
        try:
            clean = {k: (v or "").strip() for k, v in row.items() if k}
            kind = clean.get("kind") or (default_kind or "")
            report = Report(
                id=clean.get("id", ""),
                kind=kind,
                title=clean.get("title", ""),
                description=clean.get("description", ""),
                category=clean.get("category") or "other",
                colour=clean.get("colour", ""),
                brand=clean.get("brand", ""),
                location=clean.get("location", ""),
                reported_on=clean.get("reported_on") or _today(),
                contact_name=clean.get("contact_name", ""),
                contact_phone=clean.get("contact_phone", ""),
                status=clean.get("status") or "open",
            )
            question, answer = clean.get("secret_question", ""), clean.get("secret_answer", "")
            if question and answer:
                set_secret(report, question, answer)
            reports.append(report)
        except Exception as exc:  # row-level error, keep importing
            errors.append(f"line {line_no}: {exc}")
    return reports, errors


def _today() -> str:
    from datetime import date

    return date.today().isoformat()


def import_csv(path: str | Path, *, default_kind: str | None = None) -> tuple[list[Report], list[str]]:
    return parse_csv(Path(path).read_text(encoding="utf-8"), default_kind=default_kind)
