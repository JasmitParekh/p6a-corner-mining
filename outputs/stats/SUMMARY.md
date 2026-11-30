# EC2 results: team differences and signatures

12 full league seasons, 1,199 team x metric tests; Benjamini-Hochberg q = 0.1 within each season. Signature = BH rejection + metric split-half reliability >= 0.7 + same direction in >= 80% of split halves + bootstrap interval excluding 0 and at most 2x |difference|.

**188 BH rejections, 122 signatures, 141 suggestive patterns.**

## By metric

| metric | tests | bh_rejections | signatures | suggestive | perm_agrees_with_rejection |
|---|---|---|---|---|---|
| first_contact_won | 176 | 22 | 10 | 26 | 1.0 |
| shot_10s | 176 | 20 | 0 | 25 | 0.8 |
| xg_10s | 176 | 20 | 3 | 25 | 0.7 |
| goal_10s | 176 | 5 | 0 | 7 | 0.6 |
| share_in_swinging | 165 | 48 | 46 | 15 | 1.0 |
| share_out_swinging | 165 | 35 | 34 | 22 | 1.0 |
| share_short | 165 | 38 | 29 | 21 | 0.947 |

## Split-half reliability (Spearman-Brown) across seasons

| metric | reliability_median | reliability_min | reliability_max | seasons_reliable | seasons |
|---|---|---|---|---|---|
| first_contact_won | 0.57 | 0.31 | 0.81 | 2 | 12 |
| shot_10s | 0.49 | 0.02 | 0.66 | 0 | 12 |
| xg_10s | 0.46 | -0.02 | 0.7 | 1 | 12 |
| goal_10s | 0.0 | -0.49 | 0.47 | 0 | 12 |
| share_in_swinging | 0.81 | 0.67 | 0.91 | 10 | 11 |
| share_out_swinging | 0.85 | 0.51 | 0.93 | 10 | 11 |
| share_short | 0.81 | 0.52 | 0.87 | 8 | 11 |

## Signatures

| competition | season | metric | team | n | rate | league_rate | diff | effect | q_bh |
|---|---|---|---|---|---|---|---|---|---|
| FA Women's Super League | 2018/2019 | first_contact_won | Chelsea FCW | 122 | 0.664 | 0.535 | 0.128 | 1.987 | 0.043 |
| FA Women's Super League | 2020/2021 | share_out_swinging | Reading WFC | 96 | 0.052 | 0.229 | -0.177 | 0.265 | 0.048 |
| FA Women's Super League | 2020/2021 | share_out_swinging | West Ham United LFC | 87 | 0.391 | 0.229 | 0.162 | 3.239 | 0.012 |
| FA Women's Super League | 2020/2021 | share_out_swinging | Chelsea FCW | 144 | 0.444 | 0.229 | 0.215 | 3.917 | 0.0 |
| FA Women's Super League | 2020/2021 | share_short | Arsenal WFC | 157 | 0.318 | 0.132 | 0.187 | 4.021 | 0.0 |
| FA Women's Super League | 2020/2021 | xg_10s | Chelsea FCW | 144 | 0.051 | 0.038 | 0.013 | 1.489 | 0.048 |
| FA Women's Super League | 2020/2021 | xg_10s | Manchester City WFC | 171 | 0.052 | 0.038 | 0.014 | 1.54 | 0.037 |
| FA Women's Super League | 2020/2021 | xg_10s | Manchester United W | 131 | 0.058 | 0.038 | 0.02 | 1.697 | 0.017 |
| FA Women's Super League | 2023/2024 | share_in_swinging | Manchester United W | 128 | 0.258 | 0.506 | -0.248 | 0.342 | 0.0 |
| FA Women's Super League | 2023/2024 | share_in_swinging | Aston Villa W | 96 | 0.281 | 0.506 | -0.224 | 0.4 | 0.023 |
| FA Women's Super League | 2023/2024 | share_in_swinging | Brighton & Hove Albion WFC | 92 | 0.685 | 0.506 | 0.179 | 2.179 | 0.029 |
| FA Women's Super League | 2023/2024 | share_in_swinging | Leicester City WFC | 98 | 0.765 | 0.506 | 0.26 | 3.231 | 0.007 |
| FA Women's Super League | 2023/2024 | share_short | Manchester City WFC | 148 | 0.297 | 0.151 | 0.146 | 3.278 | 0.0 |
| Frauen Bundesliga | 2023/2024 | share_in_swinging | SC Freiburg | 90 | 0.267 | 0.546 | -0.279 | 0.248 | 0.0 |
| Frauen Bundesliga | 2023/2024 | share_in_swinging | SGS Essen 19/68 | 133 | 0.278 | 0.546 | -0.267 | 0.284 | 0.0 |
| Frauen Bundesliga | 2023/2024 | share_in_swinging | Hoffenheim W | 119 | 0.345 | 0.546 | -0.201 | 0.363 | 0.001 |
| Frauen Bundesliga | 2023/2024 | share_in_swinging | RB Leipzig W | 82 | 0.805 | 0.546 | 0.259 | 2.857 | 0.001 |
| Frauen Bundesliga | 2023/2024 | share_in_swinging | Nürnberg W | 45 | 0.844 | 0.546 | 0.299 | 3.874 | 0.007 |
| Indian Super league | 2021/2022 | share_in_swinging | Mohun Bagan Super Giant | 141 | 0.376 | 0.517 | -0.141 | 0.533 | 0.055 |
| Indian Super league | 2021/2022 | share_in_swinging | Bengaluru | 106 | 0.792 | 0.517 | 0.276 | 3.582 | 0.002 |
| La Liga | 2015/2016 | first_contact_won | Getafe | 172 | 0.308 | 0.445 | -0.136 | 0.564 | 0.033 |
| La Liga | 2015/2016 | first_contact_won | Málaga | 177 | 0.333 | 0.445 | -0.111 | 0.635 | 0.046 |
| La Liga | 2015/2016 | first_contact_won | Valencia | 179 | 0.358 | 0.445 | -0.087 | 0.701 | 0.074 |
| La Liga | 2015/2016 | first_contact_won | Levante UD | 157 | 0.522 | 0.445 | 0.078 | 1.39 | 0.062 |
| La Liga | 2015/2016 | first_contact_won | Barcelona | 217 | 0.544 | 0.445 | 0.099 | 1.532 | 0.033 |
| La Liga | 2015/2016 | first_contact_won | Celta Vigo | 194 | 0.546 | 0.445 | 0.102 | 1.501 | 0.074 |
| La Liga | 2015/2016 | first_contact_won | Las Palmas | 143 | 0.552 | 0.445 | 0.108 | 1.597 | 0.033 |
| La Liga | 2015/2016 | first_contact_won | Real Madrid | 250 | 0.556 | 0.445 | 0.111 | 1.656 | 0.0 |
| La Liga | 2015/2016 | first_contact_won | Sevilla | 239 | 0.582 | 0.445 | 0.137 | 1.783 | 0.001 |
| La Liga | 2015/2016 | share_in_swinging | Levante UD | 165 | 0.224 | 0.35 | -0.126 | 0.551 | 0.046 |
| La Liga | 2015/2016 | share_in_swinging | Real Madrid | 257 | 0.226 | 0.35 | -0.124 | 0.556 | 0.007 |
| La Liga | 2015/2016 | share_in_swinging | Las Palmas | 146 | 0.226 | 0.35 | -0.124 | 0.559 | 0.046 |
| La Liga | 2015/2016 | share_in_swinging | Real Sociedad | 198 | 0.47 | 0.35 | 0.12 | 1.688 | 0.03 |
| La Liga | 2015/2016 | share_in_swinging | RC Deportivo La Coruña | 191 | 0.513 | 0.35 | 0.163 | 2.034 | 0.004 |
| La Liga | 2015/2016 | share_in_swinging | Málaga | 192 | 0.531 | 0.35 | 0.181 | 2.135 | 0.0 |
| La Liga | 2015/2016 | share_out_swinging | Celta Vigo | 204 | 0.132 | 0.405 | -0.272 | 0.235 | 0.0 |
| La Liga | 2015/2016 | share_out_swinging | RC Deportivo La Coruña | 191 | 0.236 | 0.405 | -0.169 | 0.45 | 0.003 |
| La Liga | 2015/2016 | share_out_swinging | Barcelona | 221 | 0.281 | 0.405 | -0.124 | 0.571 | 0.033 |
| La Liga | 2015/2016 | share_out_swinging | Sevilla | 252 | 0.317 | 0.405 | -0.087 | 0.677 | 0.046 |
| La Liga | 2015/2016 | share_out_swinging | Levante UD | 165 | 0.503 | 0.405 | 0.098 | 1.513 | 0.033 |
| La Liga | 2015/2016 | share_out_swinging | Getafe | 183 | 0.508 | 0.405 | 0.104 | 1.528 | 0.079 |
| La Liga | 2015/2016 | share_out_swinging | Rayo Vallecano | 228 | 0.509 | 0.405 | 0.104 | 1.545 | 0.044 |
| La Liga | 2015/2016 | share_out_swinging | Real Betis | 163 | 0.583 | 0.405 | 0.178 | 2.063 | 0.0 |
| La Liga | 2015/2016 | share_short | Málaga | 192 | 0.068 | 0.168 | -0.101 | 0.405 | 0.03 |
| La Liga | 2015/2016 | share_short | Getafe | 183 | 0.082 | 0.168 | -0.086 | 0.483 | 0.044 |
| La Liga | 2015/2016 | share_short | Real Sociedad | 198 | 0.091 | 0.168 | -0.078 | 0.537 | 0.044 |
| La Liga | 2015/2016 | share_short | Real Madrid | 257 | 0.222 | 0.168 | 0.053 | 1.67 | 0.011 |
| La Liga | 2015/2016 | share_short | Celta Vigo | 204 | 0.26 | 0.168 | 0.091 | 1.881 | 0.006 |
| La Liga | 2015/2016 | share_short | Las Palmas | 146 | 0.26 | 0.168 | 0.092 | 2.0 | 0.008 |
| La Liga | 2015/2016 | share_short | Sevilla | 252 | 0.294 | 0.168 | 0.125 | 2.479 | 0.0 |
| La Liga | 2015/2016 | share_short | Barcelona | 221 | 0.321 | 0.168 | 0.153 | 2.696 | 0.0 |
| Liga F | 2023/2024 | share_in_swinging | Real Sociedad de Fútbol | 120 | 0.192 | 0.494 | -0.303 | 0.223 | 0.0 |
| Liga F | 2023/2024 | share_in_swinging | Real Betis Balompié | 92 | 0.304 | 0.494 | -0.19 | 0.441 | 0.012 |
| Liga F | 2023/2024 | share_in_swinging | Athletic Club Bilbao | 118 | 0.712 | 0.494 | 0.218 | 2.656 | 0.005 |
| Liga F | 2023/2024 | share_out_swinging | Levante UD Femenino | 140 | 0.05 | 0.195 | -0.145 | 0.221 | 0.003 |
| Liga F | 2023/2024 | share_out_swinging | SD Eibar | 82 | 0.354 | 0.195 | 0.159 | 2.401 | 0.015 |
| Liga F | 2023/2024 | share_out_swinging | Real Betis Balompié | 92 | 0.359 | 0.195 | 0.164 | 2.224 | 0.078 |
| Liga F | 2023/2024 | share_short | Real Madrid CF W | 183 | 0.219 | 0.14 | 0.078 | 2.747 | 0.003 |
| Liga F | 2023/2024 | share_short | Barcelona WFC | 285 | 0.333 | 0.14 | 0.193 | 4.498 | 0.0 |
| Ligue 1 | 2015/2016 | share_in_swinging | Nantes | 176 | 0.358 | 0.494 | -0.136 | 0.56 | 0.056 |
| Ligue 1 | 2015/2016 | share_in_swinging | Lille | 197 | 0.365 | 0.494 | -0.128 | 0.591 | 0.067 |
| Ligue 1 | 2015/2016 | share_in_swinging | Olympique de Marseille | 223 | 0.386 | 0.494 | -0.108 | 0.646 | 0.033 |
| Ligue 1 | 2015/2016 | share_in_swinging | OGC Nice | 169 | 0.586 | 0.494 | 0.092 | 1.42 | 0.033 |
| Ligue 1 | 2015/2016 | share_in_swinging | Stade de Reims | 175 | 0.634 | 0.494 | 0.14 | 1.806 | 0.029 |
| Ligue 1 | 2015/2016 | share_in_swinging | Angers | 134 | 0.634 | 0.494 | 0.14 | 1.769 | 0.043 |
| Ligue 1 | 2015/2016 | share_in_swinging | Stade Malherbe Caen | 196 | 0.673 | 0.494 | 0.18 | 2.22 | 0.001 |
| Ligue 1 | 2015/2016 | share_out_swinging | OGC Nice | 169 | 0.065 | 0.351 | -0.286 | 0.136 | 0.0 |
| Ligue 1 | 2015/2016 | share_out_swinging | AS Monaco | 204 | 0.225 | 0.351 | -0.125 | 0.562 | 0.056 |
| Ligue 1 | 2015/2016 | share_out_swinging | Montpellier | 186 | 0.441 | 0.351 | 0.09 | 1.554 | 0.033 |
| Ligue 1 | 2015/2016 | share_out_swinging | Nantes | 176 | 0.477 | 0.351 | 0.126 | 1.773 | 0.056 |
| Ligue 1 | 2015/2016 | share_out_swinging | Lille | 197 | 0.497 | 0.351 | 0.147 | 1.896 | 0.006 |
| Ligue 1 | 2015/2016 | share_out_swinging | Saint-Étienne | 201 | 0.517 | 0.351 | 0.167 | 2.096 | 0.0 |
| Ligue 1 | 2015/2016 | share_short | Olympique de Marseille | 223 | 0.157 | 0.1 | 0.057 | 1.964 | 0.01 |
| Ligue 1 | 2015/2016 | share_short | Rennes | 176 | 0.165 | 0.1 | 0.064 | 2.226 | 0.006 |
| Ligue 1 | 2015/2016 | share_short | AS Monaco | 204 | 0.191 | 0.1 | 0.091 | 2.349 | 0.0 |
| Ligue 1 | 2015/2016 | share_short | OGC Nice | 169 | 0.201 | 0.1 | 0.101 | 2.698 | 0.0 |
| NWSL | 2023 | share_in_swinging | North Carolina Courage | 99 | 0.263 | 0.485 | -0.223 | 0.385 | 0.002 |
| NWSL | 2023 | share_in_swinging | KC Current | 97 | 0.289 | 0.485 | -0.197 | 0.44 | 0.019 |
| NWSL | 2023 | share_in_swinging | Chicago Red Stars | 97 | 0.299 | 0.485 | -0.186 | 0.429 | 0.019 |
| NWSL | 2023 | share_in_swinging | Orlando Pride | 122 | 0.689 | 0.485 | 0.203 | 2.388 | 0.019 |
| NWSL | 2023 | share_in_swinging | Washington Spirit | 92 | 0.707 | 0.485 | 0.221 | 2.748 | 0.018 |
| NWSL | 2023 | share_in_swinging | Houston Dash | 97 | 0.753 | 0.485 | 0.267 | 3.646 | 0.0 |
| Premier League | 2015/2016 | share_in_swinging | Manchester City | 257 | 0.093 | 0.395 | -0.302 | 0.152 | 0.0 |
| Premier League | 2015/2016 | share_in_swinging | Liverpool | 266 | 0.267 | 0.395 | -0.128 | 0.555 | 0.027 |
| Premier League | 2015/2016 | share_in_swinging | Norwich City | 188 | 0.649 | 0.395 | 0.254 | 3.004 | 0.0 |
| Premier League | 2015/2016 | share_in_swinging | Southampton | 220 | 0.655 | 0.395 | 0.26 | 2.974 | 0.0 |
| Premier League | 2015/2016 | share_in_swinging | West Bromwich Albion | 188 | 0.729 | 0.395 | 0.334 | 3.992 | 0.0 |
| Premier League | 2015/2016 | share_out_swinging | West Bromwich Albion | 188 | 0.117 | 0.343 | -0.226 | 0.28 | 0.001 |
| Premier League | 2015/2016 | share_out_swinging | Norwich City | 188 | 0.122 | 0.343 | -0.22 | 0.287 | 0.0 |
| Premier League | 2015/2016 | share_out_swinging | Southampton | 220 | 0.127 | 0.343 | -0.215 | 0.299 | 0.002 |
| Premier League | 2015/2016 | share_out_swinging | AFC Bournemouth | 221 | 0.145 | 0.343 | -0.198 | 0.357 | 0.001 |
| Premier League | 2015/2016 | share_out_swinging | Manchester United | 228 | 0.215 | 0.343 | -0.128 | 0.563 | 0.012 |
| Premier League | 2015/2016 | share_out_swinging | Arsenal | 227 | 0.432 | 0.343 | 0.089 | 1.581 | 0.059 |
| Premier League | 2015/2016 | share_out_swinging | Watford | 164 | 0.457 | 0.343 | 0.115 | 1.835 | 0.003 |
| Premier League | 2015/2016 | share_out_swinging | Chelsea | 239 | 0.464 | 0.343 | 0.122 | 1.82 | 0.003 |
| Premier League | 2015/2016 | share_out_swinging | Manchester City | 257 | 0.728 | 0.343 | 0.385 | 5.954 | 0.0 |
| Premier League | 2015/2016 | share_short | Crystal Palace | 219 | 0.037 | 0.135 | -0.098 | 0.294 | 0.001 |
| Premier League | 2015/2016 | share_short | Aston Villa | 166 | 0.048 | 0.135 | -0.087 | 0.378 | 0.077 |
| Premier League | 2015/2016 | share_short | Tottenham Hotspur | 254 | 0.197 | 0.135 | 0.062 | 1.813 | 0.006 |
| Premier League | 2015/2016 | share_short | AFC Bournemouth | 221 | 0.208 | 0.135 | 0.073 | 1.948 | 0.008 |
| Premier League | 2015/2016 | share_short | Leicester City | 196 | 0.219 | 0.135 | 0.084 | 2.134 | 0.008 |
| Premier League | 2015/2016 | share_short | Liverpool | 266 | 0.226 | 0.135 | 0.091 | 2.12 | 0.004 |
| Premier League | 2015/2016 | share_short | Manchester United | 228 | 0.272 | 0.135 | 0.137 | 2.778 | 0.0 |
| Serie A | 2015/2016 | share_in_swinging | Inter Milan | 243 | 0.214 | 0.34 | -0.126 | 0.516 | 0.009 |
| Serie A | 2015/2016 | share_in_swinging | Torino | 182 | 0.22 | 0.34 | -0.12 | 0.556 | 0.04 |
| Serie A | 2015/2016 | share_in_swinging | Chievo | 156 | 0.449 | 0.34 | 0.109 | 1.61 | 0.064 |
| Serie A | 2015/2016 | share_in_swinging | Palermo | 162 | 0.469 | 0.34 | 0.129 | 1.696 | 0.009 |
| Serie A | 2015/2016 | share_in_swinging | Fiorentina | 208 | 0.514 | 0.34 | 0.174 | 2.107 | 0.001 |
| Serie A | 2015/2016 | share_out_swinging | Sassuolo | 201 | 0.134 | 0.397 | -0.262 | 0.243 | 0.0 |
| Serie A | 2015/2016 | share_out_swinging | Fiorentina | 208 | 0.24 | 0.397 | -0.156 | 0.504 | 0.01 |
| Serie A | 2015/2016 | share_out_swinging | Torino | 182 | 0.522 | 0.397 | 0.125 | 1.716 | 0.028 |
| Serie A | 2015/2016 | share_out_swinging | Hellas Verona | 208 | 0.606 | 0.397 | 0.209 | 2.476 | 0.0 |
| Serie A | 2015/2016 | share_short | Hellas Verona | 208 | 0.043 | 0.202 | -0.159 | 0.192 | 0.002 |
| Serie A | 2015/2016 | share_short | Frosinone | 170 | 0.065 | 0.202 | -0.138 | 0.313 | 0.014 |
| Serie A | 2015/2016 | share_short | Inter Milan | 243 | 0.272 | 0.202 | 0.069 | 1.706 | 0.01 |
| Serie A | 2015/2016 | share_short | Sassuolo | 201 | 0.383 | 0.202 | 0.181 | 2.791 | 0.0 |
| Serie A | 2015/2016 | share_short | Atalanta | 189 | 0.402 | 0.202 | 0.2 | 3.137 | 0.0 |
| Serie A Women | 2023/2024 | share_in_swinging | AS Roma W | 195 | 0.256 | 0.489 | -0.233 | 0.34 | 0.0 |
| Serie A Women | 2023/2024 | share_in_swinging | Pomigliano | 82 | 0.317 | 0.489 | -0.172 | 0.451 | 0.01 |
| Serie A Women | 2023/2024 | share_in_swinging | Sassuolo W | 102 | 0.804 | 0.489 | 0.315 | 4.168 | 0.0 |
| Serie A Women | 2023/2024 | share_out_swinging | Sassuolo W | 102 | 0.029 | 0.233 | -0.203 | 0.117 | 0.0 |
| Serie A Women | 2023/2024 | share_short | AS Roma W | 195 | 0.226 | 0.123 | 0.103 | 3.157 | 0.002 |
