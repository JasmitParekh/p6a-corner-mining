"""Interactive corner dossier (extension).

    streamlit run app/streamlit_app.py

Pick a competition-season and a team to see its dossier; the "Signatures"
page lists every stable team signature. All numbers come from the same code
and result tables as the PDF dossiers (src/p6a/dossier.py).
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from p6a import dossier
from p6a.config import OUTPUTS_DIR, PROCESSED_DIR

st.set_page_config(page_title="P6-a corner dossier", layout="wide")


@st.cache_data
def load_corners() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / "corners_v2.parquet")


@st.cache_data
def load_signatures() -> pd.DataFrame:
    p = OUTPUTS_DIR / "stats" / "signatures.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


@st.cache_data
def make(team: str, competition: str, season: str):
    d = dossier.build(team, competition, season, load_corners())
    tmp = Path(tempfile.mkdtemp())
    figs = dossier.figures(d, tmp / "figures")
    md = dossier.render_markdown(d, figs, tmp)
    return d, {k: str(v) for k, v in figs.items()}, md


corners = load_corners()
page = st.sidebar.radio("Page", ["Team dossier", "Signatures"])

if page == "Team dossier":
    seasons = (corners[["competition", "season", "group"]].drop_duplicates()
               .sort_values(["group", "competition", "season"]))
    labels = [f"{r.competition} {r.season}" for r in seasons.itertuples()]
    choice = st.sidebar.selectbox("Competition and season", labels,
                                  index=labels.index("Premier League 2015/2016") if "Premier League 2015/2016" in labels else 0)
    comp, season = seasons.iloc[labels.index(choice)][["competition", "season"]]
    sub = corners[(corners.competition == comp) & (corners.season == season)]
    group = sub["group"].iloc[0]
    teams = sub["team"].value_counts()
    if group == "single_club":
        teams = teams.head(1)                     # only the focal club has a full season here
    team = st.sidebar.selectbox("Team", sorted(teams.index))

    d, figs, md = make(team, comp, season)
    st.title(f"Corner dossier: {team}")
    st.caption(f"{comp} {season} · {len(d.corners)} corners in {d.n_matches} matches · compared with {d.reference_label}")
    st.markdown("\n".join(f"- {h}" for h in dossier.headline(d)))

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("How they take corners")
        st.image(figs["delivery"], use_container_width=True)
    with c2:
        st.subheader("Where the ball goes")
        st.image(figs["end_locations"], use_container_width=True)

    st.subheader("What their corners produce")
    o = d.outcomes[d.outcomes.metric.isin(dossier.OUTCOMES)].copy()
    show = pd.DataFrame({
        "Measure": o["label"],
        "Team": o["rate"].round(3),
        "95% CI": [f"{a:.3f}–{b:.3f}" for a, b in zip(o["wilson_lo"], o["wilson_hi"])],
        "Shrunk": o.get("shrunk_rate", pd.Series(index=o.index, dtype=float)).round(3),
        "Reference": o["reference_rate"].round(3),
        "Verdict": o["verdict"],
    })
    st.dataframe(show, hide_index=True, use_container_width=True)
    st.caption("Delivery style is a stable team trait; shots, xG and goals per corner mostly are not. "
               "Treat outcome differences without a Signature verdict as noise.")

    if "setups" in figs:
        st.subheader("How players line up (360 freeze frames)")
        st.image(figs["setups"], use_container_width=True)
    for n in d.notes:
        st.info(n)
    st.download_button("Download dossier (Markdown)", md, file_name=f"{dossier.slug(team, comp, season)}.md")

else:
    st.title("Stable team signatures")
    sig = load_signatures()
    if sig.empty:
        st.warning("Run scripts/run_stats.py first.")
    else:
        metric_names = {k: v for k, v in dossier.NICE.items() if k in sig.metric.unique()}
        pick = st.multiselect("Metrics", list(metric_names), default=list(metric_names),
                              format_func=lambda k: metric_names[k])
        s = sig[sig.metric.isin(pick)]
        st.caption(f"{len(s)} signatures: BH q ≤ 0.10, reliable metric, same direction in ≥ 80% of split "
                   "halves, bootstrap interval excluding zero.")
        st.dataframe(s.assign(metric=s.metric.map(metric_names))[
            ["competition", "season", "team", "metric", "n", "rate", "league_rate", "diff", "q_bh"]].round(3),
            hide_index=True, use_container_width=True)
