"""EC4: pre-match corner dossier for one team in one competition-season.

build(...) collects every table the dossier needs from the frozen corner table
(v2) and the result tables in outputs/; render_markdown(...) writes the report;
figures(...) draws the pitch and bar figures. The Streamlit app reuses build().

Reference group ("league"):
  * full league season: every corner in that season;
  * single-club season (only the focal club's matches are in the data): the
    opponents' corners in those same matches. No between-team tests are run.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from . import stats
from .config import OUTPUTS_DIR, PROCESSED_DIR

DELIVERY_ORDER = ["in_swinging", "out_swinging", "straight", "short", "driven_ground", "unknown"]
ZONE_ORDER = ["near_post", "goalmouth", "penalty_spot", "far_post", "top_of_box", "short_outside"]
SETUP_ORDER = ["crowded_goalmouth", "penalty_spot_pack", "spread_to_far_side", "starting_deep"]
OUTCOMES = ["first_contact_won", "shot_10s", "xg_10s", "goal_10s"]
NICE = {
    "in_swinging": "In-swinging", "out_swinging": "Out-swinging", "straight": "Straight", "short": "Short",
    "driven_ground": "Driven along the ground", "unknown": "Unknown (no label)",
    "near_post": "Near post", "goalmouth": "Goalmouth", "penalty_spot": "Penalty spot", "far_post": "Far post",
    "top_of_box": "Top of the box", "short_outside": "Short / outside the box",
    "crowded_goalmouth": "Crowded goalmouth", "penalty_spot_pack": "Penalty-spot pack",
    "spread_to_far_side": "Spread to far side", "starting_deep": "Starting deep",
    "first_contact_won": "First contact won", "shot_10s": "Shot within 10 s", "xg_10s": "xG per corner (10 s)",
    "goal_10s": "Goal within 10 s", "share_in_swinging": "Share in-swinging",
    "share_out_swinging": "Share out-swinging", "share_short": "Share short",
}


def slug(*parts) -> str:
    return re.sub(r"[^a-z0-9]+", "-", "-".join(parts).lower()).strip("-")


@dataclass
class Dossier:
    team: str
    competition: str
    season: str
    group: str
    corners: pd.DataFrame                    # the team's corners
    reference: pd.DataFrame                  # the comparison corners
    reference_label: str
    n_matches: int
    delivery: pd.DataFrame = field(default=None)
    zones: pd.DataFrame = field(default=None)
    outcomes: pd.DataFrame = field(default=None)
    signatures: pd.DataFrame = field(default=None)
    setups: pd.DataFrame | None = None
    setup_corners: pd.DataFrame | None = None
    technique_recorded: bool = True
    notes: list[str] = field(default_factory=list)


def _share_table(team: pd.Series, ref: pd.Series, order) -> pd.DataFrame:
    rows = []
    for k in order:
        kt, nt = int((team == k).sum()), len(team)
        lo, hi = stats.wilson(kt, nt)
        rows.append({"key": k, "label": NICE.get(k, k), "count": kt, "share": kt / nt if nt else np.nan,
                     "ci_lo": lo, "ci_hi": hi, "reference_share": float((ref == k).mean()) if len(ref) else np.nan})
    t = pd.DataFrame(rows)
    return t[(t["count"] > 0) | (t["reference_share"] > 0.005)].reset_index(drop=True)


def _match_bootstrap_mean(df: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> tuple[float, float]:
    """95% interval for a team's mean, resampling its matches."""
    g = df.dropna(subset=["y"]).groupby("match_id")["y"].agg(["sum", "count"])
    w = np.random.default_rng(seed).multinomial(len(g), np.full(len(g), 1 / len(g)), size=n_boot)
    means = (w @ g["sum"].to_numpy()) / (w @ g["count"].to_numpy())
    return tuple(np.percentile(means, [2.5, 97.5]))


def build(team: str, competition: str, season: str, corners: pd.DataFrame | None = None) -> Dossier:
    corners = pd.read_parquet(PROCESSED_DIR / "corners_v2.parquet") if corners is None else corners
    season_df = corners[(corners.competition == competition) & (corners.season == season)]
    if season_df.empty:
        raise ValueError(f"no corners for {competition} {season}")
    mine = season_df[season_df.team == team]
    if mine.empty:
        raise ValueError(f"no corners for {team} in {competition} {season}")
    group = mine["group"].iloc[0]
    if group == "single_club":
        ref, ref_label = season_df[season_df.team != team], f"opponents in {team}'s matches"
    else:
        ref, ref_label = season_df, f"all teams, {competition} {season}"
    matches = pd.concat([mine["match_id"]]).nunique()
    d = Dossier(team, competition, season, group, mine, ref, ref_label, int(matches))

    audit = pd.read_csv(OUTPUTS_DIR / "audit" / "02_competition_seasons.csv")
    a = audit[(audit.competition == competition) & (audit.season == season)]
    d.technique_recorded = bool(a["technique_recorded"].iloc[0]) if len(a) and "technique_recorded" in a else True

    d.delivery = _share_table(mine["delivery_category"], ref["delivery_category"], DELIVERY_ORDER)
    d.zones = _share_table(mine["end_zone"], ref["end_zone"], ZONE_ORDER)

    # outcome rates: tests from EC2 where they exist, otherwise Wilson intervals only
    tests_path = OUTPUTS_DIR / "stats" / "team_tests.csv"
    tests = pd.read_csv(tests_path) if tests_path.exists() else pd.DataFrame()
    t = tests[(tests.get("competition") == competition) & (tests.get("season") == season) & (tests.get("team") == team)] \
        if len(tests) else pd.DataFrame()
    shrink_path = OUTPUTS_DIR / "stats" / "shrinkage.csv"
    shrink = pd.read_csv(shrink_path) if shrink_path.exists() else pd.DataFrame()
    sh = shrink[(shrink.get("competition") == competition) & (shrink.get("season") == season)
                & (shrink.get("team") == team)] if len(shrink) else pd.DataFrame()
    rows = []
    for name in OUTCOMES + ["share_in_swinging", "share_out_swinging", "share_short"]:
        m = stats.METRIC_BY_NAME[name]
        y_team = m.values(mine).dropna().astype(float)
        y_ref = m.values(ref).dropna().astype(float)
        row = {"metric": name, "label": NICE[name], "n": len(y_team), "rate": y_team.mean(),
               "reference_rate": y_ref.mean(), "diff": y_team.mean() - y_ref.mean()}
        if m.kind == "binary":
            row["wilson_lo"], row["wilson_hi"] = stats.wilson(y_team.sum(), len(y_team))
        else:   # continuous (xG): bootstrap over the team's matches
            row["wilson_lo"], row["wilson_hi"] = _match_bootstrap_mean(mine.assign(y=m.values(mine)))
        tt = t[t.metric == name] if len(t) else pd.DataFrame()
        if len(tt):
            r = tt.iloc[0]
            row.update({"boot_lo": r.boot_lo, "boot_hi": r.boot_hi, "q_bh": r.q_bh, "effect": r.effect,
                        "reliability": r.reliability, "signature": bool(r.signature),
                        "suggestive": bool(r.suggestive)})
            row["verdict"] = ("Not testable" if not r.get("testable", True) else "Signature" if r.signature else "Suggestive" if r.suggestive
                              else "No clear difference")
        elif not m.tested:
            row["verdict"] = "Descriptive only"
        else:
            row["verdict"] = "–"
        if m.delivery and not d.technique_recorded:
            row["verdict"] = "–"
        ss = sh[sh.metric == name] if len(sh) else pd.DataFrame()
        if len(ss):
            row["shrunk_rate"] = float(ss.iloc[0].eb_rate)
        rows.append(row)
    d.outcomes = pd.DataFrame(rows)
    d.signatures = d.outcomes[d.outcomes.get("signature", pd.Series(False, index=d.outcomes.index)).fillna(False)
                              .astype(bool)]

    # 360 setups
    sp = OUTPUTS_DIR / "setups" / "corner_setups.csv"
    if sp.exists() and mine["has_360"].any():
        cs = pd.read_csv(sp)
        both = season_df[["corner_id", "team", "opponent"]].merge(cs, on="corner_id")
        allref = pd.read_csv(sp)
        rows = []
        for role, sel in [("attacking", both.team == team), ("defending", both.opponent == team)]:
            s = both.loc[sel, "setup"]
            for k in SETUP_ORDER:
                lo, hi = stats.wilson((s == k).sum(), len(s))
                rows.append({"role": role, "setup": k, "label": NICE[k], "n": len(s),
                             "share": (s == k).mean() if len(s) else np.nan, "ci_lo": lo, "ci_hi": hi,
                             "all_corners_share": (allref.setup == k).mean()})
        d.setups = pd.DataFrame(rows)
        d.setup_corners = both[both.team == team]

    for r in (t[~t["testable"].astype(bool)].itertuples() if "testable" in t else []):
        what = NICE[r.metric].replace("Share ", "").capitalize()
        p = "p < 0.001" if r.p_perm < 0.001 else f"p = {r.p_perm:.3f}"
        reading = "suggests a real difference" if r.p_perm <= 0.05 else "shows no clear difference"
        d.notes.append(f"{what}: {_pct(r.rate)} vs {_pct(r.league_rate)} in the league. No model estimate is available, "
                       "because at least one team in this league season has a rate of exactly 0% or 100%. The "
                       f"permutation check {reading} (unadjusted {p}); it is not counted as a signature.")
    if len(mine) < 100:
        d.notes.append(f"Only {len(mine)} corners: intervals are wide.")
    if not d.technique_recorded:
        d.notes.append("This dataset does not record the in/out-swing label, so most aerial deliveries are 'unknown'.")
    if group == "single_club":
        d.notes.append("Only this club's matches are in the data, so it is compared with its opponents in those "
                       "matches and no between-team significance tests are run (verdict '–').")
    return d


# ---------------------------------------------------------------- figures
def figures(d: Dossier, out_dir: Path) -> dict[str, Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mplsoccer import VerticalPitch

    out_dir.mkdir(parents=True, exist_ok=True)
    ink, accent, grey = "#14201a", "#c4302b", "#9aa7a0"
    paths = {}

    # 1. delivery mix: team vs reference
    t = d.delivery
    fig, ax = plt.subplots(figsize=(6.4, 0.5 + 0.42 * len(t)))
    y = np.arange(len(t))[::-1]
    ax.barh(y + 0.18, t["share"], height=0.34, color=accent, label=d.team)
    ax.errorbar(t["share"], y + 0.18, xerr=[t["share"] - t["ci_lo"], t["ci_hi"] - t["share"]], fmt="none",
                ecolor=ink, lw=1, capsize=2)
    ax.barh(y - 0.18, t["reference_share"], height=0.34, color=grey, label="Reference")
    ax.set_yticks(y, t["label"]); ax.set_xlim(0, 1); ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.spines[["top", "right"]].set_visible(False); ax.legend(frameon=False, loc="lower right", fontsize=8)
    ax.set_title("Delivery type", loc="left", fontsize=11)
    fig.tight_layout(); p = out_dir / "delivery.png"; fig.savefig(p, dpi=200); plt.close(fig); paths["delivery"] = p

    # 2. where deliveries end (normalised: corner from the y = 0 flag, attacking upwards)
    pitch = VerticalPitch(pitch_type="statsbomb", half=True, pitch_color="#2f7d46", line_color="#f6fbf7",
                          line_zorder=2)
    fig, ax = pitch.draw(figsize=(5.2, 4.4))
    e = d.corners.dropna(subset=["end_x", "end_y"])
    long = e[e.end_zone != "short_outside"]
    if len(long) > 5:
        pitch.kdeplot(long.end_x.clip(upper=120), long.end_y, ax=ax, fill=True, levels=8, thresh=0.15,
                      cmap="YlOrRd", alpha=0.65, zorder=1)
    pitch.scatter(e.end_x.clip(upper=120), e.end_y, ax=ax, s=8, color="white", edgecolors=ink, linewidth=0.3,
                  alpha=0.8, zorder=3)
    ax.set_ylim(80, 121); ax.set_title("Where the deliveries ended (all corners from the same flag)", fontsize=9)
    p = out_dir / "end_locations.png"; fig.savefig(p, dpi=200, bbox_inches="tight"); plt.close(fig)
    paths["end_locations"] = p

    # 3. setups, if 360 data exist
    if d.setups is not None and len(d.setups):
        s = d.setups
        fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.6), sharey=True)
        for ax, role in zip(axes, ["attacking", "defending"]):
            r = s[s.role == role]
            yy = np.arange(len(r))[::-1]
            ax.barh(yy + 0.18, r["share"], height=0.34, color=accent if role == "attacking" else "#1c5fd6")
            ax.barh(yy - 0.18, r["all_corners_share"], height=0.34, color=grey, label="All 360 corners")
            if role == "defending":
                ax.legend(frameon=False, fontsize=7, loc="lower right")
            ax.set_yticks(yy, r["label"]); ax.set_xlim(0, 0.8)
            ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
            ax.set_title(f"Setups when {role} (n = {int(r.n.iloc[0])})", loc="left", fontsize=9)
            ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout(); p = out_dir / "setups.png"; fig.savefig(p, dpi=200); plt.close(fig)
        paths["setups"] = p
    return paths


# ---------------------------------------------------------------- markdown
def _pct(v, digits=0):
    return "–" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{100 * v:.{digits}f}%"


def headline(d: Dossier) -> list[str]:
    """Plain-language bullet points: the things an opposing coach should know."""
    out = []
    top = d.delivery.sort_values("share", ascending=False).iloc[0]
    out.append(f"Most corners are **{top.label.lower()}** ({_pct(top.share)}; reference {_pct(top.reference_share)}).")
    phrase = {"share_in_swinging": "in-swinging", "share_out_swinging": "out-swinging", "share_short": "short",
              "first_contact_won": "first contact won", "shot_10s": "a shot within 10 s",
              "goal_10s": "a goal within 10 s"}
    for r in d.signatures.itertuples():
        q = "q < 0.001" if r.q_bh < 0.001 else f"q = {r.q_bh:.3f}"
        if r.metric == "xg_10s":
            what = f"**{r.rate:.3f} xG per corner** vs {r.reference_rate:.3f}"
        else:
            what = f"**{phrase.get(r.metric, r.label.lower())} on {_pct(r.rate)} of corners** vs {_pct(r.reference_rate)}"
        out.append(f"Team signature: {what} ({q}; holds in both halves of the season).")
    z = d.zones[d.zones.key != "short_outside"].sort_values("share", ascending=False)
    if len(z):
        out.append(f"Deliveries into the box most often reach the **{z.iloc[0].label.lower()}** ({_pct(z.iloc[0].share)} "
                   "of all corners).")
    if d.setups is not None and len(d.setups):
        s = d.setups[d.setups.role == "attacking"].sort_values("share", ascending=False).iloc[0]
        out.append(f"Most common attacking setup: **{s.label.lower()}** ({_pct(s.share)}; all 360 corners "
                   f"{_pct(s.all_corners_share)}).")
    sug = d.outcomes[d.outcomes.verdict == "Suggestive"]
    for r in sug.itertuples():
        out.append(f"Possible but not stable: {r.label.lower()} {_pct(r.rate, 1)} vs {_pct(r.reference_rate, 1)}.")
    return out


def render_markdown(d: Dossier, fig_paths: dict[str, Path], rel_to: Path) -> str:
    def img(key, caption):
        return f"![{caption}]({fig_paths[key].relative_to(rel_to).as_posix()})" if key in fig_paths else ""

    lines = [
        f"# Corner dossier: {d.team}",
        f"*{d.competition} {d.season} · {len(d.corners)} corners in {d.n_matches} matches "
        f"({len(d.corners) / d.n_matches:.1f} per match) · compared with {d.reference_label}*",
        "",
        "## At a glance",
        "",
        *[f"- {h}" for h in headline(d)],
        "",
        "## How they take corners",
        "",
        img("delivery", "Delivery type"),
        "",
        "| Delivery | Corners | Share (95% CI) | Reference |",
        "|---|--:|--:|--:|",
        *[f"| {r.label} | {r.count} | {_pct(r.share)} ({_pct(r.ci_lo)}–{_pct(r.ci_hi)}) | {_pct(r.reference_share)} |"
          for r in d.delivery.itertuples()],
        "",
        "## Where the ball goes",
        "",
        img("end_locations", "End locations"),
        "",
        "| End zone | Corners | Share | Reference |",
        "|---|--:|--:|--:|",
        *[f"| {r.label} | {r.count} | {_pct(r.share)} | {_pct(r.reference_share)} |" for r in d.zones.itertuples()],
        "",
        "## What their corners produce",
        "",
        "Within 10 seconds of the kick, until the defenders win the ball. *Shrunk* = the rate pulled toward the "
        "league by how noisy it is: the better guess for future corners.",
        "",
        "| Measure | Team | 95% CI | Shrunk | Reference | Verdict |",
        "|---|--:|--:|--:|--:|---|",
    ]
    for r in d.outcomes[d.outcomes.metric.isin(OUTCOMES)].itertuples():
        if r.metric == "xg_10s":
            val, ref = f"{r.rate:.3f}", f"{r.reference_rate:.3f}"
            ci = f"{r.wilson_lo:.3f}–{r.wilson_hi:.3f}"
            shr = f"{r.shrunk_rate:.3f}" if hasattr(r, "shrunk_rate") and not pd.isna(r.shrunk_rate) else "–"
        else:
            val, ref = _pct(r.rate, 1), _pct(r.reference_rate, 1)
            ci = f"{_pct(r.wilson_lo, 1)}–{_pct(r.wilson_hi, 1)}"
            shr = _pct(r.shrunk_rate, 1) if hasattr(r, "shrunk_rate") and not pd.isna(r.shrunk_rate) else "–"
        lines.append(f"| {r.label} | {val} | {ci} | {shr} | {ref} | {r.verdict} |")
    lines += [
        "",
        "Across the twelve full league seasons, delivery style is a stable team trait (split-half reliability about "
        "0.8), but shots, xG and goals per corner are not (about 0.5 or less): treat outcome differences without a "
        "*Signature* verdict as noise.",
        "",
    ]
    if d.setups is not None and len(d.setups):
        lines += [
            "## How players line up (360 freeze frames)",
            "",
            img("setups", "Setups"),
            "",
            "| Setup | When attacking | When defending | All 360 corners |",
            "|---|--:|--:|--:|",
        ]
        s = d.setups
        for k in SETUP_ORDER:
            a = s[(s.role == "attacking") & (s.setup == k)].iloc[0]
            df_ = s[(s.role == "defending") & (s.setup == k)].iloc[0]
            lines.append(f"| {NICE[k]} | {_pct(a.share)} | {_pct(df_.share)} | {_pct(a.all_corners_share)} |")
        lines += ["", "Setups: *crowded goalmouth* (about 8 players in front of the keeper), *penalty-spot pack*, "
                  "*spread to far side*, *starting deep* (attackers waiting at the edge of the box).", ""]
    if d.notes:
        lines += ["## Notes", "", *[f"- {n}" for n in d.notes], ""]
    lines += ["---", "",
              "Data: StatsBomb open data (Hudl StatsBomb). Generated by `scripts/make_dossier.py` from corner table v2.",
              ""]
    return "\n".join(lines)
