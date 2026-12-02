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
