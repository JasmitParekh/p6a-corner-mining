# EC3 results: static 360 corner setups

2,273 corners with a 360 frame showing at least 80% of the box; 16 features (attackers and defenders in 8 zones). K-Means on raw counts; k = 4 (largest k with mean bootstrap ARI >= 0.8).

## Choosing k

| k | silhouette | gmm_diag_bic | bootstrap_ari_mean | bootstrap_ari_p05 | kmeans_vs_gmm_ari | smallest_cluster |
|---|---|---|---|---|---|---|
| 2 | 0.179 | 79748.029 | 0.934 | 0.847 | 0.362 | 858 |
| 3 | 0.164 | 75579.314 | 0.898 | 0.810 | 0.109 | 546 |
| 4 | 0.130 | 74934.824 | 0.834 | 0.668 | 0.111 | 323 |
| 5 | 0.122 | 71802.984 | 0.751 | 0.491 | 0.197 | 330 |
| 6 | 0.122 | 69094.431 | 0.593 | 0.411 | 0.114 | 298 |
| 7 | 0.114 | 65294.895 | 0.768 | 0.534 | 0.080 | 251 |
| 8 | 0.109 | 65028.937 | 0.667 | 0.490 | 0.090 | 203 |
| 9 | 0.107 | 64310.806 | 0.719 | 0.581 | 0.081 | 188 |
| 10 | 0.105 | 63234.332 | 0.613 | 0.499 | 0.065 | 181 |

## The setups

| setup | n | share | attackers_in_box | defenders_in_box | defenders_six_yard | shot_rate | xg_per_corner | first_contact_won | share_short |
|---|---|---|---|---|---|---|---|---|---|
| spread_to_far_side | 766 | 0.337 | 5.505 | 9.005 | 4.858 | 0.315 | 0.038 | 0.398 | 0.089 |
| starting_deep | 461 | 0.203 | 5.148 | 8.568 | 2.774 | 0.351 | 0.030 | 0.560 | 0.217 |
| crowded_goalmouth | 323 | 0.142 | 5.963 | 9.276 | 6.601 | 0.344 | 0.043 | 0.339 | 0.037 |
| penalty_spot_pack | 723 | 0.318 | 5.390 | 8.795 | 3.028 | 0.333 | 0.035 | 0.449 | 0.105 |

## Do setups differ in outcome? (GEE by match, joint Wald test)

| outcome | wald_chi2 | df | p | mean_crowded_goalmouth | mean_penalty_spot_pack | mean_spread_to_far_side | mean_starting_deep |
|---|---|---|---|---|---|---|---|
| shot_10s | 1.775 | 3 | 0.621 | 0.344 | 0.333 | 0.315 | 0.351 |
| fc_won | 40.123 | 3 | 0.000 | 0.339 | 0.449 | 0.398 | 0.560 |
| xg_10s | 5.155 | 3 | 0.161 | 0.043 | 0.035 | 0.038 | 0.030 |

## Focal club-seasons: share of each setup

| team | season | role | crowded_goalmouth | penalty_spot_pack | spread_to_far_side | starting_deep |
|---|---|---|---|---|---|---|
| Barcelona | 2020/2021 | attacking | 0.021 | 0.454 | 0.270 | 0.255 |
| Barcelona | 2020/2021 | defending | 0.040 | 0.310 | 0.230 | 0.420 |
| Bayer Leverkusen | 2023/2024 | attacking | 0.199 | 0.308 | 0.363 | 0.130 |
| Bayer Leverkusen | 2023/2024 | defending | 0.021 | 0.411 | 0.337 | 0.232 |
| Paris Saint-Germain | 2021/2022 | attacking | 0.031 | 0.338 | 0.400 | 0.231 |
| Paris Saint-Germain | 2021/2022 | defending | 0.018 | 0.456 | 0.263 | 0.263 |
| Paris Saint-Germain | 2022/2023 | attacking | 0.013 | 0.494 | 0.241 | 0.253 |
| Paris Saint-Germain | 2022/2023 | defending | 0.016 | 0.387 | 0.516 | 0.081 |

Chi-square tests against all corners not involving the club:

| team | season | role | n | chi2 | df | p |
|---|---|---|---|---|---|---|
| Bayer Leverkusen | 2023/2024 | attacking | 146 | 7.080 | 3 | 0.069 |
| Bayer Leverkusen | 2023/2024 | defending | 95 | 12.775 | 3 | 0.005 |
| Barcelona | 2020/2021 | attacking | 141 | 30.238 | 3 | 0.000 |
| Barcelona | 2020/2021 | defending | 100 | 37.917 | 3 | 0.000 |
| Paris Saint-Germain | 2021/2022 | attacking | 65 | 7.907 | 3 | 0.048 |
| Paris Saint-Germain | 2021/2022 | defending | 57 | 13.121 | 3 | 0.004 |
| Paris Saint-Germain | 2022/2023 | attacking | 79 | 22.312 | 3 | 0.000 |
| Paris Saint-Germain | 2022/2023 | defending | 62 | 19.459 | 3 | 0.000 |

## Robustness

Refitting on the 1,602 corners with >= 90% of the box visible: adjusted Rand index with the main clustering 0.94.

## Extension: optimal transport

Wasserstein-1 distance (yards) between a club's attacker positions and those in all tournament corners; null = random tournament subsets of the same size (200 draws).

| team | season | corners | w1_yards | null_mean | null_p95 | p_perm |
|---|---|---|---|---|---|---|
| Bayer Leverkusen | 2023/2024 | 146 | 1.565 | 0.648 | 0.877 | 0.005 |
| Barcelona | 2020/2021 | 141 | 2.585 | 0.652 | 0.893 | 0.005 |
| Paris Saint-Germain | 2021/2022 | 65 | 2.798 | 0.909 | 1.253 | 0.005 |
| Paris Saint-Germain | 2022/2023 | 79 | 1.730 | 0.829 | 1.099 | 0.005 |

Pairwise distances between the focal club-seasons (yards):

|  | Bayer Leverkusen 2023/2024 | Barcelona 2020/2021 | Paris Saint-Germain 2021/2022 | Paris Saint-Germain 2022/2023 |
|---|---|---|---|---|
| Bayer Leverkusen 2023/2024 | 0.000 | 2.530 | 2.750 | 2.510 |
| Barcelona 2020/2021 | 2.530 | 0.000 | 1.090 | 2.860 |
| Paris Saint-Germain 2021/2022 | 2.750 | 1.090 | 0.000 | 3.000 |
| Paris Saint-Germain 2022/2023 | 2.510 | 2.860 | 3.000 | 0.000 |
