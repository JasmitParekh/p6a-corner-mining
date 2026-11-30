"""Sensitivity of corner outcomes to the chain rule (5 s, 10 s, 15 s, full possession).

    python scripts/run_sensitivity.py

For each competition-season group, how many shots, how much xG and how many
goals are attributed to corners under each rule, relative to the primary 10 s
rule; and whether team rankings change (Spearman correlation of team shot and
xG rates, 10 s vs each alternative, within full league seasons).

Writes outputs/stats/sensitivity.csv, sensitivity_rankings.csv and SENSITIVITY.md.
"""

from __future__ import annotations

import pandas as pd
from scipy.stats import spearmanr

from p6a.config import OUTPUTS_DIR, PROCESSED_DIR

OUT = OUTPUTS_DIR / "stats"
RULES = ["5s", "10s", "15s", "poss"]


def main() -> None:
    c = pd.read_parquet(PROCESSED_DIR / "corners_v2.parquet")
    rows = []
    for key, g in list(c.groupby("group")) + [("all", c)]:
        row = {"group": key, "corners": len(g)}
        for r in RULES:
            row[f"shots_{r}"] = int(g[f"n_shots_{r}"].sum())
            row[f"xg_{r}"] = round(float(g[f"xg_{r}"].sum()), 1)
            row[f"goals_{r}"] = int(g[f"goal_{r}"].sum())
        for r in RULES:
            for k in ("shots", "xg", "goals"):
                row[f"{k}_{r}_vs_10s"] = round(row[f"{k}_{r}"] / row[f"{k}_10s"], 3) if row[f"{k}_10s"] else None
        rows.append(row)
    tbl = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    tbl.to_csv(OUT / "sensitivity.csv", index=False)

    # do team rankings depend on the rule? (full league seasons)
    rk = []
    for (comp, season), g in c[c["group"] == "full_league"].groupby(["competition", "season"]):
        t = g.groupby("team").agg(**{f"shot_{r}": (f"shot_{r}", "mean") for r in RULES},
                                  **{f"xg_{r}": (f"xg_{r}", "mean") for r in RULES})
        row = {"competition": comp, "season": season, "teams": len(t)}
        for r in ("5s", "15s", "poss"):
            row[f"shot_rank_rho_10s_vs_{r}"] = round(spearmanr(t["shot_10s"], t[f"shot_{r}"]).statistic, 3)
            row[f"xg_rank_rho_10s_vs_{r}"] = round(spearmanr(t["xg_10s"], t[f"xg_{r}"]).statistic, 3)
        rk.append(row)
    rk = pd.DataFrame(rk)
    rk.to_csv(OUT / "sensitivity_rankings.csv", index=False)

    a = tbl[tbl.group == "all"].iloc[0]
    lines = [
        "# Sensitivity of corner outcomes to the chain rule",
        "",
        "| Rule | Shots | xG | Goals | Shots vs 10 s | xG vs 10 s | Goals vs 10 s |",
        "|---|---|---|---|---|---|---|",
        *[f"| {r} | {a[f'shots_{r}']:,} | {a[f'xg_{r}']:,} | {a[f'goals_{r}']:,} | {a[f'shots_{r}_vs_10s']:.2f} | "
          f"{a[f'xg_{r}_vs_10s']:.2f} | {a[f'goals_{r}_vs_10s']:.2f} |" for r in RULES],
        "",
        f"Team rankings (Spearman rho, 10 s vs alternative, median over {len(rk)} full league seasons): "
        f"shots 5 s {rk['shot_rank_rho_10s_vs_5s'].median():.2f}, 15 s {rk['shot_rank_rho_10s_vs_15s'].median():.2f}, "
        f"possession {rk['shot_rank_rho_10s_vs_poss'].median():.2f}; xG 5 s {rk['xg_rank_rho_10s_vs_5s'].median():.2f}, "
        f"15 s {rk['xg_rank_rho_10s_vs_15s'].median():.2f}, possession {rk['xg_rank_rho_10s_vs_poss'].median():.2f}.",
        "",
    ]
    (OUT / "SENSITIVITY.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(tbl[["group", "corners"] + [f"shots_{r}" for r in RULES] + [f"goals_{r}" for r in RULES]].to_string(index=False))


if __name__ == "__main__":
    main()
