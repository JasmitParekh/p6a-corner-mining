"""Build the data file for the manual check viewer.

    python scripts/make_check_viewer.py

Reads outputs/manual_check/check_sample.csv and the raw events, and writes
outputs/manual_check/viewer/check_data.json: for each sample corner, the raw
StatsBomb events from the kick to 25 s later, next to the values in the corner
table. The page (outputs/manual_check/viewer/index.html) shows them side by side.

Raw locations are shown as StatsBomb gives them (each event from its own team's
point of view); the pitch drawing uses the normalised frame of the corner table.
"""

from __future__ import annotations

import json
import math

import pandas as pd

from p6a import coords, download
from p6a.config import OUTPUTS_DIR
from p6a.corners import timestamp_to_seconds

OUT = OUTPUTS_DIR / "manual_check" / "viewer" / "check_data.json"
WINDOW_S = 25
MAX_EVENTS = 40


def _v(x):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    if hasattr(x, "item"):
        return x.item()
    return x


def _loc(v):
    return None if v is None else [round(float(a), 1) for a in v]


def _detail(e) -> str:
    """The provider fields that matter for checking this event, as one short line."""
    parts = []
    t = e.get("type")
    def add(label, key):
        val = _v(e.get(key))
        if isinstance(val, float):
            val = round(val, 3 if key.endswith("xg") else 1)
        if val is not None and val != "":
            parts.append(f"{label}: {val}")
    if t == "Pass":
        add("pass type", "pass_type"); add("height", "pass_height"); add("technique", "pass_technique")
        add("body", "pass_body_part"); add("length", "pass_length")
        end = e.get("pass_end_location")
        if end is not None:
            parts.append(f"end: {_loc(end)}")
        add("outcome", "pass_outcome"); add("to", "pass_recipient")
    elif t == "Ball Receipt*":
        add("outcome", "ball_receipt_outcome")
    elif t == "Duel":
        add("duel", "duel_type"); add("outcome", "duel_outcome")
    elif t == "Clearance":
        add("body", "clearance_body_part")
        if _v(e.get("clearance_aerial_won")):
            parts.append("aerial won")
    elif t == "Shot":
        add("outcome", "shot_outcome"); add("xG", "shot_statsbomb_xg"); add("body", "shot_body_part")
        add("technique", "shot_technique")
    elif t == "Goal Keeper":
        add("keeper", "goalkeeper_type"); add("outcome", "goalkeeper_outcome")
    elif t == "Interception":
        add("outcome", "interception_outcome")
    elif t == "Foul Committed":
        add("card", "foul_committed_card")
    if _v(e.get("pass_aerial_won")) or _v(e.get("miscontrol_aerial_won")) or _v(e.get("shot_aerial_won")):
        parts.append("aerial won")
    return " · ".join(str(p) for p in parts)


def main() -> None:
    sample = pd.read_csv(OUTPUTS_DIR / "manual_check" / "check_sample.csv")
    records = []
    cache: dict[tuple, dict] = {}
    for r in sample.itertuples(index=False):
        key = (r.competition_id, r.season_id)
        path = download.season_dir("events", *key) / f"{r.match_id}.parquet"
        ev = download._decode_lists(pd.read_parquet(path), download.LOCATION_COLUMNS)
        ev = ev.sort_values("index").reset_index(drop=True)
        i = int(ev.index[ev["id"] == r.corner_id][0])
        c = ev.loc[i]
        t0 = timestamp_to_seconds(c["timestamp"])
        att_id = int(c["team_id"])
        flip = bool(r.flipped)

        rows, shots = [], []
        for j in range(i, min(i + MAX_EVENTS, len(ev))):
            e = ev.loc[j]
            if e["period"] != c["period"]:
                break
            dt = timestamp_to_seconds(e["timestamp"]) - t0
            if dt > WINDOW_S:
                break
            attacking = int(e["team_id"]) == att_id
            rows.append({
                "dt": round(dt, 2),
                "side": "ATT" if attacking else "DEF",
                "team": e["team"],
                "player": _v(e.get("player")),
                "type": e["type"],
                "loc": _loc(e.get("location")),
                "detail": _detail(e),
                "poss_side": "ATT" if int(e["possession_team_id"]) == att_id else "DEF",
                "possession": int(e["possession"]),
            })
            if e["type"] == "Shot" and attacking:
                p = coords.normalise_event_location(e.get("location"), True, flip)
                if p:
                    shots.append({"x": round(p[0], 1), "y": round(p[1], 1), "dt": round(dt, 2),
                                  "outcome": _v(e.get("shot_outcome")), "xg": _v(e.get("shot_statsbomb_xg"))})

        records.append({
            "n": int(r.check_no), "stratum": r.stratum, "corner_id": r.corner_id, "match_id": int(r.match_id),
            "competition": r.competition, "season": r.season, "group": r.group, "date": r.match_date,
            "team": r.team, "opponent": r.opponent, "is_home": bool(r.is_home),
            "period": int(r.period), "minute": int(r.minute), "second": int(r.second),
            "possession": int(c["possession"]), "flipped": flip,
            "raw_start": _loc(c["location"]), "raw_end": _loc(c.get("pass_end_location")),
            "table": {
                "start": [_v(r.start_x), _v(r.start_y)], "end": [_v(r.end_x), _v(r.end_y)],
                "pass_length": _v(r.pass_length), "pass_height": _v(r.pass_height),
                "technique_raw": _v(r.technique_raw), "pass_outcome": _v(r.pass_outcome),
                "delivery_category": r.delivery_category, "end_zone": r.end_zone,
                "fc_type": _v(r.fc_type), "fc_team": _v(r.fc_team),
                "fc_x": _v(r.fc_x), "fc_y": _v(r.fc_y), "fc_delay_s": _v(r.fc_delay_s),
                "n_shots_10s": int(r.n_shots_10s), "xg_10s": round(float(r.xg_10s), 3),
                "goal_10s": bool(r.goal_10s), "n_shots_poss": int(r.n_shots_poss), "goal_poss": bool(r.goal_poss),
            },
            "shots": shots,
            "events": rows,
        })

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(records, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {len(records)} corners to {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
