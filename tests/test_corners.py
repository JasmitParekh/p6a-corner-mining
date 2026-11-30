from p6a.corners import delivery_category, end_zone, timestamp_to_seconds


def test_timestamp():
    assert timestamp_to_seconds("00:05:55.492") == 355.492


def test_end_zones():
    assert end_zone(40, None) == "unknown"
    assert end_zone(10, [118, 30]) == "short_outside"          # short pass
    assert end_zone(40, [100, 40]) == "short_outside"          # outside the box
    assert end_zone(40, [105, 40]) == "top_of_box"
    assert end_zone(40, [110, 30]) == "near_post"
    assert end_zone(40, [110, 50]) == "far_post"
    assert end_zone(40, [116, 40]) == "goalmouth"
    assert end_zone(40, [110, 40]) == "penalty_spot"


def test_end_zone_boundaries():
    assert end_zone(40, [102, 18]) == "top_of_box"     # box edges are inside
    assert end_zone(40, [108, 40]) == "penalty_spot"   # x = 108 is not top of box
    assert end_zone(40, [114, 40]) == "goalmouth"      # x = 114 belongs to the goalmouth
    assert end_zone(40, [110, 36]) == "penalty_spot"   # y = 36 is central
    assert end_zone(40, [110, 44]) == "penalty_spot"   # y = 44 is central
    assert end_zone(40, [123, 40]) == "goalmouth"      # beyond the goal line is clipped


def test_delivery_categories():
    assert delivery_category(5, [118, 5], None, "Ground Pass") == "short"
    assert delivery_category(40, [110, 40], "Inswinging", "High Pass") == "in_swinging"
    assert delivery_category(40, [110, 40], "Outswinging", "High Pass") == "out_swinging"
    assert delivery_category(40, [110, 40], None, "Ground Pass") == "driven_ground"
    assert delivery_category(40, [95, 30], None, "Ground Pass") == "short"      # unlabelled, outside box
    assert delivery_category(40, [110, 40], None, "High Pass") == "unknown"
    # a labelled aerial ball that is overhit keeps its swing label
    assert delivery_category(40, [100, 70], "Inswinging", "High Pass") == "in_swinging"


def test_visible_box_share():
    from p6a.corners import visible_box_share
    whole_pitch = [0, 0, 120, 0, 120, 80, 0, 80]
    assert abs(visible_box_share(whole_pitch) - 1.0) < 1e-9
    half_box = [102, 18, 120, 18, 120, 40, 102, 40]       # y from 18 to 40 = half the box
    assert abs(visible_box_share(half_box) - 0.5) < 1e-9
    assert visible_box_share(None) != visible_box_share(None)  # NaN


def test_frame_features_counts():
    import pandas as pd
    from p6a.corners import frame_features
    fr = pd.DataFrame({
        "id": ["c1"] * 4,
        "teammate": [True, True, False, False],
        "keeper": [False, False, False, True],
        "actor": [True, False, False, False],
        "location": [[120, 0], [110, 40], [112, 38], [119, 40]],
        "visible_area": [[0, 0, 120, 0, 120, 80, 0, 80]] * 4,
    })
    f = frame_features(fr).loc["c1"]
    assert (f.n_360_attackers, f.n_360_defenders, f.attackers_in_box, f.defenders_in_box) == (2, 2, 1, 2)
    assert bool(f.defending_keeper_visible) and f.visible_box_share == 1.0


def _match(events):
    import pandas as pd
    rows = []
    for k, (t, team, etype, extra) in enumerate(events):
        r = {"id": f"e{k}", "index": k, "period": 1, "timestamp": f"00:10:{t:06.3f}", "minute": 10,
             "second": int(t), "type": etype, "team": "A" if team == 1 else "B", "team_id": team,
             "possession": 5, "possession_team_id": 1, "location": [110.0, 40.0], "match_id": 1}
        r.update(extra)
        rows.append(r)
    return pd.DataFrame(rows)


CORNER = {"pass_type": "Corner", "location": [120.0, 0.1], "pass_end_location": [114.0, 38.0],
          "pass_length": 38.0, "pass_height": "High Pass", "pass_technique": "Inswinging"}
MATCH_ROW = {"competition_id": 1, "season_id": 1, "home_team": "A", "away_team": "B",
             "home_team_id": 1, "away_team_id": 2}


def test_foul_before_touch_is_stoppage_even_with_unknown_outcome():
    from p6a.corners import corners_for_match
    ev = _match([(0, 1, "Pass", {**CORNER, "pass_outcome": "Unknown"}),
                 (2, 1, "Ball Receipt*", {"ball_receipt_outcome": "Incomplete"}),
                 (2, 1, "Foul Committed", {}), (2, 2, "Foul Won", {}),
                 (30, 2, "Pass", {"pass_type": "Free Kick"})])
    row = corners_for_match(ev, MATCH_ROW)[0]
    assert row["fc_type"] == "stoppage" and row["stoppage_detail"] == "Foul Committed|attacking"
    assert row["fc_won"] is None


def test_foul_with_advantage_does_not_stop_play():
    from p6a.corners import corners_for_match
    ev = _match([(0, 1, "Pass", CORNER),
                 (1.5, 1, "Foul Committed", {"foul_committed_advantage": True}),
                 (1.5, 2, "Foul Won", {"foul_won_advantage": True}),
                 (1.8, 2, "Clearance", {})])
    row = corners_for_match(ev, MATCH_ROW)[0]
    assert (row["fc_type"], row["fc_team"]) == ("Clearance", "defending")


def test_restart_pass_is_stoppage_not_first_contact():
    from p6a.corners import corners_for_match
    ev = _match([(0, 1, "Pass", {**CORNER, "pass_outcome": "Incomplete"}),
                 (25, 2, "Pass", {"pass_type": "Free Kick"})])
    row = corners_for_match(ev, MATCH_ROW)[0]
    assert row["fc_type"] == "stoppage" and row["stoppage_detail"] == "restart Free Kick|defending"
