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
