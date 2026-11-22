"""Rebuild the raw StatsBomb data from scratch (Step 2).

    python scripts/download_all.py                 # the whole open corpus
    python scripts/download_all.py --scope used    # only what the analysis uses:
                                                   # full league seasons + 360 competitions
    python scripts/download_all.py --only 55:282 2:27   # specific competition:season pairs

Safe to stop and start again: matches already on disk are skipped.
At the end it writes data/raw/manifest.csv: every competition-season, its group
(full_league / single_club / tournament), and how many files are on disk.
"""

from __future__ import annotations

import argparse
import logging
import time

import pandas as pd

from p6a import catalog, download
from p6a.config import RAW_DIR


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scope", choices=["all", "used"], default="all")
    parser.add_argument("--only", nargs="*", metavar="CID:SID", help="competition_id:season_id pairs")
    parser.add_argument("--workers", type=int, default=8, help="parallel downloads (default 8)")
    parser.add_argument("--no-frames", action="store_true", help="skip 360 frames")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(message)s")

    t_start = time.time()
    download.competitions(refresh=True)                 # pick up any new StatsBomb releases
    cat = catalog.build_catalog()
    todo = catalog.select(cat, args.scope)
    if args.only:
        pairs = {tuple(int(v) for v in p.split(":")) for p in args.only}
        todo = cat[[(c, s) in pairs for c, s in zip(cat.competition_id, cat.season_id)]]

    total = int(todo["n_matches"].sum())
    print(f"{len(todo)} competition-seasons, {total} matches (scope: {args.scope})\n")
    done, failed = 0, []
    for i, r in enumerate(todo.itertuples(index=False), 1):
        t0 = time.time()
        res = download.download_competition_season(
            r.competition_id, r.season_id,
            with_frames=r.has_360 and not args.no_frames,
            workers=args.workers,
        )
        done += r.n_matches
        failed += [(r.competition, r.season, *f) for f in res["failed"]]
        print(f"[{i:>2}/{len(todo)}] {r.competition} {r.season:<10} {r.group:<12} "
              f"{r.n_matches:>4} matches, {res['new_files']:>4} new files, {time.time() - t0:5.0f}s "
              f"({done}/{total} matches)", flush=True)

    manifest = catalog.build_catalog()
    out = RAW_DIR / "manifest.csv"
    manifest.to_csv(out, index=False)
    keys = set(zip(todo.competition_id, todo.season_id))
    chosen = pd.Series([(c, s) in keys for c, s in zip(manifest.competition_id, manifest.season_id)], index=manifest.index)
    incomplete = manifest[chosen & (manifest.events_files < manifest.n_matches)]
    print(f"\nWrote {out}  ({(time.time() - t_start) / 60:.1f} min)")
    if failed:
        print(f"{len(failed)} downloads failed after retries (run the same command again to retry them):")
        for comp, season, kind, mid, err in failed:
            print(f"  {comp} {season}: {kind} for match {mid}: {err}")
    if len(incomplete):
        print("Incomplete (run again to finish):")
        print(incomplete[["competition", "season", "n_matches", "events_files"]].to_string(index=False))
    else:
        print("All selected competition-seasons are complete.")


if __name__ == "__main__":
    main()
