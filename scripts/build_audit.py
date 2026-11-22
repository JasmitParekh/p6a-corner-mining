"""Step 3: data completeness audit tables (EC1).

    python scripts/build_audit.py                       # reads data/processed/corners_full.parquet
    python scripts/build_audit.py --corners corners_v1

Writes to outputs/audit/:

    01_corpus_by_group.csv        competition-seasons, matches, corners, 360 corners per group
    02_competition_seasons.csv    one row per competition-season, with what it can be used for
    03_corners_per_team.csv       every team in every competition-season
    04_missing_values.csv         % missing height, body part, technique, end location, length
    05_technique_rule_check.csv   does a missing technique always mean a ground pass?
    05b_technique_exceptions.csv  the corners that break that rule (if any)
    06_delivery_counts.csv        delivery categories and end zones
    07_360_coverage.csv           360 competition-seasons: corners with a frame
    AUDIT.md                      the key numbers in one page, for the team and the paper
"""

from __future__ import annotations

import argparse
from datetime import date

import pandas as pd

from p6a import audit, catalog
from p6a.config import AUDIT_DIR, PROCESSED_DIR


def md_table(df: pd.DataFrame) -> str:
    def fmt(v):
        if isinstance(v, float):
            return "" if pd.isna(v) else (f"{v:,.0f}" if v.is_integer() else f"{v:,.2f}")
        if isinstance(v, (int,)) and not isinstance(v, bool):
            return f"{v:,}"
        return "" if v is None else str(v)
    head = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    rows = ["| " + " | ".join(fmt(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join([head, sep, *rows])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--corners", default="corners_full", help="corner table in data/processed (no extension)")
    args = parser.parse_args()

    corners = pd.read_parquet(PROCESSED_DIR / f"{args.corners}.parquet")
    cat = catalog.build_catalog()
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)

    by_group = audit.corpus_by_group(corners, cat)
    per_team = audit.corners_per_team(corners, cat)
    missing = audit.missing_values(corners)
    rule = audit.technique_rule_check(corners)
    seasons = audit.competition_seasons(corners, cat, per_team, rule)
    exceptions = audit.technique_exceptions(corners)
    counts = audit.delivery_counts(corners)
    cov = audit.coverage_360(corners, seasons)

    outputs = {
        "01_corpus_by_group": by_group, "02_competition_seasons": seasons, "03_corners_per_team": per_team,
        "04_missing_values": missing, "05_technique_rule_check": rule, "05b_technique_exceptions": exceptions,
        "06_delivery_counts": counts, "07_360_coverage": cov,
    }
    for name, df in outputs.items():
        df.to_csv(AUDIT_DIR / f"{name}.csv", index=False)

    # ------------------------------------------------------------ one-page summary
    tot = by_group[by_group.group == "total"].iloc[0]
    overall_missing = missing[missing.competition == "ALL"].iloc[0]
    overall_rule = rule[rule.competition == "ALL"].iloc[0]
    tests = seasons[seasons.use_between_team_tests][
        ["competition", "season", "gender", "n_teams", "n_matches", "corners",
         "corners_per_team_min", "corners_per_team_median", "corners_per_team_max"]]
    focal = seasons[seasons.use_team_setup_profile][["competition", "season", "focal_team", "n_matches", "corners",
                                                      "corners_with_360"]]
    cov_tbl = cov[["competition", "season", "group", "n_matches", "frames_files", "frames_missing",
                   "frames_corrupt", "corners", "corners_with_360", "share_corners_with_360"]]
    by_season = rule[rule.competition != "ALL"]
    recorded = by_season[by_season.technique_recorded.astype(bool)]
    not_recorded = by_season[~by_season.technique_recorded.astype(bool)].sort_values("corners", ascending=False)
    miss_tbl = pd.DataFrame({
        "field": list(audit.MISSING_FIELDS),
        "missing": [int(overall_missing[f"missing_{f}_n"]) for f in audit.MISSING_FIELDS],
        "percent": [float(overall_missing[f"missing_{f}_pct"]) for f in audit.MISSING_FIELDS],
    })
    lines = [
        "# Data completeness audit (EC1)",
        "",
        f"Generated {date.today().isoformat()} by `scripts/build_audit.py` from `data/processed/{args.corners}.parquet`.",
        "",
        f"**{int(tot.competition_seasons)} competition-seasons, {int(tot.matches):,} matches, "
        f"{int(tot.corners):,} corners, {int(tot.corners_with_360):,} with a 360 frame.**",
        "",
        "## By group",
        "",
        md_table(by_group),
        "",
        "## Where between-team tests can run (full league seasons)",
        "",
        md_table(tests),
        "",
        "## Focal club-seasons with 360 (team-level setup profiles)",
        "",
        md_table(focal),
        "",
        "## 360 coverage",
        "",
        "`frames_missing`: matches with no 360 file at StatsBomb. `frames_corrupt`: file exists but is unreadable.",
        "",
        md_table(cov_tbl),
        "",
        "## Missing values (all corners)",
        "",
        md_table(miss_tbl),
        "",
        "## Missing technique label = ground pass?",
        "",
        f"{int(overall_rule.no_technique):,} corners have no technique label: "
        f"{int(overall_rule.no_technique_ground):,} are Ground Pass and "
        f"{int(overall_rule.aerial_without_technique):,} are aerial. ",
        "",
        f"* In the {len(recorded)} competition-seasons where the provider records the swing label "
        f"(at least {audit.TECHNIQUE_RECORDED_SHARE:.0%} of aerial corners labelled), "
        f"{int(recorded.corners.sum()):,} corners, the rule holds for all but "
        f"{int(recorded.no_technique_not_ground.sum()):,} corner(s)"
        + (f" ({', '.join(f'{r.competition} {r.season}: {int(r.no_technique_not_ground)}' for r in recorded[recorded.no_technique_not_ground > 0].itertuples())})." if recorded.no_technique_not_ground.sum() else "."),
        f"* In {len(not_recorded)} competition-seasons ({int(not_recorded.corners.sum()):,} corners) the label is "
        "essentially never recorded, so the missingness there is a gap in the older data, not the structural rule:",
        "",
        md_table(not_recorded[["competition", "season", "group", "corners", "aerial_corners", "aerial_without_technique",
                               "aerial_labelled_share"]]),
        "",
        "Aerial corners without a label are assigned `unknown` (kept in outcome rates, excluded from delivery-mix tests). "
        "`use_delivery_mix_tests` in `02_competition_seasons.csv` is False for the seasons above.",
        "",
    ]
    (AUDIT_DIR / "AUDIT.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {len(outputs)} tables and AUDIT.md to {AUDIT_DIR}")


if __name__ == "__main__":
    main()
