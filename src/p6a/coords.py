"""Coordinate normalisation shared by the event pipeline and the 360 work.

Use these functions everywhere; do not write a second copy.

StatsBomb conventions this relies on
------------------------------------
* Every event location is given from the point of view of the team that made
  the event, attacking toward x = 120.
* 360 freeze-frame locations are given in the same frame as the event they
  belong to (for a corner: the corner-taking team attacks toward x = 120).

So for a corner we do two things:

1. ``to_attacking_frame``: an event made by the *defending* team (a clearance,
   a keeper catch) is mirrored (x -> 120 - x, y -> 80 - y) so it is expressed
   from the corner-taking team's point of view.
2. ``flip_y``: if the corner was taken from the y > 40 flag, reflect the
   across-pitch coordinate (y -> 80 - y). Afterwards every corner is taken from
   the y = 0 flag and the near post is always at y = 36.

Step 2 applies to the corner pass, every later event, the 360 player
positions and the 360 visible-area polygon alike.
"""

from __future__ import annotations

import math
from typing import Sequence

from .config import HALF_WIDTH, PITCH_LENGTH, PITCH_WIDTH

Point = tuple[float, float]


def _is_missing(loc) -> bool:
    if loc is None:
        return True
    if isinstance(loc, float) and math.isnan(loc):
        return True
    try:
        return len(loc) < 2
    except TypeError:
        return True


def corner_needs_flip(corner_location) -> bool:
    """True if the corner was taken from the y > 40 side of the pitch."""
    if _is_missing(corner_location):
        raise ValueError("corner has no location, cannot decide its side")
    return float(corner_location[1]) > HALF_WIDTH


def flip_y(loc, flip: bool):
    """Reflect y -> 80 - y when ``flip`` is True. Missing locations pass through as None.

    Keeps any extra elements (e.g. the z of a shot end location) unchanged.
    """
    if _is_missing(loc):
        return None
    out = [float(v) for v in loc]
    if flip:
        out[1] = PITCH_WIDTH - out[1]
    return out


def to_attacking_frame(loc, made_by_attacking_team: bool):
    """Express an event location from the corner-taking team's point of view.

    Locations of events made by the defending team are rotated 180 degrees.
    """
    if _is_missing(loc):
        return None
    out = [float(v) for v in loc]
    if not made_by_attacking_team:
        out[0] = PITCH_LENGTH - out[0]
        out[1] = PITCH_WIDTH - out[1]
    return out


def normalise_event_location(loc, made_by_attacking_team: bool, flip: bool):
    """Both steps in the right order: attacking frame first, then the side flip."""
    return flip_y(to_attacking_frame(loc, made_by_attacking_team), flip)


def flip_polygon(flat_coords: Sequence[float] | None, flip: bool):
    """Flip a 360 visible-area polygon.

    StatsBomb stores it as a flat list [x1, y1, x2, y2, ...]. Returns the same
    flat layout, or None if the polygon is missing.
    """
    if flat_coords is None or (isinstance(flat_coords, float) and math.isnan(flat_coords)):
        return None
    coords = [float(v) for v in flat_coords]
    if len(coords) % 2:
        raise ValueError("visible_area must have an even number of values")
    if flip:
        coords[1::2] = [PITCH_WIDTH - y for y in coords[1::2]]
    return coords


def polygon_points(flat_coords: Sequence[float]) -> list[Point]:
    """[x1, y1, x2, y2, ...] -> [(x1, y1), (x2, y2), ...] (handy for shapely)."""
    return list(zip(flat_coords[0::2], flat_coords[1::2]))
