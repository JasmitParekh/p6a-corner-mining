"""EC2: team corner rates, intervals, tests and stable team signatures.

Everything works on one competition-season at a time (a "season frame": the v2
corner rows of that season). Metrics are defined once in METRICS.

Design (proposal Section 3.3, work plan EC2):
  * team rate with a Wilson interval (binary metrics);
  * team - league difference with a match-level cluster bootstrap that
    resamples whole matches (both teams' corners together);
  * a model-based test per team: GEE with sum-coded team effects, opponent
    and home terms, and match-clustered errors (bias-reduced sandwich,
    Mancl-DeRouen); logistic for binary metrics, Tweedie (log link) for xG;
  * a stratified permutation check: team labels shuffled only within
    opponent x venue groups;
  * Benjamini-Hochberg at q = 0.10 across all team x metric tests of a season;
  * split-half reliability per metric and team-level stability conditions,
    which decide whether a significant difference counts as a "signature".
"""

from __future__ import annotations

import math
import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

Q_BH = 0.10
RELIABILITY_MIN = 0.7          # split-half (Spearman-Brown) reliability a metric needs
SAME_DIRECTION_MIN = 0.8       # share of splits in which both halves agree with the full-season sign
CI_WIDTH_MAX_RATIO = 2.0       # bootstrap interval at most twice as wide as |difference|


@dataclass(frozen=True)
class Metric:
    name: str
    label: str
    kind: str                   # "binary" or "continuous"
    family: str                 # "binomial" or "tweedie"
    delivery: bool = False      # needs the swing label recorded

    def values(self, df: pd.DataFrame) -> pd.Series:
        return _METRIC_VALUES[self.name](df)


_METRIC_VALUES = {
    "first_contact_won": lambda d: d["fc_won"].astype("float"),
    "shot_10s": lambda d: d["shot_10s"].astype(float),
    "xg_10s": lambda d: d["xg_10s"].astype(float),
    "goal_10s": lambda d: d["goal_10s"].astype(float),
    "share_in_swinging": lambda d: (d["delivery_category"] == "in_swinging").astype(float),
    "share_out_swinging": lambda d: (d["delivery_category"] == "out_swinging").astype(float),
    "share_short": lambda d: (d["delivery_category"] == "short").astype(float),
}

METRICS = [
    Metric("first_contact_won", "First contact won", "binary", "binomial"),
    Metric("shot_10s", "Shot within 10 s", "binary", "binomial"),
    Metric("xg_10s", "xG per corner (10 s)", "continuous", "tweedie"),
    Metric("goal_10s", "Goal within 10 s", "binary", "binomial"),
    Metric("share_in_swinging", "Share in-swinging", "binary", "binomial", delivery=True),
    Metric("share_out_swinging", "Share out-swinging", "binary", "binomial", delivery=True),
    Metric("share_short", "Share short", "binary", "binomial", delivery=True),
]
METRIC_BY_NAME = {m.name: m for m in METRICS}


def metric_frame(season: pd.DataFrame, metric: Metric) -> pd.DataFrame:
    """Rows usable for this metric, with the outcome in column y."""
    y = metric.values(season)
    d = season.assign(y=y)[["match_id", "team", "team_id", "opponent", "is_home", "y"]]
    return d[d["y"].notna()].reset_index(drop=True)


# ---------------------------------------------------------------- intervals
def wilson(k: float, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def match_bootstrap(d: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> pd.DataFrame:
    """Team rate, league rate, difference and its 95% percentile interval.

    Whole matches are resampled with replacement (multinomial weights), so both
    teams' corners from a match stay together and within-match dependence is kept.
    """
    rng = np.random.default_rng(seed)
    matches = np.sort(d["match_id"].unique())
    teams = np.sort(d["team"].unique())
    m_idx = np.searchsorted(matches, d["match_id"].to_numpy())
    t_idx = np.searchsorted(teams, d["team"].to_numpy())
    M, T = len(matches), len(teams)
    s = np.zeros((M, T)); n = np.zeros((M, T))
    np.add.at(s, (m_idx, t_idx), d["y"].to_numpy(dtype=float))
    np.add.at(n, (m_idx, t_idx), 1.0)

    w = rng.multinomial(M, np.full(M, 1.0 / M), size=n_boot).astype(float)   # (B, M)
    S, N = w @ s, w @ n                                                       # (B, T)
    with np.errstate(invalid="ignore", divide="ignore"):
        team = S / N
        league = S.sum(1, keepdims=True) / N.sum(1, keepdims=True)
        diff = team - league
    rate = s.sum(0) / n.sum(0)
    league_rate = s.sum() / n.sum()
    lo, hi = np.nanpercentile(diff, [2.5, 97.5], axis=0)
    return pd.DataFrame({"team": teams, "n": n.sum(0).astype(int), "rate": rate, "league_rate": league_rate,
                         "diff": rate - league_rate, "boot_lo": lo, "boot_hi": hi})


# ---------------------------------------------------------------- model-based test
def _family(metric: Metric):
    if metric.family == "binomial":
        return sm.families.Binomial()
    return sm.families.Tweedie(var_power=1.5, link=sm.families.links.Log())


def gee_team_effects(d: pd.DataFrame, metric: Metric, with_opponent: bool = True) -> pd.DataFrame:
    """Each team's effect vs the average team (sum coding), with robust match-clustered SEs.

    Returns team, beta (log-odds or log-rate scale), se, z, p_gee and the model used.
    """
    formula = "y ~ C(team, Sum)" + (" + C(opponent)" if with_opponent else "") + " + is_home"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        # Bias-reduced (Mancl-DeRouen) sandwich: the plain robust SEs were too small in the
        # null calibration (16% of null seasons with a BH rejection vs 10% with this correction).
        fit = smf.gee(formula, groups="match_id", data=d.assign(is_home=d["is_home"].astype(int)),
                      family=_family(metric)).fit(cov_type="bias_reduced")
    teams = sorted(d["team"].unique())
    names = [f"C(team, Sum)[S.{t}]" for t in teams[:-1]]
    b = fit.params[names].to_numpy()
    V = fit.cov_params().loc[names, names].to_numpy()
    last_b = -b.sum()
    last_v = V.sum()
    beta = np.append(b, last_b)
    se = np.sqrt(np.append(np.diag(V), last_v))
    z = beta / se
    from scipy.stats import norm
    p = 2 * norm.sf(np.abs(z))
    return pd.DataFrame({"team": teams, "beta": beta, "se": se, "z": z, "p_gee": p,
                         "model": "team+opponent+home" if with_opponent else "team+home"})


def gee_team_effects_safe(d: pd.DataFrame, metric: Metric) -> pd.DataFrame:
    """Fit with the opponent term; if that fails or is unstable, drop it (risk table fallback)."""
    try:
        out = gee_team_effects(d, metric, with_opponent=True)
        if np.isfinite(out["se"]).all() and (out["se"] < 50).all():
            return out
    except Exception:
        pass
    return gee_team_effects(d, metric, with_opponent=False)


# ---------------------------------------------------------------- permutation check
def permutation_test(d: pd.DataFrame, n_perm: int = 2000, seed: int = 0) -> pd.DataFrame:
    """Team mean minus the mean of the other teams; labels shuffled within opponent x venue strata."""
    rng = np.random.default_rng(seed)
    teams = np.sort(d["team"].unique())
    t_idx = np.searchsorted(teams, d["team"].to_numpy())
    y = d["y"].to_numpy(dtype=float)
    strata = (d["opponent"].astype(str) + "|" + d["is_home"].astype(str)).to_numpy()
    groups = [np.flatnonzero(strata == s) for s in np.unique(strata)]
    T = len(teams)

    def stat(labels):
        s = np.bincount(labels, weights=y, minlength=T)
        n = np.bincount(labels, minlength=T).astype(float)
        return s / n - (y.sum() - s) / (len(y) - n)

    obs = stat(t_idx)
    exceed = np.zeros(T)
    perm = t_idx.copy()
    for _ in range(n_perm):
        for g in groups:
            perm[g] = rng.permutation(t_idx[g])
        exceed += np.abs(stat(perm)) >= np.abs(obs) - 1e-12
    return pd.DataFrame({"team": teams, "perm_stat": obs, "p_perm": (exceed + 1) / (n_perm + 1)})


# ---------------------------------------------------------------- multiple testing
def benjamini_hochberg(p: np.ndarray, q: float = Q_BH) -> tuple[np.ndarray, np.ndarray]:
    """Adjusted p-values (q-values) and reject decisions.

    Tests whose p-value could not be estimated (NaN, e.g. a team with no goals at
    all) are left out of the family: their q is NaN and they are never rejected.
    """
    p = np.asarray(p, dtype=float)
    out = np.full(len(p), np.nan)
    ok = np.isfinite(p)
    m = int(ok.sum())
    if m:
        pv = p[ok]
        order = np.argsort(pv)
        ranked = pv[order] * m / np.arange(1, m + 1)
        qv = np.minimum.accumulate(ranked[::-1])[::-1]
        adj = np.empty(m); adj[order] = np.minimum(qv, 1.0)
        out[ok] = adj
    return out, np.nan_to_num(out, nan=2.0) <= q


# ---------------------------------------------------------------- split-half stability
def split_half(d: pd.DataFrame, n_splits: int = 200, seed: int = 0) -> tuple[pd.DataFrame, dict]:
    """Random match-level halves: metric reliability and each team's direction stability."""
    rng = np.random.default_rng(seed)
    matches = np.sort(d["match_id"].unique())
    teams = np.sort(d["team"].unique())
    m_idx = np.searchsorted(matches, d["match_id"].to_numpy())
    t_idx = np.searchsorted(teams, d["team"].to_numpy())
    y = d["y"].to_numpy(dtype=float)
    T = len(teams)
    full = np.bincount(t_idx, weights=y, minlength=T) / np.bincount(t_idx, minlength=T) - y.mean()

    rs, agree = [], np.zeros(T)
    for _ in range(n_splits):
        half = rng.integers(0, 2, len(matches))[m_idx]
        diffs = []
        for h in (0, 1):
            sel = half == h
            s = np.bincount(t_idx[sel], weights=y[sel], minlength=T)
            n = np.bincount(t_idx[sel], minlength=T)
            with np.errstate(invalid="ignore", divide="ignore"):
                diffs.append(s / n - y[sel].mean())
        a, b = diffs
        ok = np.isfinite(a) & np.isfinite(b)
        if ok.sum() > 2:
            rs.append(np.corrcoef(a[ok], b[ok])[0, 1])
        agree += (np.sign(a) == np.sign(full)) & (np.sign(b) == np.sign(full))
    r = float(np.nanmean(rs))
    reliability = 2 * r / (1 + r) if r > -1 else np.nan            # Spearman-Brown, full-length
    per_team = pd.DataFrame({"team": teams, "same_direction_share": agree / n_splits})
    return per_team, {"split_half_r": r, "reliability": reliability}


# ---------------------------------------------------------------- one season, all metrics
def analyse_season(season: pd.DataFrame, metrics: list[Metric], n_boot: int = 2000, n_perm: int = 2000,
                   n_splits: int = 200, seed: int = 5118) -> tuple[pd.DataFrame, pd.DataFrame]:
    """All tests for one competition-season. Returns (team x metric table, metric reliability table)."""
    rows, rel_rows = [], []
    for k, metric in enumerate(metrics):
        d = metric_frame(season, metric)
        boot = match_bootstrap(d, n_boot=n_boot, seed=seed + k)
        gee = gee_team_effects_safe(d, metric)
        perm = permutation_test(d, n_perm=n_perm, seed=seed + 100 + k)
        stab, rel = split_half(d, n_splits=n_splits, seed=seed + 200 + k)
        t = boot.merge(gee, on="team").merge(perm, on="team").merge(stab, on="team")
        t.insert(0, "metric", metric.name)
        if metric.kind == "binary":
            ks = (t["rate"] * t["n"]).round()
            ci = [wilson(kk, nn) for kk, nn in zip(ks, t["n"])]
            t["wilson_lo"] = [c[0] for c in ci]; t["wilson_hi"] = [c[1] for c in ci]
            t["effect"] = np.exp(t["beta"]); t["effect_kind"] = "odds ratio vs average team"
        else:
            t["wilson_lo"] = np.nan; t["wilson_hi"] = np.nan
            t["effect"] = np.exp(t["beta"]); t["effect_kind"] = "rate ratio vs average team"
        rows.append(t)
        rel_rows.append({"metric": metric.name, **rel, "n_corners": len(d), "n_teams": d["team"].nunique()})

    out = pd.concat(rows, ignore_index=True)
    out["q_bh"], out["reject_bh"] = benjamini_hochberg(out["p_gee"].to_numpy())
    rel = pd.DataFrame(rel_rows)
    rel["reliable"] = rel["reliability"] >= RELIABILITY_MIN
    out = out.merge(rel[["metric", "reliability", "reliable"]], on="metric")

    width = out["boot_hi"] - out["boot_lo"]
    out["ci_excludes_zero"] = (out["boot_lo"] > 0) | (out["boot_hi"] < 0)
    out["ci_tight"] = width <= CI_WIDTH_MAX_RATIO * out["diff"].abs()
    out["direction_stable"] = out["same_direction_share"] >= SAME_DIRECTION_MIN
    out["perm_agrees"] = out["p_perm"] <= 0.05
    out["signature"] = (out["reject_bh"] & out["reliable"] & out["direction_stable"]
                        & out["ci_excludes_zero"] & out["ci_tight"])
    out["suggestive"] = ~out["signature"] & (out["reject_bh"] | (out["p_gee"] < 0.05))
    return out, rel


def empirical_bayes(d: pd.DataFrame, metric: Metric) -> pd.DataFrame:
    """Shrinkage extension: each team's rate pulled toward the league by how noisy it is.

    Binary metrics: beta-binomial (method of moments). xG: normal-normal on team means.
    """
    g = d.groupby("team")["y"].agg(["sum", "count", "mean", "var"]).reset_index()
    league = d["y"].mean()
    if metric.kind == "binary":
        p, n = g["mean"].to_numpy(), g["count"].to_numpy()
        var_obs = np.average((p - league) ** 2, weights=n)
        var_samp = np.average(league * (1 - league) / n, weights=n)
        tau2 = max(var_obs - var_samp, 1e-8)
        k = max(league * (1 - league) / tau2 - 1, 1e-6)            # prior strength (alpha + beta)
        a0, b0 = league * k, (1 - league) * k
        post = (g["sum"] + a0) / (g["count"] + a0 + b0)
        from scipy.stats import beta as beta_dist
        lo = beta_dist.ppf(0.025, g["sum"] + a0, g["count"] - g["sum"] + b0)
        hi = beta_dist.ppf(0.975, g["sum"] + a0, g["count"] - g["sum"] + b0)
        weight = g["count"] / (g["count"] + k)
    else:
        se2 = d["y"].var() / g["count"]
        tau2 = max(g["mean"].var() - se2.mean(), 1e-10)
        weight = tau2 / (tau2 + se2)
        post = league + weight * (g["mean"] - league)
        sd = np.sqrt(weight * se2)
        lo, hi = post - 1.96 * sd, post + 1.96 * sd
    return pd.DataFrame({"team": g["team"], "raw_rate": g["mean"], "eb_rate": post, "eb_lo": lo, "eb_hi": hi,
                         "weight_on_team_data": weight, "league_rate": league, "prior_sd": math.sqrt(tau2)})
