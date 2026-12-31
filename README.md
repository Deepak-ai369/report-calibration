# report_calibration

Does the level on an interview report match the scores behind it?

A practice product grades a candidate and then tells them a level: strong mid, senior, needs
work. That label is the thing people repeat to themselves, and the easiest thing to get
quietly wrong. A report that says senior off mid-level scores is not a bug anyone files. It is
a candidate who walks into a real interview overconfident, or a product whose levels inflate
until they mean nothing.

## Run it

```bash
python3 report_calibration.py reports.json
python3 report_calibration.py --selftest
```

Input shape:

```json
{"calibration": [{"level": "senior", "min_score": 80}, {"level": "mid", "min_score": 60}],
 "max_top_share_percent": 25,
 "reports": [{"id": "r1", "level": "mid", "evidence": ["named the trade-off"],
              "scores": {"coding": 72, "problem_solving": 68,
                         "communication": 70, "system_design": 66}}]}
```

## What it flags

- a report labelled above the band its average score supports, and one labelled below, said
  in those words so the direction is not ambiguous
- a dimension missing from the report, which silently changes the average
- a score outside 0 to 100
- a stated level with no quoted evidence from the session
- inflation across the batch: more reports at the top level than the ceiling allows, which is
  the failure mode that makes a level meaningless even when every individual label is defensible

## Limits

It trusts the calibration table, so if the table itself is wrong every report looks fine. It
checks the label against the average rather than against the strongest or weakest dimension,
which is a choice worth stating: a candidate with one senior dimension and three junior ones
is not a senior, and an average is the bluntest way to say so.

Python 3 standard library only.

Deepak Adhikari - https://deepak-ai369.github.io
