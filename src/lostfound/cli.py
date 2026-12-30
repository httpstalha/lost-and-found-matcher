"""Command-line interface.

Examples:
    lost-and-found-matcher demo
    lost-and-found-matcher match --lost data/sample_lost.csv --found data/sample_found.csv
    lost-and-found-matcher analytics
    lost-and-found-matcher export --output reports.csv
"""
from __future__ import annotations

import argparse
import json
import sys

from . import analytics, messages
from .dataio import export_csv, import_csv
from .matcher import find_matches
from .sample import sample_reports
from .store import ReportStore


def _print(payload) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))


def cmd_demo(_args: argparse.Namespace) -> int:
    store = ReportStore(sample_reports())
    output = []
    for lost in store.list(kind="lost"):
        results = find_matches(lost, store.list(kind="found"))
        top = results[0] if results else None
        entry = {"lost": lost.title, "lost_id": lost.id, "top_match": None}
        if top:
            found = store.get(top.found_id)
            entry["top_match"] = {
                **top.to_dict(),
                "found_title": found.title,
                "notification_roman_urdu": messages.match_notification(lost, found, top),
            }
        output.append(entry)
    _print({"demo_matches": output, "analytics": analytics.summarise(store.list())})
    return 0


def cmd_match(args: argparse.Namespace) -> int:
    lost_reports, lost_errors = import_csv(args.lost, default_kind="lost")
    found_reports, found_errors = import_csv(args.found, default_kind="found")
    for error in lost_errors + found_errors:
        print(f"warning: {error}", file=sys.stderr)
    output = []
    for lost in lost_reports:
        results = find_matches(
            lost, found_reports, min_score=args.min_score, limit=args.limit
        )
        output.append({
            "lost_id": lost.id,
            "lost_title": lost.title,
            "matches": [r.to_dict() for r in results],
        })
    _print(output)
    return 0


def cmd_analytics(_args: argparse.Namespace) -> int:
    store = ReportStore(sample_reports())
    _print(analytics.summarise(store.list()))
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    store = ReportStore(sample_reports())
    path = export_csv(store.list(), args.output)
    _print({"exported": len(store), "path": str(path)})
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lost-and-found-matcher",
        description="Match lost and found reports by text, category, colour, "
                    "brand, location and date.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="run the sample dataset end to end")
    match = sub.add_parser("match", help="match lost CSV against found CSV")
    match.add_argument("--lost", required=True)
    match.add_argument("--found", required=True)
    match.add_argument("--min-score", type=float, default=0.25)
    match.add_argument("--limit", type=int, default=5)
    sub.add_parser("analytics", help="analytics for the sample dataset")
    export = sub.add_parser("export", help="export sample reports to CSV")
    export.add_argument("--output", default="reports.csv")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {
        "demo": cmd_demo,
        "match": cmd_match,
        "analytics": cmd_analytics,
        "export": cmd_export,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
