from p6a import coords


def test_corner_side():
    assert coords.corner_needs_flip([120.0, 80.0])
    assert not coords.corner_needs_flip([120.0, 0.1])


def test_flip_y_moves_far_flag_to_y0():
    assert coords.flip_y([120.0, 80.0], True) == [120.0, 0.0]
    assert coords.flip_y([110.0, 30.0], True) == [110.0, 50.0]
    assert coords.flip_y([110.0, 30.0], False) == [110.0, 30.0]


def test_near_post_is_y36_after_flip():
    # corner from the y = 80 flag: its near post is y = 44, which must become 36
    assert coords.flip_y([120.0, 44.0], True)[1] == 36.0


def test_flip_keeps_z_and_handles_missing():
    assert coords.flip_y([120.0, 38.0, 1.5], True) == [120.0, 42.0, 1.5]
    assert coords.flip_y(None, True) is None
    assert coords.flip_y(float("nan"), True) is None


def test_defending_event_rotated_into_attacking_frame():
    # a clearance recorded at (5, 40) by the defenders is at (115, 40) for the attackers
    assert coords.to_attacking_frame([5.0, 30.0], made_by_attacking_team=False) == [115.0, 50.0]
    assert coords.to_attacking_frame([5.0, 30.0], made_by_attacking_team=True) == [5.0, 30.0]
    # both steps together
    assert coords.normalise_event_location([5.0, 30.0], False, flip=True) == [115.0, 30.0]


def test_polygon_flip():
    poly = [100.0, 10.0, 120.0, 10.0, 120.0, 70.0]
    assert coords.flip_polygon(poly, True) == [100.0, 70.0, 120.0, 70.0, 120.0, 10.0]
    assert coords.polygon_points([1, 2, 3, 4]) == [(1, 2), (3, 4)]
