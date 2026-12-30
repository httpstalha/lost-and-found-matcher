"""In-memory report store with JSON persistence and expiry sweeps."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .matcher import find_duplicates
from .models import DEFAULT_EXPIRY_DAYS, Report


class ReportStore:
    def __init__(self, reports: list[Report] | None = None) -> None:
        self._reports: dict[str, Report] = {}
        for report in reports or []:
            self.add(report)

    def __len__(self) -> int:
        return len(self._reports)

    def __contains__(self, report_id: str) -> bool:
        return report_id in self._reports

    def add(self, report: Report, *, check_duplicates: bool = False) -> Report:
        if report.id in self._reports:
            raise ValueError(f"duplicate report id: {report.id}")
        if check_duplicates:
            dupes = find_duplicates(report, self.list())
            if dupes:
                raise ValueError(
                    f"possible duplicate of report {dupes[0][0].id} "
                    f"(similarity {dupes[0][1]:.2f})"
                )
        self._reports[report.id] = report
        return report

    def get(self, report_id: str) -> Report:
        try:
            return self._reports[report_id]
        except KeyError:
            raise KeyError(f"no report with id {report_id!r}") from None

    def remove(self, report_id: str) -> Report:
        report = self.get(report_id)
        del self._reports[report_id]
        return report

    def list(
        self,
        *,
        kind: str | None = None,
        status: str | None = None,
        category: str | None = None,
        location: str | None = None,
    ) -> list[Report]:
        reports = list(self._reports.values())
        if kind:
            reports = [r for r in reports if r.kind == kind]
        if status:
            reports = [r for r in reports if r.status == status]
        if category:
            reports = [r for r in reports if r.category == category]
        if location:
            reports = [r for r in reports if r.location == location]
        return sorted(reports, key=lambda r: (r.reported_on, r.id))

    def update_status(self, report_id: str, status: str) -> Report:
        report = self.get(report_id)
        if status not in ("open", "matched", "claimed", "expired", "closed"):
            raise ValueError(f"unknown status: {status!r}")
        report.status = status
        return report

    def expire_old(
        self, today: date | None = None, expiry_days: int = DEFAULT_EXPIRY_DAYS
    ) -> list[Report]:
        """Mark stale open reports expired; returns the ones just expired."""
        today = today or date.today()
        expired = [r for r in self._reports.values() if r.is_expired(today, expiry_days)]
        for report in expired:
            report.status = "expired"
        return expired

    def save_json(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = [r.to_dict() for r in self.list()]
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path

    @classmethod
    def load_json(cls, path: str | Path) -> "ReportStore":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls([Report.from_dict(item) for item in payload])
