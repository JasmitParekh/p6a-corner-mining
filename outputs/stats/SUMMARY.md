# EC2 results: team differences and signatures

12 full league seasons, 999 team x metric tests; Benjamini-Hochberg q = 0.1 within each season. Signature = BH rejection + metric split-half reliability >= 0.7 + same direction in >= 80% of split halves + bootstrap interval excluding 0 and at most 2x |difference|.

**173 BH rejections, 126 signatures, 109 suggestive patterns.**

## By metric

| metric | tests | bh_rejections | signatures | suggestive | perm_agrees_with_rejection |
|---|---|---|---|---|---|
| first_contact_won | 176 | 22 | 14 | 15 | 0.955 |
| shot_10s | 176 | 17 | 2 | 22 | 0.824 |
| xg_10s | 176 | 19 | 3 | 24 | 0.789 |
| share_in_swinging | 165 | 47 | 45 | 13 | 1.0 |
| share_out_swinging | 141 | 34 | 33 | 16 | 1.0 |
| share_short | 165 | 34 | 29 | 19 | 0.971 |

Goals are reported descriptively only (`goals_descriptive.csv`), as the proposal specifies.

## Not testable with the model

24 team x metric pairs. At least one team in the season has a rate of exactly 0% (or 100%), so the model has no finite estimate for it and the other teams' estimates are unreliable (complete separation). These pairs are left out of the Benjamini-Hochberg family and cannot be signatures. Rates and the stratified permutation p-value (unadjusted) are given for information only.

| competition | season | metric | team | n | rate | league_rate | diff | p_perm |
|---|---|---|---|---|---|---|---|---|
| Frauen Bundesliga | 2023/2024 | share_out_swinging | Nürnberg W | 45 | 0.0 | 0.17 | -0.17 | 0.0016 |
| Frauen Bundesliga | 2023/2024 | share_out_swinging | RB Leipzig W | 82 | 0.012 | 0.17 | -0.158 | 0.0002 |
| Frauen Bundesliga | 2023/2024 | share_out_swinging | VfL Wolfsburg WFC | 142 | 0.056 | 0.17 | -0.114 | 0.0001 |
| Frauen Bundesliga | 2023/2024 | share_out_swinging | Eintracht Frankfurt W | 128 | 0.062 | 0.17 | -0.108 | 0.0009 |
| Frauen Bundesliga | 2023/2024 | share_out_swinging | TSV Bayer 04 Leverkusen | 98 | 0.071 | 0.17 | -0.099 | 0.0076 |
| Frauen Bundesliga | 2023/2024 | share_out_swinging | Bayern München W | 113 | 0.08 | 0.17 | -0.09 | 0.008 |
| Frauen Bundesliga | 2023/2024 | share_out_swinging | Köln | 109 | 0.119 | 0.17 | -0.051 | 0.1627 |
| Frauen Bundesliga | 2023/2024 | share_out_swinging | Duisburg WFC | 55 | 0.182 | 0.17 | 0.012 | 0.8596 |
| Frauen Bundesliga | 2023/2024 | share_out_swinging | Hoffenheim W | 119 | 0.193 | 0.17 | 0.023 | 0.5031 |
| Frauen Bundesliga | 2023/2024 | share_out_swinging | SC Freiburg | 90 | 0.256 | 0.17 | 0.086 | 0.0313 |
| Frauen Bundesliga | 2023/2024 | share_out_swinging | SV Werder Bremen | 127 | 0.315 | 0.17 | 0.145 | 0.0002 |
| Frauen Bundesliga | 2023/2024 | share_out_swinging | SGS Essen 19/68 | 133 | 0.519 | 0.17 | 0.349 | 0.0001 |
| NWSL | 2023 | share_out_swinging | Washington Spirit | 92 | 0.0 | 0.124 | -0.124 | 0.0001 |
| NWSL | 2023 | share_out_swinging | NJ/NY Gotham FC | 146 | 0.021 | 0.124 | -0.104 | 0.0004 |
| NWSL | 2023 | share_out_swinging | Orlando Pride | 122 | 0.066 | 0.124 | -0.059 | 0.0376 |
| NWSL | 2023 | share_out_swinging | Angel City | 164 | 0.073 | 0.124 | -0.051 | 0.0376 |
| NWSL | 2023 | share_out_swinging | Houston Dash | 97 | 0.082 | 0.124 | -0.042 | 0.1987 |
| NWSL | 2023 | share_out_swinging | Portland Thorns | 124 | 0.105 | 0.124 | -0.019 | 0.5949 |
| NWSL | 2023 | share_out_swinging | North Carolina Courage | 99 | 0.131 | 0.124 | 0.007 | 0.8689 |
| NWSL | 2023 | share_out_swinging | Seattle Reign | 92 | 0.141 | 0.124 | 0.017 | 0.6094 |
| NWSL | 2023 | share_out_swinging | KC Current | 97 | 0.144 | 0.124 | 0.02 | 0.6293 |
| NWSL | 2023 | share_out_swinging | Racing Louisville FC | 120 | 0.217 | 0.124 | 0.092 | 0.0052 |
| NWSL | 2023 | share_out_swinging | San Diego Wave | 110 | 0.218 | 0.124 | 0.094 | 0.0068 |
| NWSL | 2023 | share_out_swinging | Chicago Red Stars | 97 | 0.361 | 0.124 | 0.237 | 0.0001 |

## Delivery mix: team x category chi-square test of homogeneity per season

| competition | season | chi2 | df | p_asymptotic | p_monte_carlo | cramers_v |
|---|---|---|---|---|---|---|
| FA Women's Super League | 2020/2021 | 224.7805 | 44 | 0.0 | 0.0005 | 0.2125 |
| FA Women's Super League | 2023/2024 | 262.9093 | 44 | 0.0 | 0.0005 | 0.2243 |
| Frauen Bundesliga | 2023/2024 | 363.1407 | 44 | 0.0 | 0.0005 | 0.2705 |
| Indian Super league | 2021/2022 | 125.8946 | 40 | 0.0 | 0.0005 | 0.1679 |
| La Liga | 2015/2016 | 487.7333 | 76 | 0.0 | 0.0005 | 0.1782 |
| Liga F | 2023/2024 | 399.6865 | 60 | 0.0 | 0.0005 | 0.2155 |
| Ligue 1 | 2015/2016 | 407.8981 | 76 | 0.0 | 0.0005 | 0.1686 |
| NWSL | 2023 | 274.3886 | 44 | 0.0 | 0.0005 | 0.2246 |
| Premier League | 2015/2016 | 740.8076 | 76 | 0.0 | 0.0005 | 0.2124 |
| Serie A | 2015/2016 | 425.183 | 76 | 0.0 | 0.0005 | 0.1643 |
| Serie A Women | 2023/2024 | 178.3833 | 36 | 0.0 | 0.0005 | 0.1872 |

## Split-half reliability (Spearman-Brown) across seasons: odd vs even matches (primary), 1,000 random splits (check)

| metric | odd_even_reliability_median | min | max | random_split_reliability_median | seasons_reliable | seasons |
|---|---|---|---|---|---|---|
| first_contact_won | 0.66 | 0.38 | 0.88 | 0.58 | 5 | 12 |
| shot_10s | 0.46 | -0.01 | 0.81 | 0.48 | 2 | 12 |
| xg_10s | 0.29 | -0.42 | 0.71 | 0.47 | 1 | 12 |
| share_in_swinging | 0.84 | 0.37 | 0.94 | 0.82 | 10 | 11 |
| share_out_swinging | 0.92 | 0.56 | 0.96 | 0.86 | 9 | 11 |
| share_short | 0.78 | 0.51 | 0.92 | 0.8 | 9 | 11 |

## Signatures

| competition | season | metric | team | n | rate | league_rate | diff | effect | q_bh |
|---|---|---|---|---|---|---|---|---|---|
| FA Women's Super League | 2018/2019 | first_contact_won | Chelsea FCW | 122 | 0.664 | 0.535 | 0.128 | 1.987 | 0.081 |
| FA Women's Super League | 2020/2021 | share_out_swinging | Reading WFC | 96 | 0.052 | 0.229 | -0.177 | 0.265 | 0.082 |
| FA Women's Super League | 2020/2021 | share_out_swinging | West Ham United LFC | 87 | 0.391 | 0.229 | 0.162 | 3.239 | 0.042 |
| FA Women's Super League | 2020/2021 | share_out_swinging | Chelsea FCW | 144 | 0.444 | 0.229 | 0.215 | 3.917 | 0.003 |
| FA Women's Super League | 2020/2021 | share_short | Arsenal WFC | 157 | 0.318 | 0.132 | 0.187 | 4.021 | 0.001 |
| FA Women's Super League | 2020/2021 | xg_10s | Chelsea FCW | 144 | 0.051 | 0.038 | 0.013 | 1.489 | 0.082 |
| FA Women's Super League | 2020/2021 | xg_10s | Manchester City WFC | 171 | 0.052 | 0.038 | 0.014 | 1.54 | 0.072 |
| FA Women's Super League | 2020/2021 | xg_10s | Manchester United W | 131 | 0.058 | 0.038 | 0.02 | 1.697 | 0.047 |
| FA Women's Super League | 2023/2024 | share_in_swinging | Manchester United W | 128 | 0.258 | 0.506 | -0.248 | 0.342 | 0.001 |
| FA Women's Super League | 2023/2024 | share_in_swinging | Aston Villa W | 96 | 0.281 | 0.506 | -0.224 | 0.4 | 0.07 |
| FA Women's Super League | 2023/2024 | share_in_swinging | Brighton & Hove Albion WFC | 92 | 0.685 | 0.506 | 0.179 | 2.179 | 0.073 |
| FA Women's Super League | 2023/2024 | share_in_swinging | Leicester City WFC | 98 | 0.765 | 0.506 | 0.26 | 3.231 | 0.033 |
| FA Women's Super League | 2023/2024 | share_short | Manchester City WFC | 148 | 0.297 | 0.151 | 0.146 | 3.278 | 0.001 |
| Frauen Bundesliga | 2023/2024 | share_in_swinging | SC Freiburg | 90 | 0.267 | 0.546 | -0.279 | 0.248 | 0.002 |
| Frauen Bundesliga | 2023/2024 | share_in_swinging | SGS Essen 19/68 | 133 | 0.278 | 0.546 | -0.267 | 0.284 | 0.0 |
| Frauen Bundesliga | 2023/2024 | share_in_swinging | Hoffenheim W | 119 | 0.345 | 0.546 | -0.201 | 0.363 | 0.012 |
| Frauen Bundesliga | 2023/2024 | share_in_swinging | RB Leipzig W | 82 | 0.805 | 0.546 | 0.259 | 2.857 | 0.012 |
| Frauen Bundesliga | 2023/2024 | share_in_swinging | Nürnberg W | 45 | 0.844 | 0.546 | 0.299 | 3.874 | 0.032 |
| Indian Super league | 2021/2022 | share_in_swinging | Bengaluru | 106 | 0.792 | 0.517 | 0.276 | 3.582 | 0.021 |
| La Liga | 2015/2016 | first_contact_won | Getafe | 172 | 0.308 | 0.445 | -0.136 | 0.564 | 0.045 |
| La Liga | 2015/2016 | first_contact_won | Málaga | 177 | 0.333 | 0.445 | -0.111 | 0.635 | 0.056 |
| La Liga | 2015/2016 | first_contact_won | Valencia | 179 | 0.358 | 0.445 | -0.087 | 0.701 | 0.083 |
| La Liga | 2015/2016 | first_contact_won | Levante UD | 157 | 0.522 | 0.445 | 0.078 | 1.39 | 0.073 |
| La Liga | 2015/2016 | first_contact_won | Barcelona | 217 | 0.544 | 0.445 | 0.099 | 1.532 | 0.045 |
| La Liga | 2015/2016 | first_contact_won | Celta Vigo | 194 | 0.546 | 0.445 | 0.102 | 1.501 | 0.083 |
| La Liga | 2015/2016 | first_contact_won | Las Palmas | 143 | 0.552 | 0.445 | 0.108 | 1.597 | 0.045 |
| La Liga | 2015/2016 | first_contact_won | Real Madrid | 250 | 0.556 | 0.445 | 0.111 | 1.656 | 0.002 |
| La Liga | 2015/2016 | first_contact_won | Sevilla | 239 | 0.582 | 0.445 | 0.137 | 1.783 | 0.005 |
| La Liga | 2015/2016 | share_in_swinging | Levante UD | 165 | 0.224 | 0.35 | -0.126 | 0.551 | 0.056 |
| La Liga | 2015/2016 | share_in_swinging | Real Madrid | 257 | 0.226 | 0.35 | -0.124 | 0.556 | 0.015 |
| La Liga | 2015/2016 | share_in_swinging | Las Palmas | 146 | 0.226 | 0.35 | -0.124 | 0.559 | 0.056 |
| La Liga | 2015/2016 | share_in_swinging | Real Sociedad | 198 | 0.47 | 0.35 | 0.12 | 1.688 | 0.043 |
| La Liga | 2015/2016 | share_in_swinging | RC Deportivo La Coruña | 191 | 0.513 | 0.35 | 0.163 | 2.034 | 0.011 |
| La Liga | 2015/2016 | share_in_swinging | Málaga | 192 | 0.531 | 0.35 | 0.181 | 2.135 | 0.002 |
| La Liga | 2015/2016 | share_out_swinging | Celta Vigo | 204 | 0.132 | 0.405 | -0.272 | 0.235 | 0.0 |
| La Liga | 2015/2016 | share_out_swinging | RC Deportivo La Coruña | 191 | 0.236 | 0.405 | -0.169 | 0.45 | 0.009 |
| La Liga | 2015/2016 | share_out_swinging | Barcelona | 221 | 0.281 | 0.405 | -0.124 | 0.571 | 0.045 |
| La Liga | 2015/2016 | share_out_swinging | Sevilla | 252 | 0.317 | 0.405 | -0.087 | 0.677 | 0.056 |
| La Liga | 2015/2016 | share_out_swinging | Levante UD | 165 | 0.503 | 0.405 | 0.098 | 1.513 | 0.045 |
| La Liga | 2015/2016 | share_out_swinging | Getafe | 183 | 0.508 | 0.405 | 0.104 | 1.528 | 0.088 |
| La Liga | 2015/2016 | share_out_swinging | Rayo Vallecano | 228 | 0.509 | 0.405 | 0.104 | 1.545 | 0.056 |
| La Liga | 2015/2016 | share_out_swinging | Real Betis | 163 | 0.583 | 0.405 | 0.178 | 2.063 | 0.002 |
| La Liga | 2015/2016 | share_short | Málaga | 192 | 0.068 | 0.168 | -0.101 | 0.405 | 0.043 |
| La Liga | 2015/2016 | share_short | Getafe | 183 | 0.082 | 0.168 | -0.086 | 0.483 | 0.056 |
| La Liga | 2015/2016 | share_short | Real Sociedad | 198 | 0.091 | 0.168 | -0.078 | 0.537 | 0.056 |
| La Liga | 2015/2016 | share_short | Real Madrid | 257 | 0.222 | 0.168 | 0.053 | 1.67 | 0.02 |
| La Liga | 2015/2016 | share_short | Celta Vigo | 204 | 0.26 | 0.168 | 0.091 | 1.881 | 0.013 |
| La Liga | 2015/2016 | share_short | Las Palmas | 146 | 0.26 | 0.168 | 0.092 | 2.0 | 0.016 |
| La Liga | 2015/2016 | share_short | Sevilla | 252 | 0.294 | 0.168 | 0.125 | 2.479 | 0.002 |
| La Liga | 2015/2016 | share_short | Barcelona | 221 | 0.321 | 0.168 | 0.153 | 2.696 | 0.0 |
| Liga F | 2023/2024 | first_contact_won | Barcelona WFC | 274 | 0.631 | 0.459 | 0.172 | 2.094 | 0.001 |
| Liga F | 2023/2024 | share_in_swinging | Real Sociedad de Fútbol | 120 | 0.192 | 0.494 | -0.303 | 0.223 | 0.001 |
| Liga F | 2023/2024 | share_in_swinging | Real Betis Balompié | 92 | 0.304 | 0.494 | -0.19 | 0.441 | 0.033 |
| Liga F | 2023/2024 | share_in_swinging | Athletic Club Bilbao | 118 | 0.712 | 0.494 | 0.218 | 2.656 | 0.017 |
| Liga F | 2023/2024 | share_out_swinging | Levante UD Femenino | 140 | 0.05 | 0.195 | -0.145 | 0.221 | 0.013 |
| Liga F | 2023/2024 | share_out_swinging | SD Eibar | 82 | 0.354 | 0.195 | 0.159 | 2.401 | 0.035 |
| Liga F | 2023/2024 | share_short | Real Madrid CF W | 183 | 0.219 | 0.14 | 0.078 | 2.747 | 0.013 |
| Liga F | 2023/2024 | share_short | Barcelona WFC | 285 | 0.333 | 0.14 | 0.193 | 4.498 | 0.0 |
| Ligue 1 | 2015/2016 | share_in_swinging | Nantes | 176 | 0.358 | 0.494 | -0.136 | 0.56 | 0.074 |
| Ligue 1 | 2015/2016 | share_in_swinging | Lille | 197 | 0.365 | 0.494 | -0.128 | 0.591 | 0.084 |
| Ligue 1 | 2015/2016 | share_in_swinging | Olympique de Marseille | 223 | 0.386 | 0.494 | -0.108 | 0.646 | 0.053 |
| Ligue 1 | 2015/2016 | share_in_swinging | OGC Nice | 169 | 0.586 | 0.494 | 0.092 | 1.42 | 0.053 |
| Ligue 1 | 2015/2016 | share_in_swinging | Stade de Reims | 175 | 0.634 | 0.494 | 0.14 | 1.806 | 0.051 |
| Ligue 1 | 2015/2016 | share_in_swinging | Angers | 134 | 0.634 | 0.494 | 0.14 | 1.769 | 0.066 |
| Ligue 1 | 2015/2016 | share_in_swinging | Stade Malherbe Caen | 196 | 0.673 | 0.494 | 0.18 | 2.22 | 0.005 |
| Ligue 1 | 2015/2016 | share_out_swinging | OGC Nice | 169 | 0.065 | 0.351 | -0.286 | 0.136 | 0.001 |
| Ligue 1 | 2015/2016 | share_out_swinging | AS Monaco | 204 | 0.225 | 0.351 | -0.125 | 0.562 | 0.074 |
| Ligue 1 | 2015/2016 | share_out_swinging | Montpellier | 186 | 0.441 | 0.351 | 0.09 | 1.554 | 0.053 |
| Ligue 1 | 2015/2016 | share_out_swinging | Nantes | 176 | 0.477 | 0.351 | 0.126 | 1.773 | 0.074 |
| Ligue 1 | 2015/2016 | share_out_swinging | Lille | 197 | 0.497 | 0.351 | 0.147 | 1.896 | 0.018 |
| Ligue 1 | 2015/2016 | share_out_swinging | Saint-Étienne | 201 | 0.517 | 0.351 | 0.167 | 2.096 | 0.001 |
| Ligue 1 | 2015/2016 | share_short | Olympique de Marseille | 223 | 0.157 | 0.1 | 0.057 | 1.964 | 0.023 |
| Ligue 1 | 2015/2016 | share_short | Rennes | 176 | 0.165 | 0.1 | 0.064 | 2.226 | 0.018 |
| Ligue 1 | 2015/2016 | share_short | AS Monaco | 204 | 0.191 | 0.1 | 0.091 | 2.349 | 0.001 |
| Ligue 1 | 2015/2016 | share_short | OGC Nice | 169 | 0.201 | 0.1 | 0.101 | 2.698 | 0.001 |
| NWSL | 2023 | share_in_swinging | North Carolina Courage | 99 | 0.263 | 0.485 | -0.223 | 0.385 | 0.012 |
| NWSL | 2023 | share_in_swinging | KC Current | 97 | 0.289 | 0.485 | -0.197 | 0.44 | 0.047 |
| NWSL | 2023 | share_in_swinging | Chicago Red Stars | 97 | 0.299 | 0.485 | -0.186 | 0.429 | 0.047 |
| NWSL | 2023 | share_in_swinging | Orlando Pride | 122 | 0.689 | 0.485 | 0.203 | 2.388 | 0.047 |
| NWSL | 2023 | share_in_swinging | Washington Spirit | 92 | 0.707 | 0.485 | 0.221 | 2.748 | 0.047 |
| NWSL | 2023 | share_in_swinging | Houston Dash | 97 | 0.753 | 0.485 | 0.267 | 3.646 | 0.002 |
| NWSL | 2023 | shot_10s | Angel City | 164 | 0.238 | 0.326 | -0.089 | 0.629 | 0.096 |
| Premier League | 2015/2016 | first_contact_won | West Bromwich Albion | 173 | 0.324 | 0.448 | -0.125 | 0.621 | 0.005 |
| Premier League | 2015/2016 | first_contact_won | Manchester United | 224 | 0.536 | 0.448 | 0.087 | 1.501 | 0.081 |
| Premier League | 2015/2016 | share_in_swinging | Manchester City | 257 | 0.093 | 0.395 | -0.302 | 0.152 | 0.0 |
| Premier League | 2015/2016 | share_in_swinging | Liverpool | 266 | 0.267 | 0.395 | -0.128 | 0.555 | 0.038 |
| Premier League | 2015/2016 | share_in_swinging | Norwich City | 188 | 0.649 | 0.395 | 0.254 | 3.004 | 0.0 |
| Premier League | 2015/2016 | share_in_swinging | Southampton | 220 | 0.655 | 0.395 | 0.26 | 2.974 | 0.0 |
| Premier League | 2015/2016 | share_in_swinging | West Bromwich Albion | 188 | 0.729 | 0.395 | 0.334 | 3.992 | 0.0 |
| Premier League | 2015/2016 | share_out_swinging | West Bromwich Albion | 188 | 0.117 | 0.343 | -0.226 | 0.28 | 0.003 |
| Premier League | 2015/2016 | share_out_swinging | Norwich City | 188 | 0.122 | 0.343 | -0.22 | 0.287 | 0.002 |
| Premier League | 2015/2016 | share_out_swinging | Southampton | 220 | 0.127 | 0.343 | -0.215 | 0.299 | 0.005 |
| Premier League | 2015/2016 | share_out_swinging | AFC Bournemouth | 221 | 0.145 | 0.343 | -0.198 | 0.357 | 0.003 |
| Premier League | 2015/2016 | share_out_swinging | Manchester United | 228 | 0.215 | 0.343 | -0.128 | 0.563 | 0.021 |
| Premier League | 2015/2016 | share_out_swinging | Arsenal | 227 | 0.432 | 0.343 | 0.089 | 1.581 | 0.072 |
| Premier League | 2015/2016 | share_out_swinging | Watford | 164 | 0.457 | 0.343 | 0.115 | 1.835 | 0.009 |
| Premier League | 2015/2016 | share_out_swinging | Chelsea | 239 | 0.464 | 0.343 | 0.122 | 1.82 | 0.007 |
| Premier League | 2015/2016 | share_out_swinging | Manchester City | 257 | 0.728 | 0.343 | 0.385 | 5.954 | 0.0 |
| Premier League | 2015/2016 | share_short | Crystal Palace | 219 | 0.037 | 0.135 | -0.098 | 0.294 | 0.005 |
| Premier League | 2015/2016 | share_short | Aston Villa | 166 | 0.048 | 0.135 | -0.087 | 0.378 | 0.09 |
| Premier League | 2015/2016 | share_short | Tottenham Hotspur | 254 | 0.197 | 0.135 | 0.062 | 1.813 | 0.012 |
| Premier League | 2015/2016 | share_short | AFC Bournemouth | 221 | 0.208 | 0.135 | 0.073 | 1.948 | 0.015 |
| Premier League | 2015/2016 | share_short | Leicester City | 196 | 0.219 | 0.135 | 0.084 | 2.134 | 0.015 |
| Premier League | 2015/2016 | share_short | Liverpool | 266 | 0.226 | 0.135 | 0.091 | 2.12 | 0.009 |
| Premier League | 2015/2016 | share_short | Manchester United | 228 | 0.272 | 0.135 | 0.137 | 2.778 | 0.0 |
| Serie A | 2015/2016 | share_in_swinging | Inter Milan | 243 | 0.214 | 0.34 | -0.126 | 0.516 | 0.02 |
| Serie A | 2015/2016 | share_in_swinging | Torino | 182 | 0.22 | 0.34 | -0.12 | 0.556 | 0.06 |
| Serie A | 2015/2016 | share_in_swinging | Chievo | 156 | 0.449 | 0.34 | 0.109 | 1.61 | 0.088 |
| Serie A | 2015/2016 | share_in_swinging | Palermo | 162 | 0.469 | 0.34 | 0.129 | 1.696 | 0.02 |
| Serie A | 2015/2016 | share_in_swinging | Fiorentina | 208 | 0.514 | 0.34 | 0.174 | 2.107 | 0.004 |
| Serie A | 2015/2016 | share_out_swinging | Sassuolo | 201 | 0.134 | 0.397 | -0.262 | 0.243 | 0.0 |
| Serie A | 2015/2016 | share_out_swinging | Fiorentina | 208 | 0.24 | 0.397 | -0.156 | 0.504 | 0.021 |
| Serie A | 2015/2016 | share_out_swinging | Torino | 182 | 0.522 | 0.397 | 0.125 | 1.716 | 0.045 |
| Serie A | 2015/2016 | share_out_swinging | Hellas Verona | 208 | 0.606 | 0.397 | 0.209 | 2.476 | 0.0 |
| Serie A | 2015/2016 | share_short | Hellas Verona | 208 | 0.043 | 0.202 | -0.159 | 0.192 | 0.007 |
| Serie A | 2015/2016 | share_short | Frosinone | 170 | 0.065 | 0.202 | -0.138 | 0.313 | 0.028 |
| Serie A | 2015/2016 | share_short | Inter Milan | 243 | 0.272 | 0.202 | 0.069 | 1.706 | 0.022 |
| Serie A | 2015/2016 | share_short | Sassuolo | 201 | 0.383 | 0.202 | 0.181 | 2.791 | 0.0 |
| Serie A | 2015/2016 | share_short | Atalanta | 189 | 0.402 | 0.202 | 0.2 | 3.137 | 0.0 |
| Serie A Women | 2023/2024 | first_contact_won | AS Roma W | 193 | 0.554 | 0.46 | 0.095 | 1.642 | 0.026 |
| Serie A Women | 2023/2024 | share_in_swinging | AS Roma W | 195 | 0.256 | 0.489 | -0.233 | 0.34 | 0.0 |
| Serie A Women | 2023/2024 | share_in_swinging | Pomigliano | 82 | 0.317 | 0.489 | -0.172 | 0.451 | 0.026 |
| Serie A Women | 2023/2024 | share_in_swinging | Sassuolo W | 102 | 0.804 | 0.489 | 0.315 | 4.168 | 0.0 |
| Serie A Women | 2023/2024 | share_out_swinging | Sassuolo W | 102 | 0.029 | 0.233 | -0.203 | 0.117 | 0.006 |
| Serie A Women | 2023/2024 | share_short | AS Roma W | 195 | 0.226 | 0.123 | 0.103 | 3.157 | 0.011 |
| Serie A Women | 2023/2024 | shot_10s | Napoli W | 99 | 0.273 | 0.364 | -0.091 | 0.609 | 0.095 |
