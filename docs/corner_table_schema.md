# Corner table: column list

One row per corner kick. Built by `p6a.corners.build_corner_table`.

| Version | File | Status |
|---|---|---|
| v0 (sample) | `data/processed/corners_sample.parquet` | Euro 2024 + Premier League 2015/16 (superseded). |
| v1 | `data/processed/corners_v1.parquet` | Full corpus, 38,799 corners, with 360 frame features (superseded). |
| v2 | `data/processed/corners_v2.parquet` | After the 100-corner manual check: adds `stoppage`. **Frozen Nov 30 (commit `9be9c0c`). All results use this.** |

**The column names below are the contract.** Write your code against these names and it will run on v1 and v2 unchanged. If you need a new column, ask Jasmit before Nov 25.

All coordinates are StatsBomb yards (120 × 80), **already normalised**: the corner-taking team attacks toward x = 120, and every corner is taken from the y = 0 flag, so the near post is always y = 36 and the far post y = 44.

## Identifiers and context

| Column | Type | Meaning |
|---|---|---|
| `competition_id`, `season_id` | int | StatsBomb ids. Group by these for "within a competition-season". |
| `competition`, `season` | str | Readable names, e.g. "Premier League", "2015/2016" (from the competitions list, no country prefix). |
| `group` | str | `full_league`, `single_club` or `tournament` (full-corpus table only; see `p6a.catalog`). |
| `match_id` | int | Match. **Use this as the cluster for bootstraps and GEE.** |
| `match_date` | str | YYYY-MM-DD. |
| `corner_id` | str | Event UUID of the corner pass. Joins to the 360 frames (`frames.id`). |
| `possession` | int | StatsBomb possession number within the match. |
| `period`, `minute`, `second` | int | Clock at the kick. |
| `kick_time_s` | float | Seconds since the start of the period. |
| `team`, `team_id` | str, int | Corner-taking (attacking) team. The name is the one in the match list, so each team has one name per season. |
| `opponent`, `opponent_id` | str, int | Defending team. |
| `is_home` | bool | True if `team` is the home team. |
| `player` | str | Corner taker. |

## Delivery

| Column | Type | Meaning |
|---|---|---|
| `flipped` | bool | True if the corner was taken from the y > 40 flag and was reflected. |
| `start_x`, `start_y` | float | Kick location (≈ 120, 0 after flipping). |
| `end_x`, `end_y` | float | Pass end location; NaN if missing. |
| `pass_length` | float | Yards. |
| `pass_height` | str | Ground Pass / Low Pass / High Pass (provider). |
| `body_part` | str | Right Foot / Left Foot / ... (provider). |
| `technique_raw` | str | Provider swing label (Inswinging / Outswinging / Straight), missing for ground balls. |
| `pass_outcome` | str | Provider pass outcome; missing means completed. |
| `pass_recipient` | str | Intended / actual receiver. |
| `delivery_category` | str | `in_swinging`, `out_swinging`, `straight`, `short`, `driven_ground`, `unknown` (rules below). |
| `end_zone` | str | `near_post`, `goalmouth`, `penalty_spot`, `far_post`, `top_of_box`, `short_outside`, `unknown` (rules below). |

## First contact

The first on-ball event after the corner pass (same for every outcome rule).

| Column | Type | Meaning |
|---|---|---|
| `fc_type` | str | Event type of the first contact (Ball Receipt*, Clearance, Goal Keeper, ...); `out_of_play` if the pass went out or was offside; `stoppage` if play was stopped or restarted before anyone touched the ball; missing if none was found. |
| `stoppage_detail` | str | For `stoppage`: what stopped play and by which side, e.g. `Foul Committed|attacking`, `restart Free Kick|defending`. |
| `fc_team` | str | `attacking` or `defending`. |
| `fc_won` | nullable bool | True if the attacking team got first contact. Missing for `out_of_play`. |
| `fc_x`, `fc_y` | float | Location of the first contact in the normalised frame. |
| `fc_delay_s` | float | Seconds from the kick to the first contact. |

## Outcomes, under four chain rules

Suffix `_10s` is the **primary rule**; `_5s`, `_15s` and `_poss` are the sensitivity versions.

| Column | Type | Meaning |
|---|---|---|
| `n_shots_<r>` | int | Shots by the attacking team in the chain. |
| `shot_<r>` | bool | At least one shot. |
| `xg_<r>` | float | Sum of provider `shot_statsbomb_xg` over those shots (0 if no shot). |
| `goal_<r>` | bool | A goal by the attacking team (including an opponent own goal). |

`<r>` is one of `5s`, `10s`, `15s`, `poss`.

## 360

From the freeze frame of the corner kick (missing or 0 when there is none).

| Column | Type | Meaning |
|---|---|---|
| `has_360` | bool | A 360 freeze frame exists for this corner. |
| `n_360_players` | int | Players in the frame. |
| `n_360_attackers`, `n_360_defenders` | int | Players of the corner-taking side (taker included) and of the defending side. |
| `attackers_in_box`, `defenders_in_box` | int | Of those, how many stand in the penalty area (102 ≤ x ≤ 120, 18 ≤ y ≤ 62). |
| `defending_keeper_visible` | bool | The defending goalkeeper is in the frame. |
| `visible_box_share` | float | Share (0–1) of the penalty area inside the frame's visible-area polygon. The usability cut-off is applied in the 360 analysis, not here. |

## Rules, as coded

**Teams are matched by id, not name.** StatsBomb sometimes spells one team two ways in different files (in FA WSL 2020/21 Aston Villa's corners are "Aston Villa" in the events but "Aston Villa W" in the match list, both id 2647; six competition-seasons are affected). Group by `team_id` if you can; `team` is already made consistent.

**Side flip.** `p6a.coords`: defending-team events are first rotated into the attacking team's frame (x → 120 − x, y → 80 − y); then, for corners from the y > 40 flag, y → 80 − y. The 360 player positions and the visible-area polygon get the same side flip (`coords.flip_y`, `coords.flip_polygon`). The 360 positions are already in the attacking team's frame (checked: the defending keeper sits at x ≈ 118).

**Technique label coverage.** In 11 older competition-seasons (FA WSL 2018/19, FIFA World Cup 2018, NWSL 2018 and the Champions League finals 2009–2017) the provider does not record the swing label, so aerial corners there are `unknown`. Use `use_delivery_mix_tests` in `outputs/audit/02_competition_seasons.csv` before testing delivery mix.

**Delivery category**, in this order:
1. `short` if `pass_length` < 15 yards.
2. `short` if there is no swing label and the ball ends outside the box.
3. The provider swing label if there is one.
4. `driven_ground` if there is no label and `pass_height` is Ground Pass.
5. Otherwise `unknown`.

*To confirm as a team:* a labelled aerial corner that is overhit outside the box keeps its swing label (it is not called short).

**End zone**, in the fixed order of the proposal: missing end → `unknown`; x clipped to 120; length < 15 or outside 102 ≤ x ≤ 120, 18 ≤ y ≤ 62 → `short_outside`; then `top_of_box` (102 ≤ x < 108), `near_post` (x ≥ 108, y < 36), `far_post` (x ≥ 108, y > 44), `goalmouth` (x ≥ 114, 36 ≤ y ≤ 44), `penalty_spot` (108 ≤ x < 114, 36 ≤ y ≤ 44).

**Time-window chains (5 s, 10 s, 15 s).** Events in the same period after the kick, within the window, stopping at the first event where the defending team has possession (`possession_team` changes to the opponent). **Full possession:** all events with the corner's possession number.

**First contact** skips non-ball events (pressure, substitutions, ...), failed ball receipts, and the losing side of an aerial duel. If play stops before any touch (a foul without advantage, offside, end of half) or the next event restarts play (free kick, throw-in, goal kick), it is `stoppage`. The pass outcome *Unknown* is not treated as out of play: 93% of such corners end in a foul (found in the manual check, corner 27).

## Sample numbers (v0, for checking your code)

| | Euro 2024 | Premier League 2015/16 |
|---|---|---|
| Matches | 51 | 380 |
| Corners | 508 | 4,107 |
| Corners with 360 | 288 | 0 |

Across both: 29.7% of corners have a shot within 10 s (35.9% over the full possession). Every corner without a technique label is a Ground Pass (780 of 780), which supports the proposal's claim that the missingness is structural.
