"""EC2: run every team test on every full league season.

    python scripts/run_stats.py

Reads data/processed/corners_v2.parquet and outputs/audit/02_competition_seasons.csv.
Writes to outputs/stats/:

    team_tests.csv     one row per season x metric x team: rates, Wilson and bootstrap
                       intervals, GEE effect and p-value, permutation p-value, BH q-value,
                       stability checks, signature / suggestive flags
    reliability.csv    split-half reliability per season x metric
    signatures.csv     the stable team signatures only
    shrinkage.csv      empirical-Bayes (shrunk) team rates (extension)
    SUMMARY.md         the key numbers for the paper
"""

from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd

from p6a import stats
from p6a.config import AUDIT_DIR, OUTPUTS_DIR, PROCESSED_DIR

OUT = OUTPUTS_DIR / "stats"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corners", default="corners_v2")
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--n-perm", type=int, default=10_000)
    ap.add_argument("--n-splits", type=int, default=1000)
    args = ap.parse_args()

    corners = pd.read_parquet(PROCESSED_DIR / f"{args.corners}.parquet")
    seasons = pd.read_csv(AUDIT_DIR / "02_competition_seasons.csv")
    seasons = seasons[seasons["use_between_team_tests"]]
    OUT.mkdir(parents=True, exist_ok=True)

    tests, rels, shrink, desc, homog = [], [], [], [], []
    for r in seasons.itertuples(index=False):
        t0 = time.time()
        s = corners[(corners.competition_id == r.competition_id) & (corners.season_id == r.season_id)]
        metrics = [m for m in stats.METRICS if not m.delivery or r.use_delivery_mix_tests]
        out, rel = stats.analyse_season(s, metrics, n_boot=args.n_boot, n_perm=args.n_perm, n_splits=args.n_splits)
        label = {"competition_id": r.competition_id, "season_id": r.season_id,
                 "competition": r.competition, "season": r.season}
        tests.append(out.assign(**label))
        rels.append(rel.assign(**label))
        for m in metrics:
            shrink.append(stats.empirical_bayes(stats.metric_frame(s, m), m).assign(metric=m.name, **label))
            if not m.tested:
                desc.append(stats.descriptive_rates(s, m).assign(**label))
        if r.use_delivery_mix_tests:
            homog.append({**label, **stats.delivery_homogeneity(s)})
        print(f"{r.competition} {r.season}: {int(out.testable.sum())} tests, {int(out.reject_bh.sum())} BH rejections, "
              f"{int(out.signature.sum())} signatures ({time.time() - t0:.0f}s)", flush=True)

    front = ["competition", "season", "competition_id", "season_id"]
    tests = pd.concat(tests, ignore_index=True)
    tests = tests[front + [c for c in tests.columns if c not in front]]
    rels = pd.concat(rels, ignore_index=True)[front + ["metric", "split_half_r", "reliability", "random_split_r",
                                                        "reliability_random", "reliable", "n_corners", "n_teams"]]
    pd.concat(desc, ignore_index=True).to_csv(OUT / "goals_descriptive.csv", index=False)
    homog = pd.DataFrame(homog)
    homog.to_csv(OUT / "delivery_homogeneity.csv", index=False)
    shrink = pd.concat(shrink, ignore_index=True)
    tests.to_csv(OUT / "team_tests.csv", index=False)
    rels.to_csv(OUT / "reliability.csv", index=False)
    tests[tests.signature].to_csv(OUT / "signatures.csv", index=False)
    shrink.to_csv(OUT / "shrinkage.csv", index=False)

    # ------------------------------------------------------------ summary for the paper
    by_metric = tests.groupby("metric").agg(
        tests=("testable", "sum"), bh_rejections=("reject_bh", "sum"), signatures=("signature", "sum"),
        suggestive=("suggestive", "sum"), perm_agrees_with_rejection=("perm_agrees", lambda x: np.nan)).reset_index()
    rej = tests[tests.reject_bh]
    by_metric["perm_agrees_with_rejection"] = by_metric["metric"].map(
        rej.groupby("metric")["perm_agrees"].mean().round(3))
    rel_tbl = rels.pivot_table(index="metric", values="reliability", aggfunc=["median", "min", "max"]).round(2)
    rel_tbl.columns = ["odd_even_reliability_median", "min", "max"]
    rel_tbl["random_split_reliability_median"] = rels.groupby("metric")["reliability_random"].median().round(2)
    rel_tbl["seasons_reliable"] = rels.groupby("metric")["reliable"].sum()
    rel_tbl["seasons"] = rels.groupby("metric").size()
    order = [m.name for m in stats.METRICS]
    by_metric = by_metric.set_index("metric").loc[[m for m in order if m in by_metric.metric.values]]
    rel_tbl = rel_tbl.loc[[m for m in order if m in rel_tbl.index]]

    def md(df):
        df = df.reset_index()
        return "\n".join(["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns),
                          *["| " + " | ".join(str(v) for v in row) + " |" for row in df.itertuples(index=False)]])

    untestable = tests[~tests.testable].sort_values(["competition", "season", "metric", "diff"])
    n_tests = int(tests.testable.sum())
    sig = tests[tests.signature].sort_values(["competition", "season", "metric", "diff"])
    lines = [
        "# EC2 results: team differences and signatures",
        "",
        f"{len(seasons)} full league seasons, {n_tests:,} team x metric tests; Benjamini-Hochberg q = {stats.Q_BH} "
        f"within each season. Signature = BH rejection + metric split-half reliability >= {stats.RELIABILITY_MIN} "
        f"+ same direction in >= {stats.SAME_DIRECTION_MIN:.0%} of split halves + bootstrap interval excluding 0 "
        f"and at most {stats.CI_WIDTH_MAX_RATIO:g}x |difference|.",
        "",
        f"**{int(tests.reject_bh.sum())} BH rejections, {int(tests.signature.sum())} signatures, "
        f"{int(tests.suggestive.sum())} suggestive patterns.**",
        "",
        "## By metric",
        "",
        md(by_metric),
        "",
        "Goals are reported descriptively only (`goals_descriptive.csv`), as the proposal specifies.",
        "",
        "## Not testable with the model",
        "",
        f"{len(untestable)} team x metric pairs. At least one team in the season has a rate of exactly 0% (or 100%), so "
        "the model has no finite estimate for it and the other teams' estimates are unreliable (complete separation). "
        "These pairs are left out of the Benjamini-Hochberg family and cannot be signatures. Rates and the stratified "
        "permutation p-value (unadjusted) are given for information only.",
        "",
        md(untestable[["competition", "season", "metric", "team", "n", "rate", "league_rate", "diff", "p_perm"]]
           .round({"rate": 3, "league_rate": 3, "diff": 3, "p_perm": 4}).set_index("competition")),
        "",
        "## Delivery mix: team x category chi-square test of homogeneity per season",
        "",
        md(homog[["competition", "season", "chi2", "df", "p_asymptotic", "p_monte_carlo", "cramers_v"]]
           .round(4).set_index("competition")),
        "",
        "## Split-half reliability (Spearman-Brown) across seasons: odd vs even matches (primary), "
        "1,000 random splits (check)",
        "",
        md(rel_tbl),
        "",
        "## Signatures",
        "",
        md(sig[["competition", "season", "metric", "team", "n", "rate", "league_rate", "diff", "effect", "q_bh"]]
           .round(3).set_index("competition")),
        "",
    ]
    (OUT / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"\n{n_tests} tests ({len(untestable)} not testable), {int(tests.reject_bh.sum())} BH rejections, {int(tests.signature.sum())} signatures")


if __name__ == "__main__":
    main()
