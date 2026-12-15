import numpy as np
import pandas as pd

from p6a import stats


def test_bh_matches_hand_calculation_and_skips_nan():
    p = np.array([0.01, 0.04, 0.03, 0.20, np.nan])
    q, rej = stats.benjamini_hochberg(p, q=0.10)
    # m = 4 valid tests: sorted 0.01, 0.03, 0.04, 0.20 -> 0.04, 0.0533, 0.0533, 0.20
    assert np.allclose(q[:4], [0.04, 0.0533333, 0.0533333, 0.20])
    assert np.isnan(q[4]) and not rej[4]
    assert rej.tolist() == [True, True, True, False, False]


def test_wilson_known_value():
    lo, hi = stats.wilson(1, 100)
    assert abs(lo - 0.0018) < 1e-3 and abs(hi - 0.0545) < 1e-3


def test_bootstrap_and_permutation_find_a_planted_effect():
    rng = np.random.default_rng(1)
    rows = []
    for m in range(200):
        home, away = rng.choice(6, 2, replace=False)
        for team, opp, is_home in ((home, away, True), (away, home, False)):
            for _ in range(5):
                p = 0.6 if team == 0 else 0.3
                rows.append({"match_id": m, "team": f"T{team}", "team_id": team, "opponent": f"T{opp}",
                             "is_home": is_home, "y": float(rng.random() < p)})
    d = pd.DataFrame(rows)
    boot = stats.match_bootstrap(d, n_boot=500, seed=0).set_index("team")
    assert boot.loc["T0", "boot_lo"] > 0                      # planted team clearly above the league
    d["match_date"] = "2020-01-01"
    perm = stats.permutation_test(d, n_perm=300, seed=0).set_index("team")
    assert perm.loc["T0", "p_perm"] < 0.01
    gee = stats.gee_team_effects(d, stats.METRIC_BY_NAME["shot_10s"]).set_index("team")
    assert gee.loc["T0", "p_gee"] < 0.001 and gee.loc["T0", "beta"] > 0


def test_permutation_keeps_each_teams_strata():
    # one stratum per row block: if shuffling only happens inside strata, a team that is
    # alone in its strata keeps its labels, so its statistic never changes (p = 1).
    d = pd.DataFrame({"team": ["A", "A", "B", "C", "B", "C"], "opponent": ["X", "X", "Y", "Y", "Y", "Y"],
                      "is_home": [True] * 6, "y": [1.0, 1.0, 0.0, 1.0, 1.0, 0.0], "match_id": range(6)})
    p = stats.permutation_test(d, n_perm=200, seed=0).set_index("team")
    assert p.loc["A", "p_perm"] == 1.0


def test_metric_with_a_zero_rate_team_is_not_testable():
    rng = np.random.default_rng(2)
    rows = []
    for m in range(120):
        h, a = rng.choice(6, 2, replace=False)
        for team, opp, home in ((h, a, True), (a, h, False)):
            for _ in range(5):
                cat = "in_swinging" if team == 0 or rng.random() < 0.6 else "out_swinging"   # T0: never out-swinging
                if rng.random() < 0.2:
                    cat = "short"
                rows.append({"match_id": m, "match_date": f"2020-{m // 28 + 1:02d}-{m % 28 + 1:02d}", "team": f"T{team}",
                             "team_id": team, "opponent": f"T{opp}", "is_home": home, "delivery_category": cat})
    metrics = [stats.METRIC_BY_NAME["share_out_swinging"], stats.METRIC_BY_NAME["share_short"]]
    out, _ = stats.analyse_season(pd.DataFrame(rows), metrics, n_boot=200, n_perm=200, n_splits=50)
    bad = out[out.metric == "share_out_swinging"]
    good = out[out.metric == "share_short"]
    assert not bad.testable.any() and bad.p_gee.isna().all() and bad.q_bh.isna().all()
    assert not bad.signature.any() and not bad.suggestive.any()
    assert bad.p_perm.notna().all() and bad.rate.notna().all()           # descriptive columns stay
    assert good.testable.all() and good.p_gee.notna().all()
    assert np.allclose(good.q_bh, stats.benjamini_hochberg(good.p_gee.to_numpy())[0])   # family = testable only


def test_split_half_odd_even_on_a_planted_trait():
    rng = np.random.default_rng(3)
    rows = []
    for m in range(380):
        h, a = rng.choice(20, 2, replace=False)
        for team, opp, home in ((h, a, True), (a, h, False)):
            for _ in range(5):
                rows.append({"match_id": m, "match_date": f"2020-{m // 32 + 1:02d}-{m % 28 + 1:02d}",
                             "team": f"T{team:02d}", "opponent": f"T{opp:02d}", "is_home": home,
                             "y": float(rng.random() < 0.1 + 0.04 * team)})   # a strong, stable team trait
    per_team, rel = stats.split_half(pd.DataFrame(rows), n_splits=100, seed=0)
    assert rel["reliability"] > 0.8 and rel["reliability_random"] > 0.8
    assert per_team.set_index("team").loc["T19", "odd_even_same_sign"]
