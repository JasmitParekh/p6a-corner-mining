# Manual check of 100 corners (EC1)

Sample: 100 corners drawn by `scripts/draw_check_sample.py` (seed 5118), stratified: 8 goals within 10 s, a quota per delivery category, at most 4 per competition-season; 43 competition-seasons.

Procedure: for each corner a reviewer compared six fields of the corner table (v1) with the raw StatsBomb event log on the check page (`outputs/manual_check/viewer/`) and marked each right, wrong or unsure. Every wrong or unsure mark was then reviewed against the written rules. In addition, an independent re-implementation (`scripts/independent_check.py`, reading StatsBomb's original JSON, sharing no code with the pipeline) reproduced all 600 values exactly.

**Result: 1 of 600 field values wrong (0.17%, 95% Wilson interval 0.03–0.94%); 1 of 100 corners with any wrong field (95% interval 0.2–5.4%).** The sample over-represents rare cases by design, so these rates describe the sample, not a corpus-wide estimate.

| Field | Checked | First pass ✓ | ✗ | ? | Errors after review |
|---|---|---|---|---|---|
| delivery_category | 100 | 99 | 0 | 1 | 0 |
| end_zone | 100 | 100 | 0 | 0 | 0 |
| first_contact | 100 | 98 | 1 | 1 | 1 |
| shots_10s | 100 | 100 | 0 | 0 | 0 |
| xg_10s | 100 | 100 | 0 | 0 | 0 |
| goal_10s | 100 | 100 | 0 | 0 | 0 |

## Marks other than ✓, and what they showed

| Corner | Field | Mark | Review |
|---|---|---|---|
| 27 (Liga F 2023/2024) | first_contact | wrong | Real error: outcome 'Unknown' was treated as out of play; an attacker committed a foul. Fixed in v2 (stoppage). |
| 42 (Indian Super league 2021/2022) | first_contact | unsure | A Substitution row is not a touch; the attacker's clean receipt is the first contact. |
| 83 (FA Women's Super League 2019/2020) | delivery_category | unsure | Unlabelled ground pass ending inside the box is driven_ground by rule. |

## The error found, and the fix (corner table v2)

Corner 27 was labelled `out_of_play` because its pass outcome is *Unknown*. On the full table, 802 of the 859 corners with an Unknown outcome (93%) are followed by a foul, not by the ball leaving play. v2 therefore adds a first-contact value `stoppage`, with `stoppage_detail` naming the cause, for any corner where play is stopped (a foul without advantage, offside, end of half) or restarted (free kick, throw-in, goal kick) before anyone touches the ball. This changed first contact for 928 corners (2.4%), including 58 where a defender's restart free kick had been counted as the first contact; no other column changed. In the check sample only corner 27 changed, and the independent re-implementation again agrees with all 600 values under v2.

## Rule decisions made explicit by the check

* A goal is timed by its shot: a shot inside 10 s that scores counts even if the ball crosses the line after 10 s (corner 7).
* A corner with a swing label keeps it even when it ends outside the box; the end zone (`short_outside`) records where it went (corners 12, 39, 45; 1,164 corners, 3.0% of the corpus).
* A failed ball receipt (`Ball Receipt*` with outcome Incomplete) is not a touch; the next touch is the first contact (corners 13, 18).
* Defensive touches do not end the 10 s chain; only the defending team gaining possession does (corner 6).
