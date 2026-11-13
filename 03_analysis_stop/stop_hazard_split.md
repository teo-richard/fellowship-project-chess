# Fellowship project: splitting the stop-hazard jump

## `stop_hazard_split.py`

**Question.** The stop hazard (`stop_hazard.py`, in this folder) finds that the probability of stopping jumps by 4.5 pp at a round number R. But that τ is the gap between "just above R" and "just below R", and both sides move: players one win short of R keep playing, and players who just reached R stop. This script measures **each side separately** against a counterfactual: what the stop rate near R would be without round numbers.

- **δ** = the dip in the stop rate just below R (extra continuing).
- **τ** = the excess in the stop rate at or just above R (extra stopping).

### Method

Same sample and controls as the stop hazard, but over the **full window** d = −50 … 49 (d = post-game rating − nearest R), with **one dummy for every d near R**:

$$
\text{stop}_{ij} = \alpha_i + \lambda_{g(j)} + \sum_{k=-\text{bw}}^{\text{bw}-1} \theta_k \, \mathbf{1}[d_{ij}=k] + \sum_{p=1}^{3} \gamma_p \left(\tfrac{d_{ij}}{50}\right)^p + \text{result}_{ij} + \text{pool}_{ij} + R_{ij} + \varepsilon_{ij}
$$

- $\alpha_i$: player fixed effect (absorbed by demeaning within player). λ: game-in-session dummies (1 … 19, 20+). Result (draw, loss vs win), pool and R dummies, as in the stop hazard.
- **$\theta_k$**: one dummy per d in the excluded region −bw … bw−1. Each dummy absorbs its own games, so those games add nothing to the polynomial.
- **f(d)** = the polynomial in d. Because of the dummies, it's fitted **only from the far region** (d < −bw or d > bw−1) and extrapolated across the gap. It's the counterfactual stop rate, and $\theta_k$ is the stop rate at d = k minus that counterfactual. This is the bunching estimate's method (`../02_analysis_bunching/bunching_analysis.md`), applied to the per-game stop rate.
- **Why no slope coefficients.** In the RD, β₁ and β₂ did two jobs at once: they followed the general drift in stop rates and the shape of the effect near R. Here f(d) follows the drift and the $\theta_k$ follow the shape, with no restriction on it.
- **Summaries**, all linear combinations of the $\theta_k$, with SEs from the clustered covariance (Var(w′θ) = w′Vw):
  - δ = mean of $\theta_k$ for k < 0; τ = mean of $\theta_k$ for k ≥ 0 (equal weights; game-count weights give the same numbers to 4 decimals, because the number of games barely changes with d);
  - τ − δ: the gap between the two sides, comparable with the RD's τ;
  - θ₀ − θ₋₁: the gap right at the cutoff.
- **Assumption.** Games outside the excluded region are unaffected by the round number, and the counterfactual is smooth across it. The checks: polynomial degree 1, 3, 5, and excluded widths ±10, ±15, ±20, ±25.
- **Estimation.** The design (18.8M rows × about 80 columns) doesn't fit in memory, so X′X, X′y and the per-player cluster scores are built in chunks of 1M rows. SEs are clustered by player, with statsmodels' small-sample factor G/(G−1)·(N−1)/(N−K). **Check** (`--check`): on 5% of players (929,744 games, 39,133 players), the chunked fit and statsmodels OLS on the full demeaned matrix agree to 4e-14 in coefficients and 3e-15 in SEs.

**Input.** `games/all_games_aug2026_d04.parquet`, with sessions from `02_build_panel.py`'s `player_games` and `add_sessions`. `DAYS` and paths are read from that file.

**Options.** `--gap` (quitting cutoff, minutes; default 10), `--bw` (excluded region −bw … bw−1; default 15), `--check` (the 5% comparison above).

**Output.** Printed tables, and `figures/stop_hazard_split/stop_hazard_split_d04_gap10_bwBB.png`: $\theta_k$ with 95% CIs near R, and the mean residual at each far-region d (how well f(d) fits). Each run takes about 7 minutes and about 6.4 GB of memory.

**Sample (d04, 10-minute cutoff).** The same drops as the stop hazard, giving 18,875,807 games with a post-game rating in a window (R = 600 … 2500, **no 1500**: new accounts start there, so 1450–1549 is never used). Dropping players with one game leaves **18,751,885 games** from 782,645 players and 6,284,228 sessions. With bw = 15: 5,639,426 games near R and 13,112,459 in the far region. Raw stop rates are 0.331 far from R, 0.316 just below R and 0.342 at or just above it.

### Results

**The effect at each d is stable whatever the excluded width** (degree 3; $\theta_k$):

| d | bw 10 | bw 15 | bw 20 | bw 25 |
|---|---|---|---|---|
| −20 | | | −0.0010 | −0.0020 |
| −15 | | −0.0035 | −0.0042 | −0.0053 |
| −10 | −0.0064 | −0.0073 | −0.0080 | −0.0089 |
| −5 | −0.0167 | −0.0174 | −0.0179 | −0.0187 |
| −3 | −0.0200 | −0.0205 | −0.0210 | −0.0216 |
| −1 | −0.0183 | −0.0187 | −0.0191 | −0.0197 |
| 0 | +0.0202 | +0.0198 | +0.0195 | +0.0189 |
| +1 | +0.0213 | +0.0210 | +0.0207 | +0.0201 |
| +5 | +0.0154 | +0.0155 | +0.0153 | +0.0149 |
| +10 | | +0.0066 | +0.0066 | +0.0064 |
| +14 | | +0.0028 | +0.0029 | +0.0028 |

SEs are about 0.0010–0.0011 for every $\theta_k$.

- **Both sides move by about the same amount near R.** Right below R, players are about **2 pp less likely to stop** than the counterfactual (θ₋₃ = −0.021). Right at R, they're about **2 pp more likely** (θ₁ = +0.021). The counterfactual stop rate is about 0.33, so that's about 6% each way.
- **The excess above R fades by about d = +17.** From d = +13 on, the $\theta_k$ are 0.003 or less, and from +19 they're 0.
- **The dip below R is wider.** It deepens from about d = −23 to a low at d = −3, so it reaches about two wins below R. Players start pushing for R from further away than the extra stopping lasts after it.
- **The gap at the cutoff, θ₀ − θ₋₁ = 0.0385 (SE 0.0014)**, is the same in every version (0.0383–0.0388). It's a bit smaller than the RD's 0.0451, because the RD extrapolates two straight lines to d = 0 while this takes the bins at d = 0 and d = −1 as they are.

**Summaries by excluded width and polynomial degree** (SEs clustered by player):

| bw | degree | δ (below R) | τ (above R) | τ − δ | θ₀ − θ₋₁ |
|---|---|---|---|---|---|
| 10 | 3 | −0.0146 (0.0004) | +0.0141 (0.0004) | +0.0287 (0.0005) | +0.0385 (0.0014) |
| **15** | 1 | −0.0137 (0.0003) | +0.0118 (0.0004) | +0.0255 (0.0004) | +0.0387 (0.0014) |
| **15** | **3** | **−0.0121 (0.0004)** | **+0.0107 (0.0004)** | **+0.0229 (0.0004)** | **+0.0385 (0.0014)** |
| **15** | 5 | −0.0111 (0.0005) | +0.0107 (0.0005) | +0.0218 (0.0005) | +0.0384 (0.0014) |
| 20 | 3 | −0.0103 (0.0004) | +0.0083 (0.0004) | +0.0185 (0.0004) | +0.0386 (0.0014) |
| 25 | 1 | −0.0111 (0.0003) | +0.0088 (0.0003) | +0.0198 (0.0004) | +0.0388 (0.0014) |
| 25 | 3 | −0.0095 (0.0005) | +0.0066 (0.0005) | +0.0161 (0.0004) | +0.0386 (0.0014) |
| 25 | 5 | −0.0108 (0.0009) | +0.0058 (0.0009) | +0.0166 (0.0007) | +0.0386 (0.0014) |

- **δ and τ are averages over the excluded region, so they shrink as it widens** (τ: 0.014 at ±10, 0.011 at ±15, 0.007 at ±25). That's not instability. The $\theta_k$ barely change (table above); a wider region just averages in more bins where the effect is near 0. Read δ and τ as "the average effect over the 15 points on each side of R", not as a fixed number.
- **Totals.** The sum of $\theta_k$ (the effect added up over every rating point) is more comparable across widths:

| bw (degree 3) | Sum of $\theta_k$ below R | Sum of $\theta_k$ above R |
|---|---|---|
| 10 | −0.146 | +0.141 |
| 15 | −0.182 | +0.161 |
| 20 | −0.206 | +0.165 |
| 25 | −0.237 | +0.166 |

  The sum above R levels off at about 0.165 from bw = 20, because the excess is over by d ≈ +17. The sum below R keeps growing up to bw = 25, because the dip reaches that far. So **±15 is too narrow for the dip**. At bw = 15, the games at d = −24 … −16 are part of the far region but are themselves pushed down, which pulls the counterfactual down and makes δ look smaller. The figure shows this: at bw = 15 the far-region residuals drift down from about 0 at d = −25 to −0.0045 at d = −16. At bw = 25 they're flat (−0.0023 … +0.0025 over the whole far region).
- **Degree.** At bw = 15, degree 1 → 5 moves δ from −0.0137 to −0.0111 and τ from 0.0118 to 0.0107. At bw = 25, τ moves from 0.0088 to 0.0058; the far region is then only 25 points on each side, so the higher-degree curves have less to go on.
- **Other coefficients** (bw 15, degree 3): a loss raises the probability of stopping by 5.3 pp vs a win (0.0532, SE 0.0004), a draw by 1.9 pp (0.0191, SE 0.0006), almost the same as the RD.

**Figures.** `figures/stop_hazard_split/stop_hazard_split_d04_gap10_bw15.png` (main) and `_bw10`, `_bw20`, `_bw25`.

### Reading it

- The RD's 4.5 pp jump splits roughly evenly: about half is extra stopping just above R and about half is extra continuing just below it.
- Reaching R works both as a **pull** (players keep going when R is within about two wins) and as a **stopping point** (once there, they're more likely to stop). This is the per-game version of the bunching result with `--below 15`, where the missing mass below R about equals the excess above it.
- **Recommended main version: bw = 25.** It's the narrowest width whose far region is flat on both sides, so the counterfactual isn't pulled down by the dip. Report the $\theta_k$ figure and the totals, or δ and τ over a fixed window (e.g. d = −15 … −1 and 0 … 14) from the bw = 25 fit. The script doesn't yet separate the excluded region from the averaging window; that's the next change.

### Not done yet

- An option to average δ and τ over a window narrower than the excluded region (see above), and an asymmetric excluded region (e.g. −25 … 19).
- `--gap 30` and `--gap 60`.
- The same split for the return hazard (`../04_analysis_return_hazard/`), whose RD has the same both-sides-move caveat.
