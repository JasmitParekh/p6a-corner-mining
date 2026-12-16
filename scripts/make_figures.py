"""Draw the result figures from saved tables (no raw data, no re-computation).

    python scripts/make_figures.py

Writes PNG (for slides and Markdown) and PDF (for LaTeX) to outputs/figures/:

    calibration   QQ plot of the null p-values, and the share of null seasons with a BH rejection (EC2)
    power         chance of detecting a planted team effect, by effect size (EC2)
    setups        average number of attackers and defenders per zone in each 360 setup (EC3)
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

from p6a import stats
from p6a.config import (AUDIT_DIR, BOX_X_MIN, BOX_Y_MAX, BOX_Y_MIN, FAR_POST_Y, GOAL_LINE_X, NEAR_POST_Y, OUTPUTS_DIR,
                        PENALTY_SPOT_X, PROCESSED_DIR, SIX_YARD_X)
from p6a.dossier import NICE, SETUP_ORDER
from run_calibration import _load_null_p, testable_metrics

OUT = OUTPUTS_DIR / "figures"
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"
BLUES = LinearSegmentedColormap.from_list("blues", ["#ffffff", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
SHORT = {"FA Women's Super League": "FA WSL", "Indian Super league": "Indian Super League"}

plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 10, "axes.titlelocation": "left", "pdf.fonttype": 42})


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=200, bbox_inches="tight")
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)
    print(OUT / f"{name}.png")


def calibration() -> None:
    corners = pd.read_parquet(PROCESSED_DIR / "corners_v2.parquet")
    seasons = pd.read_csv(AUDIT_DIR / "02_competition_seasons.csv")
    seasons = seasons[seasons["use_between_team_tests"]]
    null = []
    for r in seasons.itertuples(index=False):
        s = corners[(corners.competition_id == r.competition_id) & (corners.season_id == r.season_id)]
        p = _load_null_p(f"{r.competition_id}_{r.season_id}", s)
        null.append(p[p.metric.isin(testable_metrics(s))])
    null = pd.concat(null)

    fig, (a, b) = plt.subplots(1, 2, figsize=(10.4, 3.9), gridspec_kw={"wspace": 0.72})
    for col, colour, label in [("p_gee_normal", ORANGE, "Normal reference"), ("p_gee", BLUE, "t reference (used)")]:
        p = np.sort(null[col].dropna().to_numpy())
        expected = (np.arange(1, len(p) + 1) - 0.5) / len(p)
        keep = np.unique(np.geomspace(1, len(p), 600).astype(int)) - 1
        a.plot(-np.log10(expected[keep]), -np.log10(np.clip(p[keep], 1e-12, 1)), color=colour, lw=2, label=label)
    a.plot([0, 4], [0, 4], color=MUTED, lw=1, ls="--", label="Perfectly uniform")
    a.set(xlim=(0, 4), ylim=(0, 5), xlabel="Expected $-\\log_{10}(p)$", ylabel="Observed $-\\log_{10}(p)$",
          title="Null p-values, all seasons pooled")
    a.grid(color=GRID, lw=0.6); a.set_axisbelow(True); a.legend(frameon=False, loc="upper left", fontsize=8)

    cal = pd.read_csv(OUTPUTS_DIR / "stats" / "calibration.csv").sort_values("any_rejection_t", ascending=False)
    y = np.arange(len(cal))
    for ref, colour, dy in [("normal", ORANGE, 0.16), ("t", BLUE, -0.16)]:
        v, lo, hi = (100 * cal[f"any_rejection_{ref}{s}"].to_numpy() for s in ("", "_lo", "_hi"))
        b.errorbar(v, y + dy, xerr=[v - lo, hi - v], fmt="o", ms=5, color=colour, lw=1.2)
    b.axvline(100 * stats.Q_BH, color=MUTED, lw=1, ls="--")
    b.text(21.8, -0.35, "dashed: 10% target", ha="right", va="center", fontsize=8, color=MUTED)
    b.set_yticks(y, [f"{SHORT.get(c, c)} {s}" for c, s in zip(cal.competition, cal.season)])
    b.set(xlim=(0, 22), ylim=(len(cal) - 0.5, -0.8), xlabel="Null seasons with any rejection (%, 95% interval)")
    b.set_title("False alarms per season", pad=10)
    b.grid(axis="x", color=GRID, lw=0.6); b.set_axisbelow(True)
    save(fig, "calibration")


def power() -> None:
    p = pd.read_csv(OUTPUTS_DIR / "stats" / "power.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.3), sharey=True)
    for ax, (metric, title) in zip(axes, [("shot_10s", "Shot within 10 s"), ("share_short", "Short-corner share")]):
        for (comp, colour, dx) in [("Premier League", BLUE, -0.008), ("FA Women's Super League", ORANGE, 0.008)]:
            g = p[(p.metric == metric) & (p.competition == comp)].sort_values("odds_ratio")
            v = g.power_bh_full_family.to_numpy()
            ci = np.array([stats.wilson(k * n, n) for k, n in zip(v, g.n_sims)])
            label = f"{SHORT.get(comp, comp)} {g.season.iloc[0]} ({g.team_corners.iloc[0]} corners)"
            ax.errorbar(g.odds_ratio + dx, 100 * v, yerr=100 * np.array([v - ci[:, 0], ci[:, 1] - v]), color=colour,
                        marker="o", ms=6, lw=2, elinewidth=1.2, label=label)
            ax.annotate(f"{100 * v[-1]:.0f}%", (g.odds_ratio.iloc[-1] + dx, 100 * v[-1]), xytext=(7, 0),
                        textcoords="offset points", va="center", fontsize=8)
        ax.set(title=title, xlabel="True odds ratio vs average team", xticks=[1.25, 1.5, 2.0], xlim=(1.18, 2.14),
               ylim=(0, 100))
        ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
    axes[0].set_ylabel("Chance of detection (%, 95% interval)")
    axes[0].legend(frameon=False, loc="upper left", fontsize=8)
    fig.tight_layout()
    save(fig, "power")


# zone -> (y left, y right, x bottom, x top) in the normalised frame, drawn attacking upwards
_BANDS = {"near": (BOX_Y_MIN, NEAR_POST_Y), "centre": (NEAR_POST_Y, FAR_POST_Y), "far": (FAR_POST_Y, BOX_Y_MAX)}
ZONES = {**{f"six_{k}": (*v, SIX_YARD_X, GOAL_LINE_X) for k, v in _BANDS.items()},
         **{f"box_{k}": (*v, PENALTY_SPOT_X, SIX_YARD_X) for k, v in _BANDS.items()},
         "top_of_box": (BOX_Y_MIN, BOX_Y_MAX, BOX_X_MIN, PENALTY_SPOT_X)}


def setups() -> None:
    prof = pd.read_csv(OUTPUTS_DIR / "setups" / "setup_profiles.csv").set_index("setup").loc[SETUP_ORDER]
    vmax = prof[[f"{s}_{z}" for s in ("att", "def") for z in ZONES]].to_numpy().max()
    fig, axes = plt.subplots(2, 4, figsize=(11, 2.9), gridspec_kw={"wspace": 0.06, "hspace": 0.08})
    for j, (name, r) in enumerate(prof.iterrows()):
        for i, (side, side_label) in enumerate([("att", "Attackers"), ("def", "Defenders")]):
            ax = axes[i, j]
            for z, (y0, y1, x0, x1) in ZONES.items():
                v = r[f"{side}_{z}"]
                ax.add_patch(Rectangle((y0, x0), y1 - y0, x1 - x0, fc=BLUES(v / vmax), ec="white", lw=2))
                ax.text((y0 + y1) / 2, (x0 + x1) / 2, f"{v:.1f}", ha="center", va="center", fontsize=9,
                        color="white" if v / vmax > 0.5 else INK)
            ax.add_patch(Rectangle((BOX_Y_MIN, BOX_X_MIN), BOX_Y_MAX - BOX_Y_MIN, GOAL_LINE_X - BOX_X_MIN, fill=False,
                                   ec=MUTED, lw=1))
            ax.plot([NEAR_POST_Y, FAR_POST_Y], [GOAL_LINE_X + 0.5] * 2, color=INK, lw=3, solid_capstyle="butt")
            ax.set(xlim=(BOX_Y_MIN - 0.5, BOX_Y_MAX + 0.5), ylim=(BOX_X_MIN - 0.5, GOAL_LINE_X + 1.2), xticks=[], yticks=[])
            ax.set_aspect("equal"); ax.spines[:].set_visible(False)
            if j == 0:
                ax.set_ylabel(side_label)
            if i == 0:
                ax.set_title(f"{NICE[name]}\n{100 * r['share']:.0f}% of corners (n = {int(r['n'])})", fontsize=9)
    bar = fig.colorbar(plt.cm.ScalarMappable(plt.Normalize(0, vmax), BLUES), ax=axes, fraction=0.015, pad=0.015)
    bar.set_label("Average players in zone"); bar.outline.set_visible(False)
    fig.text(0.46, 0.03, "Corner taken from the left; thick bar = goal. Corner taker and goalkeepers not counted.",
             ha="center", fontsize=8, color=MUTED)
    save(fig, "setups")


if __name__ == "__main__":
    calibration()
    power()
    setups()
