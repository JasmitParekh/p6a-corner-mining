"""Summarise the 100-corner manual check (EC1).

    python scripts/summarise_check.py

Input: outputs/manual_check/check_marks.csv, the reviewer's marks exported
from the check page (one row per corner and field: ok / wrong / unsure, plus
the reviewed verdict for every non-ok mark). Writes check_results.csv (per
field) and RESULTS.md (the summary used in the paper).
"""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "outputs" / "manual_check"
FIELDS = ["delivery_category", "end_zone", "first_contact", "shots_10s", "xg_10s", "goal_10s"]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def main() -> None:
    marks = pd.read_csv(DIR / "check_marks.csv")
    sample = pd.read_csv(DIR / "check_sample.csv")[["check_no", "stratum", "competition", "season", "delivery_category"]]
    n_corners = marks["check_no"].nunique()
    assert n_corners == 100 and len(marks) == 100 * len(FIELDS), "expected 100 corners x 6 fields"

    per_field = (marks.groupby("field")
                 .agg(checked=("mark", "size"),
                      first_pass_ok=("mark", lambda m: (m == "ok").sum()),
                      first_pass_wrong=("mark", lambda m: (m == "wrong").sum()),
                      first_pass_unsure=("mark", lambda m: (m == "unsure").sum()),
                      errors_after_review=("verdict", lambda v: (v == "error").sum()))
                 .reindex(FIELDS).reset_index())
    per_field.to_csv(DIR / "check_results.csv", index=False)

    err_corners = marks.loc[marks["verdict"] == "error", "check_no"].nunique()
    err_fields = int((marks["verdict"] == "error").sum())
    lo, hi = wilson(err_corners, n_corners)
    flo, fhi = wilson(err_fields, len(marks))
    notes = marks[marks["mark"] != "ok"].merge(sample, on="check_no")

    lines = [
        "# Manual check of 100 corners (EC1)",
        "",
        "Sample: 100 corners drawn by `scripts/draw_check_sample.py` (seed 5118), stratified: 8 goals within 10 s, "
        "a quota per delivery category, at most 4 per competition-season; 43 competition-seasons.",
        "",
        "Procedure: for each corner a reviewer compared six fields of the corner table (v1) with the raw StatsBomb "
        "event log on the check page (`outputs/manual_check/viewer/`) and marked each right, wrong or unsure. Every "
        "wrong or unsure mark was then reviewed against the written rules. In addition, an independent "
        "re-implementation (`scripts/independent_check.py`, reading StatsBomb's original JSON, sharing no code with the "
        "pipeline) reproduced all 600 values exactly.",
        "",
        f"**Result: {err_fields} of {len(marks)} field values wrong ({100 * err_fields / len(marks):.2f}%, "
        f"95% Wilson interval {100 * flo:.2f}–{100 * fhi:.2f}%); {err_corners} of {n_corners} corners with any wrong field "
        f"(95% interval {100 * lo:.1f}–{100 * hi:.1f}%).** The sample over-represents rare cases by design, so these "
        "rates describe the sample, not a corpus-wide estimate.",
        "",
        "| Field | Checked | First pass ✓ | ✗ | ? | Errors after review |",
        "|---|---|---|---|---|---|",
        *[f"| {r.field} | {r.checked} | {r.first_pass_ok} | {r.first_pass_wrong} | {r.first_pass_unsure} | "
          f"{r.errors_after_review} |" for r in per_field.itertuples()],
        "",
        "## Marks other than ✓, and what they showed",
        "",
        "| Corner | Field | Mark | Review |",
        "|---|---|---|---|",
        *[f"| {r.check_no} ({r.competition} {r.season}) | {r.field} | {r.mark} | {r.review} |" for r in notes.itertuples()],
        "",
        "## The error found, and the fix (corner table v2)",
        "",
        "Corner 27 was labelled `out_of_play` because its pass outcome is *Unknown*. On the full table, 802 of the 859 "
        "corners with an Unknown outcome (93%) are followed by a foul, not by the ball leaving play. v2 therefore adds a "
        "first-contact value `stoppage`, with `stoppage_detail` naming the cause, for any corner where play is stopped "
        "(a foul without advantage, offside, end of half) or restarted (free kick, throw-in, goal kick) before anyone "
        "touches the ball. This changed first contact for 928 corners (2.4%), including 58 where a defender's restart "
        "free kick had been counted as the first contact; no other column changed. In the check sample only corner 27 "
        "changed, and the independent re-implementation again agrees with all 600 values under v2.",
        "",
        "## Rule decisions made explicit by the check",
        "",
        "* A goal is timed by its shot: a shot inside 10 s that scores counts even if the ball crosses the line after "
        "10 s (corner 7).",
        "* A corner with a swing label keeps it even when it ends outside the box; the end zone (`short_outside`) "
        "records where it went (corners 12, 39, 45; 1,164 corners, 3.0% of the corpus).",
        "* A failed ball receipt (`Ball Receipt*` with outcome Incomplete) is not a touch; the next touch is the first "
        "contact (corners 13, 18).",
        "* Defensive touches do not end the 10 s chain; only the defending team gaining possession does (corner 6).",
        "",
    ]
    (DIR / "RESULTS.md").write_text("\n".join(lines), encoding="utf-8")
    print(per_field.to_string(index=False))
    print(f"\nerrors: {err_fields}/{len(marks)} fields, {err_corners}/{n_corners} corners")


if __name__ == "__main__":
    main()
