"""EC3: static 360 corner setups (proposal Section 3.3), with the optimal-transport extension.

    python scripts/run_setups.py

1. Two representations of every usable frame (>= 80% of the box visible), both
   built from the same player points (data/processed/setup_points.parquet):
     * zone counts: attackers and defenders in 8 zones (16 features, the baseline);
     * a smoothed 2D density grid: Gaussian (sigma 2 yd) on 2-yard cells, attackers
       and defenders as separate channels (930 cells), reduced by PCA.
2. K-Means and Gaussian mixtures for k = 2..10 on each, with silhouette, BIC and
   bootstrap stability (ARI). Silhouette and BIC are the proposal's criteria; when
   they do not single out a k, the largest k whose clusters are stable (mean
   bootstrap ARI >= 0.8) is used, and the curves are reported.
3. Agreement between representations and methods (ARI): zone vs grid, K-Means vs GMM.
4. Focal club-seasons compared with their OWN OPPONENTS in the same matches
   (same competition-season): chi-square of setup shares, and a Wasserstein
   test whose permutation null pools the focal and opponent corners and keeps the
   focal sample size.
5. Extension: corner-to-corner optimal-transport distances (W1 attackers + W1
   defenders) on a random sample of 1,000 frames, clustered (average linkage) and
   compared with the grid baseline on the same corners.
6. Robustness: refit on frames with >= 90% of the box visible.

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
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.mixture import GaussianMixture

from p6a import setups
from p6a.config import OUTPUTS_DIR, PROCESSED_DIR

OUT = OUTPUTS_DIR / "setups"
FEAT_CACHE = PROCESSED_DIR / "setup_features.parquet"
POINTS_CACHE = PROCESSED_DIR / "setup_points.parquet"
ARI_MIN = 0.8
SEED = 5118
N_PCA = 20
N_OT_SAMPLE = 1000
N_PERM_OT = 1000
FOCAL = [("Bayer Leverkusen", "2023/2024"), ("Barcelona", "2020/2021"),
         ("Paris Saint-Germain", "2021/2022"), ("Paris Saint-Germain", "2022/2023")]


def k_table(X: np.ndarray, gmm_cov: str, label: str) -> pd.DataFrame:
    rows = []
    for k in range(2, 11):
        km = KMeans(n_clusters=k, n_init=20, random_state=SEED).fit(X)
        gm = GaussianMixture(n_components=k, covariance_type=gmm_cov, n_init=3, random_state=SEED,
                             reg_covar=1e-2).fit(X)
        st = setups.stability(X, k, n_boot=100, seed=SEED)
        rows.append({"representation": label, "k": k, "kmeans_silhouette": silhouette_score(X, km.labels_),
                     "gmm_bic": gm.bic(X), "bootstrap_ari_mean": st["ari_mean"], "bootstrap_ari_p05": st["ari_p05"],
                     "kmeans_vs_gmm_ari": adjusted_rand_score(km.labels_, gm.predict(X))})
    return pd.DataFrame(rows)


def choose(t: pd.DataFrame) -> int:
    """Largest k with stable clusters; the silhouette and BIC curves are reported alongside."""
    ok = t[t.bootstrap_ari_mean >= ARI_MIN]
    return int(ok["k"].max()) if len(ok) else int(t.loc[t.kmeans_silhouette.idxmax(), "k"])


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


def grid_density(points: pd.DataFrame, ids) -> np.ndarray:
    """Attacker density on the grid, normalised to sum 1 per corner (for team-level W1)."""
    G = setups.density_grid(points, ids)
    half = G.shape[1] // 2
    A = G[:, :half]
    return A / np.clip(A.sum(1, keepdims=True), 1e-9, None)


_cx = (setups.GRID_X[:-1] + setups.GRID_X[1:]) / 2
_cy = (setups.GRID_Y[:-1] + setups.GRID_Y[1:]) / 2
_CENTRES = np.array([(x, y) for x in _cx for y in _cy])
_COST = ot.dist(_CENTRES, _CENTRES, metric="euclidean")


def w1(a: np.ndarray, b: np.ndarray) -> float:
    keep = (a > 1e-12) | (b > 1e-12)
    return float(ot.emd2(a[keep] / a[keep].sum(), b[keep] / b[keep].sum(), _COST[np.ix_(keep, keep)]))


def md(df: pd.DataFrame) -> str:
    return "\n".join(["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns),
                      *["| " + " | ".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in row) + " |"
                        for row in df.itertuples(index=False)]])


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    corners = pd.read_parquet(PROCESSED_DIR / "corners_v2.parquet")
    feats = pd.read_parquet(FEAT_CACHE) if FEAT_CACHE.exists() else setups.setup_features(corners)
    feats.to_parquet(FEAT_CACHE, index=False)
    points = pd.read_parquet(POINTS_CACHE) if POINTS_CACHE.exists() else setups.setup_points(corners)
    points.to_parquet(POINTS_CACHE, index=False)
    ids = feats["corner_id"].tolist()
    rng = np.random.default_rng(SEED)
    print(f"{len(feats)} corners with a usable 360 frame")

    # ---------------------------------------------------------------- representations and k
    Xz = feats[setups.FEATURES].to_numpy(float)
    G = setups.density_grid(points, ids)
    pca = PCA(n_components=N_PCA, random_state=SEED).fit(G)
    Xg = pca.transform(G)
    tz = k_table(Xz, "diag", "zone counts")
    tg = k_table(Xg, "full", f"density grid (PCA {N_PCA}, {pca.explained_variance_ratio_.sum():.0%} variance)")
    ksel = pd.concat([tz, tg], ignore_index=True)
    ksel.to_csv(OUT / "k_selection.csv", index=False)
    kz, kg = choose(tz), choose(tg)
    print(f"chosen k: zone counts {kz}, density grid {kg}")

    # ---------------------------------------------------------------- final clusterings
    kmz = KMeans(n_clusters=kz, n_init=100, random_state=SEED).fit(Xz)
    names = name_clusters(pd.DataFrame(kmz.cluster_centers_, columns=setups.FEATURES))
    feats["setup"] = [names[l] for l in kmz.labels_]
    kmg = KMeans(n_clusters=kz, n_init=100, random_state=SEED).fit(Xg)          # grid at the same k, to compare
    kmg_own = KMeans(n_clusters=kg, n_init=100, random_state=SEED).fit(Xg)
    gmz = GaussianMixture(n_components=kz, covariance_type="diag", n_init=5, random_state=SEED, reg_covar=1e-2).fit(Xz)
    gmg = GaussianMixture(n_components=kz, covariance_type="full", n_init=5, random_state=SEED, reg_covar=1e-2).fit(Xg)
    agree = pd.DataFrame([
        {"comparison": f"zone K-Means vs grid K-Means (k = {kz})", "ari": adjusted_rand_score(kmz.labels_, kmg.labels_)},
        {"comparison": f"zone K-Means vs grid K-Means (grid's own k = {kg})",
         "ari": adjusted_rand_score(kmz.labels_, kmg_own.labels_)},
        {"comparison": f"zone K-Means vs zone GMM (k = {kz})", "ari": adjusted_rand_score(kmz.labels_, gmz.predict(Xz))},
        {"comparison": f"grid K-Means vs grid GMM (k = {kz})", "ari": adjusted_rand_score(kmg.labels_, gmg.predict(Xg))},
    ])
    # which zone setup does each grid cluster mostly correspond to?
    grid_vs_zone = pd.crosstab(pd.Series(kmg.labels_, name="grid_cluster"), feats["setup"], normalize="index").round(3)
    grid_vs_zone.to_csv(OUT / "grid_vs_zone_crosstab.csv")
    feats.assign(grid_cluster=kmg.labels_)[["corner_id", "setup", "grid_cluster"]].to_csv(
        OUT / "corner_setups.csv", index=False)

    prof = setups.describe_clusters(feats, kmz.labels_)
    prof.insert(1, "setup", prof["cluster"].map(names))
    prof.to_csv(OUT / "setup_profiles.csv", index=False)
    pd.crosstab(feats["setup"], feats["delivery_category"], normalize="index").round(3).to_csv(OUT / "setup_by_delivery.csv")
    pd.crosstab(feats["setup"], feats["end_zone"], normalize="index").round(3).to_csv(OUT / "setup_by_end_zone.csv")

    # setup -> outcomes (GEE by match)
    out_rows = []
    for col, fam in [("shot_10s", sm.families.Binomial()), ("fc_won", sm.families.Binomial()),
                     ("xg_10s", sm.families.Tweedie(var_power=1.5, link=sm.families.links.Log()))]:
        d = feats[["match_id", "setup", col]].dropna().assign(y=lambda x: x[col].astype(float))
        fit = smf.gee("y ~ C(setup)", groups="match_id", data=d, family=fam).fit(cov_type="bias_reduced")
        wt = fit.wald_test_terms(skip_single=True, scalar=True).table
        out_rows.append({"outcome": col, "wald_chi2": float(wt.loc["C(setup)", "statistic"]),
                         "df": int(wt.loc["C(setup)", "df_constraint"]), "p": float(wt.loc["C(setup)", "pvalue"]),
                         **{f"mean_{s}": d.loc[d.setup == s, "y"].mean() for s in sorted(d.setup.unique())}})
    # first contact without short corners (short corners are nearly always "won")
    d = feats[(feats.delivery_category != "short")][["match_id", "setup", "fc_won"]].dropna()
    d = d.assign(y=d.fc_won.astype(float))
    fit = smf.gee("y ~ C(setup)", groups="match_id", data=d, family=sm.families.Binomial()).fit(cov_type="bias_reduced")
    wt = fit.wald_test_terms(skip_single=True, scalar=True).table
    out_rows.append({"outcome": "fc_won (no short corners)", "wald_chi2": float(wt.loc["C(setup)", "statistic"]),
                     "df": int(wt.loc["C(setup)", "df_constraint"]), "p": float(wt.loc["C(setup)", "pvalue"]),
                     **{f"mean_{s}": d.loc[d.setup == s, "y"].mean() for s in sorted(d.setup.unique())}})
    outcomes = pd.DataFrame(out_rows)
    outcomes.to_csv(OUT / "setup_outcome_tests.csv", index=False)

    # ---------------------------------------------------------------- focal clubs vs their own opponents
    focal_rows, ot_rows = [], []
    for team, season in FOCAL:
        s = feats[(feats.season == season) & ((feats.team == team) | (feats.opponent == team))]
        mine, opp = s[s.team == team], s[s.opponent == team]       # same matches, same competition-season
        tbl = pd.crosstab(np.where(s.team == team, "focal", "opponents"), s.setup)
        chi2, p, dof, _ = chi2_contingency(tbl)
        shares = tbl.div(tbl.sum(1), axis=0)
        focal_rows.append({"team": team, "season": season, "focal_corners": len(mine), "opponent_corners": len(opp),
                           "chi2": chi2, "df": dof, "p": p,
                           **{f"focal_{c}": shares.loc["focal", c] for c in shares.columns},
                           **{f"opponents_{c}": shares.loc["opponents", c] for c in shares.columns}})
        # Wasserstein: focal attackers vs opponents' attackers; null pools both, keeps the focal size
        pool_ids = mine.corner_id.tolist() + opp.corner_id.tolist()
        dens = grid_density(points, pool_ids)
        nf = len(mine)
        obs = w1(dens[:nf].mean(0), dens[nf:].mean(0))
        null = np.empty(N_PERM_OT)
        for b in range(N_PERM_OT):
            perm = rng.permutation(len(pool_ids))
            null[b] = w1(dens[perm[:nf]].mean(0), dens[perm[nf:]].mean(0))
        ot_rows.append({"team": team, "season": season, "focal_corners": nf, "opponent_corners": len(opp),
                        "w1_yards": obs, "null_mean": null.mean(), "null_p95": np.percentile(null, 95),
                        "p_perm": (1 + (null >= obs).sum()) / (1 + N_PERM_OT)})
    focal = pd.DataFrame(focal_rows)
    otd = pd.DataFrame(ot_rows)
    focal.to_csv(OUT / "focal_vs_opponents.csv", index=False)
    otd.to_csv(OUT / "ot_focal_vs_opponents.csv", index=False)
    pair = pd.DataFrame(index=[f"{t} {s}" for t, s in FOCAL], columns=[f"{t} {s}" for t, s in FOCAL], dtype=float)
    dens_team = {f"{t} {s}": grid_density(points, feats[(feats.team == t) & (feats.season == s)].corner_id.tolist()).mean(0)
                 for t, s in FOCAL}
    for a in dens_team:
        for b in dens_team:
            pair.loc[a, b] = 0.0 if a == b else w1(dens_team[a], dens_team[b])
    pair.round(3).to_csv(OUT / "ot_pairwise_focal.csv")

    # ---------------------------------------------------------------- extension: corner-to-corner OT
    sample = np.sort(rng.choice(len(ids), N_OT_SAMPLE, replace=False))
    sids = [ids[i] for i in sample]
    cache = PROCESSED_DIR / "frame_ot_distances_sample.npy"
    D = np.load(cache) if cache.exists() else setups.frame_ot_distances(points, sids)
    np.save(cache, D)
    ot_k = []
    for k in range(2, 11):
        # k-medoids: average linkage isolated single outlier frames (smallest cluster = 1 corner)
        lab = setups.k_medoids(D, k, seed=SEED)
        ot_k.append({"k": k, "silhouette_precomputed": silhouette_score(D, lab, metric="precomputed"),
                     "smallest_cluster": int(np.bincount(lab).min()),
                     "ari_vs_zone": adjusted_rand_score(kmz.labels_[sample], lab),
                     "ari_vs_grid": adjusted_rand_score(kmg.labels_[sample], lab)})
    ot_k = pd.DataFrame(ot_k)
    ot_k.to_csv(OUT / "ot_frame_clustering.csv", index=False)
    # how close are corners of the same zone setup in OT distance? (within vs between)
    lab = kmz.labels_[sample]
    same = lab[:, None] == lab[None, :]
    iu = np.triu_indices(len(sample), 1)
    within, between = D[iu][same[iu]].mean(), D[iu][~same[iu]].mean()

    # ---------------------------------------------------------------- robustness: 90% visibility
    strict = (feats["visible_box_share"] >= 0.9).to_numpy()
    km9 = KMeans(n_clusters=kz, n_init=100, random_state=SEED).fit(Xz[strict])
    robust = {"corners_at_0.9": int(strict.sum()), "ari_vs_main": adjusted_rand_score(kmz.labels_[strict], km9.labels_)}
    pd.DataFrame([robust]).to_csv(OUT / "robustness_visibility_0.9.csv", index=False)

    # ---------------------------------------------------------------- summary
    p_show = prof[["setup", "n", "share", "attackers_in_box", "defenders_in_box", "defenders_six_yard",
                   "shot_rate", "xg_per_corner", "first_contact_won", "share_short"]]
    fshow = focal[["team", "season", "focal_corners", "opponent_corners", "chi2", "df", "p"] +
                  [c for c in focal.columns if c.startswith(("focal_", "opponents_")) and c not in
                   ("focal_corners",)]]
    lines = [
        "# EC3 results: static 360 corner setups", "",
        f"{len(feats):,} corners whose 360 frame shows at least {setups.VISIBILITY_CUTOFF:.0%} of the box. "
        "Two representations from the same player points: zone counts (16 features) and a smoothed density grid "
        f"(2-yd cells, sigma {setups.GRID_SIGMA:g} yd, 930 cells, PCA to {N_PCA} components).", "",
        "## Choosing k", "",
        "Silhouette is highest at k = 2 and falls with k; BIC improves with every added component; neither picks an "
        f"interior k. We therefore use the largest k whose clusters are stable (mean bootstrap ARI >= {ARI_MIN}): "
        f"**k = {kz} for zone counts**, k = {kg} for the density grid.", "",
        md(ksel.round(3)), "",
        "## Agreement between representations and methods (adjusted Rand index)", "", md(agree.round(3)), "",
        "Share of each density-grid cluster's corners in each zone setup:", "",
        md(grid_vs_zone.reset_index()), "",
        "## The zone-count setups", "", md(p_show.round(3)), "",
        "## Do setups differ in outcome? (GEE by match, joint Wald test)", "", md(outcomes.round(4)), "",
        "## Focal clubs vs their own opponents in the same matches", "",
        "Chi-square of setup shares (focal club's corners vs its opponents' corners, same competition-season):", "",
        md(fshow.round(3)), "",
        "Wasserstein-1 distance (yards) between the attacker densities of the focal club's corners and its "
        f"opponents' corners; permutation null pools both groups and keeps the focal size ({N_PERM_OT} draws):", "",
        md(otd.round(3)), "",
        "Pairwise distances between the focal club-seasons' attacker densities (yards, descriptive):", "",
        md(pair.round(2).reset_index().rename(columns={"index": ""})), "",
        "## Extension: corner-to-corner optimal transport", "",
        f"W1(attackers) + W1(defenders) between freeze frames for a random sample of {N_OT_SAMPLE} corners; k-medoids "
        "on the distance matrix (average linkage only split off single outlier frames), compared with the zone and "
        "grid clusterings on the same corners.", "",
        md(ot_k.round(3)), "",
        f"Mean OT distance between corners of the same zone setup {within:.2f} yd vs different setups {between:.2f} yd.", "",
        "## Robustness", "",
        f"Refit on the {robust['corners_at_0.9']:,} corners with >= 90% of the box visible: ARI with the main "
        f"clustering {robust['ari_vs_main']:.2f}.", "",
    ]
    (OUT / "SETUPS.md").write_text("\n".join(lines), encoding="utf-8")
    print(agree.round(3).to_string(index=False))
    print(outcomes.round(4).to_string(index=False))
    print(focal[["team", "season", "focal_corners", "opponent_corners", "chi2", "p"]].round(4).to_string(index=False))
    print(otd.round(3).to_string(index=False))
    print(ot_k.round(3).to_string(index=False))
    print(f"OT within {within:.2f} vs between {between:.2f}; robustness ARI {robust['ari_vs_main']:.2f}")


if __name__ == "__main__":
    main()
