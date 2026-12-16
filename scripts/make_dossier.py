"""Make a pre-match corner dossier (Markdown + PDF) for one team.

    python scripts/make_dossier.py --team "Manchester City" --competition "Premier League" --season 2015/2016
    python scripts/make_dossier.py --examples        # the three example dossiers in the paper

Writes outputs/dossiers/<team-competition-season>/dossier.md, its figures and dossier.pdf
(PDF needs pandoc and xelatex; without them only the Markdown is written).
"""

from __future__ import annotations

import argparse
import shutil
import subprocess

import pandas as pd

from p6a import dossier
from p6a.config import OUTPUTS_DIR, PROCESSED_DIR

EXAMPLES = [
    ("Manchester City", "Premier League", "2015/2016"),
    ("Barcelona", "La Liga", "2020/2021"),
    ("Chelsea FCW", "FA Women's Super League", "2020/2021"),
]
OUT = OUTPUTS_DIR / "dossiers"


def make(team: str, competition: str, season: str, corners: pd.DataFrame) -> None:
    d = dossier.build(team, competition, season, corners)
    folder = OUT / dossier.slug(team, competition, season)
    figs = dossier.figures(d, folder / "figures")
    md = dossier.render_markdown(d, figs, folder)
    (folder / "dossier.md").write_text(md, encoding="utf-8")
    msg = f"{team}, {competition} {season}: {folder / 'dossier.md'}"
    if shutil.which("pandoc") and shutil.which("xelatex"):
        r = subprocess.run(["pandoc", "dossier.md", "-o", "dossier.pdf", "--pdf-engine=xelatex",
                            "-V", "geometry:margin=2cm", "-V", "mainfont=DejaVu Sans", "-V", "fontsize=10pt",
                            "-V", "colorlinks=true"],
                           cwd=folder, capture_output=True, text=True)
        msg += " + dossier.pdf" if r.returncode == 0 else f" (PDF failed: {r.stderr.strip()[:200]})"
    else:
        msg += " (no PDF: pandoc and xelatex not found)"
    print(msg)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--team"); ap.add_argument("--competition"); ap.add_argument("--season")
    ap.add_argument("--examples", action="store_true")
    a = ap.parse_args()
    corners = pd.read_parquet(PROCESSED_DIR / "corners_v2.parquet")
    jobs = EXAMPLES if a.examples else [(a.team, a.competition, a.season)]
    if not a.examples and not all(jobs[0]):
        ap.error("give --team, --competition and --season, or --examples")
    for job in jobs:
        make(*job, corners)


if __name__ == "__main__":
    main()
