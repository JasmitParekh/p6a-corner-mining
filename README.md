# P6-a: Team-Level Corner Strategy Analysis

COMP 5118 (Trends in Big Data Management), Carleton University, Fall 2026.
Stage 1 sub-project P6-a of the CARDS soccer analytics programme: set-piece mining on StatsBomb open data.

Team: Jasmit Parekh, Omkumar Patel, Jayashree Maharajan.

## What this repo produces

1. **EC1:** a reproducible pipeline from StatsBomb open data to one Parquet table of corners, plus audit tables and the 100-corner manual check.
2. **EC2:** team delivery and outcome rates with confidence intervals, significance tests and stable team signatures.
3. **EC3:** clustering of static 360 setups on a zone grid.
4. **EC4:** the pre-match dossier generator and the ACM sigconf paper.

## Quick start (about 10 minutes, no download)

The corner tables, result tables and example dossiers are committed, so you can run the app and the tests
straight after cloning, with no StatsBomb download.

```bash
git clone https://github.com/JasmitParekh/p6a-corner-mining.git
cd p6a-corner-mining
python -m venv .venv
.venv\Scripts\activate             # Windows (PowerShell: .venv\Scripts\Activate.ps1); macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest                   # checks the install
streamlit run app/streamlit_app.py # opens http://localhost:8501
```

## What you need

| Requirement | Needed for | Notes |
|---|---|---|
| Python 3.10 to 3.14 (3.12 recommended) | everything | check with `python --version` |
| Internet and about 2.4 GB free disk | rebuilding from raw data | not needed for the quick start |
| [pandoc](https://pandoc.org) and `xelatex` with DejaVu Sans | PDF dossiers only | without them dossiers are written as Markdown |

## Which path do I need?

| I want to... | Run | Needs raw data? | Time |
|---|---|---|---|
| Explore the app and example dossiers | quick start above | no | minutes |
| Redo statistics, figures and dossiers | `run_stats.py`, `make_figures.py`, `make_dossier.py` | no | minutes |
| Rebuild the corner table and audit | `download_all.py`, then `build_corner_table.py`, `build_audit.py` | yes | about 30 min |
| Redo 360 setups | `run_setups.py` | yes (360 files) | minutes |
| Redo the null calibration and power | `run_calibration.py` | no | about 1.5 h on 2 cores |

## Setup (one command)

Python 3.10 to 3.14 (3.12 recommended). On Python 3.15 the install fails on Windows, because the optimal-transport
package `pot` has no prebuilt version for it.

The PDF dossiers also need [pandoc](https://pandoc.org) and `xelatex` (from TeX Live or MiKTeX) with the DejaVu Sans font.
Without them everything else still runs and dossiers are written as Markdown with figures.

```bash
git clone https://github.com/JasmitParekh/p6a-corner-mining.git
cd p6a-corner-mining
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` also installs this repo's own package (`p6a`) in editable mode, so `from p6a import coords` works from scripts, notebooks and tests.

Check it worked:

```bash
python -m pytest
```

## Get the data

The raw data is **not** committed to git; rebuild it locally into `data/raw/`. The corner tables
(`data/processed/corners_v1.parquet` and `corners_v2.parquet`) are committed, so the statistics, figures, dossiers
and app run without the download. The audit, the corner table itself and the 360 setups need the raw data.

```bash
# Quick start: the sample (Euro 2024 + Premier League 2015/16), about 5 minutes
python scripts/make_sample_extract.py

# The whole open corpus: 80 competition-seasons, 3,961 matches
python scripts/download_all.py

# Only what the analysis uses (full league seasons + 360 competitions), 3,118 matches
python scripts/download_all.py --scope used
```

The full corpus is about **2.4 GB** on disk (1.9 GB events, 0.4 GB 360 frames) and took about
25 minutes to download. Both scripts can be stopped and started again: matches already on disk are skipped.

Then build the corner table and the audit (Step 3), about 5 minutes together:

```bash
python scripts/build_corner_table.py     # -> data/processed/corners_v2.parquet (38,799 corners, frozen; commit 9be9c0c)
python scripts/build_audit.py            # -> outputs/audit/*.csv and outputs/audit/AUDIT.md
```

`outputs/audit/AUDIT.md` is the one-page summary of the data (what EC1 reports).

Manual check of 100 corners (EC1):

```bash
python scripts/draw_check_sample.py      # -> outputs/manual_check/check_sample.csv (stratified, fixed seed)
python scripts/make_check_viewer.py      # -> outputs/manual_check/viewer/ (page + data for checking)
python scripts/independent_check.py      # independent re-implementation, compared with the table
python scripts/summarise_check.py        # -> outputs/manual_check/RESULTS.md
```

Result: 1 of 600 checked values wrong (corner 27, a foul recorded as "out of play"), fixed in v2.

Known gaps in the StatsBomb data (recorded in the manifest, not errors in our code):

* **African Cup of Nations 2023** is labelled as a 360 competition, but StatsBomb has a 360 file for
  only 1 of its 52 matches (`frames_missing` = 51).
* **UEFA Women's Euro 2022, match 3845506**: the 360 file is corrupted at the source (a block of
  null bytes inside the JSON). It is marked `.corrupt` and skipped (`frames_corrupt` = 1).
* Even in matches with a 360 file, not every corner has a frame: 2,468 of 4,477 corners (55%) in the 360 competitions.
* **Swing label (in/out/straight) not recorded** in 11 older competition-seasons, e.g. FIFA World Cup 2018 and FA WSL 2018/19.
* **Team names vary between files** (e.g. "Aston Villa" / "Aston Villa W"); the pipeline matches teams by id.

`download_all.py` finishes by writing `data/raw/manifest.csv`, which lists every competition-season,
its group (`full_league`, `single_club` or `tournament`, worked out from the match list),
whether it has 360 data, and how many files are on disk.

## Statistics (EC2)

```bash
python scripts/run_stats.py              # team tests, intervals, signatures -> outputs/stats/SUMMARY.md
python scripts/run_calibration.py        # 500 null seasons per league season, full test family + power (~1.5 h on 2 cores, resumable)
python scripts/run_sensitivity.py        # 5 s / 10 s / 15 s / full-possession comparison
python scripts/run_shrinkage_eval.py     # empirical-Bayes extension, out-of-sample check
```

## 360 setups (EC3)

```bash
python scripts/run_setups.py             # zone counts, K-Means (k by stability), focal clubs, optimal transport
```

Results: `outputs/setups/SETUPS.md`. Zone counts and a smoothed density grid, K-Means and GMM, focal clubs vs their own opponents, optimal transport. Uses corners whose 360 frame shows at least 80% of the penalty area
(below that, players go missing from the frame: 12.6 counted in the box vs 15.3 above it).

## Figures

```bash
python scripts/make_figures.py           # -> outputs/figures/: calibration, power, average 360 setups
```

Draws saved results only, so it needs no raw data and takes a few seconds.

## Dossiers and app (EC4)

```bash
python scripts/make_dossier.py --examples        # Manchester City 15/16, Barcelona 20/21, Chelsea FCW 20/21
python scripts/make_dossier.py --team "Arsenal" --competition "Premier League" --season 2015/2016
streamlit run app/streamlit_app.py               # interactive app: dossiers, signatures, team comparison, leagues, 360 setups
```

Each dossier (`outputs/dossiers/<team>/dossier.md` and `.pdf`) covers delivery mix, where the ball ends,
outcomes with intervals and shrunk estimates, signatures, and 360 setups where available.

Every difference between this implementation and the proposal is listed in `docs/DEVIATIONS.md`.

## Troubleshooting

* **`pip install` fails on `pot` (Windows, Python 3.15):** use Python 3.12.
* **`ModuleNotFoundError: p6a`:** run `pip install -r requirements.txt` from the repo root inside the activated venv (it installs the repo with `-e .`).
* **PowerShell refuses to activate the venv:** run `Set-ExecutionPolicy -Scope Process Bypass`, then activate again.
* **Dossier PDF is not produced:** pandoc or `xelatex` is missing; the Markdown dossier is still written.
* **`FileNotFoundError` under `data/raw/`:** that script needs the raw data; run `python scripts/make_sample_extract.py` (small) or `python scripts/download_all.py` (full). Downloads can be interrupted and resumed.
* **Streamlit port already in use:** `streamlit run app/streamlit_app.py --server.port 8502`.
* **Calibration is slow:** `run_calibration.py` is resumable; stop it and run it again to continue.

## Layout

```
data/raw/          StatsBomb data as Parquet, one file per match, by competition and season (not in git)
data/processed/    corner tables (v1 and v2 are in git, other files are not)
docs/              corner_table_schema.md: the column list everyone codes against
notebooks/         exploration
outputs/           audit tables, results tables, figures, dossiers
paper/             main.tex and figures for the ACM sigconf paper
scripts/           entry points you run
src/p6a/           shared code
  config.py        paths, pitch geometry, zone boundaries, sample competitions
  coords.py        THE coordinate flip, shared by the event pipeline and the 360 work
  download.py      download and load StatsBomb open data
  corners.py       corner table: delivery category, end zone, first contact, outcomes
  catalog.py       competition-season groups (full league / single club / tournament)
  audit.py         EC1 data completeness audit tables
  stats.py         EC2 intervals, GEE and permutation tests, BH, split-half signatures, shrinkage
  setups.py        EC3 360 zone-count features and clustering helpers
  dossier.py       EC4 team dossier: tables, figures, Markdown (used by the script and the app)
  app_views.py     interactive app pages: dossier, signatures, compare teams, league overview, 360 setups
app/               Streamlit app
tests/             pytest
```

## Working rules

* **One shared flip function.** Use `p6a.coords` for every coordinate change (events, 360 positions, visible-area polygons). Do not write a second copy.
* **Code against `docs/corner_table_schema.md`.** The columns stay the same from the sample through v1 to v2 (frozen Nov 29).
* Constants (zone edges, the 10-second window) live in `p6a/config.py`, not inside functions.
* Each person works on a branch and opens a pull request; `main` must always pass `python -m pytest`.

## Data source and attribution

This project uses [StatsBomb Open Data](https://github.com/statsbomb/open-data), provided by Hudl StatsBomb.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/master/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)

StatsBomb open data is free for non-commercial use. When publishing work that uses it, credit StatsBomb as the data source and include their logo; see the [open-data repository](https://github.com/statsbomb/open-data) and its licence for the full terms. This repository does not redistribute the data: the scripts download it from StatsBomb's public repository.

The code in this repository is for academic, non-commercial use.
