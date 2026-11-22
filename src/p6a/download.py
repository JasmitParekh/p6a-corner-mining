"""Download StatsBomb open data once and keep it as Parquet.

Layout written under data/raw/:

    competitions.parquet
    matches/competition_id=<c>/season_id=<s>.parquet
    events/competition_id=<c>/season_id=<s>/<match_id>.parquet
    frames/competition_id=<c>/season_id=<s>/<match_id>.parquet   (360 matches only)

One file per match keeps memory low (a full league season is ~1.3M events)
and makes the download resumable: a match whose file exists is skipped, so a
run that stops halfway can simply be started again.

Marker files next to the frames: ``<match_id>.no360`` means StatsBomb has no
360 file for that match; ``<match_id>.corrupt`` means the file exists but is
not valid JSON (it is listed in the manifest and skipped on later runs).

Nested fields: location-like columns are stored as list<double>; other nested
columns (tactics, related_events, shot_freeze_frame, ...) are stored as JSON
strings.
"""

from __future__ import annotations

import json
import logging
import time
import warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Iterator

import pandas as pd
import pyarrow.parquet as pq
from statsbombpy import sb

from .config import RAW_DIR

warnings.filterwarnings("ignore", message=".*credentials.*")  # statsbombpy open-data notice
log = logging.getLogger(__name__)

LOCATION_COLUMNS = [
    "location",
    "pass_end_location",
    "carry_end_location",
    "shot_end_location",
    "goalkeeper_end_location",
]
FRAME_LIST_COLUMNS = ["location", "visible_area"]


# ---------------------------------------------------------------- helpers
def _retry(fn, *args, tries: int = 6, **kwargs):
    for attempt in range(1, tries + 1):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # network hiccups on raw.githubusercontent.com
            if attempt == tries or "404" in str(exc):
                raise
            wait = min(2 ** attempt, 30)
            log.warning("%s failed (%s); retrying in %ss", getattr(fn, "__name__", fn), exc, wait)
            time.sleep(wait)


def _is_null(v) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v))


def _to_float_list(v):
    if isinstance(v, (list, tuple)):
        return [float(x) for x in v]
    return None


def _to_json(v):
    if _is_null(v):
        return None
    return v if isinstance(v, str) else json.dumps(v)


def _parquet_safe(df: pd.DataFrame, list_cols=()) -> pd.DataFrame:
    """Make object columns writable by pyarrow."""
    df = df.copy()
    for col in df.columns:
        if df[col].dtype != object:
            continue
        if col in list_cols:
            df[col] = df[col].map(_to_float_list)
            continue
        sample = df[col].dropna()
        if sample.map(lambda v: isinstance(v, (list, dict, tuple))).any():
            df[col] = df[col].map(_to_json)
        elif sample.map(lambda v: not isinstance(v, str)).any():
            # mixed str / bool / number columns: store as string
            df[col] = df[col].map(lambda v: None if _is_null(v) else str(v))
    return df


def season_dir(kind: str, competition_id: int, season_id: int, root: Path = RAW_DIR) -> Path:
    return root / kind / f"competition_id={competition_id}" / f"season_id={season_id}"


# ---------------------------------------------------------------- downloads
def competitions(root: Path = RAW_DIR, refresh: bool = False) -> pd.DataFrame:
    path = root / "competitions.parquet"
    if path.exists() and not refresh:
        return pd.read_parquet(path)
    df = _retry(sb.competitions)
    path.parent.mkdir(parents=True, exist_ok=True)
    _parquet_safe(df).to_parquet(path, index=False)
    return df


def matches(competition_id: int, season_id: int, root: Path = RAW_DIR) -> pd.DataFrame:
    path = root / "matches" / f"competition_id={competition_id}" / f"season_id={season_id}.parquet"
    if path.exists():
        return pd.read_parquet(path)
    df = _retry(sb.matches, competition_id=competition_id, season_id=season_id)
    df["competition_id"] = competition_id
    df["season_id"] = season_id
    path.parent.mkdir(parents=True, exist_ok=True)
    _parquet_safe(df).to_parquet(path, index=False)
    return df


def _save_match_events(match_id: int, out_dir: Path) -> bool:
    path = out_dir / f"{match_id}.parquet"
    if path.exists():
        return False
    ev = _retry(sb.events, match_id)
    tmp = path.with_suffix(".tmp")
    _parquet_safe(ev, LOCATION_COLUMNS).to_parquet(tmp, index=False)
    tmp.replace(path)                       # never leave a half-written file behind
    return True


def _save_match_frames(match_id: int, out_dir: Path) -> bool:
    path = out_dir / f"{match_id}.parquet"
    missing_marker = out_dir / f"{match_id}.no360"
    corrupt_marker = out_dir / f"{match_id}.corrupt"
    if path.exists() or missing_marker.exists() or corrupt_marker.exists():
        return False
    try:
        fr = _retry(sb.frames, match_id)
    except Exception as exc:
        if "404" in str(exc):                # some matches in a 360 competition have no file
            missing_marker.touch()
            return False
        if isinstance(exc, ValueError):      # JSON still unreadable after every retry: broken at the source
            # (seen for Women's Euro 2022 match 3845506: a block of NUL bytes inside the file).
            # Delete the .corrupt file to try again later.
            corrupt_marker.write_text(f"{exc}\n")
        raise
    tmp = path.with_suffix(".tmp")
    _parquet_safe(fr, FRAME_LIST_COLUMNS).to_parquet(tmp, index=False)
    tmp.replace(path)
    return True


FRAMES_MAX_WORKERS = 4   # 360 files are 5-10 MB each; many in parallel get cut off in transit


def download_competition_season(
    competition_id: int,
    season_id: int,
    with_frames: bool,
    root: Path = RAW_DIR,
    workers: int = 8,
) -> dict:
    """Download matches, events and (optionally) 360 frames for one competition-season.

    A match that still fails after the retries is logged in ``failed`` and
    skipped, so one bad file never stops the whole run; running again retries it.
    """
    match_ids = matches(competition_id, season_id, root)["match_id"].tolist()
    jobs = [(_save_match_events, season_dir("events", competition_id, season_id, root), workers)]
    if with_frames:
        jobs.append((_save_match_frames, season_dir("frames", competition_id, season_id, root),
                     min(workers, FRAMES_MAX_WORKERS)))

    new, failed = 0, []
    for fn, out_dir, n_workers in jobs:
        out_dir.mkdir(parents=True, exist_ok=True)
        kind = out_dir.parts[-3]
        with ThreadPoolExecutor(max_workers=n_workers) as pool:
            futures = {pool.submit(fn, mid, out_dir): mid for mid in match_ids}
            for f in as_completed(futures):
                try:
                    new += bool(f.result())
                except Exception as exc:
                    failed.append((kind, futures[f], str(exc)[:120]))
                    log.error("%s for match %s failed: %s", kind, futures[f], exc)
    return {"competition_id": competition_id, "season_id": season_id,
            "matches": len(match_ids), "new_files": new, "failed": failed}


# ---------------------------------------------------------------- loading
def _existing_columns(path: Path, columns):
    if columns is None:
        return None
    names = set(pq.read_schema(path).names)
    return [c for c in columns if c in names]


def _decode_lists(df: pd.DataFrame, cols) -> pd.DataFrame:
    for col in cols:
        if col in df:
            df[col] = df[col].map(lambda v: list(v) if v is not None else None)
    return df


def iter_match_events(competition_id: int, season_id: int, columns=None, root: Path = RAW_DIR
                      ) -> Iterator[tuple[int, pd.DataFrame]]:
    """Yield (match_id, events) one match at a time. ``columns`` limits what is read."""
    for path in sorted(season_dir("events", competition_id, season_id, root).glob("*.parquet")):
        df = pd.read_parquet(path, columns=_existing_columns(path, columns))
        yield int(path.stem), _decode_lists(df, LOCATION_COLUMNS)


def load_events(competition_id: int, season_id: int, columns=None, root: Path = RAW_DIR) -> pd.DataFrame:
    """All events of one competition-season. Pass ``columns`` for a full league season."""
    parts = [df.assign(match_id=mid) for mid, df in iter_match_events(competition_id, season_id, columns, root)]
    return pd.concat(parts, ignore_index=True, sort=False) if parts else pd.DataFrame()


def load_frames(competition_id: int, season_id: int, root: Path = RAW_DIR) -> pd.DataFrame | None:
    """All 360 frames of one competition-season (one row per player in a frame), or None."""
    files = sorted(season_dir("frames", competition_id, season_id, root).glob("*.parquet"))
    if not files:
        return None
    df = pd.concat([pd.read_parquet(p) for p in files], ignore_index=True, sort=False)
    return _decode_lists(df, FRAME_LIST_COLUMNS)
