#!/usr/bin/env python3
"""report_calibration - does the level on an interview report match the scores behind it?

A practice product grades a candidate and then tells them a level: strong mid, senior,
needs work. That label is the thing people repeat to themselves, and the thing that is
easiest to get wrong quietly. A report that says senior off mid-level scores is not a bug
anyone files; it is a candidate who walks into a real interview overconfident, or a
product whose levels inflate until they mean nothing.

This reads a batch of reports and a calibration table, and reports the labels the scores do
not support.

Usage:
    python3 report_calibration.py reports.json
    python3 report_calibration.py --selftest
"""
import argparse
import json
import sys

DIMENSIONS = ("coding", "problem_solving", "communication", "system_design")


def band_for(score, table):
    """Which level a score falls into, from the calibration table."""
    for band in table:
        if score >= band["min_score"]:
            return band["level"]
    return table[-1]["level"]


def audit_report(report, table):
    """Every way one report's label fails its own scores."""
    problems = []
    label = report.get("id") or "?"
    scores = report.get("scores") or {}

    missing = [dimension for dimension in DIMENSIONS if dimension not in scores]
    if missing:
        problems.append("%s is missing %s" % (label, ", ".join(missing)))

    for dimension, score in scores.items():
        if not isinstance(score, (int, float)) or not 0 <= score <= 100:
            problems.append("%s has %s at %r, outside 0 to 100" % (label, dimension, score))

    usable = [score for score in scores.values() if isinstance(score, (int, float))]
    if not usable:
        problems.append("%s has no usable scores" % label)
        return problems

    average = sum(usable) / len(usable)
    supported = band_for(average, table)
    stated = report.get("level")

    if stated != supported:
        direction = "above" if _rank(stated, table) > _rank(supported, table) else "below"
        problems.append("%s is labelled %s at an average of %.1f, which supports %s, so it is %s what the scores allow"
                        % (label, stated, average, supported, direction))

    if not report.get("evidence"):
        problems.append("%s states a level with no quoted evidence from the session" % label)

    return problems


def _rank(level, table):
    """Where a level sits in the table, high is senior."""
    order = [band["level"] for band in table]
    if level not in order:
        return -1
    # The table runs from the highest band down, so invert the index.
    return len(order) - order.index(level)


def audit(batch):
    """Findings per report, plus whether the batch inflates."""
    table = batch.get("calibration") or []
    rows = []
    for report in batch.get("reports") or []:
        rows.append({"id": report.get("id") or "?", "problems": audit_report(report, table)})

    top = table[0]["level"] if table else None
    stated_top = sum(1 for report in batch.get("reports") or [] if report.get("level") == top)
    total = len(batch.get("reports") or [])
    share = (stated_top / total * 100) if total else 0.0

    inflation = []
    limit = batch.get("max_top_share_percent", 25)
    if total >= 5 and share > limit:
        inflation.append("%.0f percent of reports are labelled %s against a %d percent ceiling, which reads as inflation"
                         % (share, top, limit))

    return {"rows": rows, "total": total, "inflation": inflation,
            "top_share": share}


def report(batch):
    result = audit(batch)
    lines = ["%d report(s)." % result["total"]]
    for row in result["rows"]:
        for problem in row["problems"]:
            lines.append("  %s" % problem)
    for problem in result["inflation"]:
        lines.append("  %s" % problem)
    if len(lines) == 1:
        lines.append("  every label matches the scores behind it")
    return "\n".join(lines)


TABLE = [
    {"level": "senior", "min_score": 80},
    {"level": "mid", "min_score": 60},
    {"level": "junior", "min_score": 40},
    {"level": "needs work", "min_score": 0},
]

BATCH = {
    "calibration": TABLE,
    "max_top_share_percent": 25,
    "reports": [
        {"id": "r1", "level": "mid", "evidence": ["named the trade-off in the caching question"],
         "scores": {"coding": 72, "problem_solving": 68, "communication": 70, "system_design": 66}},
        {"id": "r2", "level": "senior", "evidence": ["clean recursion"],
         "scores": {"coding": 65, "problem_solving": 62, "communication": 64, "system_design": 60}},
        {"id": "r3", "level": "junior", "scores": {"coding": 85, "problem_solving": 88,
                                                   "communication": 84, "system_design": 82}},
        {"id": "r4", "level": "mid", "evidence": ["ok"],
         "scores": {"coding": 120, "problem_solving": 70, "communication": 70}},
        {"id": "r5", "level": "senior", "evidence": ["strong"], "scores": {"coding": 90}},
        {"id": "r6", "level": "senior", "evidence": ["strong"], "scores": {"coding": 86}},
    ],
}


def selftest():
    result = audit(BATCH)
    by_id = {row["id"]: row["problems"] for row in result["rows"]}

    assert by_id["r1"] == [], by_id["r1"]

    r2 = " ".join(by_id["r2"])
    assert "labelled senior at an average of 62.8, which supports mid" in r2, r2
    assert "above what the scores allow" in r2, r2

    r3 = " ".join(by_id["r3"])
    assert "labelled junior at an average of 84.8, which supports senior" in r3, r3
    assert "below what the scores allow" in r3, r3
    assert "no quoted evidence" in r3, r3

    r4 = " ".join(by_id["r4"])
    assert "coding at 120, outside 0 to 100" in r4, r4
    assert "is missing system_design" in r4, r4

    r5 = " ".join(by_id["r5"])
    assert "is missing problem_solving" in r5, r5

    assert result["inflation"], "three of six at the top level should read as inflation"
    assert abs(result["top_share"] - 50.0) < 0.01, result["top_share"]

    text = report(BATCH)
    assert text.startswith("6 report(s)."), text
    print("all checks passed")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    parser = argparse.ArgumentParser(description="Check interview report levels against their scores.")
    parser.add_argument("path")
    args = parser.parse_args(argv[1:])
    with open(args.path, encoding="utf-8") as handle:
        print(report(json.load(handle)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
