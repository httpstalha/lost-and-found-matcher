"""Offline evaluation on the labelled sample dataset.

For every lost report with a known true match, rank all found reports and
check whether the true match comes first (top-1 accuracy). Also reports
precision/recall of strong+possible matches against the ground truth.
Exits 0 when top-1 accuracy is at least 0.8.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lostfound.matcher import POSSIBLE, find_matches
from lostfound.sample import sample_pairs, sample_reports


def main() -> int:
    reports = sample_reports()
    by_id = {r.id: r for r in reports}
    found = [r for r in reports if r.kind == "found"]
    pairs = sample_pairs()
    truth = set(pairs)

    top1_hits = 0
    predicted: set[tuple[str, str]] = set()
    rows = []
    for lost_id, found_id in pairs:
        lost = by_id[lost_id]
        results = find_matches(lost, found, min_score=0.0, limit=len(found))
        top = results[0] if results else None
        hit = bool(top and top.found_id == found_id)
        top1_hits += int(hit)
        for result in results:
            if result.score >= POSSIBLE:
                predicted.add((lost_id, result.found_id))
        rows.append({
            "lost_id": lost_id,
            "expected_found_id": found_id,
            "top_found_id": top.found_id if top else None,
            "top_score": top.score if top else 0.0,
            "top_band": top.band if top else "none",
            "top1_hit": hit,
        })

    top1_accuracy = top1_hits / len(pairs) if pairs else 0.0
    true_positives = len(predicted & truth)
    precision = true_positives / len(predicted) if predicted else 0.0
    recall = true_positives / len(truth) if truth else 0.0
    summary = {
        "labelled_pairs": len(pairs),
        "top1_accuracy": round(top1_accuracy, 4),
        "precision_at_possible": round(precision, 4),
        "recall_at_possible": round(recall, 4),
        "rows": rows,
    }
    print(json.dumps(summary, indent=2))
    Path(__file__).with_name("results.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return 0 if top1_accuracy >= 0.8 else 1


if __name__ == "__main__":
    raise SystemExit(main())
