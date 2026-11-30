"""Independent re-implementation of the corner rules, for the manual check.

    python scripts/independent_check.py

Deliberately shares no code with the pipeline: it reads StatsBomb's original
JSON from GitHub (not our Parquet copies, not statsbombpy), and applies the
rules as written in docs/corner_table_schema.md in plain Python. First contact
uses a skip-list here where the pipeline uses an allow-list, so a difference in
how an event type is treated shows up as a disagreement.

Writes outputs/manual_check/independent_check.csv: for each sample corner, the
pipeline value, the independent value and whether they agree, per field.
"""

from __future__ import annotations

import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "outputs" / "manual_check" / "check_sample.csv"
TABLE = ROOT / "data" / "processed" / "corners_v2.parquet"   # values compared: the current table
OUT = ROOT / "outputs" / "manual_check" / "independent_check.csv"
URL = "https://raw.githubusercontent.com/statsbomb/open-data/master/data/events/{}.json"

# Events that are not a player touching the ball (skipped when looking for first contact).
NOT_A_TOUCH = {
    "Pressure", "Foul Committed", "Foul Won", "Dribbled Past", "Substitution", "Tactical Shift",
    "Injury Stoppage", "Referee Ball-Drop", "Half Start", "Half End", "Player Off", "Player On",
    "Camera On", "Camera off", "Shield", "Bad Behaviour", "Starting XI", "Error",
}
# Play stops before anyone touches the ball (a foul only if the referee did not play advantage).
STOPS_PLAY = {"Foul Committed", "Foul Won", "Offside", "Half End", "Referee Ball-Drop"}
RESTARTS = {"Free Kick", "Throw-in", "Goal Kick", "Corner", "Kick Off"}


def fetch(match_id: int) -> list[dict]:
    for attempt in range(5):
        try:
            with urllib.request.urlopen(URL.format(match_id), timeout=60) as r:
                return json.load(r)
        except Exception:
            if attempt == 4:
                raise


def secs(ts: str) -> float:
    h, m, s = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def name(d, key):
    v = d.get(key)
    return v.get("name") if isinstance(v, dict) else v


def check_corner(events: list[dict], corner_id: str) -> dict:
    events = sorted(events, key=lambda e: e["index"])
    i = next(k for k, e in enumerate(events) if e["id"] == corner_id)
    c = events[i]
    p = c["pass"]
    att = c["team"]["id"]
    flip = c["location"][1] > 40
    length = p.get("length")
    end = p.get("end_location")
    if end is not None:
        ex, ey = min(end[0], 120.0), (80 - end[1] if flip else end[1])
    technique = name(p, "technique")
    height = name(p, "height")
    outcome = name(p, "outcome")

    def inside_box(x, y):
        return 102 <= x <= 120 and 18 <= y <= 62

    # delivery category
    if length is not None and length < 15:
        cat = "short"
    elif technique in ("Inswinging", "Outswinging", "Straight") :
        cat = {"Inswinging": "in_swinging", "Outswinging": "out_swinging", "Straight": "straight"}[technique]
    elif end is not None and not inside_box(ex, ey):
        cat = "short"
    elif height == "Ground Pass":
        cat = "driven_ground"
    else:
        cat = "unknown"

    # end zone
    if end is None:
        zone = "unknown"
    elif (length is not None and length < 15) or not inside_box(ex, ey):
        zone = "short_outside"
    elif ex < 108:
        zone = "top_of_box"
    elif ey < 36:
        zone = "near_post"
    elif ey > 44:
        zone = "far_post"
    elif ex >= 114:
        zone = "goalmouth"
    else:
        zone = "penalty_spot"

    t0 = secs(c["timestamp"])
    later = [e for e in events[i + 1:] if e["period"] == c["period"]]

    # first contact
    fc = "none"
    if outcome in ("Out", "Pass Offside", "Injury Clearance"):
        fc = "out_of_play"
    else:
        for e in later:
            t = e["type"]["name"]
            if t in ("Foul Committed", "Foul Won"):
                key = "foul_committed" if t == "Foul Committed" else "foul_won"
                if e.get(key, {}).get("advantage"):
                    continue
            if t in STOPS_PLAY or (t == "Pass" and name(e["pass"], "type") in RESTARTS):
                fc = "stoppage"
                break
            if t in NOT_A_TOUCH:
                continue
            if t == "Ball Receipt*" and "ball_receipt" in e:      # has an outcome = failed receipt
                continue
            if t == "Duel" and name(e.get("duel", {}), "type") == "Aerial Lost":
                continue
            fc = f"{t}|{'attacking' if e['team']['id'] == att else 'defending'}"
            break

    # 10 s chain: stop at the first event where the defending team has possession
    chain = []
    for e in later:
        if secs(e["timestamp"]) - t0 > 10:
            break
        if e["possession_team"]["id"] != att:
            break
        chain.append(e)
    shots = [e for e in chain if e["type"]["name"] == "Shot" and e["team"]["id"] == att]
    xg = round(sum(e["shot"].get("statsbomb_xg", 0) or 0 for e in shots), 3)
    goal = any(name(e["shot"], "outcome") == "Goal" for e in shots) or any(
        e["type"]["name"] == "Own Goal For" and e["team"]["id"] == att for e in chain)
    return {"delivery_category": cat, "end_zone": zone, "first_contact": fc,
            "shots_10s": len(shots), "xg_10s": xg, "goal_10s": goal}


def main() -> None:
    s = pd.read_csv(SAMPLE)[["check_no", "corner_id", "match_id"]].merge(
        pd.read_parquet(TABLE), on=["corner_id", "match_id"], how="left")
    match_ids = sorted(s["match_id"].unique())
    with ThreadPoolExecutor(6) as pool:
        raw = dict(zip(match_ids, pool.map(fetch, match_ids)))
    rows = []
    for r in s.itertuples(index=False):
        ind = check_corner(raw[r.match_id], r.corner_id)
        fc_pipe = r.fc_type if r.fc_type in ("out_of_play", "stoppage") else (
            "none" if pd.isna(r.fc_type) else f"{r.fc_type}|{r.fc_team}")
        pipe = {"delivery_category": r.delivery_category, "end_zone": r.end_zone, "first_contact": fc_pipe,
                "shots_10s": int(r.n_shots_10s), "xg_10s": round(float(r.xg_10s), 3), "goal_10s": bool(r.goal_10s)}
        row = {"check_no": r.check_no, "corner_id": r.corner_id}
        for k in pipe:
            row[f"{k}_pipeline"] = pipe[k]
            row[f"{k}_independent"] = ind[k]
            row[f"{k}_agree"] = (abs(pipe[k] - ind[k]) < 0.0015) if k == "xg_10s" else (pipe[k] == ind[k])
        rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(OUT, index=False)
    agree = out[[c for c in out.columns if c.endswith("_agree")]]
    print(agree.sum().to_string())
    print(f"corners with any disagreement: {(~agree.all(axis=1)).sum()}")


if __name__ == "__main__":
    main()
