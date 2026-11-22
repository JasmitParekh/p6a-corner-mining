"""Build the corner table: one row per corner kick.

This is corner table v0 (sample version). The column names are the ones the
team agreed for v1 (see docs/corner_table_schema.md); the rules below follow
the proposal (Sections 3.1 and 3.2) and get checked in the 100-corner manual
check.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from . import coords
from .config import (
    BOX_X_MIN,
    BOX_Y_MAX,
    BOX_Y_MIN,
    FAR_POST_Y,
    GOAL_LINE_X,
    NEAR_POST_Y,
    PENALTY_SPOT_X,
    PRIMARY_WINDOW_S,
    SENSITIVITY_WINDOWS_S,
    SHORT_PASS_MAX_LENGTH,
    SIX_YARD_X,
)

# Event types that count as someone touching the ball (first contact).
ON_BALL_TYPES = {
    "Ball Receipt*", "Clearance", "Shot", "Pass", "Interception", "Goal Keeper",
    "Block", "Miscontrol", "Ball Recovery", "Carry", "Dribble", "50/50", "Duel",
    "Own Goal Against", "Own Goal For",
}
# Corner-pass outcomes after which nobody touches the ball in play.
DEAD_BALL_OUTCOMES = {"Out", "Pass Offside", "Unknown", "Injury Clearance"}

TECHNIQUE_MAP = {"Inswinging": "in_swinging", "Outswinging": "out_swinging", "Straight": "straight"}

OUTCOME_RULES = [f"{w}s" for w in sorted((PRIMARY_WINDOW_S, *SENSITIVITY_WINDOWS_S))] + ["poss"]


# ---------------------------------------------------------------- small helpers
def timestamp_to_seconds(ts: str) -> float:
    """'00:05:55.492' -> 355.492 (seconds since the start of the period)."""
    h, m, s = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def _missing(v) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


def in_penalty_area(x: float, y: float) -> bool:
    """Box edges count as inside (proposal, Section 3.2)."""
    return BOX_X_MIN <= x <= GOAL_LINE_X and BOX_Y_MIN <= y <= BOX_Y_MAX


# ---------------------------------------------------------------- delivery rules
def delivery_category(pass_length, end_xy, technique, height) -> str:
    """in_swinging / out_swinging / straight / short / driven_ground / unknown.

    Order: short first (length < 15 yd, or an unlabelled delivery ending outside
    the box), then the provider's swing label, then unlabelled ground balls
    into the box are driven_ground; anything left is unknown.
    """
    is_short_length = not _missing(pass_length) and pass_length < SHORT_PASS_MAX_LENGTH
    if is_short_length:
        return "short"
    label = TECHNIQUE_MAP.get(technique) if not _missing(technique) else None
    if label is None and end_xy is not None:
        x = min(end_xy[0], GOAL_LINE_X)
        if not in_penalty_area(x, end_xy[1]):
            return "short"
    if label is not None:
        return label
    if height == "Ground Pass":
        return "driven_ground"
    return "unknown"


def end_zone(pass_length, end_xy) -> str:
    """Delivery end zone, rules applied in the fixed order of the proposal.

    1. missing end location -> unknown
    2. (after clipping x > 120 to 120) length < 15 yd or ending outside the box -> short_outside
    3. spatial zones inside the box.
    """
    if end_xy is None:
        return "unknown"
    x, y = min(end_xy[0], GOAL_LINE_X), end_xy[1]
    if (not _missing(pass_length) and pass_length < SHORT_PASS_MAX_LENGTH) or not in_penalty_area(x, y):
        return "short_outside"
    if x < PENALTY_SPOT_X:                       # 102 <= x < 108
        return "top_of_box"
    if y < NEAR_POST_Y:                          # x >= 108
        return "near_post"
    if y > FAR_POST_Y:
        return "far_post"
    return "goalmouth" if x >= SIX_YARD_X else "penalty_spot"   # 36 <= y <= 44


# ---------------------------------------------------------------- per-match work
def _first_contact(after: pd.DataFrame, attacking_team: str, pass_outcome, flip: bool) -> dict:
    empty = {"fc_type": None, "fc_team": None, "fc_won": None, "fc_x": np.nan, "fc_y": np.nan, "fc_delay_s": np.nan}
    if not _missing(pass_outcome) and pass_outcome in DEAD_BALL_OUTCOMES:
        return {**empty, "fc_type": "out_of_play"}
    for ev in after.itertuples(index=False):
        if ev.type not in ON_BALL_TYPES:
            continue
        if ev.type == "Ball Receipt*" and not _missing(getattr(ev, "ball_receipt_outcome", None)):
            continue                              # failed receipt: someone else touched it
        if ev.type == "Duel" and getattr(ev, "duel_type", None) == "Aerial Lost":
            continue                              # the loser of an aerial duel did not win contact
        attacking = ev.team == attacking_team
        loc = coords.normalise_event_location(ev.location, attacking, flip)
        return {
            "fc_type": ev.type,
            "fc_team": "attacking" if attacking else "defending",
            "fc_won": attacking,
            "fc_x": loc[0] if loc else np.nan,
            "fc_y": loc[1] if loc else np.nan,
            "fc_delay_s": ev.t_s - after.t0_s.iloc[0],
        }
    return empty


def _outcomes(chain: pd.DataFrame, attacking_team: str, suffix: str) -> dict:
    by_att = chain[chain["team"] == attacking_team]
    shots = by_att[by_att["type"] == "Shot"]
    goal = (shots.get("shot_outcome", pd.Series(dtype=object)) == "Goal").any() or (by_att["type"] == "Own Goal For").any()
    return {
        f"n_shots_{suffix}": len(shots),
        f"shot_{suffix}": len(shots) > 0,
        f"xg_{suffix}": float(shots["shot_statsbomb_xg"].fillna(0).sum()) if len(shots) else 0.0,
        f"goal_{suffix}": bool(goal),
    }


def _window_chain(after: pd.DataFrame, attacking_team: str, seconds: float) -> pd.DataFrame:
    """Events within ``seconds`` of the kick, stopped when the defending team gains possession."""
    within = after[after["t_s"] - after["t0_s"] <= seconds]
    lost = within["possession_team"] != attacking_team
    if lost.any():
        within = within.loc[: lost.idxmax()].iloc[:-1]   # stop before the first defending possession
    return within


def corners_for_match(ev: pd.DataFrame, match_row: pd.Series) -> list[dict]:
    ev = ev.sort_values("index").reset_index(drop=True)
    ev["t_s"] = ev["timestamp"].map(timestamp_to_seconds)
    is_corner = (ev["type"] == "Pass") & (ev.get("pass_type") == "Corner")
    rows = []
    for i in ev.index[is_corner]:
        c = ev.loc[i]
        team = c["team"]
        flip = coords.corner_needs_flip(c["location"])
        start = coords.flip_y(c["location"], flip)
        end = coords.flip_y(c.get("pass_end_location"), flip)
        home = team == match_row["home_team"]

        after = ev[(ev.index > i) & (ev["period"] == c["period"])].copy()
        after["t0_s"] = c["t_s"]

        row = {
            "competition_id": match_row["competition_id"],
            "season_id": match_row["season_id"],
            "competition": match_row.get("competition"),
            "season": match_row.get("season"),
            "match_id": c["match_id"],
            "match_date": match_row.get("match_date"),
            "corner_id": c["id"],
            "possession": c["possession"],
            "period": c["period"],
            "minute": c["minute"],
            "second": c["second"],
            "kick_time_s": c["t_s"],
            "team": team,
            "opponent": match_row["away_team"] if home else match_row["home_team"],
            "is_home": home,
            "player": c.get("player"),
            "flipped": flip,
            "start_x": start[0], "start_y": start[1],
            "end_x": end[0] if end else np.nan, "end_y": end[1] if end else np.nan,
            "pass_length": c.get("pass_length"),
            "pass_height": c.get("pass_height"),
            "body_part": c.get("pass_body_part"),
            "technique_raw": c.get("pass_technique"),
            "pass_outcome": c.get("pass_outcome"),
            "pass_recipient": c.get("pass_recipient"),
        }
        row["delivery_category"] = delivery_category(row["pass_length"], end, row["technique_raw"], row["pass_height"])
        row["end_zone"] = end_zone(row["pass_length"], end)
        row.update(_first_contact(after, team, row["pass_outcome"], flip))

        for rule in OUTCOME_RULES:
            if rule == "poss":
                chain = after[after["possession"] == c["possession"]]
            else:
                chain = _window_chain(after, team, float(rule[:-1]))
            row.update(_outcomes(chain, team, rule))
        rows.append(row)
    return rows


# Columns the corner builder reads (keeps memory low on full league seasons).
EVENT_COLUMNS = [
    "id", "index", "period", "timestamp", "minute", "second", "type", "team",
    "player", "possession", "possession_team", "location", "pass_type",
    "pass_end_location", "pass_length", "pass_height", "pass_body_part",
    "pass_technique", "pass_outcome", "pass_recipient", "ball_receipt_outcome",
    "duel_type", "shot_outcome", "shot_statsbomb_xg",
]


def build_corner_table(events_by_match, matches: pd.DataFrame, frames: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per corner.

    ``events_by_match``: an iterable of (match_id, events) pairs, e.g.
    ``download.iter_match_events(c, s, columns=EVENT_COLUMNS)``, or one events
    DataFrame with a match_id column. ``matches`` holds home_team/away_team.
    """
    if isinstance(events_by_match, pd.DataFrame):
        events_by_match = events_by_match.groupby("match_id", sort=True)
    mi = matches.set_index("match_id")
    rows: list[dict] = []
    for mid, ev in events_by_match:
        ev = ev.assign(match_id=mid)
        rows.extend(corners_for_match(ev, mi.loc[mid].to_dict() | {"match_id": mid}))
    table = pd.DataFrame(rows)
    if table.empty:
        return table
    table["fc_won"] = table["fc_won"].astype("boolean")   # missing when nobody touched the ball

    if frames is not None and len(frames):
        n = frames.groupby("id").size().rename("n_360_players")
        table = table.merge(n, left_on="corner_id", right_index=True, how="left")
        table["has_360"] = table["n_360_players"].notna()
        table["n_360_players"] = table["n_360_players"].fillna(0).astype(int)
    else:
        table["has_360"] = False
        table["n_360_players"] = 0
    return table
