"""Build the corner table for every competition-season on disk.

    python scripts/build_corner_table.py                    # -> data/processed/corners_full.parquet
    python scripts/build_corner_table.py --out corners_v1   # name the version

Needs scripts/download_all.py first. Columns: docs/corner_table_schema.md.
"""

from __future__ import annotations

import argparse
import time

import pandas as pd

from p6a import catalog, download
from p6a.config import PROCESSED_DIR
from p6a.corners import EVENT_COLUMNS, build_corner_table


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default="corners_full", help="file name in data/processed (no extension)")
    args = parser.parse_args()

    t_start = time.time()
    cat = catalog.build_catalog()
    cat = cat[cat["events_files"] > 0]
    tables = []
    for i, r in enumerate(cat.itertuples(index=False), 1):
        frames = download.load_frames(r.competition_id, r.season_id) if r.has_360 else None
        m = download.matches(r.competition_id, r.season_id)
        ev = download.iter_match_events(r.competition_id, r.season_id, columns=EVENT_COLUMNS)
        t = build_corner_table(ev, m, frames)
        if len(t):
            t["competition"], t["season"], t["group"] = r.competition, r.season, r.group
            tables.append(t)
        print(f"[{i:>2}/{len(cat)}] {r.competition} {r.season}: {len(t)} corners", flush=True)

    table = pd.concat(tables, ignore_index=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out = PROCESSED_DIR / f"{args.out}.parquet"
    table.to_parquet(out, index=False)
    print(f"\nWrote {len(table):,} corners x {table.shape[1]} columns to {out} "
          f"({(time.time() - t_start) / 60:.1f} min)")


if __name__ == "__main__":
    main()
