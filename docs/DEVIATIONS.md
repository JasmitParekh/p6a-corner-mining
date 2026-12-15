# Where the implementation differs from the proposal, and why

The proposal ("New Project Proposal") is the specification. This file lists every
place where the code does something different, so the paper can state it plainly.
Items marked **fixed** were deviations found in review (Dec 2) and brought back in
line with the proposal.

## Step 1: data (EC1)

| Proposal | Implementation | Why |
|---|---|---|
| First contact = first on-ball event after the corner pass | Same, plus a `stoppage` value when play is stopped (foul without advantage, offside, end of half) or restarted (free kick, throw-in, goal kick) before any touch | Found in the 100-corner check (corner 27): the pass outcome *Unknown* was treated as "out of play", but 93% of such corners end in a foul. Corner table v2. |
| Visible-area check for 360 frames ("enough of the penalty box") | Cut-off: at least 80% of the box inside the visible-area polygon | Below 80% about 3 players per frame go missing (12.6 vs 15.3 counted in the box); above it the count is flat. Robustness at 90%: clusters agree (ARI 0.94). |

## Step 2: statistics (EC2)

| Proposal | Implementation | Why |
|---|---|---|
| Delivery mix: multinomial model with team and home terms, match-clustered errors | One logistic GEE per delivery category (in-swinging, out-swinging, short), same terms and clustering, each a team x metric test in the BH family | Gives a per-category effect for every team, which is what a signature names ("out-swinging on 73%"); a multinomial model has no single team test per category. The proposal's omnibus check (team x category chi-square of homogeneity, Monte Carlo p-value) is reported per season. |
| Chi-square Monte Carlo p-value "generated in the same way" as the match-level permutation | Team labels shuffled within opponent x venue strata (corner level) | Matches the stratified permutation; recorded here as a corner-level check. |
| Fisher's exact test and Wilson intervals as corner-level checks | Implemented (`p_fisher`, Wilson columns) | **fixed** |
| Permutation test with 10,000 label shuffles | 10,000 shuffles, within opponent x venue strata | **fixed** (was 2,000) |
| Goals reported descriptively, not tested | Goals are not in the test family; team goal rates with Wilson intervals in `goals_descriptive.csv` | **fixed** (goals had been tested) |
| Split-half: odd vs even matches, plus 1,000 random match-level splits as a check; condition (iii): same sign in both halves and in >= 80% of the 1,000 splits | Implemented exactly: reliability from odd/even (Spearman-Brown), 1,000 random splits of each team's matches reported as a check, condition (iii) uses both | **fixed** (was 200 random splits only). Note: one odd/even split is noisier than the average of 1,000 random splits; the 2 shot and 3 xG signatures come from seasons where odd/even passed 0.7 while the random-split reliability did not. |
| GEE with match-clustered sandwich errors, normal reference | Bias-reduced sandwich (Mancl-DeRouen); each team's z referred to a t distribution with (team's matches - 1) df; the normal-reference result is kept as a sensitivity check | The full-family calibration showed the normal reference too liberal in the extreme tail (p < 0.001 1.45 times too often), so 9.6-16.8% of null seasons had a BH rejection (10 of 12 seasons above q = 0.10, one exactly at it). With the t reference: 2.0-8.2%, all 12 seasons within q. All 126 signatures also hold under the normal reference (which finds 134). |
| Calibration: >= 500 null datasets from a fitted null model (opponent and home effects, match random effect, no team effect), complete pipeline | 500 null seasons per full league season, complete production family (every tested metric, one BH family). Nulls by stratified team-match block resampling: each team-match is replaced by a random team-match against the same opponent at the same venue | **fixed** (previous calibration covered two metrics with BH per metric). Block resampling keeps opponent/venue structure, within-team-match dependence and the dependence between metrics, which separate parametric models per metric cannot. It does not keep the dependence between the two teams' blocks of the same match. |
| Every team x metric pair tested with the model | Out-swinging share is **not testable** in Frauen Bundesliga 2023/24 and NWSL 2023 (24 team x metric pairs). These keep their rates, intervals and permutation p-value but leave the BH family, which has 999 tests | At least one team in each of these seasons took no out-swinging corners (complete separation), so the model has no finite estimate for it and, with sum coding, unreliable estimates for every other team. The pairs had been reported as "no clear difference" or with no p-value. Leaving them out changes no other decision: 173 rejections and 126 signatures before and after. Using the permutation p-value there instead would add 12 signatures; it was not done, because it would change the test after seeing the results. The calibration is computed on the same reduced family. |
| Calibration check: p-values about uniform (QQ plot), any-rejection share <= q | Both reported, with a Wilson interval for the any-rejection share | A Kolmogorov-Smirnov test is not used: with tens of thousands of p-values it flags negligible departures. |

## Step 3: 360 setups (EC3)

| Proposal | Implementation | Why |
|---|---|---|
| Tactical zones and a smoothed 2D density grid; zone counts of attackers and defenders as the feature vector | Both: zone counts (8 zones x 2 sides, the baseline) and a smoothed grid (2-yd cells, Gaussian sigma 2 yd, attackers and defenders as channels, PCA to 20 components), clustered separately and compared | **fixed** (only zone counts had been built). |
| K-Means and GMM; k chosen with silhouette and BIC | Both methods, both representations; silhouette and BIC reported for k = 2..10 | Silhouette is highest at k = 2 and falls; BIC keeps improving to k = 10, so neither picks an interior k. k is the largest with stable clusters (mean bootstrap ARI >= 0.8), which the proposal also requires. K-Means is the reported clustering; GMM agreement is reported. |
| Setup types (e.g. crowded six-yard box) | Four K-Means clusters, named by rules on their centroids | Silhouette is low (about 0.13) and K-Means and GMM disagree: setups form a continuum and the four types summarise it; they are not presented as natural, distinct routines. |
| Per-team setup distributions for the four focal club-seasons | Focal club's corners compared with its own opponents' corners in the same matches (chi-square) | **fixed** (the reference had pooled other competitions and seasons). |
| Optimal-transport extension: point-set distances between freeze frames, clusters compared with the grid baseline on the same corners | W1(attackers) + W1(defenders) between frames for a random sample of 1,000 corners, k-medoids clustering of the distance matrix, compared with zone and grid clusters on the same corners (ARI 0.12 and 0.15 at k = 4). In addition, a team-level Wasserstein test of focal vs opponents | **fixed** (only team-level distributions had been compared). Sampled because the full 2.6 million pairs take about 90 minutes. Average linkage was tried first and only split off single outlier frames. |
| Wasserstein permutation test | Null pools the focal and opponent corners and keeps the focal sample size (1,000 draws) | **fixed**: the earlier null compared random halves of the reference pool, not focal vs reference, so its p-values were invalid. |
