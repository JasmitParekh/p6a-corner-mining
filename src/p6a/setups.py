"""EC3: static 360 corner setups - zone-count features, clustering, team profiles.

A "setup" is where the outfield players stand at the moment of the kick,
summarised as the number of attackers and of defenders in each of 8 zones of
the penalty area (corner taker and goalkeepers left out). Positions are side-
flipped with the shared coords.flip_y, so every corner is taken from the y = 0
flag and the near post is at y = 36.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

from . import coords, download
from .config import BOX_X_MIN, BOX_Y_MAX, BOX_Y_MIN, FAR_POST_Y, NEAR_POST_Y, PENALTY_SPOT_X, SIX_YARD_X

VISIBILITY_CUTOFF = 0.8      # share of the box on camera (justified in the audit: below it players go missing)

# Zones of the penalty area in the normalised frame (corner from the y = 0 flag, near post y = 36):
#   x >= 114 (six-yard depth): six_near (y < 36), six_centre (36-44), six_far (y > 44)
#   108 <= x < 114:            box_near, box_centre, box_far
#   102 <= x < 108:            top_of_box
# plus outside_box: within 30 yd of the corner flag but outside the area (short-corner options).
ZONE_NAMES = ["six_near", "six_centre", "six_far", "box_near", "box_centre", "box_far", "top_of_box", "outside_box"]
FEATURES = [f"att_{z}" for z in ZONE_NAMES] + [f"def_{z}" for z in ZONE_NAMES]
NEAR_FLAG_RADIUS = 30.0      # "outside_box" counts players within 30 yd of the corner flag, outside the box


def zone_of(x: float, y: float) -> str | None:
    """Zone of a normalised position, or None if outside the box and away from the corner area.

    As in the end-zone rule, the central band includes y = 36 and y = 44.
    """
    if BOX_X_MIN <= x <= 120.5 and BOX_Y_MIN <= y <= BOX_Y_MAX:
        band = "near" if y < NEAR_POST_Y else "far" if y > FAR_POST_Y else "centre"
        if x >= SIX_YARD_X:
            return f"six_{band}"
        if x >= PENALTY_SPOT_X:
            return f"box_{band}"
        return "top_of_box"
    if np.hypot(120 - x, y) <= NEAR_FLAG_RADIUS:
        return "outside_box"
    return None


def setup_features(corners: pd.DataFrame) -> pd.DataFrame:
    """One row per usable 360 corner: 16 zone counts plus the frame's metadata.

    Usable = has a 360 frame and at least VISIBILITY_CUTOFF of the box on camera.
    """
    use = corners[corners["has_360"] & (corners["visible_box_share"] >= VISIBILITY_CUTOFF)]
    rows = []
    for (cid, sid), part in use.groupby(["competition_id", "season_id"]):
        frames = download.load_frames(cid, sid)
        frames = frames[frames["id"].isin(set(part["corner_id"]))]
        flip = part.set_index("corner_id")["flipped"]
        for corner_id, f in frames.groupby("id"):
            counts = dict.fromkeys(FEATURES, 0)
            for loc, mate, actor, keeper in zip(f["location"], f["teammate"], f["actor"], f["keeper"]):
                if actor or keeper or loc is None:
                    continue
                x, y = coords.flip_y(loc, bool(flip[corner_id]))[:2]
                z = zone_of(x, y)
                if z is not None:
                    counts[f"{'att' if mate else 'def'}_{z}"] += 1
            rows.append({"corner_id": corner_id, **counts})
    feats = pd.DataFrame(rows)
    keep = ["corner_id", "competition_id", "season_id", "competition", "season", "group", "team", "opponent",
            "match_id", "delivery_category", "end_zone", "fc_won", "shot_10s", "xg_10s", "goal_10s",
            "visible_box_share"]
    return use[keep].merge(feats, on="corner_id", how="inner").reset_index(drop=True)


# ---------------------------------------------------------------- choosing k
def choose_k(X: np.ndarray, ks=range(2, 11), seed: int = 0) -> pd.DataFrame:
    rows = []
    for k in ks:
        km = KMeans(n_clusters=k, n_init=20, random_state=seed).fit(X)
        gm = GaussianMixture(n_components=k, covariance_type="full", n_init=3, random_state=seed).fit(X)
        sample = np.random.default_rng(seed).choice(len(X), min(len(X), 3000), replace=False)
        rows.append({"k": k, "kmeans_inertia": km.inertia_,
                     "kmeans_silhouette": silhouette_score(X[sample], km.labels_[sample]),
                     "gmm_bic": gm.bic(X)})
    return pd.DataFrame(rows)


def stability(X: np.ndarray, k: int, n_boot: int = 100, seed: int = 0) -> dict:
    """Bootstrap stability: refit K-Means on resampled corners, compare labels on all corners (ARI)."""
    rng = np.random.default_rng(seed)
    ref = KMeans(n_clusters=k, n_init=20, random_state=seed).fit(X)
    aris = []
    for b in range(n_boot):
        idx = rng.integers(0, len(X), len(X))
        km = KMeans(n_clusters=k, n_init=10, random_state=seed + b + 1).fit(X[idx])
        aris.append(adjusted_rand_score(ref.labels_, km.predict(X)))
    aris = np.array(aris)
    return {"k": k, "ari_mean": aris.mean(), "ari_p05": np.percentile(aris, 5), "ari_min": aris.min()}


def fit_final(feats: pd.DataFrame, k: int, seed: int = 0):
    scaler = StandardScaler().fit(feats[FEATURES])
    X = scaler.transform(feats[FEATURES])
    km = KMeans(n_clusters=k, n_init=50, random_state=seed).fit(X)
    gm = GaussianMixture(n_components=k, covariance_type="full", n_init=5, random_state=seed).fit(X)
    return scaler, km, gm, X


def describe_clusters(feats: pd.DataFrame, labels: np.ndarray) -> pd.DataFrame:
    """Mean zone counts per cluster, its size, and its outcomes."""
    d = feats.assign(cluster=labels)
    prof = d.groupby("cluster")[FEATURES].mean()
    prof["n"] = d.groupby("cluster").size()
    prof["share"] = prof["n"] / len(d)
    prof["attackers_in_box"] = prof[[f"att_{z}" for z in ZONE_NAMES[:-1]]].sum(axis=1)
    prof["defenders_in_box"] = prof[[f"def_{z}" for z in ZONE_NAMES[:-1]]].sum(axis=1)
    prof["defenders_six_yard"] = prof[["def_six_near", "def_six_centre", "def_six_far"]].sum(axis=1)
    prof["attackers_outside"] = prof["att_outside_box"]
    prof["shot_rate"] = d.groupby("cluster")["shot_10s"].mean()
    prof["xg_per_corner"] = d.groupby("cluster")["xg_10s"].mean()
    prof["first_contact_won"] = d.groupby("cluster")["fc_won"].apply(lambda s: s.dropna().astype(float).mean())
    prof["share_short"] = d.groupby("cluster")["delivery_category"].apply(lambda s: (s == "short").mean())
    return prof.reset_index()


# ---------------------------------------------------------------- player points (shared by every representation)
def setup_points(corners: pd.DataFrame) -> pd.DataFrame:
    """Normalised (x, y) of every outfield player in the usable 360 frames (taker and keepers left out).

    One row per player: corner_id, x, y, attacker (bool). Zone counts, the smoothed
    density grid and the optimal-transport distances are all computed from this table.
    """
    use = corners[corners["has_360"] & (corners["visible_box_share"] >= VISIBILITY_CUTOFF)]
    rows = []
    for (cid, sid), part in use.groupby(["competition_id", "season_id"]):
        frames = download.load_frames(cid, sid)
        frames = frames[frames["id"].isin(set(part["corner_id"]))]
        flip = part.set_index("corner_id")["flipped"]
        for loc, mate, actor, keeper, corner_id in zip(frames["location"], frames["teammate"], frames["actor"],
                                                        frames["keeper"], frames["id"]):
            if actor or keeper or loc is None:
                continue
            x, y = coords.flip_y(loc, bool(flip[corner_id]))[:2]
            rows.append((corner_id, x, y, bool(mate)))
    return pd.DataFrame(rows, columns=["corner_id", "x", "y", "attacker"])


# ---------------------------------------------------------------- smoothed 2D density grid (proposal Section 3.3)
GRID_CELL = 2.0                                   # yards
GRID_X = np.arange(90.0, 120.0 + GRID_CELL, GRID_CELL)   # 90..120: the box and the area in front of it
GRID_Y = np.arange(0.0, 62.0 + GRID_CELL, GRID_CELL)     # near touchline (short options) to the far box edge
GRID_SIGMA = 2.0                                  # Gaussian smoothing, yards


def density_grid(points: pd.DataFrame, corner_ids) -> np.ndarray:
    """Smoothed attacker and defender densities on a 2-yard grid, one row per corner.

    Each player adds a Gaussian (sigma = 2 yd) integrated over the grid cells, so a
    row sums to about the number of players on the grid. Columns: attacker cells,
    then defender cells.
    """
    from scipy.stats import norm
    cx, cy = GRID_X, GRID_Y
    nx, ny = len(cx) - 1, len(cy) - 1
    idx = {c: i for i, c in enumerate(corner_ids)}
    out = np.zeros((len(corner_ids), 2, nx, ny))
    p = points[points["corner_id"].isin(idx)]
    px = norm.cdf((cx[None, :] - p["x"].to_numpy()[:, None]) / GRID_SIGMA)
    py = norm.cdf((cy[None, :] - p["y"].to_numpy()[:, None]) / GRID_SIGMA)
    wx, wy = np.diff(px, axis=1), np.diff(py, axis=1)              # mass of each player in each cell
    rows = p["corner_id"].map(idx).to_numpy()
    ch = (~p["attacker"].to_numpy()).astype(int)
    for k in range(len(p)):
        out[rows[k], ch[k]] += np.outer(wx[k], wy[k])
    return out.reshape(len(corner_ids), -1)


def zone_counts_from_points(points: pd.DataFrame, corner_ids) -> np.ndarray:
    """The 16 zone-count features from the shared point table (same as setup_features)."""
    idx = {c: i for i, c in enumerate(corner_ids)}
    X = np.zeros((len(corner_ids), len(FEATURES)))
    col = {f: j for j, f in enumerate(FEATURES)}
    for cid, x, y, att in points.itertuples(index=False):
        if cid not in idx:
            continue
        z = zone_of(x, y)
        if z is not None:
            X[idx[cid], col[f"{'att' if att else 'def'}_{z}"]] += 1
    return X


# ---------------------------------------------------------------- corner-to-corner optimal transport
def frame_ot_distances(points: pd.DataFrame, corner_ids, max_dist: float = 40.0) -> np.ndarray:
    """Pairwise distance between freeze frames: W1(attackers) + W1(defenders), in yards.

    Each side's players are an unordered point set with equal weights (sizes may
    differ). Players are clipped to 40 yd from the goal so a far-away straggler
    cannot dominate. Uses POT's exact solver; about 2.5 million pairs for 2,273 corners.
    """
    import ot
    pts = {}
    p = points.copy()
    p["x"] = p["x"].clip(lower=120 - max_dist)
    for (cid, att), g in p.groupby(["corner_id", "attacker"]):
        pts[(cid, att)] = g[["x", "y"]].to_numpy()
    n = len(corner_ids)
    D = np.zeros((n, n))
    empty = np.array([[110.0, 40.0]])                               # a frame with no player of one side
    sets = [(pts.get((c, True), empty), pts.get((c, False), empty)) for c in corner_ids]
    for i in range(n):
        ai, di = sets[i]
        wa_i, wd_i = np.full(len(ai), 1 / len(ai)), np.full(len(di), 1 / len(di))
        for j in range(i + 1, n):
            aj, dj = sets[j]
            d = ot.emd2(wa_i, np.full(len(aj), 1 / len(aj)), ot.dist(ai, aj, metric="euclidean"))
            d += ot.emd2(wd_i, np.full(len(dj), 1 / len(dj)), ot.dist(di, dj, metric="euclidean"))
            D[i, j] = D[j, i] = d
    return D


def k_medoids(D: np.ndarray, k: int, n_init: int = 20, max_iter: int = 100, seed: int = 0) -> np.ndarray:
    """k-medoids (alternating) on a precomputed distance matrix; best of n_init k-means++ starts."""
    rng = np.random.default_rng(seed)
    n = len(D)
    best, best_cost = None, np.inf
    for _ in range(n_init):
        med = [rng.integers(n)]
        for _ in range(k - 1):                                    # k-means++ style seeding
            d2 = D[:, med].min(1) ** 2
            med.append(rng.choice(n, p=d2 / d2.sum()))
        med = np.array(med)
        for _ in range(max_iter):
            lab = D[:, med].argmin(1)
            new = med.copy()
            for c in range(k):
                members = np.flatnonzero(lab == c)
                if len(members):
                    new[c] = members[D[np.ix_(members, members)].sum(1).argmin()]
            if np.array_equal(new, med):
                break
            med = new
        lab = D[:, med].argmin(1)
        cost = D[np.arange(n), med[lab]].sum()
        if cost < best_cost:
            best, best_cost = lab, cost
    return best
