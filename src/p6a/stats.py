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
    z referred to t with (team's matches - 1) df (normal kept as a check);
  * a stratified permutation check: team labels shuffled only within
    opponent x venue groups;
  * Benjamini-Hochberg at q = 0.10 across all team x metric tests of a season;
  * split-half reliability per metric (odd vs even matches, Spearman-Brown;
    1,000 random splits as a check) and team-level stability conditions,
    which decide whether a significant difference counts as a "signature";
  * goals are reported descriptively and never tested (too rare).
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
    tested: bool = True         # False: reported descriptively, never tested (proposal: goals are too rare)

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
    Metric("goal_10s", "Goal within 10 s", "binary", "binomial", tested=False),
    Metric("share_in_swinging", "Share in-swinging", "binary", "binomial", delivery=True),
    Metric("share_out_swinging", "Share out-swinging", "binary", "binomial", delivery=True),
    Metric("share_short", "Share short", "binary", "binomial", delivery=True),
]
METRIC_BY_NAME = {m.name: m for m in METRICS}
TESTED_METRICS = [m for m in METRICS if m.tested]


def metric_frame(season: pd.DataFrame, metric: Metric) -> pd.DataFrame:
    """Rows usable for this metric, with the outcome in column y."""
    y = metric.values(season)
    d = season.assign(y=y)[["match_id", "match_date", "team", "team_id", "opponent", "is_home", "y"]]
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
    with np.errstate(invalid="ignore"):          # a degenerate fit can give a negative variance -> NaN
        se = np.sqrt(np.append(np.diag(V), last_v))
    z = beta / se
    from scipy.stats import norm, t as tdist
    # Small-sample reference: a team's effect is estimated from its own matches only, so z is
    # referred to a t distribution with (team's matches - 1) df. The full-family calibration
    # showed the normal reference too liberal in the extreme tail (12.4% of null seasons with a
    # BH rejection vs the 10% target); with t it is 3.6%. The normal p is kept as a sensitivity check.
    team_matches = d.groupby("team")["match_id"].nunique().reindex(teams).to_numpy()
    p_t = 2 * tdist.sf(np.abs(z), np.maximum(team_matches - 1, 1))
    p_norm = 2 * norm.sf(np.abs(z))
    return pd.DataFrame({"team": teams, "beta": beta, "se": se, "z": z, "df_t": team_matches - 1,
                         "p_gee": p_t, "p_gee_normal": p_norm,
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


def model_testable(d: pd.DataFrame, metric: Metric) -> bool:
    """False when a binary metric is 0% or 100% for some team (complete separation).

    That team's coefficient then runs off to infinity, and because effects are sum-coded
    it takes every other team's estimate and standard error in the season with it.
    """
    if metric.kind != "binary":
        return True
    rates = d.groupby("team")["y"].mean()
    return not bool(((rates == 0) | (rates == 1)).any())


# ---------------------------------------------------------------- permutation check
def permutation_test(d: pd.DataFrame, n_perm: int = 10_000, seed: int = 0, batch: int = 500) -> pd.DataFrame:
    """Team mean minus the mean of the other teams; labels shuffled within opponent x venue strata.

    Vectorised: each batch of shuffles sorts random keys inside each stratum, so
    every team keeps exactly its opponents and home/away schedule.
    """
    rng = np.random.default_rng(seed)
    teams = np.sort(d["team"].unique())
    t_idx = np.searchsorted(teams, d["team"].to_numpy())
    y = d["y"].to_numpy(dtype=float)
    strata = pd.factorize(d["opponent"].astype(str) + "|" + d["is_home"].astype(str))[0]
    n, T = len(y), len(teams)
    base = np.argsort(strata, kind="stable")             # positions grouped by stratum
    tot = y.sum()

    def stat(lab, axis_rows):
        flat = (lab + T * np.arange(axis_rows)[:, None]).ravel()
        s = np.bincount(flat, weights=np.tile(y, axis_rows), minlength=axis_rows * T).reshape(axis_rows, T)
        c = np.bincount(flat, minlength=axis_rows * T).reshape(axis_rows, T).astype(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            return s / c - (tot - s) / (n - c)

    obs = stat(t_idx[None, :], 1)[0]
    exceed = np.zeros(T)
    done = 0
    while done < n_perm:
        b = min(batch, n_perm - done)
        keys = strata[None, :] + rng.random((b, n))      # random order inside each stratum
        order = np.argsort(keys, axis=1)                 # rows: positions grouped by stratum, shuffled
        lab = np.empty((b, n), dtype=t_idx.dtype)
        lab[:, base] = t_idx[order]                      # stratum blocks receive their own labels, shuffled
        exceed += (np.abs(stat(lab, b)) >= np.abs(obs) - 1e-12).sum(0)
        done += b
    return pd.DataFrame({"team": teams, "perm_stat": obs, "p_perm": (exceed + 1) / (n_perm + 1)})


def fisher_checks(d: pd.DataFrame) -> pd.DataFrame:
    """Corner-level check (proposal): Fisher's exact test, team vs rest of the league, binary metrics."""
    from scipy.stats import fisher_exact
    rows = []
    tot1, tot = d["y"].sum(), len(d)
    for team, g in d.groupby("team"):
        a, n1 = g["y"].sum(), len(g)
        table = [[a, n1 - a], [tot1 - a, (tot - n1) - (tot1 - a)]]
        rows.append({"team": team, "p_fisher": fisher_exact(table)[1]})
    return pd.DataFrame(rows)


def delivery_homogeneity(season: pd.DataFrame, n_sim: int = 2000, seed: int = 0) -> dict:
    """Team x delivery-category chi-square test of homogeneity, with a Monte Carlo p-value.

    The simulated p-value shuffles team labels within opponent x venue strata, as
    the permutation test does. Categories: in, out, straight, short, other.
    """
    from scipy.stats import chi2_contingency
    cat = season["delivery_category"].where(
        season["delivery_category"].isin(["in_swinging", "out_swinging", "straight", "short"]), "other")
    tab = pd.crosstab(season["team"], cat)
    chi2, p_asym, dof, exp = chi2_contingency(tab)
    rng = np.random.default_rng(seed)
    teams = season["team"].to_numpy()
    c = cat.to_numpy()
    strata = (season["opponent"].astype(str) + "|" + season["is_home"].astype(str)).to_numpy()
    idx = [np.flatnonzero(strata == s) for s in np.unique(strata)]
    hits = 0
    perm = teams.copy()
    for _ in range(n_sim):
        for g in idx:
            perm[g] = rng.permutation(teams[g])
        hits += chi2_contingency(pd.crosstab(perm, c))[0] >= chi2 - 1e-9
    n = tab.to_numpy().sum()
    cramers_v = float(np.sqrt(chi2 / (n * (min(tab.shape) - 1))))
    return {"chi2": chi2, "df": dof, "p_asymptotic": p_asym, "p_monte_carlo": (hits + 1) / (n_sim + 1),
            "cramers_v": cramers_v, "min_expected": float(exp.min())}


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
def _sb(r: float) -> float:
    """Spearman-Brown: reliability of the full-length measure from a half-half correlation."""
    return 2 * r / (1 + r) if np.isfinite(r) and r > -1 else np.nan


def split_half(d: pd.DataFrame, n_splits: int = 1000, seed: int = 0) -> tuple[pd.DataFrame, dict]:
    """Proposal Section 3.2 (ii)-(iii).

    Primary: each team's matches in date order are split into odd- and even-numbered
    matches; the team-minus-league deviations of the two halves are correlated
    across teams (Spearman-Brown corrected). Check: 1,000 random splits of each
    team's matches into two halves. Team-level condition (iii): the deviation has
    the same sign in both odd/even halves AND in at least 80% of the random splits.
    """
    rng = np.random.default_rng(seed)
    league = d["y"].mean()
    # team-match units
    u = (d.groupby(["team", "match_id"]).agg(s=("y", "sum"), n=("y", "size"), date=("match_date", "first"))
         .reset_index().sort_values(["team", "date", "match_id"]))
    u["k"] = u.groupby("team").cumcount()
    teams = np.sort(u["team"].unique())
    t_idx = np.searchsorted(teams, u["team"].to_numpy())
    S, N = u["s"].to_numpy(float), u["n"].to_numpy(float)
    T = len(teams)
    full = np.bincount(t_idx, weights=S, minlength=T) / np.bincount(t_idx, weights=N, minlength=T) - league

    def halves(mask):
        out = []
        for m in (mask, ~mask):
            s = np.bincount(t_idx[m], weights=S[m], minlength=T)
            n = np.bincount(t_idx[m], weights=N[m], minlength=T)
            with np.errstate(invalid="ignore", divide="ignore"):
                out.append(s / n - league)
        return out

    odd = (u["k"].to_numpy() % 2 == 1)
    a, b = halves(odd)
    ok = np.isfinite(a) & np.isfinite(b)
    r_oe = float(np.corrcoef(a[ok], b[ok])[0, 1]) if ok.sum() > 2 else np.nan
    same_oe = (np.sign(a) == np.sign(full)) & (np.sign(b) == np.sign(full))

    # random halves of each team's matches (balanced within team)
    sizes = np.bincount(t_idx, minlength=T)
    rs, agree = [], np.zeros(T)
    for _ in range(n_splits):
        key = rng.random(len(u))
        rank = pd.Series(key).groupby(t_idx).rank(method="first").to_numpy()
        mask = rank <= sizes[t_idx] / 2
        a2, b2 = halves(mask)
        ok2 = np.isfinite(a2) & np.isfinite(b2)
        if ok2.sum() > 2:
            rs.append(np.corrcoef(a2[ok2], b2[ok2])[0, 1])
        agree += (np.sign(a2) == np.sign(full)) & (np.sign(b2) == np.sign(full))
    r_rand = float(np.nanmean(rs))
    per_team = pd.DataFrame({"team": teams, "odd_even_same_sign": same_oe,
                             "same_direction_share": agree / n_splits})
    return per_team, {"split_half_r": r_oe, "reliability": _sb(r_oe),
                      "random_split_r": r_rand, "reliability_random": _sb(r_rand)}


# ---------------------------------------------------------------- one season, all metrics
def analyse_season(season: pd.DataFrame, metrics: list[Metric], n_boot: int = 2000, n_perm: int = 10_000,
                   n_splits: int = 1000, seed: int = 5118) -> tuple[pd.DataFrame, pd.DataFrame]:
    """All tests for one competition-season. Returns (team x metric table, metric reliability table).

    Only metrics with tested=True enter; all of them form ONE Benjamini-Hochberg family.
    A metric the model cannot estimate in this season (see model_testable) keeps its rates,
    intervals and permutation p-value, but gets no model result and leaves the family
    (testable = False), so it can be neither a signature nor suggestive.
    """
    metrics = [m for m in metrics if m.tested]
    rows, rel_rows = [], []
    for k, metric in enumerate(metrics):
        d = metric_frame(season, metric)
        boot = match_bootstrap(d, n_boot=n_boot, seed=seed + k)
        gee = gee_team_effects_safe(d, metric)
        testable = model_testable(d, metric)
        if not testable:
            gee[["beta", "se", "z", "p_gee", "p_gee_normal"]] = np.nan
            gee["model"] = "not testable"
        gee["testable"] = testable
        perm = permutation_test(d, n_perm=n_perm, seed=seed + 100 + k)
        stab, rel = split_half(d, n_splits=n_splits, seed=seed + 200 + k)
        t = boot.merge(gee, on="team").merge(perm, on="team").merge(stab, on="team")
        if metric.kind == "binary":
            t = t.merge(fisher_checks(d), on="team")
        t.insert(0, "metric", metric.name)
        if metric.kind == "binary":
            ks = (t["rate"] * t["n"]).round()
            ci = [wilson(kk, nn) for kk, nn in zip(ks, t["n"])]
            t["wilson_lo"] = [c[0] for c in ci]; t["wilson_hi"] = [c[1] for c in ci]
            t["effect"] = np.exp(t["beta"]); t["effect_kind"] = "odds ratio vs average team"
        else:
            t["wilson_lo"] = np.nan; t["wilson_hi"] = np.nan; t["p_fisher"] = np.nan
            t["effect"] = np.exp(t["beta"]); t["effect_kind"] = "rate ratio vs average team"
        rows.append(t)
        rel_rows.append({"metric": metric.name, **rel, "n_corners": len(d), "n_teams": d["team"].nunique()})

    out = pd.concat(rows, ignore_index=True)
    out["q_bh"], out["reject_bh"] = benjamini_hochberg(out["p_gee"].to_numpy())
    out["q_bh_normal"], out["reject_bh_normal"] = benjamini_hochberg(out["p_gee_normal"].to_numpy())
    rel = pd.DataFrame(rel_rows)
    rel["reliable"] = rel["reliability"] >= RELIABILITY_MIN
    out = out.merge(rel[["metric", "reliability", "reliability_random", "reliable"]], on="metric")

    width = out["boot_hi"] - out["boot_lo"]
    out["ci_excludes_zero"] = (out["boot_lo"] > 0) | (out["boot_hi"] < 0)
    out["ci_tight"] = width <= CI_WIDTH_MAX_RATIO * out["diff"].abs()
    out["direction_stable"] = out["odd_even_same_sign"] & (out["same_direction_share"] >= SAME_DIRECTION_MIN)
    out["perm_agrees"] = out["p_perm"] <= 0.05
    out["signature"] = (out["reject_bh"] & out["reliable"] & out["direction_stable"]
                        & out["ci_excludes_zero"] & out["ci_tight"])
    out["suggestive"] = ~out["signature"] & (out["reject_bh"] | (out["p_gee"] < 0.05))
    out["signature_normal_ref"] = (out["reject_bh_normal"] & out["reliable"] & out["direction_stable"]
                                   & out["ci_excludes_zero"] & out["ci_tight"])
    return out, rel


def descriptive_rates(season: pd.DataFrame, metric: Metric) -> pd.DataFrame:
    """Untested metrics (goals): team rate with a Wilson interval and the league rate only."""
    d = metric_frame(season, metric)
    g = d.groupby("team")["y"].agg(["sum", "count"]).reset_index()
    ci = [wilson(k, n) for k, n in zip(g["sum"], g["count"])]
    return pd.DataFrame({"metric": metric.name, "team": g["team"], "n": g["count"], "rate": g["sum"] / g["count"],
                         "wilson_lo": [c[0] for c in ci], "wilson_hi": [c[1] for c in ci],
                         "league_rate": d["y"].mean()})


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
