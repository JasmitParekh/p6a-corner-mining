# Data completeness audit (EC1)

Generated 2026-11-21 by `scripts/build_audit.py` from `data/processed/corners_full.parquet`.

**80 competition-seasons, 3,961 matches, 38,799 corners, 2,468 with a 360 frame.**

## By group

| group | competition_seasons | matches | corners | corners_with_360 | corners_per_match |
|---|---|---|---|---|---|
| full_league | 12 | 2,641 | 26,143 | 0 | 9.90 |
| single_club | 20 | 643 | 6,244 | 766 | 9.71 |
| tournament | 48 | 677 | 6,412 | 1,702 | 9.47 |
| total | 80 | 3,961 | 38,799 | 2,468 | 9.80 |

## Where between-team tests can run (full league seasons)

| competition | season | gender | n_teams | n_matches | corners | corners_per_team_min | corners_per_team_median | corners_per_team_max |
|---|---|---|---|---|---|---|---|---|
| FA Women's Super League | 2018/2019 | female | 11 | 107 | 975 | 30 | 81 | 163 |
| FA Women's Super League | 2020/2021 | female | 12 | 131 | 1,244 | 52 | 96 | 171 |
| FA Women's Super League | 2023/2024 | female | 12 | 132 | 1,307 | 59 | 99 | 193 |
| Frauen Bundesliga | 2023/2024 | female | 12 | 132 | 1,241 | 45 | 111 | 142 |
| Indian Super league | 2021/2022 | male | 11 | 115 | 1,117 | 73 | 104 | 141 |
| La Liga | 2015/2016 | male | 20 | 380 | 3,841 | 146 | 188 | 257 |
| Liga F | 2023/2024 | female | 16 | 240 | 2,151 | 80 | 123 | 285 |
| Ligue 1 | 2015/2016 | male | 20 | 377 | 3,588 | 130 | 178 | 223 |
| NWSL | 2023 | female | 12 | 137 | 1,360 | 92 | 104.50 | 164 |
| Premier League | 2015/2016 | male | 20 | 380 | 4,107 | 153 | 218.50 | 266 |
| Serie A | 2015/2016 | male | 20 | 380 | 3,939 | 156 | 193.50 | 243 |
| Serie A Women | 2023/2024 | female | 10 | 130 | 1,273 | 82 | 107 | 195 |

## Focal club-seasons with 360 (team-level setup profiles)

| competition | season | focal_team | n_matches | corners | corners_with_360 |
|---|---|---|---|---|---|
| 1. Bundesliga | 2023/2024 | Bayer Leverkusen | 34 | 348 | 245 |
| La Liga | 2020/2021 | Barcelona | 35 | 329 | 250 |
| Ligue 1 | 2021/2022 | Paris Saint-Germain | 26 | 223 | 126 |
| Ligue 1 | 2022/2023 | Paris Saint-Germain | 32 | 288 | 145 |

## 360 coverage

`frames_missing`: matches with no 360 file at StatsBomb. `frames_corrupt`: file exists but is unreadable.

| competition | season | group | n_matches | frames_files | frames_missing | frames_corrupt | corners | corners_with_360 | share_corners_with_360 |
|---|---|---|---|---|---|---|---|---|---|
| 1. Bundesliga | 2023/2024 | single_club | 34 | 34 | 0 | 0 | 348 | 245 | 0.70 |
| La Liga | 2020/2021 | single_club | 35 | 35 | 0 | 0 | 329 | 250 | 0.76 |
| Ligue 1 | 2021/2022 | single_club | 26 | 26 | 0 | 0 | 223 | 126 | 0.56 |
| Ligue 1 | 2022/2023 | single_club | 32 | 32 | 0 | 0 | 288 | 145 | 0.50 |
| African Cup of Nations | 2023 | tournament | 52 | 1 | 51 | 0 | 460 | 0 | 0 |
| FIFA World Cup | 2022 | tournament | 64 | 64 | 0 | 0 | 569 | 300 | 0.53 |
| Major League Soccer | 2023 | tournament | 6 | 6 | 0 | 0 | 57 | 25 | 0.44 |
| UEFA Euro | 2020 | tournament | 51 | 51 | 0 | 0 | 461 | 258 | 0.56 |
| UEFA Euro | 2024 | tournament | 51 | 51 | 0 | 0 | 508 | 288 | 0.57 |
| UEFA Women's Euro | 2022 | tournament | 31 | 30 | 0 | 1 | 327 | 230 | 0.70 |
| UEFA Women's Euro | 2025 | tournament | 31 | 31 | 0 | 0 | 305 | 195 | 0.64 |
| Women's World Cup | 2023 | tournament | 64 | 64 | 0 | 0 | 602 | 406 | 0.67 |
| ALL | ALL | all | 477 | 425 | 51 | 1 | 4,477 | 2,468 | 0.55 |

## Missing values (all corners)

| field | missing | percent |
|---|---|---|
| pass_height | 0 | 0 |
| body_part | 0 | 0 |
| technique | 8,656 | 22.31 |
| end_location | 0 | 0 |
| pass_length | 0 | 0 |

## Missing technique label = ground pass?

8,656 corners have no technique label: 7,227 are Ground Pass and 1,429 are aerial. 

* In the 69 competition-seasons where the provider records the swing label (at least 95% of aerial corners labelled), 36,831 corners, the rule holds for all but 1 corner(s) (Liga F 2023/2024: 1).
* In 11 competition-seasons (1,968 corners) the label is essentially never recorded, so the missingness there is a gap in the older data, not the structural rule:

| competition | season | group | corners | aerial_corners | aerial_without_technique | aerial_labelled_share |
|---|---|---|---|---|---|---|
| FA Women's Super League | 2018/2019 | full_league | 975 | 805 | 593 | 0.26 |
| FIFA World Cup | 2018 | tournament | 579 | 472 | 472 | 0 |
| NWSL | 2018 | tournament | 318 | 284 | 284 | 0 |
| Champions League | 2011/2012 | tournament | 21 | 18 | 18 | 0 |
| Champions League | 2013/2014 | tournament | 18 | 17 | 17 | 0 |
| Champions League | 2014/2015 | tournament | 14 | 10 | 10 | 0 |
| Champions League | 2012/2013 | tournament | 14 | 14 | 14 | 0 |
| Champions League | 2015/2016 | tournament | 13 | 12 | 12 | 0 |
| Champions League | 2009/2010 | tournament | 8 | 5 | 5 | 0 |
| Champions League | 2010/2011 | tournament | 6 | 1 | 1 | 0 |
| Champions League | 2016/2017 | tournament | 2 | 2 | 2 | 0 |

Aerial corners without a label are assigned `unknown` (kept in outcome rates, excluded from delivery-mix tests). `use_delivery_mix_tests` in `02_competition_seasons.csv` is False for the seasons above.
