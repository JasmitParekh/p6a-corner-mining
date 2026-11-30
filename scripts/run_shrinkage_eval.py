"""Shrinkage extension: do empirical-Bayes team rates predict better than raw rates?

    python scripts/run_shrinkage_eval.py

For each full league season and metric, split the matches at random into two
halves, estimate each team's rate from half A (raw and empirical-Bayes), and
measure the error against the team's rate in half B (corner-weighted mean squared
error). Repeated over 200 random splits. Writes outputs/stats/shrinkage_eval.csv
and SHRINKAGE.md.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from p6a import stats
from p6a.config import AUDIT_DIR, OUTPUTS_DIR, PROCESSED_DIR

OUT = OUTPUTS_DIR / "stats"
N_SPLITS = 200


def main() -> None:
    c = pd.read_parquet(PROCESSED_DIR / "corners_v2.parquet")
    seasons = pd.read_csv(AUDIT_DIR / "02_competition_seasons.csv")
    seasons = seasons[seasons["use_between_team_tests"]]
    rng = np.random.default_rng(5118)
    rows = []
    for r in seasons.itertuples(index=False):
        s = c[(c.competition_id == r.competition_id) & (c.season_id == r.season_id)]
        for m in stats.METRICS:
            if m.delivery and not r.use_delivery_mix_tests:
                continue
            d = stats.metric_frame(s, m)
            matches = d["match_id"].unique()
            mse_raw, mse_eb = [], []
            for _ in range(N_SPLITS):
                half = set(rng.choice(matches, len(matches) // 2, replace=False))
                a, b = d[d.match_id.isin(half)], d[~d.match_id.isin(half)]
                est = stats.empirical_bayes(a, m).set_index("team")
                tgt = b.groupby("team")["y"].agg(["mean", "count"])
                j = est.join(tgt, how="inner")
                w = j["count"] / j["count"].sum()
                mse_raw.append(float((w * (j["raw_rate"] - j["mean"]) ** 2).sum()))
                mse_eb.append(float((w * (j["eb_rate"] - j["mean"]) ** 2).sum()))
            rows.append({"competition": r.competition, "season": r.season, "metric": m.name,
                         "mse_raw": np.mean(mse_raw), "mse_eb": np.mean(mse_eb),
                         "error_reduction": 1 - np.mean(mse_eb) / np.mean(mse_raw),
                         "eb_better_share": float(np.mean(np.array(mse_eb) < np.array(mse_raw)))})
    t = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT / "shrinkage_eval.csv", index=False)
    by = t.groupby("metric").agg(seasons=("season", "size"), median_error_reduction=("error_reduction", "median"),
                                 seasons_eb_better=("error_reduction", lambda x: int((x > 0).sum())))
    by = by.loc[[m.name for m in stats.METRICS if m.name in by.index]]
    lines = ["# Shrinkage extension: out-of-sample error, raw vs empirical-Bayes team rates", "",
             f"{N_SPLITS} random match-level half splits per season; error = corner-weighted MSE predicting the "
             "other half's team rate.", "",
             "| Metric | Seasons | Median error reduction | Seasons where EB is better |", "|---|---|---|---|",
             *[f"| {k} | {int(v.seasons)} | {v.median_error_reduction:.1%} | {int(v.seasons_eb_better)} |" for k, v in by.iterrows()],
             ""]
    (OUT / "SHRINKAGE.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
