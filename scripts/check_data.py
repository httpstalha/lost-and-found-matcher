"""Validate the sample CSV files: parse cleanly, ids unique, kinds right."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lostfound.dataio import import_csv


def main() -> int:
    problems: list[str] = []
    seen: set[str] = set()
    for filename, kind in [("sample_lost.csv", "lost"), ("sample_found.csv", "found")]:
        reports, errors = import_csv(ROOT / "data" / filename, default_kind=kind)
        problems.extend(f"{filename}: {e}" for e in errors)
        for report in reports:
            if report.kind != kind:
                problems.append(f"{filename}: {report.id} has kind {report.kind}")
            if report.id in seen:
                problems.append(f"duplicate id across files: {report.id}")
            seen.add(report.id)
        print(f"{filename}: {len(reports)} reports")
    if problems:
        print("PROBLEMS:")
        for problem in problems:
            print(" -", problem)
        return 1
    print("Sample data OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
