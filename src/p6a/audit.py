"""Data completeness audit (EC1, proposal Section 3.1).

Every function takes the corner table (and the catalog where needed) and
returns one tidy DataFrame; scripts/build_audit.py writes them to outputs/audit/.
"""

from __future__ import annotations

import pandas as pd

from . import download

KEYS = ["competition_id", "season_id"]
LABELS = ["competition", "season", "group"]


def _season_labels(catalog: pd.DataFrame) -> pd.DataFrame:
    return catalog[KEYS + ["competition", "season", "group", "gender", "has_360"]]


def corpus_by_group(corners: pd.DataFrame, catalog: pd.DataFrame) -> pd.DataFrame:
    """Competition-seasons, matches, corners and 360 corners per group, plus a total row."""
    seasons = catalog.groupby("group").agg(competition_seasons=("n_matches", "size"), matches=("n_matches", "sum"))
    c = corners.groupby("group").agg(corners=("corner_id", "size"), corners_with_360=("has_360", "sum"))
    out = seasons.join(c).fillna(0).astype(int)
    out.loc["total"] = out.sum()
    out["corners_per_match"] = (out["corners"] / out["matches"]).round(2)
    return out.reset_index()


def matches_per_team(catalog: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for r in catalog.itertuples(index=False):
        m = download.matches(r.competition_id, r.season_id)
        teams = pd.concat([m["home_team"], m["away_team"]]).value_counts()
        rows.append(pd.DataFrame({"competition_id": r.competition_id, "season_id": r.season_id,
                                  "team": teams.index, "matches": teams.values}))
    return pd.concat(rows, ignore_index=True)


def corners_per_team(corners: pd.DataFrame, catalog: pd.DataFrame) -> pd.DataFrame:
    """Every team in every competition-season, including teams with zero corners."""
    mpt = matches_per_team(catalog)
    c = corners.groupby(KEYS + ["team"]).agg(corners=("corner_id", "size"), corners_with_360=("has_360", "sum"))
    out = mpt.merge(c.reset_index(), on=KEYS + ["team"], how="left").fillna({"corners": 0, "corners_with_360": 0})
    out[["corners", "corners_with_360"]] = out[["corners", "corners_with_360"]].astype(int)
    out["corners_per_match"] = (out["corners"] / out["matches"]).round(2)
    out = _season_labels(catalog).merge(out, on=KEYS)
    return out.sort_values(["group", "competition", "season", "corners"], ascending=[True, True, True, False])


def competition_seasons(corners: pd.DataFrame, catalog: pd.DataFrame, per_team: pd.DataFrame,
                        rule: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per competition-season: sizes, corners per team, 360 coverage, what it can be used for."""
    c = corners.groupby(KEYS).agg(corners=("corner_id", "size"), corners_with_360=("has_360", "sum"))
    t = per_team.groupby(KEYS)["corners"].agg(corners_per_team_min="min", corners_per_team_median="median",
                                              corners_per_team_max="max")
    cols = KEYS + ["competition", "season", "group", "gender", "has_360", "n_matches", "n_teams",
                   "matches_per_team_median", "focal_team", "frames_files", "frames_missing", "frames_corrupt"]
    out = catalog[cols].merge(c.reset_index(), on=KEYS, how="left").merge(t.reset_index(), on=KEYS, how="left")
    out[["corners", "corners_with_360"]] = out[["corners", "corners_with_360"]].fillna(0).astype(int)
    out["corners_per_match"] = (out["corners"] / out["n_matches"]).round(2)
    out["share_corners_with_360"] = (out["corners_with_360"] / out["corners"]).where(out["has_360"]).round(3)
    if rule is not None:
        out = out.merge(rule[KEYS + ["aerial_labelled_share", "technique_recorded"]].dropna(subset=KEYS),
                        on=KEYS, how="left")
    out["use_between_team_tests"] = out["group"] == "full_league"
    if "technique_recorded" in out:
        # delivery-mix (swing) tests need the label; shot / xG / first-contact tests do not
        out["use_delivery_mix_tests"] = out["use_between_team_tests"] & out["technique_recorded"].fillna(False).astype(bool)
    out["use_360_clustering"] = out["corners_with_360"] > 0
    out["use_team_setup_profile"] = (out["group"] == "single_club") & out["use_360_clustering"]
    return out.sort_values(["group", "competition", "season"]).reset_index(drop=True)


TECHNIQUE_RECORDED_SHARE = 0.95   # at least 95% of aerial corners carry a swing label

MISSING_FIELDS = {
    "pass_height": "pass_height",
    "body_part": "body_part",
    "technique": "technique_raw",
    "end_location": "end_x",
    "pass_length": "pass_length",
}


def missing_values(corners: pd.DataFrame) -> pd.DataFrame:
    """Percent missing per field, per competition-season and overall."""
    def pct(df):
        row = {"corners": len(df)}
        for name, col in MISSING_FIELDS.items():
            row[f"missing_{name}_n"] = int(df[col].isna().sum())
            row[f"missing_{name}_pct"] = round(100 * df[col].isna().mean(), 2)
        return pd.Series(row)

    per = corners.groupby(KEYS + LABELS).apply(pct, include_groups=False).reset_index()
    total = pct(corners).to_frame().T.assign(competition="ALL", season="ALL", group="all")
    return pd.concat([per, total], ignore_index=True)


def technique_rule_check(corners: pd.DataFrame) -> pd.DataFrame:
    """Does a missing technique label always mean a ground pass? Counted per competition-season."""
    no_label = corners["technique_raw"].isna()
    df = corners.assign(no_label=no_label, ground=corners["pass_height"] == "Ground Pass")
    g = df.groupby(KEYS + LABELS)
    out = pd.DataFrame({
        "corners": g.size(),
        "no_technique": g["no_label"].sum(),
        "no_technique_ground": g.apply(lambda x: (x.no_label & x.ground).sum(), include_groups=False),
        "no_technique_not_ground": g.apply(lambda x: (x.no_label & ~x.ground).sum(), include_groups=False),
        "aerial_without_technique": g.apply(lambda x: (x.no_label & x.pass_height.isin(["High Pass", "Low Pass"])).sum(),
                                            include_groups=False),
    }).reset_index()
    aerial = g.apply(lambda x: x.pass_height.isin(["High Pass", "Low Pass"]).sum(), include_groups=False)
    out["aerial_corners"] = aerial.values
    out["aerial_labelled_share"] = (1 - out["aerial_without_technique"] / out["aerial_corners"]).round(3)
    # The provider records the swing label for this competition-season (older datasets often do not).
    out["technique_recorded"] = out["aerial_labelled_share"] >= TECHNIQUE_RECORDED_SHARE
    out["rule_holds"] = out["no_technique_not_ground"] == 0
    total = out[["corners", "no_technique", "no_technique_ground", "no_technique_not_ground",
                 "aerial_without_technique", "aerial_corners"]].sum()
    total_row = {**{k: "ALL" for k in ["competition", "season"]}, "group": "all", **total.to_dict(),
                 "rule_holds": total["no_technique_not_ground"] == 0}
    return pd.concat([out, pd.DataFrame([total_row])], ignore_index=True)


def technique_exceptions(corners: pd.DataFrame) -> pd.DataFrame:
    """The individual corners that break the rule (for the manual check)."""
    bad = corners[corners["technique_raw"].isna() & (corners["pass_height"] != "Ground Pass")]
    return bad[KEYS + ["competition", "season", "match_id", "corner_id", "team", "minute", "second",
                       "pass_height", "pass_length", "end_x", "end_y", "delivery_category"]]


def delivery_counts(corners: pd.DataFrame) -> pd.DataFrame:
    """Delivery category and end-zone counts per competition-season."""
    dc = pd.crosstab([corners[k] for k in KEYS + LABELS], corners["delivery_category"]).add_prefix("cat_")
    ez = pd.crosstab([corners[k] for k in KEYS + LABELS], corners["end_zone"]).add_prefix("zone_")
    return dc.join(ez).reset_index()


def coverage_360(corners: pd.DataFrame, comp_seasons: pd.DataFrame) -> pd.DataFrame:
    """360 competition-seasons only: how many corners have a frame and how full the frames are."""
    c = corners[corners["has_360"]].groupby(KEYS)["n_360_players"].agg(
        players_per_frame_median="median", players_per_frame_min="min")
    cols = KEYS + ["competition", "season", "group", "n_matches", "frames_files", "frames_missing",
                   "frames_corrupt", "corners", "corners_with_360", "share_corners_with_360"]
    out = comp_seasons[comp_seasons["has_360"]][cols].merge(c.reset_index(), on=KEYS, how="left")
    total = out[["n_matches", "frames_files", "frames_missing", "frames_corrupt", "corners", "corners_with_360"]].sum()
    total_row = {"competition": "ALL", "season": "ALL", "group": "all", **total.to_dict(),
                 "share_corners_with_360": round(total["corners_with_360"] / total["corners"], 3)}
    return pd.concat([out, pd.DataFrame([total_row])], ignore_index=True)
