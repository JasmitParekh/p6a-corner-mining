"""EC3: cluster static 360 corner setups, profile the focal clubs, compare setups with optimal transport.

    python scripts/run_setups.py

Steps
  1. zone-count features for every 360 corner with >= 80% of the box visible
     (cached in data/processed/setup_features.parquet);
  2. K-Means on raw counts for k = 2..10: silhouette, bootstrap stability (ARI),
     and a diagonal Gaussian mixture as a check; k = the largest k with mean
     bootstrap ARI >= 0.8;
  3. clusters named by explicit rules on their centroids;
  4. setup shares of the focal club-seasons, attacking and defending, against all
     other 360 corners (chi-square), and setup -> outcome tests (GEE by match);
  5. robustness: refit on corners with >= 90% of the box visible;
  6. extension: optimal-transport (Wasserstein) distance between each focal club's
     attacker-position distribution and everyone else's, with a permutation test.

Writes outputs/setups/*.csv and SETUPS.md.
"""

from __future__ import annotations

import numpy as np
import ot
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.stats import chi2_contingency
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.mixture import GaussianMixture

from p6a import coords, download, setups
from p6a.config import OUTPUTS_DIR, PROCESSED_DIR

OUT = OUTPUTS_DIR / "setups"
FEAT_CACHE = PROCESSED_DIR / "setup_features.parquet"
ARI_MIN = 0.8
SEED = 5118
FOCAL = [("Bayer Leverkusen", "2023/2024"), ("Barcelona", "2020/2021"),
         ("Paris Saint-Germain", "2021/2022"), ("Paris Saint-Germain", "2022/2023")]


def name_clusters(centroids: pd.DataFrame) -> dict[int, str]:
    """Readable names from centroid rules (so names never depend on arbitrary label numbers)."""
    names, left = {}, list(centroids.index)
    rules = [
        ("crowded_goalmouth", lambda c: c["att_six_centre"] + c["def_six_centre"]),
        ("starting_deep", lambda c: c["att_top_of_box"] + c["def_top_of_box"]),
        ("penalty_spot_pack", lambda c: c["att_box_centre"] + c["def_box_centre"]),
    ]
    for name, score in rules:
        if len(left) <= 1:
            break
        best = max(left, key=lambda k: score(centroids.loc[k]))
        names[best] = name
        left.remove(best)
    for k in left:
        names[k] = "spread_to_far_side" if "spread_to_far_side" not in names.values() else f"setup_{k}"
    return names


def attacker_points(feat_rows: pd.DataFrame, frames_by_season: dict) -> dict[str, np.ndarray]:
    """Normalised (x, y) of attackers in or near the box, per corner (taker and keepers left out)."""
    pts = {}
    for r in feat_rows.itertuples(index=False):
        f = frames_by_season[(r.competition_id, r.season_id)]
        g = f.get(r.corner_id)
        if g is None:
            continue
        xy = [coords.flip_y(loc, r.flipped)[:2] for loc, mate, actor, keeper in g if mate and not actor and not keeper]
        xy = [p for p in xy if setups.zone_of(*p) is not None]
        if xy:
            pts[r.corner_id] = np.array(xy)
    return pts


GRID = 2.0                                   # yards per histogram cell for optimal transport
_GX = np.arange(90.0, 121.0, GRID)           # covers the box and the area near the flag
_GY = np.arange(0.0, 81.0, GRID)
_CENTRES = np.array([(x + GRID / 2, y + GRID / 2) for x in _GX[:-1] for y in _GY[:-1]])
_COST = ot.dist(_CENTRES, _CENTRES, metric="euclidean")


def density(ids, pts) -> np.ndarray:
    """Attacker-position density on the 2-yard grid; each corner weighs the same."""
    h = np.zeros((len(_GX) - 1, len(_GY) - 1))
    for i in ids:
        p = pts[i]
        hh, _, _ = np.histogram2d(np.clip(p[:, 0], 90, 120.99), p[:, 1], bins=[_GX, _GY])
        h += hh / max(len(p), 1)
    h = h.ravel()
    return h / h.sum()


def ot_distance(a_ids, b_ids, pts) -> float:
    """Wasserstein-1 distance (yards) between two sets of corners' attacker-position densities."""
    a, b = density(a_ids, pts), density(b_ids, pts)
    keep = (a > 0) | (b > 0)
    return float(ot.emd2(a[keep] / a[keep].sum(), b[keep] / b[keep].sum(), _COST[np.ix_(keep, keep)]))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    corners = pd.read_parquet(PROCESSED_DIR / "corners_v2.parquet")
    if FEAT_CACHE.exists():
        feats = pd.read_parquet(FEAT_CACHE)
    else:
        feats = setups.setup_features(corners)
        feats.to_parquet(FEAT_CACHE, index=False)
    X = feats[setups.FEATURES].to_numpy(float)
    print(f"{len(feats)} corners with a usable 360 frame")

    # ---------------------------------------------------------------- choose k
    rows = []
    for k in range(2, 11):
        km = KMeans(n_clusters=k, n_init=20, random_state=SEED).fit(X)
        gm = GaussianMixture(n_components=k, covariance_type="diag", n_init=3, random_state=SEED,
                             reg_covar=1e-2).fit(X)
        st = setups.stability(X, k, n_boot=100, seed=SEED)
        rows.append({"k": k, "silhouette": silhouette_score(X, km.labels_), "gmm_diag_bic": gm.bic(X),
                     "bootstrap_ari_mean": st["ari_mean"], "bootstrap_ari_p05": st["ari_p05"],
                     "kmeans_vs_gmm_ari": adjusted_rand_score(km.labels_, gm.predict(X)),
                     "smallest_cluster": int(np.bincount(km.labels_).min())})
    ksel = pd.DataFrame(rows)
    ksel.to_csv(OUT / "k_selection.csv", index=False)
    k = int(ksel.loc[ksel.bootstrap_ari_mean >= ARI_MIN, "k"].max())
    print(f"chosen k = {k}")

    # ---------------------------------------------------------------- final clusters
    km = KMeans(n_clusters=k, n_init=100, random_state=SEED).fit(X)
    cent = pd.DataFrame(km.cluster_centers_, columns=setups.FEATURES)
    names = name_clusters(cent)
    feats["setup"] = [names[l] for l in km.labels_]
    feats[["corner_id", "setup"]].to_csv(OUT / "corner_setups.csv", index=False)
    prof = setups.describe_clusters(feats, km.labels_)
    prof.insert(1, "setup", prof["cluster"].map(names))
    prof.to_csv(OUT / "setup_profiles.csv", index=False)
    pd.crosstab(feats["setup"], feats["delivery_category"], normalize="index").round(3).to_csv(OUT / "setup_by_delivery.csv")
    pd.crosstab(feats["setup"], feats["end_zone"], normalize="index").round(3).to_csv(OUT / "setup_by_end_zone.csv")

    # setup -> outcomes: GEE with match clusters, joint Wald test of the setup term
    out_rows = []
    for col, fam in [("shot_10s", sm.families.Binomial()), ("fc_won", sm.families.Binomial()),
                     ("xg_10s", sm.families.Tweedie(var_power=1.5, link=sm.families.links.Log()))]:
        d = feats[["match_id", "setup", col]].dropna().assign(y=lambda x: x[col].astype(float))
        fit = smf.gee("y ~ C(setup)", groups="match_id", data=d, family=fam).fit(cov_type="bias_reduced")
        wt = fit.wald_test_terms(skip_single=True, scalar=True).table
        out_rows.append({"outcome": col, "wald_chi2": float(wt.loc["C(setup)", "statistic"]),
                         "df": int(wt.loc["C(setup)", "df_constraint"]), "p": float(wt.loc["C(setup)", "pvalue"]),
                         **{f"mean_{s}": d.loc[d.setup == s, "y"].mean() for s in sorted(d.setup.unique())}})
    outcomes = pd.DataFrame(out_rows)
    outcomes.to_csv(OUT / "setup_outcome_tests.csv", index=False)

    # ---------------------------------------------------------------- focal clubs
    focal_rows, focal_tests = [], []
    for team, season in FOCAL:
        for role, mask in [("attacking", (feats.team == team)), ("defending", (feats.opponent == team))]:
            sel = mask & (feats.season == season)
            if sel.sum() == 0:
                continue
            rest = feats[~(feats.team.eq(team) | feats.opponent.eq(team))]
            tbl = pd.DataFrame({"focal": feats.loc[sel, "setup"].value_counts(),
                                "rest": rest["setup"].value_counts()}).fillna(0)
            chi2, p, dof, _ = chi2_contingency(tbl.T.to_numpy())
            shares = (tbl / tbl.sum()).round(3)
            for s in tbl.index:
                focal_rows.append({"team": team, "season": season, "role": role, "setup": s,
                                   "n_focal": int(sel.sum()), "share_focal": shares.loc[s, "focal"],
                                   "share_rest": shares.loc[s, "rest"]})
            focal_tests.append({"team": team, "season": season, "role": role, "n": int(sel.sum()),
                                "chi2": chi2, "df": dof, "p": p})
    focal = pd.DataFrame(focal_rows)
    focal_t = pd.DataFrame(focal_tests)
    focal.to_csv(OUT / "focal_setup_shares.csv", index=False)
    focal_t.to_csv(OUT / "focal_setup_tests.csv", index=False)

    # ---------------------------------------------------------------- robustness: 90% visibility
    strict = feats["visible_box_share"] >= 0.9
    km9 = KMeans(n_clusters=k, n_init=100, random_state=SEED).fit(X[strict.to_numpy()])
    robust = {"corners_at_0.9": int(strict.sum()),
              "ari_vs_main_on_shared_corners": adjusted_rand_score(km.labels_[strict.to_numpy()], km9.labels_)}
    pd.DataFrame([robust]).to_csv(OUT / "robustness_visibility_0.9.csv", index=False)

    # ---------------------------------------------------------------- extension: optimal transport
    meta = corners.set_index("corner_id")[["flipped"]]
    fr = feats.join(meta, on="corner_id")
    frames_by_season = {}
    for (cid, sid), part in fr.groupby(["competition_id", "season_id"]):
        f = download.load_frames(cid, sid)
        f = f[f["id"].isin(set(part.corner_id))]
        frames_by_season[(cid, sid)] = {i: list(zip(g.location, g.teammate, g.actor, g.keeper))
                                        for i, g in f.groupby("id")}
    pts = attacker_points(fr, frames_by_season)
    rng = np.random.default_rng(SEED)
    ot_rows = []
    pool = [i for i in fr.loc[fr.group != "single_club", "corner_id"] if i in pts]   # reference: tournaments
    for team, season in FOCAL:
        ids = [i for i in fr.loc[(fr.team == team) & (fr.season == season), "corner_id"] if i in pts]
        obs = ot_distance(ids, pool, pts)
        # permutation: random sets of the same size from the reference pool vs the rest of the pool
        null = []
        for _ in range(200):
            pick = set(rng.choice(pool, len(ids), replace=False))
            null.append(ot_distance(list(pick), [i for i in pool if i not in pick], pts))
        # (a 2-yard grid keeps each distance to a fraction of a second)
        null = np.array(null)
        ot_rows.append({"team": team, "season": season, "corners": len(ids), "w1_yards": obs,
                        "null_mean": null.mean(), "null_p95": np.percentile(null, 95),
                        "p_perm": (1 + (null >= obs).sum()) / (1 + len(null))})
    otd = pd.DataFrame(ot_rows)
    # pairwise distances between the focal club-seasons
    pair = pd.DataFrame(index=[f"{t} {s}" for t, s in FOCAL], columns=[f"{t} {s}" for t, s in FOCAL], dtype=float)
    groups = {f"{t} {s}": [i for i in fr.loc[(fr.team == t) & (fr.season == s), "corner_id"] if i in pts]
              for t, s in FOCAL}
    for a in groups:
        for b in groups:
            pair.loc[a, b] = 0.0 if a == b else ot_distance(groups[a], groups[b], pts)
    otd.to_csv(OUT / "ot_focal_vs_reference.csv", index=False)
    pair.round(3).to_csv(OUT / "ot_pairwise_focal.csv")

    # ---------------------------------------------------------------- summary
    def md(df):
        return "\n".join(["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns),
                          *["| " + " | ".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in row) + " |"
                            for row in df.itertuples(index=False)]])
    p_show = prof[["setup", "n", "share", "attackers_in_box", "defenders_in_box", "defenders_six_yard",
                   "shot_rate", "xg_per_corner", "first_contact_won", "share_short"]]
    fs = focal.pivot_table(index=["team", "season", "role"], columns="setup", values="share_focal").reset_index()
    lines = ["# EC3 results: static 360 corner setups", "",
             f"{len(feats):,} corners with a 360 frame showing at least {setups.VISIBILITY_CUTOFF:.0%} of the box; "
             f"16 features (attackers and defenders in 8 zones). K-Means on raw counts; k = {k} "
             f"(largest k with mean bootstrap ARI >= {ARI_MIN}).", "",
             "## Choosing k", "", md(ksel.round(3)), "",
             "## The setups", "", md(p_show.round(3)), "",
             "## Do setups differ in outcome? (GEE by match, joint Wald test)", "", md(outcomes.round(4)), "",
             "## Focal club-seasons: share of each setup", "", md(fs.round(3)), "",
             "Chi-square tests against all corners not involving the club:", "", md(focal_t.round(4)), "",
             "## Robustness", "",
             f"Refitting on the {robust['corners_at_0.9']:,} corners with >= 90% of the box visible: "
             f"adjusted Rand index with the main clustering {robust['ari_vs_main_on_shared_corners']:.2f}.", "",
             "## Extension: optimal transport", "",
             "Wasserstein-1 distance (yards) between a club's attacker positions and those in all tournament "
             "corners; null = random tournament subsets of the same size (200 draws).", "",
             md(otd.round(3)), "", "Pairwise distances between the focal club-seasons (yards):", "",
             md(pair.round(2).reset_index().rename(columns={"index": ""})), ""]
    (OUT / "SETUPS.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"k={k}; robustness ARI {robust['ari_vs_main_on_shared_corners']:.2f}")
    print(outcomes.round(4).to_string(index=False))
    print(focal_t.round(4).to_string(index=False))
    print(otd.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
