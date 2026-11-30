"""EC2 calibration and power: does the testing procedure behave as claimed?

    python scripts/run_calibration.py                # 500 null seasons per case
    python scripts/run_calibration.py --n-null 200   # faster

Null model (no team effect): for each real season, fit y ~ opponent + home
(logistic), estimate a match random-intercept SD, then simulate fake outcomes
y* ~ Bernoulli(expit(eta_i + u_match)) on the real fixtures and corners. Run the
same GEE team tests + Benjamini-Hochberg (q = 0.10) on each fake season.
A calibrated procedure gives roughly uniform p-values and rejects anything in at
most ~10% of null seasons (under the global null, FDR = P(any rejection)).

Power: plant a known effect (odds ratio 1.25, 1.5, 2.0) on one team and count
how often that team is rejected.

Writes outputs/stats/calibration.csv, power.csv, calibration_pvalues.csv and
appends nothing else; figures are drawn by scripts/make_figures.py.
"""

from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.special import expit
from scipy.stats import kstest

from p6a import stats
from p6a.config import OUTPUTS_DIR, PROCESSED_DIR

OUT = OUTPUTS_DIR / "stats"
CASES = [  # (competition_id, season_id): two 20-team men's leagues, two 12-team women's leagues
    (2, 27), (11, 27), (37, 281), (49, 107),
]
METRICS = ["shot_10s", "first_contact_won"]
ODDS_RATIOS = [1.25, 1.5, 2.0]


def null_model(d: pd.DataFrame) -> tuple[np.ndarray, float]:
    """Linear predictor without team effects, and a match random-intercept SD (method of moments)."""
    d = d.assign(is_home=d["is_home"].astype(int))
    glm = smf.glm("y ~ C(opponent) + is_home", data=d, family=sm.families.Binomial()).fit()
    eta = np.log(glm.fittedvalues / (1 - glm.fittedvalues)).to_numpy()
    # extra-binomial variance of match totals -> latent SD on the logit scale (first-order approximation)
    p = glm.fittedvalues.to_numpy()
    g = pd.DataFrame({"m": d["match_id"], "r": d["y"] - p, "v": p * (1 - p)}).groupby("m")
    tot = g["r"].sum() ** 2 - g["v"].sum()
    n_pairs = g.size() * (g.size() - 1)
    pv = (p * (1 - p)).mean()
    cov = tot.sum() / max(n_pairs.sum(), 1)
    sigma = float(np.sqrt(max(cov, 0.0)) / pv) if pv > 0 else 0.0
    return eta, sigma


def simulate(d, eta, sigma, rng, planted_team=None, log_or=0.0):
    matches, m_idx = np.unique(d["match_id"].to_numpy(), return_inverse=True)
    u = rng.normal(0.0, sigma, len(matches))[m_idx]
    lin = eta + u + (log_or * (d["team"].to_numpy() == planted_team) if planted_team is not None else 0.0)
    return d.assign(y=(rng.random(len(d)) < expit(lin)).astype(float))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-null", type=int, default=500)
    ap.add_argument("--n-power", type=int, default=200)
    args = ap.parse_args()
    corners = pd.read_parquet(PROCESSED_DIR / "corners_v2.parquet")
    rng = np.random.default_rng(5118)
    cal_rows, p_rows, pow_rows = [], [], []

    for cid, sid in CASES:
        season = corners[(corners.competition_id == cid) & (corners.season_id == sid)]
        label = f"{season.competition.iloc[0]} {season.season.iloc[0]}"
        for mname in METRICS:
            metric = stats.METRIC_BY_NAME[mname]
            d = stats.metric_frame(season, metric)
            eta, sigma = null_model(d)
            t0 = time.time()
            any_rej, ps = 0, []
            for i in range(args.n_null):
                fake = simulate(d, eta, sigma, rng)
                res = stats.gee_team_effects_safe(fake, metric)
                p = res["p_gee"].to_numpy()
                _, rej = stats.benjamini_hochberg(p)
                any_rej += bool(rej.any())
                ps.extend(p[np.isfinite(p)])
                p_rows.extend({"case": label, "metric": mname, "sim": i, "p": v} for v in p)
            ps = np.array(ps)
            cal_rows.append({"case": label, "metric": mname, "n_null": args.n_null, "match_sd": round(sigma, 3),
                             "share_null_seasons_any_rejection": any_rej / args.n_null,
                             "share_p_below_0.05": float((ps < 0.05).mean()),
                             "share_p_below_0.01": float((ps < 0.01).mean()),
                             "ks_uniform_p": float(kstest(ps, "uniform").pvalue)})
            print(f"null  {label:32} {mname:18} any-rejection {any_rej / args.n_null:.3f}  "
                  f"P(p<.05) {(ps < 0.05).mean():.3f}  ({time.time() - t0:.0f}s)", flush=True)

            # power: plant an effect on a mid-table team (median number of corners)
            counts = d["team"].value_counts()
            team = counts.index[len(counts) // 2]
            for odds in ODDS_RATIOS:
                hit_bh = hit_05 = 0
                for _ in range(args.n_power):
                    fake = simulate(d, eta, sigma, rng, planted_team=team, log_or=np.log(odds))
                    res = stats.gee_team_effects_safe(fake, metric).set_index("team")
                    _, rej = stats.benjamini_hochberg(res["p_gee"].to_numpy())
                    k = list(res.index).index(team)
                    hit_bh += bool(rej[k]) and res["beta"].iloc[k] > 0
                    hit_05 += res["p_gee"].iloc[k] < 0.05 and res["beta"].iloc[k] > 0
                pow_rows.append({"case": label, "metric": mname, "team": team, "team_corners": int(counts[team]),
                                 "odds_ratio": odds, "n_sims": args.n_power,
                                 "power_bh": hit_bh / args.n_power, "power_p05": hit_05 / args.n_power})
                print(f"power {label:32} {mname:18} OR {odds}: BH {hit_bh / args.n_power:.2f}", flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(cal_rows).to_csv(OUT / "calibration.csv", index=False)
    pd.DataFrame(pow_rows).to_csv(OUT / "power.csv", index=False)
    pd.DataFrame(p_rows).to_csv(OUT / "calibration_pvalues.csv", index=False)


if __name__ == "__main__":
    main()
