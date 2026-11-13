# Fellowship project: the time price of pushing

Does pushing toward a round number respond to its price? Here the price is the **time one more game takes**. If round numbers are goals players trade off against other things, they should push less when reaching R costs more time.

Pushing is measured two ways:
- **the dip below R (depth):** the dip in the probability of stopping below R, against a counterfactual fitted 26–50 points from R, over every game whatever its result. This is the dip δ of `../03_analysis_stop/stop_hazard_split.py` (summed over d = −25 … −1 instead of averaged). It is **not** measure 1 of `../05_analysis_pushing/pushing.md` (`pushing_depth.py`), which splits the dip by a successful push (a win from below R) vs a failed push (a loss from below R). That split isn't interacted with the price here (see "Not done yet").
- **measure 3 (persistence)** from `../05_analysis_pushing/pushing.md`: the extra share of players who reach a round number, compared with a placebo threshold 50 points away, from the same distance below.

This folder interacts each with the price and reports an **elasticity**: the percent change in pushing for a 1% longer game.

Both scripts reuse `../05_analysis_pushing/pushing_common.py` (sample, persistence episodes, chunked fixed-effects OLS with player-clustered SEs). Each has `--check`, which compares the chunked fit with `statsmodels` on 5% of players; both agree to about 1e-13.

**Data and sample.** Every rated Lichess game from 1–4 August 2026 (`games/all_games_aug2026_d04.parquet`), every time control, with the stop-hazard drops (tournament, bot and correspondence games, no rating change, left-truncated sessions, right-censored last games). A break of more than 10 minutes ends a session. Round numbers R = 600 … 2500 **without 1500**: new accounts start there, so ratings 1450–1549 are never used.

## The price

$$\text{max minutes} = \frac{2\,(\text{base} + 40 \times \text{increment})}{60}$$

This is the nominal maximum length of a game: two players, each with the base time plus 40 moves' worth of increment (Lichess's convention for estimating game length). With an increment there's no hard maximum. Examples: 1+0 → 2 min, 3+0 → 6, 3+2 → 8.7, 5+0 → 10, 10+0 → 20, 15+10 → 43.3. The price is m = log(max minutes) of the game just played (the dip) or of the episode's entry game (measure 3). It stands in for the next game's length, since players mostly repeat a time control.

**Two versions of m:**
- **all variation:** m centered at its overall mean. Most of this variation is **between** pools (geometric mean 2.4 min in bullet, 8.2 in blitz, 21.9 in rapid, 65.8 in classical), where players also differ in other ways.
- **within pool:** m minus its pool mean, so only slower vs faster games **inside** a pool count (e.g. 3+0 vs 5+0 blitz, 1+0 vs 2+1 bullet, 10+0 vs 15+10 rapid). Pool dummies alone don't do this: they shift each pool's **level** of stopping, but the elasticity comes from how the **dip** varies with m, and with overall m that variation is mostly bullet's dip vs rapid's dip.

**How much variation there is.** About 10% of player-pool pairs use more than one maximum length (13% of games). In the dip sample, the SD of m is 0.88 overall, 0.25 within player, and 0.33 within pool (0.11 within player and pool).

---

## `elasticity_time_depth.py` (the dip below R)

### Equation

Linear probability model over every game with −50 ≤ d ≤ 49 (d = post-game rating − nearest R), window K = −25 … 24:

$$
\text{stop}_{ij} = \alpha_i + \lambda_{g(j)} + \sum_{k \in K}\phi_k \mathbf{1}[d_{ij}=k] + \sum_{k \in K}\theta_k \mathbf{1}[d_{ij}=k]\, m_{ij} + f(d_{ij}) + m_{ij} f_m(d_{ij}) + \kappa m_{ij} + \text{result} + \text{pool} + R + \varepsilon_{ij}
$$

- **$\phi_k$:** stop rate at d = k minus the counterfactual, at the average price (m = 0).
- **$\theta_k$:** how that effect changes per unit of log(max minutes).
- **f, $f_m$:** cubics in d/50. $f_m$ has every term multiplied by m, so the counterfactual's shape can change with m too. The d dummies absorb the games in K, so both are fitted from games 26–50 points from R.
- **κ:** how stopping in general changes with max minutes (absorbed into the counterfactual).
- Player FE, game-in-session dummies, result (draw, loss), pool and R dummies. SEs clustered by player.

The dip below R at price m is $\sum_{k<0}(\phi_k + \theta_k m)$. A 1% increase in max minutes raises m by 0.01 and changes the dip by $0.01 \sum \theta_k$, a fraction $0.01 \sum \theta_k / (\sum \phi_k + m \sum \theta_k)$ of the dip. In percent per 1% (the 0.01 and the 100 cancel), the **elasticity of the dip with respect to max minutes** at price m is

$$\varepsilon(m) = \frac{\sum_{k<0}\theta_k}{\sum_{k<0}\phi_k + m\sum_{k<0}\theta_k} \qquad\text{and at the average length (m = 0)}\qquad \varepsilon(0) = \frac{\sum_{k<0}\theta_k}{\sum_{k<0}\phi_k}$$

The headline numbers are ε(0). Because the dip is a straight line in m, the elasticity is larger in size at longer games, where the dip is shallower (table by time control below). A negative ε means a longer game makes the dip shallower: less pushing. The same ratio over k ≥ 0 is the elasticity of the extra stopping above R.

**Standard errors.** Sums of coefficients use the full clustered covariance V (SE = √(w′Vw)). Elasticities are ratios of such sums, so their SEs use the delta method: SE = √(g′Vg), with g the gradient of the ratio with respect to the coefficients (computed numerically in the per-pool table; for the overall elasticity, the numerical and analytical versions agree: −0.545, SE 0.155). Each run saves the coefficients and V to `results/elasticity_time_depth_<tag>.npz`, so other ratios can be computed without refitting.

**Sample.** Draws and falls are kept here (there's no win/loss split); ultrabullet is left out (one time control). 18,661,612 games from 781,620 players after dropping 123,945 games of players with one game.

### Results

| m varies | Σφ below R (SE) | Σθ below R (SE) | **Elasticity of the dip** | Elasticity of the excess above R |
|---|---|---|---|---|
| All variation | −0.236 (0.012) | +0.033 (0.013) | **−0.14** (0.06) | −0.11 (0.08) |
| Within pool | −0.236 (0.012) | +0.129 (0.036) | **−0.55** (0.16) | −0.29 (0.22) |
| Within pool, a dip per pool (`--pool-dips`) | −0.236 (0.012) | +0.129 (0.036) | **−0.55** (0.16) | −0.29 (0.22) |

κ = +0.075 (SE 0.001) with all variation, +0.074 (0.002) within pool: far from R, players stop more after longer games.

- **Players push less when a game takes longer.** With all variation, a 1% longer maximum game makes the dip below R 0.14% shallower. Within pool, 0.55% shallower: going from 3+0 (6 min) to 5+0 (10 min) blitz (log difference 0.51) makes the dip about 28% shallower (0.129 × 0.51 / 0.236).
- **The within-pool elasticity is about four times larger** and noisier (SE 0.16). Comparing pools mixes the time price with other differences between bullet and rapid players, which seems to pull the estimate toward 0. The within-pool number is the cleaner one; the all-variation one is a lower bound in size.
- **The extra stopping above R** also shrinks with longer games, but not significantly in either version.
- **Explicit check: a dip per pool.** `--pool-dips` gives each pool (bullet as reference) its own dip, $\psi_{p,k} \cdot \mathbf{1}[d = k] \cdot \mathbf{1}[\text{pool} = p]$, and its own counterfactual shape, so $\theta_k$ can only come from comparing faster and slower games inside the same pool. The elasticity's denominator is then the game-weighted average dip over pools. The result is the same as the within-pool version to three decimals (−0.545, SE 0.155; above R −0.292, SE 0.221), so centering the price within pool was already enough. The pools' own dips at the average price (Σ over d < 0) are similar: bullet −0.247 (0.018), blitz −0.243 (0.018), rapid −0.195 (0.030), classical −0.195 (0.166). 308 regressors; about 10 minutes and 6 GB.

### Elasticities by pool (`--pool-dips`)

θ is shared across pools (a slower game changes every pool's dip by the same amount), and each pool has its own dip, so pool p's elasticity at price m is

$$\varepsilon_p(m) = \frac{\sum_{k<0}\theta_k}{\sum_{k<0}\phi_k + \sum_{k<0}\psi_{p,k} + m\sum_{k<0}\theta_k}$$

(no ψ for bullet, the reference pool). With m centered within pool, m = 0 is each pool's average max length.

**At each pool's average length** (delta-method SEs):

| Pool | Average max length | Share of games | Dip, $\sum(\phi + \psi_p)$ | **Elasticity $\varepsilon_p(0)$** |
|---|---|---|---|---|
| Bullet | 2.4 min | 36.0% | −0.247 (0.018) | **−0.52** (0.15) |
| Blitz | 8.2 min | 46.3% | −0.243 (0.018) | **−0.53** (0.15) |
| Rapid | 21.9 min | 17.1% | −0.195 (0.030) | **−0.66** (0.21) |
| Classical | 66.4 min | 0.6% | −0.195 (0.166) | −0.66 (0.59) |
| Game-weighted average of the four elasticities | | | | −0.549 (0.156) |
| Elasticity of the game-weighted average dip | | | −0.236 | −0.545 (0.155) |

- Every pool's elasticity is clearly negative except classical, which has too few games (0.6%) to say.
- Rapid's is larger because its dip is shallower: the same change in the dip (Σθ is shared) is a larger percent of it. The pool differences come only from the size of each pool's dip, since the model assumes the same θ everywhere; a pool-specific θ would need θ × pool interactions.
- **Two ways to average.** The average of the pools' elasticities (−0.549) weights each pool by its share of games. The elasticity of the average dip (−0.545) also weights by dip size, so the deeper-dip pools (bullet, blitz) count a bit more. It answers "by what percent does total pushing shrink when every game gets 1% longer". They differ only in the third decimal because the pools' dips are similar.

**At common time controls**, m = ln(max minutes) − the pool's mean log max minutes:

| Pool | Time control | Max minutes | m | Dip at m (SE) | **Elasticity $\varepsilon_p(m)$** |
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

Within each pool the elasticity grows in size with game length, because the fitted dip shrinks along a straight line in m. The values far above a pool's average (2+1 bullet, 15+10 rapid) are extrapolations of that line with wide SEs; whether the dip really flattens that much would need a more flexible dependence on m (e.g. a dip per common time control).

### Against a benchmark, on two scales

**Why it's needed.** The dip is a difference in stop probabilities (percentage points), and the stop rate it's measured against moves with the price: far from R, players stop more after longer games (κ ≈ +0.075). If round numbers changed stopping by a **fixed proportion**, the pp dip would change with game length even if the round-number motive didn't respond to the price at all. Measure 3 has the same issue, and there the two scales are reaching and not reaching. Here it's the elasticity of the counterfactual stop rate $p_k$ (the stop rate the polynomial predicts at d = k without a round number).

**Two price responses.** Players do respond to the price in this benchmark: far from R they stop more after longer games, which is κ (and $f_m$ near R). That's a response of their stopping in general, with or without a round number nearby. What the benchmark holds fixed is the **round-number response**: the proportion $c_k$ by which R changes stopping is the same at every price. So the benchmark isn't "players ignore the price"; it's "the round-number motive ignores the price". The dip still moves with m, but only because the stop rate it scales with moves.

**Two scales.** A probability of stopping is also a probability of continuing. In pp the two are the same: a 1 pp fall in stopping is a 1 pp rise in continuing. But "a fixed proportion" means something different on each, because the bases differ (about 33% stopping, 67% continuing) and move in opposite directions with the price:
- **Stop scale**: round numbers cut stopping by a fixed share, dip$_k = c_k\,p_k$. Since $p_k$ rises with m, the dip would get *deeper* with longer games: benchmark $= \sum_k \text{dip}_k\,(p_k'/p_k) / \sum_k \text{dip}_k$.
- **Continue scale**: round numbers raise continuing by a fixed share, dip$_k = -c_k(1-p_k)$. Since $1-p_k$ falls with m, the dip would get *shallower*: benchmark $= \sum_k \text{dip}_k\,(-p_k'/(1-p_k)) / \sum_k \text{dip}_k$.

**Example** (blitz 3+0 → 5+0, Δm = 0.51; the counterfactual stop rate rises from 33.1% to 36.9% at slope 0.075; a dip of 0.94 pp per bin, Σφ = −0.236 over 25 bins):

| | At 3+0 | At 5+0 | Change in the dip |
|---|---|---|---|
| Stop rate / continue rate | 33.1% / 66.9% | 36.9% / 63.1% | |
| Stop scale: R cuts stopping by 2.8% of the stop rate | 0.94 pp | 1.05 pp | **+11%** (deeper) |
| Continue scale: R raises continuing by 1.4% of the continue rate | 0.94 pp | 0.89 pp | **−6%** (shallower) |

The same 0.94 pp dip is 2.8% of stopping and 1.4% of continuing. Longer games make stopping more common and continuing less common, so a fixed share of the first grows and a fixed share of the second shrinks. These are the two benchmarks below (+0.226 and −0.112 per unit of m, × 0.51).

$p_k' = \kappa + f_m(k)$ is the counterfactual's slope in m. $p_k$ (at m = 0) is the mean stop rate in bin k minus the fitted dip terms there: with the d dummies and player FE, residuals sum to zero within each bin. The bins' mean stop rates are treated as known. Each benchmark is the dip-weighted average over d < 0 (the elasticity of a sum is the weighted average of the elasticities of its parts). The data can't tell which scale is right, so both are reported. Elasticity − benchmark = how much $c_k$ itself falls with the price, i.e. the round-number motive's own price response (delta-method SEs). Zero means the dip moves only because general stopping moves; negative means players push less toward R when each game takes more time.

**Results** (below R; the counterfactual stop rate is 0.331, with slope +0.075 to +0.076 per unit of m):

| m varies | Elasticity of the dip | Benchmark, stop scale | Benchmark, continue scale | **Minus stop-scale** | **Minus continue-scale** |
|---|---|---|---|---|---|
| All variation | −0.141 (0.057) | +0.226 (0.004) | −0.112 (0.002) | −0.367 (0.056) | **−0.029** (0.058) |
| Within pool | −0.545 (0.155) | +0.226 (0.005) | −0.112 (0.003) | −0.772 (0.152) | **−0.433** (0.156) |
| Within pool, a dip per pool | −0.545 (0.155) | +0.226 (0.005) | −0.112 (0.003) | −0.772 (0.152) | **−0.433** (0.157) |

Above R (excess stopping): all variation −0.113 (0.082) against +0.223 / −0.111, differences −0.336 (0.084) / −0.002 (0.082). Within pool −0.291 (0.220) against +0.218 / −0.109, differences −0.509 (0.223) / −0.182 (0.218).

- **Within pool, the round-number motive itself responds to the price on either scale.** On the stop scale the difference is −0.77 (5 SEs). On the more cautious continue scale it's −0.43 (2.8 SEs).
- **With all variation, it depends on the scale.** −0.14 is almost exactly the continue-scale benchmark (−0.11; difference −0.03, SE 0.06). If round numbers raise the chance of continuing by a fixed share, comparing bullet with rapid shows no round-number price response: the dip shrinks only because players stop more after longer games in general. This is the same pattern as measure 3 on its cautious scale, the share of reaching (−0.08, SE 0.07).
- The excess stopping above R is not distinguishable from the continue-scale benchmark in either version.

### What "a 1% longer game" means, and where it's an extrapolation (`elasticity_support.py`)

A game's maximum length is fixed by its time control. Nobody plays "the same game, 1% longer", and m never moves by 1 or by 0.01 inside a game. m only takes a few values per pool, one per time control, and it changes only when a player picks another one. θ is the slope of a straight line through those few points. The elasticity converts that slope into percent at m = 0: it's the slope of the line divided by the dip there. The script draws this. It runs no new regression: it reads the `--pool-dips` coefficients and covariance from `results/elasticity_time_depth_d04_gap10_bw25_pooldips.npz` and rebuilds the same sample only to count games by time control (about 40 seconds).

- **Top row:** the share of each pool's games at each max length. Blue = games by players who use two or more max lengths in that pool. With player fixed effects, only these games identify θ: 13.1% of bullet games, 12.7% of blitz, 11.0% of rapid.
- **Bottom row:** the fitted dip below R at price m, $\sum(\phi + \psi_p + \theta m)$, with its 95% CI (delta method). The line is solid between the smallest and largest time controls with at least 5% of the pool's games, and dashed with a grey band outside them. Common time controls are marked. The orange arrow is the arc change between the pool's two most played time controls.

| Pool | Data range (time controls ≥ 5% of games) | Local ε at m = 0 | Arc between the two most played time controls | Dip | Arc elasticity |
|---|---|---|---|---|---|
| Bullet | 1+0 … 2+1 (m −0.19 … +0.79) | −0.52 | 1+0 → 2+1 (+167% max length) | −0.271 → −0.145 (−46%) | −0.47 |
| Blitz | 3+0 … 5+3 (m −0.32 … +0.53) | −0.53 | 3+0 → 5+0 (+67%) | −0.283 → −0.218 (−23%) | −0.45 |
| Rapid | 10+0 … 10+5 (m −0.09 … +0.20) | −0.66 | 10+0 → 10+5 (+33%) | −0.207 → −0.170 (−18%) | −0.62 |

The arc elasticity is the % change in the dip divided by the change in log max length. It compares two time controls that people actually play.

- **The headline elasticity isn't an extrapolation.** m = 0 lies inside each pool's data range, and the arc elasticities between real time controls are close to it (−0.45 to −0.62 against −0.52 to −0.66). The arcs are a bit smaller because a straight line in m gives a dip that changes by a constant amount, so its % change depends on where it starts.
- **Extrapolation enters at the ends.** In rapid, 15+10 has 4.5% of the games and lies outside the 5% range. Its dip (−0.108) and elasticity (−1.19, in the table above) come from extending the line fitted mostly on 10+0 vs 10+5. The same applies to anything below 1+0 or above 2+1 in bullet, and outside 3+0 … 5+3 in blitz.
- **The line through the points is an assumption.** Each pool has 2–4 time controls with real mass, so the straight line can't be tested well. A dip per time control (not done yet, see below) would give the arc elasticities without the line.

Output: `figures/elasticity_support/elasticity_support_d04_gap10_bw25.png`.

**Figures.** `figures/elasticity_time_depth/elasticity_time_depth_d04_gap10_bw25.png`, `_withinpool.png` and `_pooldips.png`: $\phi_k$ (left) and $\theta_k$ (right) with 95% CIs. With all variation, $\theta_k$ is mostly positive below R (between +0.0005 and +0.0046 at d = −16 … −8) and negative just above R (between −0.001 and −0.006 at d = 0 … 3). Each run takes about 5 minutes and 6.5 GB.

---

## `elasticity_time_persistence.py` (measure 3)

### Equation

Over persistence episodes (`pushing_common.persistence_episodes`, X = 25), as in `pushing_persistence.py` plus the price:

$$
\text{reached}_e = \alpha_i + \beta\,\text{Real}_e + \beta_m\,\text{Real}_e\, m_e + \kappa\, m_e + \text{gap dummies} + \text{entry} + \lambda_{g(e)} + \text{pool} + c(T_e) + \text{own level}_e + \varepsilon_e
$$

- **β:** real − placebo gap in the chance of reaching T, at the average max time.
- **$\beta_m$:** how that gap changes per unit of log(max minutes) of the entry game.
- **κ:** how the chance of reaching any threshold changes with max minutes.
- Controls as in measure 3: starting-distance dummies, entry type, game-in-session dummies, pool dummies, cubic in (T − 1500)/1000, own-level bins. Player FE; SEs clustered by player.
- **Elasticity** of the real − placebo gap with respect to max minutes. The gap at price m is $\beta + \beta_m m$, so $\varepsilon(m) = \beta_m / (\beta + \beta_m m)$; the reported number is $\varepsilon(0) = \beta_m / \beta$, at the average max length (delta-method SE). One β and $\beta_m$ for all pools, so there are no per-pool elasticities here yet (that would need Real × pool interactions).
- **What the elasticity is not.** It's the % change in the real − placebo **gap**, not in the probability of reaching a real threshold. And "1%" is 1% of max minutes, a change of 0.01 in m.
- **Two scales.** The premium as a share of reaching, $\beta_m/\beta - \kappa/\bar p_0$, and as a share of not reaching, $\beta_m/\beta + \kappa/(1-\bar p_0)$, explained below. The script also prints the total elasticity of reaching a real threshold, $(\kappa + \beta_m)/\bar p_1$. Delta-method SEs, with the mean reach rates $\bar p_0$, $\bar p_1$ treated as known (1.8–1.9 million episodes each).

### Why the elasticity of β needs a benchmark, on two scales

A negative $\beta_m$ doesn't by itself show that players push less toward R when pushing costs more. Part of it would happen even if the pull of round numbers didn't depend on the price at all, simply because sessions with longer games hold fewer games.

**Fewer games, fewer chances.** An episode starts at the first game that leaves the player 1 … X points below T. They can get there from below (a win), from above (a loss from T or higher) or from inside the band (the game started in the band too, mostly a session's first game in the pool). A player who starts the session in the band only has an episode once a game *ends* there, so one who reaches T in their first game never has one. From there, reaching T means a later game in the session ends at or above T, so the rating has to climb back up before the session ends. Losses along the way are fine, but each game is one more chance for the rating to get there. With longer games, sessions hold fewer games (κ < 0: the chance of reaching *any* threshold falls with m). Fewer games means fewer chances to reach T, whether T is a round number or a placebo.

**A premium that only scales with the chances.** Suppose a round number raises the chance of reaching T by a fixed *proportion* r of the ordinary chance, the same r for every game length:

$$
p_1 = p_0\,(1 + r) \quad\Rightarrow\quad \beta = p_1 - p_0 = r\,p_0 .
$$

Here $p_0$ is the chance of reaching a placebo T and $p_1$ of reaching a real one. If r doesn't move with m, β is a fixed share of $p_0$, so when longer games cut $p_0$ by some percent, they cut β by the same percent:

$$
\frac{d \log \beta}{dm} = \frac{d \log p_0}{dm} = \frac{\kappa}{\bar p_0}.
$$

**$p_0$ vs $\bar p_0$.** $p_0$ (and $p_1$) is the chance of reaching T, which changes with the price: $p_0(m)$. In the linear model its slope is the constant κ, so its elasticity $\kappa / p_0(m)$ depends on where along m it's measured. $\bar p_0$ is one number: the share of placebo episodes in the sample that reach T (15.2%; $\bar p_1$ = 16.0% for real ones). m is centered, so m = 0 is the average price, and $\bar p_0$ stands in for $p_0(0)$. That gives the elasticity at the average price, the same point where $\beta_m/\beta$ is measured. The SEs treat $\bar p_0$ and $\bar p_1$ as known, which is harmless with 1.8–1.9 million episodes each.

**What the benchmark is, and isn't.** $\kappa/\bar p_0$ is the elasticity of reaching a threshold nobody cares about: how the reach rate falls with m when the threshold plays no part in anyone's choices. Players don't need to know how many games are left. Their sessions just hold fewer games when games are longer (for example, because they have a fixed amount of time to play), and that alone lowers the reach rate. It is **not** the elasticity of β when players don't care about round numbers: then β = 0 and has no elasticity. It's the elasticity of β when players do care about round numbers, but by the same proportion r at every price. The pull of R is then unchanged, and β falls only because the ordinary chance it scales with falls.

**Two price responses.** Players do respond to the price in this benchmark: with longer games they play fewer games per session, which is κ. That's a response of their play in general, the same for every threshold. What the benchmark holds fixed is the **round-number response**: r, the extra pull of R, is the same at every price. So the benchmark isn't "players ignore the price"; it's "the round-number motive ignores the price".

**Why compare in percent, not in pp.** β (about 1.1 pp) is small next to $p_0$ (15.2%). A fall of 0.1 pp is tiny for $p_0$ but large for β, so pp changes can't be compared. Elasticities put both on the same scale.

**What's left is the price response.** $\beta_m/\beta - \kappa/\bar p_0$ is how much faster the premium shrinks than the chances do, i.e. how much r itself falls when pushing costs more. If it's zero, the premium shrinks only because players play fewer games overall; if it's negative, the round-number motive itself weakens: players put less extra effort into reaching R when each game takes more time.

**Two scales.** As with the dip, "a fixed proportion r" depends on the base. Reaching and not reaching are two sides of the same outcome: in pp, a 1 pp rise in reaching is a 1 pp fall in not reaching. But as a percent, the same 1.1 pp premium is 7.2% of the reach rate (15.2%) and 1.3% of the not-reach rate (84.8%). Longer games move the two bases in opposite directions:
- **Reach scale:** R raises the chance of reaching by a fixed share of the ordinary reach rate, β = r $p_0$. $p_0$ falls with m, so β would *shrink*: benchmark $\kappa/\bar p_0$ (−0.26 within pool). The premium as a share of reaching has elasticity $\beta_m/\beta - \kappa/\bar p_0$.
- **Not-reach scale:** R cuts the chance of *not* reaching by a fixed share of the ordinary not-reach rate, β = r (1 − $p_0$). 1 − $p_0$ rises with m, so β would *grow* a little: benchmark $-\kappa/(1-\bar p_0)$ (+0.05 within pool). The premium as a share of not reaching has elasticity $\beta_m/\beta + \kappa/(1-\bar p_0)$.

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

**Sample.** 3,707,449 episodes from 542,556 players (the measure 3 sample). SD of m: 0.88 overall, 0.33 within pool, 0.29 within player.

### Results

Raw real − placebo gap in the share that reaches T, by pool: ultrabullet +1.7 pp (8,683 episodes), bullet +1.3 pp, blitz +0.6 pp, rapid +0.5 pp, classical +0.1 pp (33,746 episodes). The gap shrinks steadily as games get longer.

| m varies | β (SE) | $\beta_m$ (SE) | κ (SE) | **Elasticity of β** |
|---|---|---|---|---|
| All variation | +0.0107 (0.0006) | −0.0038 (0.0007) | −0.042 (0.002) | **−0.35** (0.07) |
| Within pool | +0.0110 (0.0006) | −0.0091 (0.0018) | −0.039 (0.002) | **−0.83** (0.18) |

- **The extra persistence at round numbers shrinks when games take longer.** With all variation, a 1% longer game lowers the real − placebo gap by 0.35%. Within pool, by 0.83%: from 3+0 to 5+0 blitz, the gap falls by about 42% (0.0091 × 0.51 / 0.0110).
- **Again the within-pool elasticity is larger** (more than twice) and noisier.
- κ < 0: with longer games, players are less likely to reach any threshold, round or not, since they play fewer games per session.
- β at the average price (1.07–1.10 pp) is close to the main measure 3 estimate (1.13 pp).

**On the two scales.** Mean reach rates: 15.2% of placebo episodes and 16.0% of real ones reach T.

| m varies | Premium in pp, $\beta_m/\beta$ | Placebo reach rate, $\kappa/\bar p_0$ | Placebo not-reach rate, $-\kappa/(1-\bar p_0)$ | **Premium as a share of reaching** | **Premium as a share of not reaching** | Real reach rate, $(\kappa+\beta_m)/\bar p_1$ |
|---|---|---|---|---|---|---|
| All variation | −0.352 (0.070) | −0.273 (0.012) | +0.049 (0.002) | **−0.080** (0.073) | **−0.401** (0.070) | −0.284 (0.011) |
| Within pool | −0.825 (0.177) | −0.255 (0.013) | +0.046 (0.002) | **−0.570** (0.184) | **−0.870** (0.176) | −0.299 (0.012) |

- **Within pool, R's effect shrinks with the price on both scales.** A 1% longer game makes players 0.26% less likely to reach any threshold, but shrinks the round-number premium by 0.83%. As a share of reaching, R's effect falls 0.57% (3.1 SEs); as a share of not reaching, 0.87% (4.9 SEs).
- **With all variation, it depends on the scale.** As a share of reaching, R's effect doesn't change (−0.08, SE 0.07): comparing bullet with rapid, the premium shrinks about as fast as reaching any threshold does. As a share of not reaching, it falls 0.40% (5.7 SEs).
- **The reach scale is the cautious one here** (the not-reach rate barely moves, since 85% of episodes don't reach T), the reverse of the dip, where the continue scale is the cautious one.
- **The probability of reaching a real threshold** falls by about 0.3% per 1% longer game. That's modest because most of it is ordinary progress (15.2 of the 16.0%). Only the small premium on top reacts strongly.

---

## Reading the two together

Both measures give the same answer: **pushing toward a round number responds to its price.** When one more game takes longer, players push less below R (the dip) and fewer extra players make it to R (measure 3). The within-pool elasticities, which compare faster and slower games of the same kind, are the larger and cleaner ones: about −0.5 for the dip and −0.8 for persistence. Within pool, R's effect shrinks on every scale. For persistence: −0.57 (SE 0.18) as a share of reaching, −0.87 (0.18) as a share of not reaching. For the dip: −0.77 (0.15) as a share of stopping, −0.43 (0.16) as a share of continuing. With all variation, the cautious scale of each shows no change (persistence as a share of reaching −0.08, SE 0.07; the dip as a share of continuing −0.03, SE 0.06), while the other scale does (−0.40 and −0.37). That fits round numbers as goals that players trade off against time, not a fixed habit, but the evidence comes from within-pool variation only.

## Limits

- **Max minutes is nominal.** Real game length depends on how the game goes. Measured durations (from start and end times) would be a closer price, but they're partly a result of the game, not set in advance.
- **The price of the next game is proxied by the current game's.** A player who switches time control after the game faces a different price.
- **Choosing a time control is itself a choice.** Within pool, a player who plays 5+0 one evening and 3+0 another may differ in mood or time available. Player FE removes only fixed differences.
- **Within-pool variation comes from a minority of players** (about 10% of player-pool pairs), so the cleaner estimates are also the noisier ones.

## Not done yet

- Other prices: minutes already played in the session, hour of day.
- m is the entry game's price for the whole episode. Count how often a player switches time control within the pool after the entry game, and re-estimate on episodes without a switch.
- A dip per common time control (1+0, 2+1, 3+0, 3+2, 5+0, 5+3, 10+0, 10+5, …) instead of a straight line in m, giving arc elasticities between real time controls without the linear form (see `elasticity_support.py`).
- 30- and 60-minute quitting cutoffs; X = 15 and 10 for measure 3.
- Measure 1 of `pushing.md` with the price: interact m with the dips after a successful and a failed push (`pushing_depth.py`), to see whether the price changes the pull of R after a win from below more than after a loss.
