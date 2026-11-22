import itertools

import pandas as pd

from p6a.catalog import classify_season


def _matches(pairs):
    return pd.DataFrame(pairs, columns=["home_team", "away_team"])


def test_full_league_is_double_round_robin():
    teams = list("ABCDEF")
    m = _matches(list(itertools.permutations(teams, 2)))   # 30 = 6 * 5 matches
    info = classify_season(m)
    assert info["group"] == "full_league"
    assert info["n_teams"] == 6


def test_single_club_season():
    rivals = [f"T{i}" for i in range(19)]
    m = _matches([("Barcelona", r) for r in rivals] + [(r, "Barcelona") for r in rivals[:16]])
    info = classify_season(m)
    assert info["group"] == "single_club"
    assert info["focal_team"] == "Barcelona"


def test_tournament():
    teams = [f"N{i}" for i in range(16)]
    m = _matches([(teams[i], teams[i + 1]) for i in range(0, 16, 2)] + [(teams[0], teams[2]), (teams[4], teams[6])])
    assert classify_season(m)["group"] == "tournament"
