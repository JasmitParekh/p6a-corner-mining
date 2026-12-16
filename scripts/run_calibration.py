"""EC2 calibration and power of the COMPLETE production testing procedure.

    python scripts/run_calibration.py                 # 500 null seasons for every full league season
    python scripts/run_calibration.py --n-null 100    # quicker

What is calibrated is exactly what scripts/run_stats.py does in one season: GEE
team tests (bias-reduced sandwich) for every tested metric (first contact,
shots, xG, and the delivery-mix shares where the swing label is recorded), with
ONE Benjamini-Hochberg family across all team x metric tests at q = 0.10.

Null seasons (no team effect) by stratified team-match block resampling: every
team-match (the corners one team takes in one match) is replaced by the block
of a randomly drawn team-match against the SAME opponent at the SAME venue,
taken from any attacking team. This removes team effects while keeping
  * the opponent and home/away structure (each block comes from its stratum),
  * the dependence between metrics (whole corners move, with all their values),
  * the dependence between corners of one team in one match (whole blocks move).
It is a nonparametric version of the proposal's fitted null model (opponent and
home effects, match random effect, no team effect) that can also keep the
cross-metric dependence, which a separate parametric model per metric cannot.

Checks (proposal Section 3.2): unadjusted p-values about uniform (share below
0.05 about 5%; QQ plot), and the share of null seasons with at least one BH
rejection at most q = 0.10.

Power: in null seasons, a known effect is planted on one mid-table team for
one metric (odds ratio 1.25 / 1.5 / 2.0 on the shot rate and the short-corner
share), and we count how often that team-metric is rejected in the full family.

Results are written per season, so an interrupted run can be resumed.
"""

from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd

from p6a import stats
from p6a.config import AUDIT_DIR, OUTPUTS_DIR, PROCESSED_DIR

OUT = OUTPUTS_DIR / "stats" / "calibration"
SEED = 5118
POWER_METRICS = ["shot_10s", "share_short"]
ODDS_RATIOS = [1.25, 1.5, 2.0]
VALUE_COLUMNS = ["fc_won", "shot_10s", "xg_10s", "goal_10s", "delivery_category"]


class BlockNull:
    """Draw null seasons by stratified team-match block resampling."""

    def __init__(self, season: pd.DataFrame):
        s = season.reset_index(drop=True)
        units = s.groupby(["team", "match_id"]).agg(opponent=("opponent", "first"), is_home=("is_home", "first"),
                                                    match_date=("match_date", "first")).reset_index()
        units["stratum"] = units["opponent"].astype(str) + "|" + units["is_home"].astype(str)
        rows_of = s.groupby(["team", "match_id"]).indices
        self.blocks = [s.loc[rows_of[(t, m)], VALUE_COLUMNS].to_dict("list") for t, m in zip(units.team, units.match_id)]
        self.sizes = np.array([len(rows_of[(t, m)]) for t, m in zip(units.team, units.match_id)])
        self.units = units
        self.by_stratum = list(units.groupby("stratum").indices.values())

    def draw(self, rng: np.random.Generator) -> pd.DataFrame:
        u = self.units
        donor = np.empty(len(u), dtype=int)
        for idx in self.by_stratum:
            donor[idx] = rng.choice(idx, size=len(idx), replace=True)
        cols = {c: [] for c in VALUE_COLUMNS}
        for d in donor:
            for c in VALUE_COLUMNS:
                cols[c].extend(self.blocks[d][c])
        n = self.sizes[donor]
        out = pd.DataFrame(cols)
        for c in ("team", "match_id", "opponent", "is_home", "match_date"):
            out[c] = np.repeat(u[c].to_numpy(), n)
        out["team_id"] = 0
        return out


def family_pvalues(fake: pd.DataFrame, metrics) -> pd.DataFrame:
    """The production model step: GEE per tested metric, one table for the whole family."""
    rows = []
    for m in metrics:
        d = stats.metric_frame(fake, m)
        rows.append(stats.gee_team_effects_safe(d, m).assign(metric=m.name))
    return pd.concat(rows, ignore_index=True)


def plant(fake: pd.DataFrame, team: str, metric: str, odds: float, rng) -> pd.DataFrame:
    """Raise one team's rate on one binary metric to the given odds ratio by flipping 0s to 1s."""
    f = fake.copy()
    y = (f["shot_10s"].astype(bool) if metric == "shot_10s" else f["delivery_category"] == "short").to_numpy()
    sel = (f["team"] == team).to_numpy()
    p0 = y[sel].mean()
    p1 = odds * p0 / (1 - p0 + odds * p0)
    flip = sel & ~y & (rng.random(len(f)) < (p1 - p0) / (1 - p0))
    if metric == "shot_10s":
        f.loc[flip, "shot_10s"] = True
    else:
        f.loc[flip, "delivery_category"] = "short"
    return f


def _load_null_p(tag: str, season: pd.DataFrame) -> pd.DataFrame:
    """Null p-values with both references. Files written before the t reference was added hold
    only the normal p-value; the t p-value is an exact function of it and the team's matches."""
    from scipy.stats import norm, t as tdist
    p = pd.read_csv(OUT / f"null_pvalues_{tag}.csv.gz")
    if "p_gee_normal" not in p:
        p = p.rename(columns={"p_gee": "p_gee_normal"})
        tm = season.groupby("team")["match_id"].nunique()
        z = norm.isf(p["p_gee_normal"] / 2)
        p["df_t"] = p["team"].map(tm) - 1
        p["p_gee"] = 2 * tdist.sf(z, np.maximum(p["df_t"], 1))
    return p


def testable_metrics(season: pd.DataFrame) -> set[str]:
    """Metrics the production run can test in this season (stats.model_testable)."""
    return {m.name for m in stats.TESTED_METRICS if stats.model_testable(stats.metric_frame(season, m), m)}


def combine(seasons: pd.DataFrame, corners: pd.DataFrame) -> None:
    rows = []
    for r in seasons.itertuples(index=False):
        tag = f"{r.competition_id}_{r.season_id}"
        if not (OUT / f"null_pvalues_{tag}.csv.gz").exists():
            continue
        season = corners[(corners.competition_id == r.competition_id) & (corners.season_id == r.season_id)]
        p = _load_null_p(tag, season)
        p = p[p["metric"].isin(testable_metrics(season))]       # the same family as run_stats.py
        row = {"competition": r.competition, "season": r.season, "n_null": p["sim"].nunique(),
               "tests_per_season": int(p.groupby("sim").size().median())}
        for col, label in [("p_gee", "t"), ("p_gee_normal", "normal")]:
            anyrej = p.groupby("sim")[col].apply(lambda x: stats.benjamini_hochberg(x.to_numpy())[1].any())
            k = int(anyrej.sum())
            lo, hi = stats.wilson(k, len(anyrej))
            row.update({f"any_rejection_{label}": k / len(anyrej), f"any_rejection_{label}_lo": lo,
                        f"any_rejection_{label}_hi": hi,
                        f"p_below_0.05_{label}": (p[col] < 0.05).mean(),
                        f"p_below_0.01_{label}": (p[col] < 0.01).mean(),
                        f"p_below_0.001_{label}": (p[col] < 0.001).mean()})
        rows.append(row)
    if rows:
        cal = pd.DataFrame(rows)
        cal.to_csv(OUTPUTS_DIR / "stats" / "calibration.csv", index=False)
        print(cal[["competition", "season", "tests_per_season", "any_rejection_t", "any_rejection_normal",
                   "p_below_0.05_t", "p_below_0.05_normal"]].round(3).to_string(index=False))
    pw = [pd.read_csv(f) for f in sorted(OUT.glob("power_*.csv"))]
    if pw:
        pd.concat(pw).to_csv(OUTPUTS_DIR / "stats" / "power.csv", index=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-null", type=int, default=500)
    ap.add_argument("--n-power", type=int, default=100)
    ap.add_argument("--power-seasons", nargs="*", default=["2:27", "37:281"],
                    help="competition_id:season_id where power is estimated")
    ap.add_argument("--only", nargs="*", help="competition_id:season_id to run (default: all full leagues)")
    ap.add_argument("--combine-only", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    corners = pd.read_parquet(PROCESSED_DIR / "corners_v2.parquet")
    all_seasons = pd.read_csv(AUDIT_DIR / "02_competition_seasons.csv")
    all_seasons = all_seasons[all_seasons["use_between_team_tests"]]
    seasons = all_seasons
    if a.only:
        keep = {tuple(map(int, x.split(":"))) for x in a.only}
        seasons = seasons[[(c, s) in keep for c, s in zip(seasons.competition_id, seasons.season_id)]]
    power_keys = {tuple(map(int, x.split(":"))) for x in a.power_seasons}

    for r in ([] if a.combine_only else seasons.itertuples(index=False)):
        tag = f"{r.competition_id}_{r.season_id}"
        season = corners[(corners.competition_id == r.competition_id) & (corners.season_id == r.season_id)]
        metrics = [m for m in stats.TESTED_METRICS if not m.delivery or r.use_delivery_mix_tests]
        null = BlockNull(season)
        rng = np.random.default_rng(SEED + r.competition_id * 1000 + r.season_id)
        if not (OUT / f"null_{tag}.csv").exists():
            t0 = time.time()
            summ, pv = [], []
            for i in range(a.n_null):
                res = family_pvalues(null.draw(rng), metrics)
                _, rej = stats.benjamini_hochberg(res["p_gee"].to_numpy())
                summ.append({"sim": i, "tests": int(np.isfinite(res.p_gee).sum()), "rejections": int(rej.sum())})
                pv.append(res[["metric", "team", "z", "df_t", "p_gee", "p_gee_normal"]].assign(sim=i))
            pd.concat(pv).to_csv(OUT / f"null_pvalues_{tag}.csv.gz", index=False)
            pd.DataFrame(summ).to_csv(OUT / f"null_{tag}.csv", index=False)
            p = pd.concat(pv)["p_gee"].dropna()
            print(f"null  {r.competition} {r.season}: {len(metrics)} metrics, any-rejection "
                  f"{np.mean([x['rejections'] > 0 for x in summ]):.3f}, P(p<.05) {(p < .05).mean():.3f} "
                  f"({time.time() - t0:.0f}s)", flush=True)

        if (r.competition_id, r.season_id) in power_keys and not (OUT / f"power_{tag}.csv").exists():
            counts = season["team"].value_counts()
            team = counts.index[len(counts) // 2]
            prow = []
            for metric in POWER_METRICS:
                if metric == "share_short" and not r.use_delivery_mix_tests:
                    continue
                for odds in ODDS_RATIOS:
                    hits = hits_n = hits05 = 0
                    for _ in range(a.n_power):
                        res = family_pvalues(plant(null.draw(rng), team, metric, odds, rng), metrics)
                        _, rej = stats.benjamini_hochberg(res["p_gee"].to_numpy())
                        _, rej_n = stats.benjamini_hochberg(res["p_gee_normal"].to_numpy())
                        k = np.flatnonzero((res.metric == metric).to_numpy() & (res.team == team).to_numpy())[0]
                        up = res["beta"].iloc[k] > 0
                        hits += bool(rej[k]) and up
                        hits_n += bool(rej_n[k]) and up
                        hits05 += res["p_gee"].iloc[k] < 0.05 and up
                    prow.append({"competition": r.competition, "season": r.season, "metric": metric, "team": team,
                                 "team_corners": int(counts[team]), "odds_ratio": odds, "n_sims": a.n_power,
                                 "power_bh_full_family": hits / a.n_power,
                                 "power_bh_full_family_normal_ref": hits_n / a.n_power,
                                 "power_p05": hits05 / a.n_power})
                    print(f"power {r.competition} {r.season} {metric} OR {odds}: {hits / a.n_power:.2f}", flush=True)
            pd.DataFrame(prow).to_csv(OUT / f"power_{tag}.csv", index=False)
    combine(all_seasons, corners)


if __name__ == "__main__":
    main()
