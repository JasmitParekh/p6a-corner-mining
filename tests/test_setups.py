from p6a.setups import zone_of


def test_zone_boundaries():
    assert zone_of(118, 30) == "six_near"
    assert zone_of(118, 36) == "six_centre"        # y = 36 is central, as in the end-zone rule
    assert zone_of(118, 44) == "six_centre"
    assert zone_of(118, 50) == "six_far"
    assert zone_of(110, 40) == "box_centre"
    assert zone_of(114, 40) == "six_centre"        # x = 114 belongs to the six-yard depth
    assert zone_of(105, 60) == "top_of_box"
    assert zone_of(110, 5) == "outside_box"        # short-corner area near the flag
    assert zone_of(70, 40) is None                 # far away: not counted
