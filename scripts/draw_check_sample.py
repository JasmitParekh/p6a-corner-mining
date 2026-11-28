"""Draw the 100-corner manual check sample (EC1).

    python scripts/draw_check_sample.py

The sample is stratified, not simple random, so that rare cases get checked:
  * 8 corners that end in a goal within 10 s (a random 100 would hold about 3),
  * then a fixed quota per delivery category (so straight, driven_ground and
    unknown are all checked),
  * at most 4 corners from any one competition-season, so it is spread across the corpus.

Because of this design, error rates are reported per field and per category,
not as a corpus-wide estimate. Fixed seed: the same sample every run.

Writes outputs/manual_check/check_sample.csv.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from p6a.config import OUTPUTS_DIR, PROCESSED_DIR

SEED = 5118
N_GOALS = 8
QUOTAS = {"in_swinging": 26, "out_swinging": 20, "short": 16, "straight": 12, "driven_ground": 10, "unknown": 8}
MAX_PER_SEASON = 4
OUT_DIR = OUTPUTS_DIR / "manual_check"


def draw(corners: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    order = corners.sample(frac=1, random_state=seed).reset_index(drop=True)   # one random order
    taken: list[int] = []
    per_season: dict[tuple, int] = {}

    def take(pool: pd.DataFrame, n: int, stratum: str):
        got = 0
        for idx, r in pool.iterrows():
            key = (r.competition_id, r.season_id)
            if idx in taken or per_season.get(key, 0) >= MAX_PER_SEASON:
                continue
            taken.append(idx)
            per_season[key] = per_season.get(key, 0) + 1
            order.loc[idx, "stratum"] = stratum
            got += 1
            if got == n:
                return
        raise RuntimeError(f"could not fill stratum {stratum}")

    take(order[order["goal_10s"]], N_GOALS, "goal_10s")
    for cat, n in QUOTAS.items():
        take(order[order["delivery_category"] == cat], n, f"category:{cat}")

    sample = order.loc[taken].copy()
    sample.insert(0, "check_no", np.arange(1, len(sample) + 1))
    del rng
    return sample


def main() -> None:
    corners = pd.read_parquet(PROCESSED_DIR / "corners_v1.parquet")
    corners["stratum"] = None
    sample = draw(corners)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sample.to_csv(OUT_DIR / "check_sample.csv", index=False)
    print(f"{len(sample)} corners from {sample.groupby(['competition_id', 'season_id']).ngroups} competition-seasons")
    print(sample["delivery_category"].value_counts().to_string())
    print(sample["group"].value_counts().to_string())


if __name__ == "__main__":
    main()
