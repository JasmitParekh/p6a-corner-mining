"""Which competition-seasons exist, what kind they are, and what is on disk.

The proposal (Section 3.1) splits the corpus into three groups:

* ``full_league``  every team plays a whole season (between-team tests run here)
* ``single_club``  one focal club's season only (e.g. Barcelona 2020/21 with 360)
* ``tournament``   cups and tournaments: few matches per team

The group is worked out from the match list itself, not typed in by hand.
"""

from __future__ import annotations

import pandas as pd

from . import download
from .config import RAW_DIR

FULL_LEAGUE_SHARE = 0.9    # at least 90% of a double round robin's T*(T-1) matches
SINGLE_CLUB_SHARE = 0.9    # one team appears in at least 90% of the matches


def classify_season(matches: pd.DataFrame) -> dict:
    teams = pd.concat([matches["home_team"], matches["away_team"]])
    n_matches = len(matches)
    n_teams = teams.nunique()
    per_team = teams.value_counts()
    top_share = per_team.iloc[0] / n_matches if n_matches else 0.0

    if n_teams >= 4 and n_matches >= FULL_LEAGUE_SHARE * n_teams * (n_teams - 1):
        group = "full_league"
    elif n_matches >= 10 and top_share >= SINGLE_CLUB_SHARE:
        group = "single_club"
    else:
        group = "tournament"
    return {
        "n_matches": n_matches,
        "n_teams": n_teams,
        "matches_per_team_median": float(per_team.median()) if n_matches else 0.0,
        "matches_per_team_max": int(per_team.max()) if n_matches else 0,
        "focal_team": per_team.index[0] if group == "single_club" else None,
        "group": group,
    }


def build_catalog(root=RAW_DIR) -> pd.DataFrame:
    """One row per competition-season, with its group and what is downloaded.

    Downloads the (small) match lists if they are not there yet.
    """
    comps = download.competitions(root)
    rows = []
    for c in comps.itertuples(index=False):
        m = download.matches(c.competition_id, c.season_id, root)
        info = classify_season(m)
        ev_dir = download.season_dir("events", c.competition_id, c.season_id, root)
        fr_dir = download.season_dir("frames", c.competition_id, c.season_id, root)
        rows.append({
            "competition_id": c.competition_id,
            "season_id": c.season_id,
            "competition": c.competition_name,
            "season": c.season_name,
            "gender": c.competition_gender,
            "has_360": pd.notna(c.match_available_360),
            **info,
            "events_files": len(list(ev_dir.glob("*.parquet"))) if ev_dir.exists() else 0,
            "frames_files": len(list(fr_dir.glob("*.parquet"))) if fr_dir.exists() else 0,
            "frames_missing": len(list(fr_dir.glob("*.no360"))) if fr_dir.exists() else 0,
            "frames_corrupt": len(list(fr_dir.glob("*.corrupt"))) if fr_dir.exists() else 0,
        })
    return pd.DataFrame(rows).sort_values(["group", "competition", "season"]).reset_index(drop=True)


def select(catalog: pd.DataFrame, scope: str) -> pd.DataFrame:
    """``all``: everything. ``used``: full league seasons plus every 360 competition-season."""
    if scope == "all":
        return catalog
    if scope == "used":
        return catalog[(catalog["group"] == "full_league") | catalog["has_360"]]
    raise ValueError(f"unknown scope {scope!r}")
