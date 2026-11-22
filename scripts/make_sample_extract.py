"""Download the sample competitions and build the sample corner table.

    python scripts/make_sample_extract.py

Writes data/processed/corners_sample.parquet (and a .csv copy for a quick look).
Om and Jayashree use this file until corner table v1 is handed over on Nov 25.
"""

from __future__ import annotations

import argparse
import logging
import time

import pandas as pd

from p6a import download
from p6a.config import PROCESSED_DIR, SAMPLE_COMPETITIONS
from p6a.corners import EVENT_COLUMNS, build_corner_table


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=8, help="parallel downloads")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    comps = download.competitions()
    tables = []
    for cid, sid, label in SAMPLE_COMPETITIONS:
        t0 = time.time()
        row = comps[(comps.competition_id == cid) & (comps.season_id == sid)].iloc[0]
        has_360 = pd.notna(row.get("match_available_360"))
        download.download_competition_season(cid, sid, with_frames=has_360, workers=args.workers)
        ev = download.iter_match_events(cid, sid, columns=EVENT_COLUMNS)
        fr = download.load_frames(cid, sid) if has_360 else None
        m = download.matches(cid, sid)
        t = build_corner_table(ev, m, fr)
        t["competition"], t["season"] = row["competition_name"], row["season_name"]
        tables.append(t)
        print(f"{label}: {m.shape[0]} matches, {len(t)} corners, "
              f"{int(t['has_360'].sum())} with 360 ({time.time() - t0:.0f}s)")

    table = pd.concat(tables, ignore_index=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out = PROCESSED_DIR / "corners_sample.parquet"
    table.to_parquet(out, index=False)
    table.to_csv(out.with_suffix(".csv"), index=False)
    print(f"\nWrote {len(table)} corners x {table.shape[1]} columns to {out}")


if __name__ == "__main__":
    main()
