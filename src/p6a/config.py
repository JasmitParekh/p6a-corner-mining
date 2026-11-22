"""Shared constants: paths, pitch geometry and the sample competitions.

Every module imports its numbers from here, so a rule changes in one place.
All pitch numbers are StatsBomb yards (120 x 80 pitch).
"""

from pathlib import Path

# ---------------------------------------------------------------- paths
REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
OUTPUTS_DIR = REPO_ROOT / "outputs"
AUDIT_DIR = OUTPUTS_DIR / "audit"

# ---------------------------------------------------------------- pitch geometry
PITCH_LENGTH = 120.0
PITCH_WIDTH = 80.0
HALF_WIDTH = PITCH_WIDTH / 2          # 40: corners from y > 40 are flipped

GOAL_LINE_X = 120.0
NEAR_POST_Y = 36.0                    # after flipping, the near post is always y = 36
FAR_POST_Y = 44.0
PENALTY_SPOT_X = 108.0
SIX_YARD_X = 114.0

BOX_X_MIN = 102.0                     # penalty area: 102 <= x <= 120, 18 <= y <= 62
BOX_Y_MIN = 18.0
BOX_Y_MAX = 62.0

SHORT_PASS_MAX_LENGTH = 15.0          # pass_length < 15 yards counts as short

# ---------------------------------------------------------------- outcome windows
PRIMARY_WINDOW_S = 10                 # the primary 10-second chain rule
SENSITIVITY_WINDOWS_S = (5, 15)       # plus the full-possession version

# ---------------------------------------------------------------- sample data
# The sample both Om and Jayashree build on until the full table lands (Nov 25).
# (competition_id, season_id, label)
SAMPLE_COMPETITIONS = [
    (55, 282, "UEFA Euro 2024"),          # has 360 frames
    (2, 27, "Premier League 2015/16"),    # full league season, no 360
]
