# EC3 results: static 360 corner setups

2,273 corners whose 360 frame shows at least 80% of the box. Two representations from the same player points: zone counts (16 features) and a smoothed density grid (2-yd cells, sigma 2 yd, 930 cells, PCA to 20 components).

## Choosing k

Silhouette is highest at k = 2 and falls with k; BIC improves with every added component; neither picks an interior k. We therefore use the largest k whose clusters are stable (mean bootstrap ARI >= 0.8): **k = 4 for zone counts**, k = 3 for the density grid.

| representation | k | kmeans_silhouette | gmm_bic | bootstrap_ari_mean | bootstrap_ari_p05 | kmeans_vs_gmm_ari |
|---|---|---|---|---|---|---|
| zone counts | 2 | 0.179 | 79748.029 | 0.934 | 0.847 | 0.362 |
| zone counts | 3 | 0.164 | 75579.314 | 0.898 | 0.810 | 0.109 |
| zone counts | 4 | 0.130 | 74934.824 | 0.834 | 0.668 | 0.111 |
| zone counts | 5 | 0.122 | 71802.984 | 0.751 | 0.491 | 0.197 |
| zone counts | 6 | 0.122 | 69094.431 | 0.593 | 0.411 | 0.114 |
| zone counts | 7 | 0.114 | 65294.895 | 0.768 | 0.534 | 0.080 |
| zone counts | 8 | 0.109 | 65028.937 | 0.667 | 0.490 | 0.090 |
| zone counts | 9 | 0.107 | 64310.806 | 0.719 | 0.581 | 0.081 |
| zone counts | 10 | 0.105 | 63234.332 | 0.613 | 0.499 | 0.065 |
| density grid (PCA 20, 72% variance) | 2 | 0.160 | -35605.820 | 0.916 | 0.812 | 0.640 |
| density grid (PCA 20, 72% variance) | 3 | 0.128 | -35124.336 | 0.820 | 0.531 | 0.549 |
| density grid (PCA 20, 72% variance) | 4 | 0.112 | -34106.422 | 0.625 | 0.352 | 0.368 |
| density grid (PCA 20, 72% variance) | 5 | 0.109 | -32711.790 | 0.800 | 0.525 | 0.362 |
| density grid (PCA 20, 72% variance) | 6 | 0.100 | -31271.625 | 0.630 | 0.443 | 0.454 |
| density grid (PCA 20, 72% variance) | 7 | 0.096 | -29881.258 | 0.682 | 0.371 | 0.356 |
| density grid (PCA 20, 72% variance) | 8 | 0.091 | -28362.919 | 0.558 | 0.417 | 0.388 |
| density grid (PCA 20, 72% variance) | 9 | 0.089 | -26796.108 | 0.594 | 0.435 | 0.357 |
| density grid (PCA 20, 72% variance) | 10 | 0.088 | -25319.040 | 0.559 | 0.432 | 0.338 |

## Agreement between representations and methods (adjusted Rand index)

| comparison | ari |
|---|---|
| zone K-Means vs grid K-Means (k = 4) | 0.306 |
| zone K-Means vs grid K-Means (grid's own k = 3) | 0.274 |
| zone K-Means vs zone GMM (k = 4) | 0.111 |
| grid K-Means vs grid GMM (k = 4) | 0.367 |

Share of each density-grid cluster's corners in each zone setup:

| grid_cluster | crowded_goalmouth | penalty_spot_pack | spread_to_far_side | starting_deep |
|---|---|---|---|---|
| 0 | 0.015 | 0.174 | 0.180 | 0.631 |
| 1 | 0.002 | 0.667 | 0.100 | 0.232 |
| 2 | 0.042 | 0.295 | 0.633 | 0.031 |
| 3 | 0.721 | 0.000 | 0.274 | 0.005 |

## The zone-count setups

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
| fc_won (no short corners) | 12.250 | 3 | 0.007 | 0.311 | 0.383 | 0.338 | 0.431 |

## Focal clubs vs their own opponents in the same matches

Chi-square of setup shares (focal club's corners vs its opponents' corners, same competition-season):

| team | season | focal_corners | opponent_corners | chi2 | df | p | focal_crowded_goalmouth | focal_penalty_spot_pack | focal_spread_to_far_side | focal_starting_deep | opponents_crowded_goalmouth | opponents_penalty_spot_pack | opponents_spread_to_far_side | opponents_starting_deep |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bayer Leverkusen | 2023/2024 | 146 | 95 | 19.430 | 3 | 0.000 | 0.199 | 0.308 | 0.363 | 0.130 | 0.021 | 0.411 | 0.337 | 0.232 |
| Barcelona | 2020/2021 | 141 | 100 | 9.043 | 3 | 0.029 | 0.021 | 0.454 | 0.270 | 0.255 | 0.040 | 0.310 | 0.230 | 0.420 |
| Paris Saint-Germain | 2021/2022 | 65 | 57 | 3.107 | 3 | 0.375 | 0.031 | 0.338 | 0.400 | 0.231 | 0.018 | 0.456 | 0.263 | 0.263 |
| Paris Saint-Germain | 2022/2023 | 79 | 62 | 14.040 | 3 | 0.003 | 0.013 | 0.494 | 0.241 | 0.253 | 0.016 | 0.387 | 0.516 | 0.081 |

Wasserstein-1 distance (yards) between the attacker densities of the focal club's corners and its opponents' corners; permutation null pools both groups and keeps the focal size (1000 draws):

| team | season | focal_corners | opponent_corners | w1_yards | null_mean | null_p95 | p_perm |
|---|---|---|---|---|---|---|---|
| Bayer Leverkusen | 2023/2024 | 146 | 95 | 2.137 | 0.590 | 0.859 | 0.001 |
| Barcelona | 2020/2021 | 141 | 100 | 2.435 | 0.701 | 1.046 | 0.001 |
| Paris Saint-Germain | 2021/2022 | 65 | 57 | 1.809 | 1.063 | 1.590 | 0.019 |
| Paris Saint-Germain | 2022/2023 | 79 | 62 | 2.259 | 0.836 | 1.226 | 0.001 |

Pairwise distances between the focal club-seasons' attacker densities (yards, descriptive):

|  | Bayer Leverkusen 2023/2024 | Barcelona 2020/2021 | Paris Saint-Germain 2021/2022 | Paris Saint-Germain 2022/2023 |
|---|---|---|---|---|
| Bayer Leverkusen 2023/2024 | 0.000 | 2.360 | 2.590 | 2.560 |
| Barcelona 2020/2021 | 2.360 | 0.000 | 1.310 | 3.160 |
| Paris Saint-Germain 2021/2022 | 2.590 | 1.310 | 0.000 | 2.690 |
| Paris Saint-Germain 2022/2023 | 2.560 | 3.160 | 2.690 | 0.000 |

## Extension: corner-to-corner optimal transport

W1(attackers) + W1(defenders) between freeze frames for a random sample of 1000 corners; k-medoids on the distance matrix (average linkage only split off single outlier frames), compared with the zone and grid clusterings on the same corners.

| k | silhouette_precomputed | smallest_cluster | ari_vs_zone | ari_vs_grid |
|---|---|---|---|---|
| 2 | 0.220 | 399 | 0.004 | 0.003 |
| 3 | 0.112 | 293 | 0.084 | 0.111 |
| 4 | 0.098 | 202 | 0.116 | 0.151 |
| 5 | 0.085 | 176 | 0.087 | 0.117 |
| 6 | 0.061 | 139 | 0.075 | 0.103 |
| 7 | 0.059 | 46 | 0.061 | 0.076 |
| 8 | 0.048 | 46 | 0.071 | 0.087 |
| 9 | 0.045 | 54 | 0.065 | 0.110 |
| 10 | 0.044 | 51 | 0.077 | 0.114 |

Mean OT distance between corners of the same zone setup 12.52 yd vs different setups 13.73 yd.

## Robustness

Refit on the 1,602 corners with >= 90% of the box visible: ARI with the main clustering 0.94.
