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
# Corner-pass outcomes after which the ball is dead. "Unknown" is NOT one of them:
# in the manual check (corner 27) and on the full data, 93% of "Unknown" corners
# are followed by a foul, not by the ball going out; those become "stoppage" below.
DEAD_BALL_OUTCOMES = {"Out", "Pass Offside", "Injury Clearance"}
# Play stops before anyone touches the ball.
# A foul where the referee plays advantage does not stop play and is skipped.
# ("Injury Stoppage" and "Bad Behaviour" are not here: StatsBomb logs them while play
# can still be running, e.g. a keeper catching the ball two seconds later.)
STOPPAGE_TYPES = {"Foul Committed", "Foul Won", "Offside", "Half End", "Referee Ball-Drop"}
# A pass of one of these types restarts play, so the ball was dead before it.
RESTART_PASS_TYPES = {"Free Kick", "Throw-in", "Goal Kick", "Corner", "Kick Off"}

TECHNIQUE_MAP = {"Inswinging": "in_swinging", "Outswinging": "out_swinging", "Straight": "straight"}

LOOKAHEAD_EVENTS = 400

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
# The per-corner logic works on plain NumPy arrays of one match: filtering a
# pandas DataFrame once per corner was ~10x slower on the full corpus.

def _col(ev: pd.DataFrame, name: str) -> np.ndarray:
    """Column as an object array (None for missing); all None if the column is absent."""
    if name not in ev:
        return np.full(len(ev), None, dtype=object)
    return ev[name].astype(object).where(ev[name].notna(), None).to_numpy()


def _first_contact(a: dict, pos: np.ndarray, attacking_team: int, pass_outcome, flip: bool, t0: float) -> dict:
    empty = {"fc_type": None, "fc_team": None, "fc_won": None, "fc_x": np.nan, "fc_y": np.nan,
             "fc_delay_s": np.nan, "stoppage_detail": None}
    if not _missing(pass_outcome) and pass_outcome in DEAD_BALL_OUTCOMES:
        return {**empty, "fc_type": "out_of_play"}
    for j in pos:
        etype = a["type"][j]
        side = "attacking" if a["team_id"][j] == attacking_team else "defending"
        if etype in ("Foul Committed", "Foul Won") and a["advantage"][j]:
            continue                              # advantage played: the game goes on
        if etype in STOPPAGE_TYPES:
            # e.g. "Foul Committed|attacking": an attacker fouled before anyone touched the ball
            return {**empty, "fc_type": "stoppage", "stoppage_detail": f"{etype}|{side}",
                    "fc_delay_s": a["t_s"][j] - t0}
        if etype == "Pass" and a["pass_type"][j] in RESTART_PASS_TYPES:
            return {**empty, "fc_type": "stoppage", "stoppage_detail": f"restart {a['pass_type'][j]}|{side}",
                    "fc_delay_s": a["t_s"][j] - t0}
        if etype not in ON_BALL_TYPES:
            continue
        if etype == "Ball Receipt*" and a["ball_receipt_outcome"][j] is not None:
            continue                              # failed receipt: someone else touched it
        if etype == "Duel" and a["duel_type"][j] == "Aerial Lost":
            continue                              # the loser of an aerial duel did not win contact
        attacking = a["team_id"][j] == attacking_team
        loc = coords.normalise_event_location(a["location"][j], attacking, flip)
        return {
            "fc_type": etype,
            "fc_team": "attacking" if attacking else "defending",
            "fc_won": attacking,
            "fc_x": loc[0] if loc else np.nan,
            "fc_y": loc[1] if loc else np.nan,
            "fc_delay_s": a["t_s"][j] - t0,
        }
    return empty


def _outcomes(a: dict, chain: np.ndarray, attacking_team: int, suffix: str) -> dict:
    att = chain[a["team_id"][chain] == attacking_team]
    types = a["type"][att]
    shots = att[types == "Shot"]
    goal = bool((a["shot_outcome"][shots] == "Goal").any() or (types == "Own Goal For").any())
    xg = a["xg"][shots]
    return {
        f"n_shots_{suffix}": len(shots),
        f"shot_{suffix}": len(shots) > 0,
        f"xg_{suffix}": float(np.nansum(xg)) if len(shots) else 0.0,
        f"goal_{suffix}": goal,
    }


def _window_chain(a: dict, pos: np.ndarray, attacking_team: int, seconds: float, t0: float) -> np.ndarray:
    """Events within ``seconds`` of the kick, stopped when the defending team gains possession."""
    within = pos[a["t_s"][pos] - t0 <= seconds]
    lost = np.flatnonzero(a["possession_team_id"][within] != attacking_team)
    return within[: lost[0]] if len(lost) else within    # stop before the first defending possession


def corners_for_match(ev: pd.DataFrame, match_row: dict) -> list[dict]:
    ev = ev.sort_values("index").reset_index(drop=True)
    a = {name: _col(ev, name) for name in
         ["type", "location", "ball_receipt_outcome", "duel_type", "shot_outcome", "pass_type"]}
    # Teams are compared by id: StatsBomb sometimes spells one team two ways
    # (e.g. "Aston Villa" and "Aston Villa W", both id 2647).
    a["team_id"] = ev["team_id"].to_numpy()
    a["possession_team_id"] = ev["possession_team_id"].to_numpy()
    a["t_s"] = ev["timestamp"].map(timestamp_to_seconds).to_numpy(dtype=float)
    adv = np.zeros(len(ev), dtype=bool)
    for col in ("foul_committed_advantage", "foul_won_advantage"):
        if col in ev:
            adv |= ev[col].astype(object).map(lambda v: v is True or v == "True").to_numpy(dtype=bool)
    a["advantage"] = adv
    a["period"] = ev["period"].to_numpy()
    a["possession"] = ev["possession"].to_numpy()
    a["xg"] = pd.to_numeric(ev["shot_statsbomb_xg"], errors="coerce").to_numpy(dtype=float) \
        if "shot_statsbomb_xg" in ev else np.full(len(ev), np.nan)

    is_corner = (ev["type"] == "Pass") & (ev.get("pass_type") == "Corner")
    rows = []
    for i in np.flatnonzero(is_corner.to_numpy()):
        c = ev.iloc[i]
        team_id = int(c["team_id"])
        t0 = a["t_s"][i]
        flip = coords.corner_needs_flip(c["location"])
        start = coords.flip_y(c["location"], flip)
        end = coords.flip_y(c.get("pass_end_location"), flip)
        home = team_id == int(match_row["home_team_id"])
        if not home and team_id != int(match_row["away_team_id"]):
            raise ValueError(f"match {c['match_id']}: corner team id {team_id} is neither home nor away")

        # Positions of the next events in the same period. 400 events (minutes of play) is far
        # more than any 15 s window or corner possession needs.
        pos = np.arange(i + 1, min(i + 1 + LOOKAHEAD_EVENTS, len(ev)))
        pos = pos[a["period"][pos] == a["period"][i]]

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
            "kick_time_s": t0,
            # canonical names from the match list, so a team has one name per season
            "team": match_row["home_team"] if home else match_row["away_team"],
            "team_id": team_id,
            "opponent": match_row["away_team"] if home else match_row["home_team"],
            "opponent_id": int(match_row["away_team_id"] if home else match_row["home_team_id"]),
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
        row.update(_first_contact(a, pos, team_id, row["pass_outcome"], flip, t0))

        for rule in OUTCOME_RULES:
            if rule == "poss":
                chain = pos[a["possession"][pos] == c["possession"]]
            else:
                chain = _window_chain(a, pos, team_id, float(rule[:-1]), t0)
            row.update(_outcomes(a, chain, team_id, rule))
        rows.append(row)
    return rows


# ---------------------------------------------------------------- 360 freeze frames
FRAME_COUNT_COLUMNS = ["n_360_players", "n_360_attackers", "n_360_defenders",
                       "attackers_in_box", "defenders_in_box"]
_BOX = None


def _box_polygon():
    global _BOX
    if _BOX is None:
        from shapely.geometry import box
        _BOX = box(BOX_X_MIN, BOX_Y_MIN, GOAL_LINE_X, BOX_Y_MAX)
    return _BOX


def visible_box_share(visible_area) -> float:
    """Share (0-1) of the penalty area inside a 360 visible-area polygon.

    The box is symmetric about y = 40, so the side flip does not change this.
    """
    if visible_area is None or len(visible_area) < 6:
        return np.nan
    from shapely.geometry import Polygon
    poly = Polygon(coords.polygon_points(visible_area))
    if not poly.is_valid:
        poly = poly.buffer(0)
    box_poly = _box_polygon()
    return float(poly.intersection(box_poly).area / box_poly.area)


def frame_features(frames: pd.DataFrame) -> pd.DataFrame:
    """Per 360 frame (indexed by event id): player counts, box counts and box visibility.

    ``teammate`` in StatsBomb 360 is relative to the event's team, i.e. the
    corner-taking side; the corner taker (actor) counts as an attacker.
    """
    f = frames
    x = f["location"].map(lambda v: v[0] if v is not None else np.nan)
    y = f["location"].map(lambda v: v[1] if v is not None else np.nan)
    in_box = (x >= BOX_X_MIN) & (x <= GOAL_LINE_X) & (y >= BOX_Y_MIN) & (y <= BOX_Y_MAX)
    att = f["teammate"].astype(bool)
    keeper = f["keeper"].fillna(False).astype(bool)
    d = pd.DataFrame({"id": f["id"], "att": att, "def": ~att, "att_box": att & in_box,
                      "def_box": ~att & in_box, "def_keeper": ~att & keeper})
    g = d.groupby("id")
    out = pd.DataFrame({
        "n_360_players": g.size(),
        "n_360_attackers": g["att"].sum(),
        "n_360_defenders": g["def"].sum(),
        "attackers_in_box": g["att_box"].sum(),
        "defenders_in_box": g["def_box"].sum(),
        "defending_keeper_visible": g["def_keeper"].any(),
    })
    first_area = f.groupby("id")["visible_area"].first()
    out["visible_box_share"] = first_area.map(visible_box_share).round(4)
    return out


# Columns the corner builder reads (keeps memory low on full league seasons).
EVENT_COLUMNS = [
    "id", "index", "period", "timestamp", "minute", "second", "type", "team", "team_id",
    "player", "possession", "possession_team", "possession_team_id", "location", "pass_type",
    "pass_end_location", "pass_length", "pass_height", "pass_body_part",
    "pass_technique", "pass_outcome", "pass_recipient", "ball_receipt_outcome",
    "duel_type", "shot_outcome", "shot_statsbomb_xg",
    "foul_committed_advantage", "foul_won_advantage",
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
        corner_frames = frames[frames["id"].isin(set(table["corner_id"]))]   # only corners, not every event
        table = table.merge(frame_features(corner_frames), left_on="corner_id", right_index=True, how="left")
        table["has_360"] = table["n_360_players"].notna()
        for col in FRAME_COUNT_COLUMNS:
            table[col] = table[col].fillna(0).astype(int)
    else:
        table["has_360"] = False
        for col in FRAME_COUNT_COLUMNS:
            table[col] = 0
        table["visible_box_share"] = np.nan
        table["defending_keeper_visible"] = pd.NA
    return table
