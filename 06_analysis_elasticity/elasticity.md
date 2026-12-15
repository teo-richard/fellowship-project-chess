# Fellowship project: the time price of pushing

Does pushing toward a round number respond to its price? Here the price is the **time one more game takes**. If round numbers are goals players trade off against other things, they should push less when reaching R costs more time.

Pushing is measured two ways:
- **the dip below R (depth):** the dip in the probability of stopping below R, against a counterfactual fitted 26–50 points from R, over every game whatever its result. This is the dip δ of `../03_analysis_stop/stop_hazard_split.py` (summed over d = −25 … −1 instead of averaged). It is **not** measure 1 of `../05_analysis_pushing/pushing.md` (`pushing_depth.py`), which splits the dip by a successful push (a win from below R) vs a failed push (a loss from below R). That split isn't interacted with the price here (see "Not done yet").
- **measure 3 (persistence)** from `../05_analysis_pushing/pushing.md`: the extra share of players who reach a round number, compared with a placebo threshold 50 points away, from the same distance below.

This folder interacts each with the price and reports an **elasticity**: the percent change in pushing for a 1% longer game.

Both scripts reuse `../05_analysis_pushing/pushing_common.py` (sample, persistence episodes, chunked fixed-effects OLS with player-clustered SEs). Each has `--check`, which compares the chunked fit with `statsmodels` on 5% of players; both agree to about 1e-13.

**Data and sample.** Every rated Lichess game from 1–4 August 2026 (`games/all_games_aug2026_d04.parquet`), every time control, with the stop-hazard drops (tournament, bot and correspondence games, no rating change, left-truncated sessions, right-censored last games). A break of more than 10 minutes ends a session. Round numbers R = 600 … 2500 **without 1500**: new accounts start there, so ratings 1450–1549 are never used.

## The price

$$m = \text{max minutes} = \frac{2\,(\text{base} + 40 \times \text{increment})}{60}$$

This is the nominal maximum length of a game: two players, each with the base time plus 40 moves' worth of increment (Lichess's convention for estimating game length). With an increment there's no hard maximum. Examples: 1+0 → 2 min, 3+0 → 6, 3+2 → 8.7, 5+0 → 10, 10+0 → 20, 15+10 → 43.3. The price is the centred log of m, $\tilde m = \ln m - \bar m$, with $\bar m$ the mean of $\ln m$ (see the two versions below), where m is that of the game just played (the dip) or of the episode's entry game (measure 3). It stands in for the next game's length, since players mostly repeat a time control.

**Two versions of $\tilde m$:**
- **all variation:** $\bar m$ is the mean of $\ln m$ over the whole sample, so $\tilde m = 0$ is the sample's geometric-mean max length. Most of this variation is **between** pools (geometric mean 2.4 min in bullet, 8.2 in blitz, 21.9 in rapid, 65.8 in classical), where players also differ in other ways.
- **within pool:** $\bar m$ is the mean of $\ln m$ in the game's pool, so $\tilde m = 0$ is the pool's geometric-mean max length, and only slower vs faster games **inside** a pool count (e.g. 3+0 vs 5+0 blitz, 1+0 vs 2+1 bullet, 10+0 vs 15+10 rapid). Pool dummies alone don't do this: they shift each pool's **level** of stopping, but the elasticity comes from how the **dip** varies with $\tilde m$, and with overall $\tilde m$ that variation is mostly bullet's dip vs rapid's dip.

**How much variation there is.** About 10% of player-pool pairs use more than one maximum length (13% of games). In the dip sample, the SD of $\tilde m$ is 0.88 overall, 0.25 within player, and 0.33 within pool (0.11 within player and pool).

**Who identifies the slope.** The player FE α_i absorbs each player's overall level of stopping (or of reaching T), not their dip (or premium). The dip terms 1[d = k]·$\tilde m$ still vary within a player who only ever plays one time control, because d varies from game to game. So the price slope uses two comparisons: the **same player** at different time controls (the switchers, 10% of player-pool pairs), and **different players** at different time controls (a 3+0-only player's dip vs a 5+0-only player's dip). Within pool means both comparisons stay inside one pool; it does not mean only switchers count. The between-player part is open to composition: players who pick 5+0 may push less toward R for reasons other than the price. A switcher-only version would need a player FE per region (below R, above R, far from R) so each player's own dip level is absorbed (not done yet).

---

## `elasticity_time_depth.py` (the dip below R)

### Equation

Linear probability model over every game with −50 ≤ d ≤ 49 (d = post-game rating − nearest R), window K = −25 … 24:

$$
\text{stop}_{ij} = \alpha_i + \lambda_{g(j)} + \sum_{k \in K}\theta_k \mathbf{1}[d_{ij}=k] + \sum_{k \in K}\phi_k \mathbf{1}[d_{ij}=k]\, \tilde m_{ij} + f(d_{ij}) + \tilde m_{ij} f_m(d_{ij}) + \kappa \tilde m_{ij} + \text{result} + \text{pool} + R + \varepsilon_{ij}
$$

- **$\theta_k$:** stop rate at d = k minus the counterfactual, at the average price ($\tilde m$ = 0) (the same symbol as the per-d effect in `../03_analysis_stop/stop_hazard_split.md`).
- **$\phi_k$:** how that effect changes per unit of $\tilde m$ (i.e. of $\ln m$).
- **f, $f_m$:** cubics in d/50. $f_m$ has every term multiplied by $\tilde m$, so the counterfactual's shape can change with $\tilde m$ too. The d dummies absorb the games in K, so both are fitted from games 26–50 points from R.
- **κ:** how stopping in general changes with max minutes (absorbed into the counterfactual).
- Player FE, game-in-session dummies, result (draw, loss), pool and R dummies. SEs clustered by player.
- **Main fit (`--pool-dips`, within pool):** each pool p other than bullet also gets its own dip and counterfactual shape, $+\sum_{k \in K}\psi_{p,k}\mathbf{1}[d_{ij}=k]\mathbf{1}[\text{pool}_{ij}=p] + \mathbf{1}[\text{pool}_{ij}=p]\,f_p(d_{ij})$. Then $\theta_k$ is bullet's effect, $\theta_k + \psi_{p,k}$ pool p's, and the dip in the elasticity is the game-weighted average over pools, $\bar\theta_k = \theta_k + \sum_p \text{share}_p\,\psi_{p,k}$ (written $\theta_k$ below where it doesn't matter). φ stays one slope for all pools; `--pool-slopes` relaxes that.

The dip below R at price $\tilde m$ is $\sum_{k<0}(\theta_k + \phi_k \tilde m)$. A 1% increase in max minutes raises $\tilde m$ by 0.01 and changes the dip by $0.01 \sum \phi_k$, a fraction $0.01 \sum \phi_k / (\sum \theta_k + \tilde m \sum \phi_k)$ of the dip. In percent per 1% (the 0.01 and the 100 cancel), the **elasticity of the dip with respect to max minutes** at price $\tilde m$ is

$$\varepsilon(\tilde m) = \frac{\sum_{k<0}\phi_k}{\sum_{k<0}\theta_k + \tilde m\sum_{k<0}\phi_k} \qquad\text{and at the average length (\tilde m = 0)}\qquad \varepsilon(0) = \frac{\sum_{k<0}\phi_k}{\sum_{k<0}\theta_k}$$

The headline numbers are ε(0). Because the dip is a straight line in $\tilde m$, the elasticity is larger in size at longer games, where the dip is shallower (table by time control below). A negative ε means a longer game makes the dip shallower: less pushing. The same ratio over k ≥ 0 is the elasticity of the extra stopping above R.

**Standard errors.** Sums of coefficients use the full clustered covariance V (SE = √(w′Vw)). Elasticities are ratios of such sums, so their SEs use the delta method: SE = √(g′Vg), with g the gradient of the ratio with respect to the coefficients (computed numerically in the per-pool table; for the overall elasticity, the numerical and analytical versions agree: −0.545, SE 0.155). Each run saves the coefficients and V to `results/elasticity_time_depth_<tag>.npz`, so other ratios can be computed without refitting.

**Sample.** Draws and falls are kept here (there's no win/loss split); ultrabullet is left out (one time control). 18,661,612 games from 781,620 players after dropping 123,945 games of players with one game.

### Results

| $\tilde m$ varies | Σθ below R (SE) | Σφ below R (SE) | **Elasticity of the dip** | Elasticity of the excess above R |
|---|---|---|---|---|
| All variation | −0.236 (0.012) | +0.033 (0.013) | **−0.14** (0.06) | −0.11 (0.08) |
| **Within pool, a dip per pool (`--pool-dips`), main** | −0.236 (0.012) | +0.129 (0.036) | **−0.55** (0.16) | −0.29 (0.22) |
| Within pool, one dip for all pools (`--within-pool`, check) | −0.236 (0.012) | +0.129 (0.036) | **−0.55** (0.16) | −0.29 (0.22) |

κ = +0.075 (SE 0.001) with all variation, +0.074 (0.002) within pool: far from R, players stop more after longer games.

- **Players push less when a game takes longer.** With all variation, a 1% longer maximum game makes the dip below R 0.14% shallower. Within pool, 0.55% shallower: going from 3+0 (6 min) to 5+0 (10 min) blitz (log difference 0.51) makes the dip about 28% shallower (0.129 × 0.51 / 0.236).
- **The within-pool elasticity is about four times larger** and noisier (SE 0.16). Comparing pools mixes the time price with other differences between bullet and rapid players, which seems to pull the estimate toward 0. The within-pool number is the cleaner one; the all-variation one is a lower bound in size.
- **The extra stopping above R** also shrinks with longer games, but not significantly in either version.
- **Main fit: a dip per pool.** `--pool-dips` gives each pool (bullet as reference) its own dip, $\psi_{p,k} \cdot \mathbf{1}[d = k] \cdot \mathbf{1}[\text{pool} = p]$, and its own counterfactual shape, so $\phi_k$ can only come from comparing faster and slower games inside the same pool, by construction. The elasticity's denominator is then the game-weighted average dip over pools. It is the main fit (since 2 Dec 2026; before, the plain within-pool fit was) because it makes the within-pool comparison hold exactly rather than through centring, and because the support figure (`elasticity_support.py`) and `--pool-slopes` are built on it. **Check, one dip for all pools** (`--within-pool`): the same to three decimals (−0.545, SE 0.155; above R −0.292, SE 0.221), so centring the price within pool was already close to enough. The pools' own dips at the average price (Σ over d < 0) are similar: bullet −0.247 (0.018), blitz −0.243 (0.018), rapid −0.195 (0.030), classical −0.195 (0.166). 308 regressors; about 10 minutes and 6 GB.

**One-month test on the server (June 2026, 11 Dec 2026, `--pool-dips`, `MAX_CORES=2`; a timing test, not a result to cite).** 16,141 s (4 h 29 min), peak memory 37.8 GB; output tagged `d30_gap10_bw25_pooldips`. The elasticity of the effect below R is −0.337 (SE 0.061) and above R −0.554 (0.084), against −0.55 (0.16) and −0.29 (0.22) on d04. By time control at its own length, the dip's elasticity runs from −0.316 (0.052) for 3+0 to −0.470 (0.117) for 15+10; 10+0 is −0.345 (0.063). Scaled to June–August (3.1 times June): about 14 hours at 2 cores and about 115–130 GB (memory is nearly all the loaded sample). The 581-regressor fits (`--pool-slopes`, `elasticity_arc.py`) weren't tested: by the number of regressors they take 1.9 to 3.6 times as long, so 27–50 hours at 2 cores on June–August, and about 12 GB more memory for the per-player means.

### Elasticities by pool (`--pool-dips`, the main fit)

φ is shared across pools (a slower game changes every pool's dip by the same amount), and each pool has its own dip, so pool p's elasticity at price $\tilde m$ is

$$\varepsilon_p(\tilde m) = \frac{\sum_{k<0}\phi_k}{\sum_{k<0}\theta_k + \sum_{k<0}\psi_{p,k} + \tilde m\sum_{k<0}\phi_k}$$

(no ψ for bullet, the reference pool). With $\bar m$ the pool's mean of $\ln m$, $\tilde m = 0$ is each pool's geometric-mean max length.

**At each pool's average length** (delta-method SEs):

| Pool | Average max length | Share of games | Dip, $\sum(\theta + \psi_p)$ | **Elasticity $\varepsilon_p(0)$** |
|---|---|---|---|---|
| Bullet | 2.4 min | 36.0% | −0.247 (0.018) | **−0.52** (0.15) |
| Blitz | 8.2 min | 46.3% | −0.243 (0.018) | **−0.53** (0.15) |
| Rapid | 21.9 min | 17.1% | −0.195 (0.030) | **−0.66** (0.21) |
| Classical | 66.4 min | 0.6% | −0.195 (0.166) | −0.66 (0.59) |
| Game-weighted average of the four elasticities | | | | −0.549 (0.156) |
| Elasticity of the game-weighted average dip | | | −0.236 | −0.545 (0.155) |

- Every pool's elasticity is clearly negative except classical, which has too few games (0.6%) to say.
- Rapid's is larger because its dip is shallower: the same change in the dip (Σφ is shared) is a larger percent of it. The pool differences come only from the size of each pool's dip, since the model assumes the same φ everywhere. `--pool-slopes` (next section) drops that assumption.
- **Two ways to average.** The average of the pools' elasticities (−0.549) weights each pool by its share of games. The elasticity of the average dip (−0.545) also weights by dip size, so the deeper-dip pools (bullet, blitz) count a bit more. It answers "by what percent does total pushing shrink when every game gets 1% longer". They differ only in the third decimal because the pools' dips are similar.

**At common time controls**, $\tilde m = \ln m - \bar m$ with $\bar m$ the pool's mean of $\ln m$:

| Pool | Time control | Max minutes | $\tilde m$ | Dip at $\tilde m$ (SE) | **Elasticity $\varepsilon_p(\tilde m)$** |
|---|---|---|---|---|---|
| Bullet | 1+0 | 2.0 | −0.19 | −0.271 (0.019) | −0.47 (0.13) |
| Bullet | 2+1 | 5.3 | +0.79 | −0.145 (0.035) | −0.89 (0.44) |
| Blitz | 3+0 | 6.0 | −0.32 | −0.283 (0.021) | −0.45 (0.11) |
| Blitz | 3+2 | 8.7 | +0.05 | −0.236 (0.018) | −0.55 (0.16) |
| Blitz | 5+0 | 10.0 | +0.19 | −0.218 (0.019) | −0.59 (0.19) |
| Blitz | 5+3 | 14.0 | +0.53 | −0.174 (0.026) | −0.74 (0.30) |
| Rapid | 10+0 | 20.0 | −0.09 | −0.207 (0.031) | −0.62 (0.19) |
| Rapid | 10+5 | 26.7 | +0.20 | −0.170 (0.031) | −0.76 (0.28) |
| Rapid | 15+10 | 43.3 | +0.68 | −0.108 (0.039) | −1.19 (0.69) |

Within each pool the elasticity grows in size with game length, because the fitted dip shrinks along a straight line in $\tilde m$. The values far above a pool's average (2+1 bullet, 15+10 rapid) are extrapolations of that line with wide SEs; whether the dip really flattens that much would need a more flexible dependence on $\tilde m$ (e.g. a dip per common time control).

### A price slope per pool (`--pool-slopes`)

**Why.** With `--pool-dips` every pool shares one Σφ, so the per-pool elasticities above differ only through each pool's base dip, and rapid's −0.66 is mostly the faster pools' slope divided by rapid's base. `--pool-slopes` gives each pool its own slope of the dip, $\phi_k + \phi_{p,k}$, and its own slope of the counterfactual ($\kappa_p$ and $f_{m,p}$), so a pool's φ can't pick up a difference in how its counterfactual moves with $\tilde m$:

$$
\ldots + \sum_{p \neq \text{bullet}} \Big[\sum_{k \in K}\phi_{p,k}\,\mathbf{1}[d_{ij}=k] + \kappa_p + f_{m,p}(d_{ij})\Big]\,\tilde m_{ij}\,\mathbf{1}[\text{pool}_{ij}=p]
$$

added to the `--pool-dips` equation. Pool p's elasticity at its geometric-mean length is $\varepsilon_p(0) = \sum_{k<0}(\phi_k + \phi_{p,k}) / \sum_{k<0}(\theta_k + \psi_{p,k})$; the pooled one is the elasticity of the game-weighted average dip, with the game-weighted slope. A Wald test asks whether the pools' slopes below R are equal. Same sample (18,661,612 games, 781,620 players), 470 regressors; checked against statsmodels on 5% of players (max coefficient gap 6e−14). Output: `results/elasticity_time_depth_d04_gap10_bw25_poolslopes.npz`, `figures/elasticity_time_depth/elasticity_time_depth_d04_gap10_bw25_poolslopes.png`.

| Pool | Share of games | Dip below R at $\tilde m = 0$ (SE) | **Own slope Σφ (SE)** | **Elasticity $\varepsilon_p(0)$** | One slope (`--pool-dips`) |
|---|---|---|---|---|---|
| Bullet | 36.0% | −0.248 (0.018) | +0.129 (0.046) | **−0.52** (0.19) | −0.52 (0.15) |
| Blitz | 46.3% | −0.241 (0.018) | +0.194 (0.060) | **−0.80** (0.26) | −0.53 (0.15) |
| Rapid | 17.1% | −0.197 (0.030) | −0.227 (0.159) | **+1.15** (0.82) | −0.66 (0.21) |
| Classical | 0.6% | −0.185 (0.166) | +0.057 (0.430) | −0.31 (2.36) | −0.66 (0.59) |
| Elasticity of the game-weighted average dip | | −0.236 | +0.098 (0.043) | **−0.41** (0.18) | −0.545 (0.155) |
| Game-weighted average of the pool elasticities | | | | −0.36 (0.20) | −0.549 (0.156) |

Wald test, equal slopes below R: bullet, blitz, rapid χ²(2) = 6.13, **p = 0.047**; with classical χ²(3) = 6.16, p = 0.104.

At common time controls (own slope): bullet 1+0 −0.47 (0.16), 2+1 −0.88 (0.56); blitz 3+0 −0.64 (0.17), 3+2 −0.84 (0.28), 5+0 −0.95 (0.36), 5+3 −1.40 (0.79); rapid 10+0 +1.28 (1.03), 10+5 +0.94 (0.55), 15+10 +0.64 (0.26).

- **Bullet and blitz hold up on their own slopes.** Bullet's own slope (+0.129) is the shared one; blitz's is steeper (+0.194), so its elasticity rises to −0.80 (0.26).
- **Rapid's dip doesn't shrink with game length.** Its own slope is negative (−0.227, SE 0.159), so its elasticity is positive and not significant (+1.15, SE 0.82). This matches the arc estimates (rapid's own dip deepens from 10+0 to 15+10). The −0.66 under one slope was borrowed from bullet and blitz.
- **The slopes differ** (p = 0.047 for bullet, blitz, rapid), so a single slope isn't supported for the dip.
- **Pooled, the dip elasticity is smaller:** −0.41 (0.18) instead of −0.545 (0.155), since rapid now pulls the other way. Still negative at about 2.3 SEs.
- **Benchmarks (pooled, below R):** stop scale +0.242, continue scale −0.120; elasticity minus them −0.66 (0.18) and −0.29 (0.18). On the cautious continue scale, R's effect is no longer clearly price-sensitive once rapid has its own slope.
- **Above R** (pooled): Σφ −0.101 (0.043), elasticity −0.62 (0.27).

### Against a benchmark, on two scales

**Why it's needed.** The dip is a difference in stop probabilities (percentage points), and the stop rate it's measured against moves with the price: far from R, players stop more after longer games (κ ≈ +0.075). If round numbers changed stopping by a **fixed proportion**, the pp dip would change with game length even if the round-number motive didn't respond to the price at all. Measure 3 has the same issue, and there the two scales are reaching and not reaching. Here it's the elasticity of the counterfactual stop rate $p_k$ (the stop rate the polynomial predicts at d = k without a round number).

**Two price responses.** Players do respond to the price in this benchmark: far from R they stop more after longer games, which is κ (and $f_m$ near R). That's a response of their stopping in general, with or without a round number nearby. What the benchmark holds fixed is the **round-number response**: the proportion $c_k$ by which R changes stopping is the same at every price. So the benchmark isn't "players ignore the price"; it's "the round-number motive ignores the price". The dip still moves with $\tilde m$, but only because the stop rate it scales with moves.

**Two scales.** A probability of stopping is also a probability of continuing. In pp the two are the same: a 1 pp fall in stopping is a 1 pp rise in continuing. But "a fixed proportion" means something different on each, because the bases differ (about 33% stopping, 67% continuing) and move in opposite directions with the price:
- **Stop scale**: round numbers cut stopping by a fixed share, dip$_k = c_k\,p_k$. Since $p_k$ rises with $\tilde m$, the dip would get *deeper* with longer games: benchmark $= \sum_k \text{dip}_k\,(p_k'/p_k) / \sum_k \text{dip}_k$.
- **Continue scale**: round numbers raise continuing by a fixed share, dip$_k = -c_k(1-p_k)$. Since $1-p_k$ falls with $\tilde m$, the dip would get *shallower*: benchmark $= \sum_k \text{dip}_k\,(-p_k'/(1-p_k)) / \sum_k \text{dip}_k$.

**Example** (blitz 3+0 → 5+0, Δm = 0.51; the counterfactual stop rate rises from 33.1% to 36.9% at slope 0.075; a dip of 0.94 pp per bin, Σθ = −0.236 over 25 bins):

| | At 3+0 | At 5+0 | Change in the dip |
|---|---|---|---|
| Stop rate / continue rate | 33.1% / 66.9% | 36.9% / 63.1% | |
| Stop scale: R cuts stopping by 2.8% of the stop rate | 0.94 pp | 1.05 pp | **+11%** (deeper) |
| Continue scale: R raises continuing by 1.4% of the continue rate | 0.94 pp | 0.89 pp | **−6%** (shallower) |

The same 0.94 pp dip is 2.8% of stopping and 1.4% of continuing. Longer games make stopping more common and continuing less common, so a fixed share of the first grows and a fixed share of the second shrinks. These are the two benchmarks below (+0.226 and −0.112 per unit of $\tilde m$, × 0.51).

$p_k' = \kappa + f_m(k)$ is the counterfactual's slope in $\tilde m$. $p_k$ (at $\tilde m$ = 0) is the mean stop rate in bin k minus the fitted dip terms there: with the d dummies and player FE, residuals sum to zero within each bin. The bins' mean stop rates are treated as known. Each benchmark is the dip-weighted average over d < 0 (the elasticity of a sum is the weighted average of the elasticities of its parts). The data can't tell which scale is right, so both are reported. Elasticity − benchmark = how much $c_k$ itself falls with the price, i.e. the round-number motive's own price response (delta-method SEs). Zero means the dip moves only because general stopping moves; negative means players push less toward R when each game takes more time.

**Results** (below R; the counterfactual stop rate is 0.331, with slope +0.075 to +0.076 per unit of $\tilde m$):

| $\tilde m$ varies | Elasticity of the dip | Benchmark, stop scale | Benchmark, continue scale | **Minus stop-scale** | **Minus continue-scale** |
|---|---|---|---|---|---|
| All variation | −0.141 (0.057) | +0.226 (0.004) | −0.112 (0.002) | −0.367 (0.056) | **−0.029** (0.058) |
| **Within pool, a dip per pool (main)** | −0.545 (0.155) | +0.226 (0.005) | −0.112 (0.003) | −0.772 (0.152) | **−0.433** (0.157) |
| Within pool, one dip (check) | −0.545 (0.155) | +0.226 (0.005) | −0.112 (0.003) | −0.772 (0.152) | **−0.433** (0.156) |

Above R (excess stopping): all variation −0.113 (0.082) against +0.223 / −0.111, differences −0.336 (0.084) / −0.002 (0.082). Within pool −0.291 (0.220) against +0.218 / −0.109, differences −0.509 (0.223) / −0.182 (0.218).

- **Within pool, the round-number motive itself responds to the price on either scale.** On the stop scale the difference is −0.77 (5 SEs). On the more cautious continue scale it's −0.43 (2.8 SEs).
- **With all variation, it depends on the scale.** −0.14 is almost exactly the continue-scale benchmark (−0.11; difference −0.03, SE 0.06). If round numbers raise the chance of continuing by a fixed share, comparing bullet with rapid shows no round-number price response: the dip shrinks only because players stop more after longer games in general. This is the same pattern as measure 3 on its cautious scale, the share of reaching (−0.08, SE 0.07).
- The excess stopping above R is not distinguishable from the continue-scale benchmark in either version.

### What "a 1% longer game" means, and where it's an extrapolation (`elasticity_support.py`)

A game's maximum length is fixed by its time control. Nobody plays "the same game, 1% longer", and $\tilde m$ never moves by 1 or by 0.01 inside a game. $\tilde m$ only takes a few values per pool, one per time control. φ is the slope of a straight line through those few points. The headline elasticity converts that slope into percent at $\tilde m$ = 0, the pool's average length: it's the slope of the line divided by the line's height there. The figure draws exactly that. It runs no new regression: it reads the `--pool-dips` coefficients and covariance from `results/elasticity_time_depth_d04_gap10_bw25_pooldips.npz` and rebuilds the same sample only to count games by time control (about 40 seconds).

- **Top row:** the share of each pool's games at each max length. Blue = games by players who use two or more max lengths in that pool: 13.1% of bullet games, 12.7% of blitz, 11.0% of rapid. Only these give a within-player comparison of prices. The player FE absorbs each player's stop rate, not their dip, so the grey games (one max length) also identify φ, by comparing different players' dips at different max lengths (see "Who identifies the slope" above).
- **Bottom row:** the fitted dip below R at price $\tilde m$, $\sum_{k<0}(\theta_k + \psi_{p,k} + \phi_k \tilde m)$, with its 95% CI (delta method). The line is solid between the smallest and largest time controls with at least 5% of the pool's games, and dashed with a grey band outside them. Common time controls are marked.
- **Orange: the headline elasticity.** The orange point is the base, the dip at $\tilde m$ = 0. The orange triangle shows the slope: a step of 0.25 in $\tilde m$ moves the dip by 0.25 × Σφ = +0.032. The box gives the ratio, with its delta-method SE.

| Pool | Data range (time controls ≥ 5% of games) | Base: dip(0) (SE) | Slope Σφ (SE) | ε(0) = Σφ / dip(0) (SE) |
|---|---|---|---|---|
| Bullet (2.4 min) | 1+0 … 2+1 ($\tilde m$ −0.19 … +0.79) | −0.247 (0.018) | +0.129 (0.036) | −0.52 (0.15) |
| Blitz (8.2 min) | 3+0 … 5+3 ($\tilde m$ −0.32 … +0.53) | −0.243 (0.018) | +0.129 (0.036) | −0.53 (0.15) |
| Rapid (21.9 min) | 10+0 … 10+5 ($\tilde m$ −0.09 … +0.20) | −0.195 (0.030) | +0.129 (0.036) | −0.66 (0.21) |

A 1% longer game raises $\tilde m$ by 0.01, so the dip moves by 0.01 × 0.129 = +0.0013, which is 0.52% of bullet's base, 0.53% of blitz's and 0.66% of rapid's. The slope is the same in every pool (one φ for all pools); only the base differs.

- **The headline elasticity isn't an extrapolation.** $\tilde m$ = 0 lies inside each pool's data range.
- **Extrapolation enters at the ends.** In rapid, 15+10 has 4.5% of the games and lies outside the 5% range. Its dip on the line (−0.108) and elasticity (−1.19, in the table above) come from extending the line fitted mostly on 10+0 vs 10+5. The same applies to anything below 1+0 or above 2+1 in bullet, and outside 3+0 … 5+3 in blitz.
- **The line through the points is an assumption.** `elasticity_arc.py` (below) drops it: each time control gets its own dip, and arc elasticities compare real time controls directly.

Output: `figures/elasticity_support/elasticity_support_d04_gap10_bw25.png`.

**Figures.** `figures/elasticity_time_depth/elasticity_time_depth_d04_gap10_bw25.png`, `_withinpool.png` and `_pooldips.png`: $\theta_k$ (left) and $\phi_k$ (right) with 95% CIs. With all variation, $\phi_k$ is mostly positive below R (between +0.0005 and +0.0046 at d = −16 … −8) and negative just above R (between −0.001 and −0.006 at d = 0 … 3). Each run takes about 5 minutes and 6.5 GB.

---

## `elasticity_time_persistence.py` (measure 3)

### Equation

Over persistence episodes (`pushing_common.persistence_episodes`, X = 25), as in `pushing_persistence.py` plus the price:

$$
\text{reached}_e = \alpha_i + \beta\,\text{Real}_e + \beta_m\,\text{Real}_e\, \tilde m_e + \kappa\, \tilde m_e + \text{gap dummies} + \text{entry} + \lambda_{g(e)} + \text{pool} + c(T_e) + \text{own level}_e + \varepsilon_e
$$

- **β:** real − placebo gap in the chance of reaching T, at the average max time.
- **$\beta_m$:** how that gap changes per unit of $\tilde m$ (i.e. of $\ln m$) of the entry game.
- **κ:** how the chance of reaching any threshold changes with max minutes.
- Controls as in measure 3: starting-distance dummies, entry type, game-in-session dummies, pool dummies, cubic in (T − 1500)/1000, own-level bins. Player FE; SEs clustered by player.
- **Elasticity** of the real − placebo gap with respect to max minutes. The gap at price $\tilde m$ is $\beta + \beta_m \tilde m$, so $\varepsilon(\tilde m) = \beta_m / (\beta + \beta_m \tilde m)$; the reported number is $\varepsilon(0) = \beta_m / \beta$, at the average max length (delta-method SE). One β and $\beta_m$ for all pools, so there are no per-pool elasticities here yet (that would need Real × pool interactions).
- **What the elasticity is not.** It's the % change in the real − placebo **gap**, not in the probability of reaching a real threshold. And "1%" is 1% of max minutes, a change of 0.01 in $\tilde m$.
- **Two scales.** The premium as a share of reaching, $\beta_m/\beta - \kappa/\bar p_0$, and as a share of not reaching, $\beta_m/\beta + \kappa/(1-\bar p_0)$, explained below. The script also prints the total elasticity of reaching a real threshold, $(\kappa + \beta_m)/\bar p_1$. Delta-method SEs, with the mean reach rates $\bar p_0$, $\bar p_1$ treated as known (1.8–1.9 million episodes each).

### Why the elasticity of β needs a benchmark, on two scales

A negative $\beta_m$ doesn't by itself show that players push less toward R when pushing costs more. Part of it would happen even if the pull of round numbers didn't depend on the price at all, simply because sessions with longer games hold fewer games.

**Fewer games, fewer chances.** An episode starts at the first game that leaves the player 1 … X points below T. They can get there from below (a win), from above (a loss from T or higher) or from inside the band (the game started in the band too, mostly a session's first game in the pool). A player who starts the session in the band only has an episode once a game *ends* there, so one who reaches T in their first game never has one. From there, reaching T means a later game in the session ends at or above T, so the rating has to climb back up before the session ends. Losses along the way are fine, but each game is one more chance for the rating to get there. With longer games, sessions hold fewer games (κ < 0: the chance of reaching *any* threshold falls with $\tilde m$). Fewer games means fewer chances to reach T, whether T is a round number or a placebo.

**A premium that only scales with the chances.** Suppose a round number raises the chance of reaching T by a fixed *proportion* r of the ordinary chance, the same r for every game length:

$$
p_1 = p_0\,(1 + r) \quad\Rightarrow\quad \beta = p_1 - p_0 = r\,p_0 .
$$

Here $p_0$ is the chance of reaching a placebo T and $p_1$ of reaching a real one. If r doesn't move with $\tilde m$, β is a fixed share of $p_0$, so when longer games cut $p_0$ by some percent, they cut β by the same percent:

$$
\frac{d \log \beta}{dm} = \frac{d \log p_0}{dm} = \frac{\kappa}{\bar p_0}.
$$

**$p_0$ vs $\bar p_0$.** $p_0$ (and $p_1$) is the chance of reaching T, which changes with the price: $p_0(\tilde m)$. In the linear model its slope is the constant κ, so its elasticity $\kappa / p_0(\tilde m)$ depends on where along $\tilde m$ it's measured. $\bar p_0$ is one number: the share of placebo episodes in the sample that reach T (15.2%; $\bar p_1$ = 16.0% for real ones). $\tilde m$ is centered, so $\tilde m$ = 0 is the average price, and $\bar p_0$ stands in for $p_0(0)$. That gives the elasticity at the average price, the same point where $\beta_m/\beta$ is measured. The SEs treat $\bar p_0$ and $\bar p_1$ as known, which is harmless with 1.8–1.9 million episodes each.

**What the benchmark is, and isn't.** $\kappa/\bar p_0$ is the elasticity of reaching a threshold nobody cares about: how the reach rate falls with $\tilde m$ when the threshold plays no part in anyone's choices. Players don't need to know how many games are left. Their sessions just hold fewer games when games are longer (for example, because they have a fixed amount of time to play), and that alone lowers the reach rate. It is **not** the elasticity of β when players don't care about round numbers: then β = 0 and has no elasticity. It's the elasticity of β when players do care about round numbers, but by the same proportion r at every price. The pull of R is then unchanged, and β falls only because the ordinary chance it scales with falls.

**Two price responses.** Players do respond to the price in this benchmark: with longer games they play fewer games per session, which is κ. That's a response of their play in general, the same for every threshold. What the benchmark holds fixed is the **round-number response**: r, the extra pull of R, is the same at every price. So the benchmark isn't "players ignore the price"; it's "the round-number motive ignores the price".

**Why compare in percent, not in pp.** β (about 1.1 pp) is small next to $p_0$ (15.2%). A fall of 0.1 pp is tiny for $p_0$ but large for β, so pp changes can't be compared. Elasticities put both on the same scale.

**What's left is the price response.** $\beta_m/\beta - \kappa/\bar p_0$ is how much faster the premium shrinks than the chances do, i.e. how much r itself falls when pushing costs more. If it's zero, the premium shrinks only because players play fewer games overall; if it's negative, the round-number motive itself weakens: players put less extra effort into reaching R when each game takes more time.

**Two scales.** As with the dip, "a fixed proportion r" depends on the base. Reaching and not reaching are two sides of the same outcome: in pp, a 1 pp rise in reaching is a 1 pp fall in not reaching. But as a percent, the same 1.1 pp premium is 7.2% of the reach rate (15.2%) and 1.3% of the not-reach rate (84.8%). Longer games move the two bases in opposite directions:
- **Reach scale:** R raises the chance of reaching by a fixed share of the ordinary reach rate, β = r $p_0$. $p_0$ falls with $\tilde m$, so β would *shrink*: benchmark $\kappa/\bar p_0$ (−0.26 within pool). The premium as a share of reaching has elasticity $\beta_m/\beta - \kappa/\bar p_0$.
- **Not-reach scale:** R cuts the chance of *not* reaching by a fixed share of the ordinary not-reach rate, β = r (1 − $p_0$). 1 − $p_0$ rises with $\tilde m$, so β would *grow* a little: benchmark $-\kappa/(1-\bar p_0)$ (+0.05 within pool). The premium as a share of not reaching has elasticity $\beta_m/\beta + \kappa/(1-\bar p_0)$.

Neither is wrong; they're different statements, and the data can't tell which share is the one R keeps fixed. Both are reported. Note the order is the reverse of the dip's: here the reach scale is the cautious one.

**Example with the within-pool estimates** (blitz 3+0 → 5+0, Δm = 0.51):

| | At the average price | Change at 5+0 vs 3+0 | % change |
|---|---|---|---|
| Placebo reach rate $p_0$ | 15.2% | κ × 0.51 = −2.0 pp | −13% |
| Placebo not-reach rate 1 − $p_0$ | 84.8% | +2.0 pp | +2.3% |
| **Premium β (estimated)** | 1.10 pp | $\beta_m$ × 0.51 = −0.46 pp | **−42%** |
| β if R's share of reaching were fixed (7.2% of $p_0$) | 1.10 pp | → 0.96 pp | −13% |
| β if R's share of not reaching were fixed (1.3% of 1 − $p_0$) | 1.10 pp | → 1.13 pp | +2.3% |

Longer games cut the chance of reaching any threshold by 13%. If R's effect were a fixed share of reaching, the premium would also fall by 13%, to 0.96 pp; if it were a fixed share of not reaching, it would rise slightly, to 1.13 pp. It falls by 42%, to 0.64 pp, more than either. (In elasticities: −0.83 against −0.26 or +0.05; see the results below.)

**Sample.** 3,707,449 episodes from 542,556 players (the measure 3 sample). SD of $\tilde m$: 0.88 overall, 0.33 within pool, 0.29 within player.

### Results

Raw real − placebo gap in the share that reaches T, by pool: ultrabullet +1.7 pp (8,683 episodes), bullet +1.3 pp, blitz +0.6 pp, rapid +0.5 pp, classical +0.1 pp (33,746 episodes). The gap shrinks steadily as games get longer.

| $\tilde m$ varies | β (SE) | $\beta_m$ (SE) | κ (SE) | **Elasticity of β** |
|---|---|---|---|---|
| All variation | +0.0107 (0.0006) | −0.0038 (0.0007) | −0.042 (0.002) | **−0.35** (0.07) |
| Within pool | +0.0110 (0.0006) | −0.0091 (0.0018) | −0.039 (0.002) | **−0.83** (0.18) |

- **The extra persistence at round numbers shrinks when games take longer.** With all variation, a 1% longer game lowers the real − placebo gap by 0.35%. Within pool, by 0.83%: from 3+0 to 5+0 blitz, the gap falls by about 42% (0.0091 × 0.51 / 0.0110).
- **Again the within-pool elasticity is larger** (more than twice) and noisier.
- κ < 0: with longer games, players are less likely to reach any threshold, round or not, since they play fewer games per session.
- β at the average price (1.07–1.10 pp) is close to the main measure 3 estimate (1.13 pp).

**On the two scales.** Mean reach rates: 15.2% of placebo episodes and 16.0% of real ones reach T.

| $\tilde m$ varies | Premium in pp, $\beta_m/\beta$ | Placebo reach rate, $\kappa/\bar p_0$ | Placebo not-reach rate, $-\kappa/(1-\bar p_0)$ | **Premium as a share of reaching** | **Premium as a share of not reaching** | Real reach rate, $(\kappa+\beta_m)/\bar p_1$ |
|---|---|---|---|---|---|---|
| All variation | −0.352 (0.070) | −0.273 (0.012) | +0.049 (0.002) | **−0.080** (0.073) | **−0.401** (0.070) | −0.284 (0.011) |
| Within pool | −0.825 (0.177) | −0.255 (0.013) | +0.046 (0.002) | **−0.570** (0.184) | **−0.870** (0.176) | −0.299 (0.012) |

- **Within pool, R's effect shrinks with the price on both scales.** A 1% longer game makes players 0.26% less likely to reach any threshold, but shrinks the round-number premium by 0.83%. As a share of reaching, R's effect falls 0.57% (3.1 SEs); as a share of not reaching, 0.87% (4.9 SEs).
- **With all variation, it depends on the scale.** As a share of reaching, R's effect doesn't change (−0.08, SE 0.07): comparing bullet with rapid, the premium shrinks about as fast as reaching any threshold does. As a share of not reaching, it falls 0.40% (5.7 SEs).
- **The reach scale is the cautious one here** (the not-reach rate barely moves, since 85% of episodes don't reach T), the reverse of the dip, where the continue scale is the cautious one.
- **The probability of reaching a real threshold** falls by about 0.3% per 1% longer game. That's modest because most of it is ordinary progress (15.2 of the 16.0%). Only the small premium on top reacts strongly.

### A premium and a slope per pool (`--pool-slopes`)

**Why.** Above, β and $\beta_m$ are one level and one slope for all pools, so every pool has the same elasticity. `--pool-slopes` (within pool only) adds $[\beta_p\,\text{Real}_e + \beta_{m,p}\,\text{Real}_e\,\tilde m_e + \kappa_p\,\tilde m_e]\,\mathbf{1}[\text{pool}_e=p]$ for every pool but bullet. Pool p's elasticity at its geometric-mean length is $(\beta_m + \beta_{m,p})/(\beta + \beta_p)$. Ultrabullet has one time control, so it gets its own premium but no slope. 95 regressors; checked against statsmodels on 5% of players (max coefficient gap 1e−13). Output: `results/elasticity_time_persistence_d04_gap10_x25_poolslopes.npz`.

| Pool | Share of episodes | Premium at $\tilde m = 0$ (SE) | **Own slope (SE)** | **Elasticity (SE)** |
|---|---|---|---|---|
| Bullet | 29.4% | +0.0146 (0.0011) | −0.0081 (0.0025) | **−0.55** (0.18) |
| Blitz | 48.0% | +0.0094 (0.0010) | −0.0093 (0.0031) | **−0.98** (0.35) |
| Rapid | 21.4% | +0.0084 (0.0014) | −0.0104 (0.0062) | −1.25 (0.78) |
| Classical | 0.9% | +0.0042 (0.0058) | −0.0205 (0.0130) | −4.9 (7.6) |
| Ultrabullet | 0.2% | +0.0056 (0.0102) | no variation in $\tilde m$ | |
| Episode-weighted average premium (bullet … classical) | | | | **−0.87** (0.21) |

Wald test, equal slopes: bullet, blitz, rapid χ²(2) = 0.18, **p = 0.92**; with classical χ²(3) = 0.99, p = 0.80.

- **The slopes are the same in every pool** (about −0.008 to −0.010 per unit of $\tilde m$), so one slope fits persistence well, unlike the dip.
- **The elasticities differ because the premiums differ:** bullet's premium is about 1.5 times blitz's, so the same slope is a smaller share of it.
- **The pooled elasticity barely moves:** −0.87 (0.21), against −0.83 (0.18) with one slope.

---

## `elasticity_arc.py` (arc elasticities between real time controls)

**Question.** The headline elasticities are point elasticities on a straight line in $\tilde m$. Do real time controls, each with its own estimate, give the same answer?

**Equations.** Each common time control c (bullet 1+0, 2+1; blitz 3+0, 3+2, 5+0, 5+3; rapid 10+0, 10+5, 15+10) gets its own coefficient. Every other time control is one group, "other", with its own coefficients but no arcs.

- **Depth.** Over the dip sample (every game with −50 ≤ d ≤ 49, window ±25):
$$\text{stop}_{ij} = \alpha_i + \lambda_{g(j)} + \sum_c \sum_{k \in K}\theta_{k,c}\,\mathbf{1}[d_{ij}=k]\,\mathbf{1}[\text{tc}_{ij}=c] + \sum_c \mathbf{1}[\text{tc}_{ij}=c]\,f_c(d_{ij}) + \text{tc} + \text{pool} + \text{result} + R + \varepsilon_{ij}$$
Each group has its own dip and its own cubic counterfactual $f_c$, fitted from games 26–50 points from R. $Y_c = \sum_{k<0}\theta_{k,c}$ is the dip below R at c. 581 regressors.
- **Persistence.** Over the measure-3 episodes (X = 25), with c the entry game's time control:
$$\text{reached}_e = \alpha_i + \sum_c \beta_c\,\text{Real}_e\,\mathbf{1}[\text{tc}_e=c] + \text{tc} + \text{gap} + \text{entry} + \lambda_{g(e)} + \text{pool} + c(T_e) + \text{own level}_e + \varepsilon_e$$
$Y_c = \beta_c$ is the real − placebo premium at c. The time-control dummies replace $\kappa\tilde m$.
- Player FE (each player's level only, as everywhere in this folder); SEs clustered by player.

**Midpoint (arc) elasticity** between time controls A and B of the same pool:
$$\varepsilon_{AB} = \frac{(Y_B - Y_A)\,/\,\tfrac{1}{2}(Y_A + Y_B)}{(m_B - m_A)\,/\,\tfrac{1}{2}(m_A + m_B)}$$
m is max minutes (not logged, not centred). Both % changes are measured against the average of the two ends, so A → B and B → A give the same number. Example, blitz 3+0 → 5+0: max minutes 6 → 10, so %Δm = 4/8 = +0.50; the dip −0.298 → −0.186, so %ΔY = +0.112/−0.242 = −0.46; ε = −0.46/0.50 = −0.92. Delta-method SEs. An arc needs $Y_A$ and $Y_B$ of the same sign (the script flags it otherwise; it never happens here).

**Checks.** (1) A Wald test, per pool, that the $Y_c$ lie on a straight line in $\ln m$ (J − 2 restrictions: 2 in blitz, 1 in rapid, none in bullet). (2) The same arcs read off each pool's own straight line, from the `--pool-slopes` fits (`results/elasticity_time_depth_d04_gap10_bw25_poolslopes.npz` and `results/elasticity_time_persistence_d04_gap10_x25_poolslopes.npz`). The one-slope within-pool Real × $\tilde m$ fit is still refitted and saved here (it reproduces β_m/β = −0.825, SE 0.177) and is used only if the persistence `--pool-slopes` file is missing.

**Input / output.** `games/all_games_aug2026_d04.parquet` via `pushing_common.py`, and the two `--pool-slopes` `.npz` files above. Writes `results/elasticity_arc_depth_d04_gap10_bw25.npz`, `results/elasticity_arc_persistence_d04_gap10_x25.npz` and `figures/elasticity_arc/elasticity_arc_d04_gap10_bw25_x25.png`. `--reuse` redraws the tables and figure from the saved estimates; `--test` runs on 5% of players. `pushing_common.persistence_episodes` now also returns `max_min`. The depth fit took about 7 hours on a 17 GB laptop (581 regressors, memory-bound); persistence takes about 2 minutes.

**Sample.** As the headline fits: 20,904,355 games before dropping one-game players (dip; groups: 1+0 5.0M, 3+0 3.4M, 5+0 2.4M, 10+0 2.4M, 3+2 1.8M, 2+1 1.3M, 5+3 1.0M, other 0.7M, 10+5 0.5M, 15+10 0.14M) and 3,901,027 episodes (persistence; 15+10 has 41,601).

### Results

Value at each time control (SE), with the pool's own straight line's value (`--pool-slopes` fits: each pool its own level and slope):

| Pool | Time control | Max min | Dip below R | Line | Persistence premium | Line |
|---|---|---|---|---|---|---|
| Bullet | 1+0 | 2.0 | −0.281 (0.021) | −0.272 | +0.0171 (0.0013) | +0.0166 |
| | 2+1 | 5.3 | −0.150 (0.045) | −0.146 | +0.0090 (0.0023) | +0.0087 |
| Blitz | 3+0 | 6.0 | −0.298 (0.027) | −0.303 | +0.0122 (0.0015) | +0.0126 |
| | 3+2 | 8.7 | −0.263 (0.040) | −0.232 | +0.0117 (0.0020) | +0.0092 |
| | 5+0 | 10.0 | −0.186 (0.033) | −0.204 | +0.0062 (0.0018) | +0.0079 |
| | 5+3 | 14.0 | −0.129 (0.054) | −0.139 | +0.0051 (0.0026) | +0.0047 |
| Rapid | 10+0 | 20.0 | −0.181 (0.035) | −0.176 | +0.0089 (0.0016) | +0.0094 |
| | 10+5 | 26.7 | −0.282 (0.079) | −0.242 | +0.0073 (0.0034) | +0.0064 |
| | 15+10 | 43.3 | −0.318 (0.151) | −0.352 | +0.0018 (0.0057) | +0.0014 |

Straight line in $\ln m$ not rejected anywhere: depth blitz p = 0.62, rapid p = 0.61; persistence blitz p = 0.28, rapid p = 0.79.

Midpoint arc elasticities (SE), with the same arc on the pool's own straight line:

| Pool | A → B | %Δ max min | Depth arc ε | Depth, line | Persistence arc ε | Persistence, line |
|---|---|---|---|---|---|---|
| Bullet | 1+0 → 2+1 | +0.91 | **−0.67** (0.31) | −0.66 | **−0.68** (0.26) | −0.69 |
| Blitz | 3+0 → 3+2 | +0.36 | −0.34 (0.48) | −0.73 | −0.11 (0.57) | −0.86 |
| | 3+0 → 5+0 | +0.50 | **−0.92** (0.38) | −0.78 | **−1.31** (0.55) | −0.93 |
| | 3+0 → 5+3 | +0.80 | **−0.99** (0.45) | −0.93 | −1.04 (0.55) | −1.13 |
| | 3+2 → 5+0 | +0.14 | −2.40 (1.59) | −0.89 | −4.32 (2.11) | −1.09 |
| | 3+2 → 5+3 | +0.47 | −1.45 (0.83) | −1.07 | −1.69 (0.96) | −1.35 |
| | 5+0 → 5+3 | +0.33 | −1.09 (1.31) | −1.14 | −0.61 (1.74) | −1.48 |
| Rapid | 10+0 → 10+5 | +0.29 | +1.53 (1.13) | +1.09 | −0.67 (1.69) | −1.33 |
| | 10+0 → 15+10 | +0.74 | +0.75 (0.64) | +0.90 | −1.79 (2.39) | −2.03 |
| | 10+5 → 15+10 | +0.48 | +0.25 (1.15) | +0.78 | −2.53 (4.18) | −2.73 |

(Redrawn 2 Dec 2026 with `--reuse` on the per-pool lines; until then the lines were the one-slope fits, `--pool-dips` for the dip and one β and β_m for persistence, which put rapid's dip line at −0.207 → −0.108 and the bullet persistence line below both points.)

- **Bullet and blitz confirm the point elasticities without the line.** Between real time controls, pushing falls with game length on both measures: bullet 1+0 → 2+1 −0.67 (dip) and −0.68 (persistence); blitz 3+0 → 5+0 −0.92 and −1.31. The pools' own point elasticities are dip −0.52 (bullet) and −0.80 (blitz), persistence −0.55 and −0.98, and the blitz dips fall monotonically from 3+0 to 5+3.
- **Rapid's dip doesn't follow.** Its own dips get deeper, not shallower, with game length (10+0 −0.181, 10+5 −0.282, 15+10 −0.318), so its arcs are positive, but with SEs of 0.6–1.2 they are far from significant, and the straight line isn't rejected (p = 0.61). Rapid's own line slopes the same way (point elasticity +1.15, SE 0.82). Rapid's persistence premium does fall with length (+0.0089 → +0.0073 → +0.0018), but noisily.
- **Prefer wide steps.** Arcs between neighbours with a small change in max length (3+2 → 5+0: +14%) divide noise by a small number, hence −2.40 (1.59) and −4.32 (2.11).
- **With its own level and slope, each pool's line tracks its time controls.** The line arcs are close to the per-time-control arcs on the long steps (bullet −0.66 vs −0.67 and −0.69 vs −0.68; blitz 3+0 → 5+3 −0.93 vs −0.99), so the straight line isn't what drives the point elasticities.
- The arcs compare different players as well as switchers, as the headline does (player FE absorb levels only).

**Figure.** `figures/elasticity_arc/elasticity_arc_d04_gap10_bw25_x25.png`: top row the dip, bottom row the persistence premium, one panel per pool; each time control's own estimate with a 95% CI (blue), the pool's own straight line in $\tilde m$ from the slope-per-pool fit (grey dashed) with its point elasticity at $\tilde m$ = 0 marked by a grey diamond, and the long arcs drawn as coloured arrows between their two time controls (bullet 1+0 → 2+1; blitz 3+0 → 5+0 and 3+0 → 5+3; rapid 10+0 → 10+5 and 10+0 → 15+10, the `ARCS` constant). Each panel's box gives the point elasticity and those arcs, in the arrow's colour. Arcs between neighbouring time controls are noisy (short steps in max minutes) and are only printed, with every other pair.

---

## Reading the two together

Both measures give the same answer: **pushing toward a round number responds to its price.** When one more game takes longer, players push less below R (the dip) and fewer extra players make it to R (measure 3). The within-pool elasticities, which compare faster and slower games of the same kind, are the larger and cleaner ones: about −0.5 for the dip and −0.8 for persistence. Within pool, R's effect shrinks on every scale. For persistence: −0.57 (SE 0.18) as a share of reaching, −0.87 (0.18) as a share of not reaching. For the dip: −0.77 (0.15) as a share of stopping, −0.43 (0.16) as a share of continuing. With all variation, the cautious scale of each shows no change (persistence as a share of reaching −0.08, SE 0.07; the dip as a share of continuing −0.03, SE 0.06), while the other scale does (−0.40 and −0.37). That fits round numbers as goals that players trade off against time, not a fixed habit, but the evidence comes from within-pool variation only. Without the straight line in $\tilde m$ (`elasticity_arc.py`), real time controls give the same answer in bullet and blitz, with arcs as large as or larger than the point elasticities (dip: bullet 1+0 → 2+1 −0.67, blitz 3+0 → 5+0 −0.92; persistence: −0.68 and −1.31). Rapid's dip doesn't show it (imprecise positive arcs); its headline elasticity rests on the slope shared with the faster pools.

## Limits

- **Max minutes is nominal.** Real game length depends on how the game goes. Measured durations (from start and end times) would be a closer price, but they're partly a result of the game, not set in advance.
- **The price of the next game is proxied by the current game's.** A player who switches time control after the game faces a different price.
- **Choosing a time control is itself a choice.** Within pool, a player who plays 5+0 one evening and 3+0 another may differ in mood or time available. Player FE removes only fixed differences.
- **One slope for all pools.** In the main fits, every pool shares φ (and β_m). `--pool-slopes` drops this: for persistence the pools' slopes are equal (p = 0.92) and nothing changes; for the dip they differ (p = 0.047), rapid's own slope goes the wrong way (elasticity +1.15, SE 0.82), and the pooled dip elasticity falls to −0.41 (0.18). Report per-pool dip elasticities from the `--pool-slopes` fit, not the one-slope fit.
- **The slope also compares different players.** Player FE absorbs a player's level of stopping, not their dip, so φ and β_m also come from comparing players who play different time controls (e.g. 3+0-only vs 5+0-only), not only from the 10% of player-pool pairs who switch. If players who choose longer games push less for other reasons, that composition is part of the estimate. The within-pool estimates are noisier mainly because $\tilde m$ varies less within pool (SD 0.33 vs 0.88).

## Not done yet

- Other prices: minutes already played in the session, hour of day.
- $\tilde m$ is the entry game's price for the whole episode. Count how often a player switches time control within the pool after the entry game, and re-estimate on episodes without a switch.
- ~~A slope per pool in the straight-line fit~~ Done: `--pool-slopes` in both scripts (sections above).
- A switcher-only version: player FE per region (below R, above R, far from R; for measure 3, per player × Real), so the slope comes only from players who change time control. Compare it with the current estimate to see how much of it is composition.
- 30- and 60-minute quitting cutoffs; X = 15 and 10 for measure 3.
- Measure 1 of `pushing.md` with the price: interact $\tilde m$ with the dips after a successful and a failed push (`pushing_depth.py`), to see whether the price changes the pull of R after a win from below more than after a loss.
