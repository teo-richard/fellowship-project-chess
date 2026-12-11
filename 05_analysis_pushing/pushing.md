# Fellowship project: pushing toward a round number

Two measures of "pushing": continuing to play when a round number R is close below. They come from Part B of `../looking_at_utility_ideas.md`, which asks whether pushing responds to its price and to what happened in the last game.

- **Measure 1, depth of the dip** (`pushing_depth.py`): per game. Does the pull of R below it differ after a **successful push** (a win from below R) and a **failed push** (a loss from below R)?
- **Measure 3, persistence** (`pushing_persistence.py`): per episode. Among players who get within X points below a threshold during a session, how many more reach it before stopping when it's a **real round number** rather than a **placebo** threshold 50 points away?

Shared code is in `pushing_common.py`: the stop-hazard sample and a chunked OLS with player FE and player-clustered SEs. The design matrices are too big for memory, so X′X, X′y and the cluster scores are built in chunks. Both scripts have `--check`, which compares the chunked fit with `statsmodels` on 5% of players. The two agree to about 1e-13 in coefficients and 1e-14 in SEs.

**Data and sample (both measures).** Every rated Lichess game from 1–4 August 2026 (`games/all_games_aug2026_d04.parquet`), every time control. Sessions come from `02_build_panel.py`'s `player_games` and `add_sessions` (break > 10 minutes ends a session). The drops are the same as in the stop hazard (`../03_analysis_stop/stop_hazard.md`): tournament, bot and correspondence games, games with no rating change, left-truncated sessions, right-censored last games. That leaves 20,904,355 player-games. **The 1500 hole:** R = 1500 is left out (new accounts start there), so ratings 1450–1549 are never used.

---

## Measure 1: `pushing_depth.py`

### Question

At the same distance below R, do players keep playing more after a game that moved them **closer** to R than after one that moved them **further away**, beyond the general difference between stopping after wins and after losses?

### Groups

S describes the game just played, so it's known when the player decides whether to stop:
- **S = 1, successful push:** the game was a win (below R, the pre-game rating was below R too).
- **S = 0, failed push:** the game was a loss and the pre-game rating was below R.

Draws are dropped (713,153). **Falls**, losses from at or above R to below it (pre ≥ R > post), are a different situation and are dropped (670,297). S is never "eventually reached R": players who later reach R didn't stop on the way, so their stop rate below R would be 0 by construction.

### Equation

Linear probability model over every game with −50 ≤ d ≤ 49 (d = post-game rating − nearest R), window K = −25 … 24:

$$
\begin{aligned}
\text{stop}_{ij} = {} & \alpha_i + \lambda_{g(j)} + \sum_{k \in K} \phi_k \mathbf{1}[d_{ij}=k] + \sum_{k \in K_0} \theta_k \mathbf{1}[d_{ij}=k]\, S_{ij} \\
& + f(d_{ij}) + S_{ij}\, f_S(d_{ij}) + \kappa S_{ij} + \text{pool}_{ij} + R_{ij} + \varepsilon_{ij}
\end{aligned}
$$

- $\alpha_i$: player FE. λ: game-in-session dummies (1 … 19, 20+). Pool and R dummies.
- **f, $f_S$:** cubics in d/50; $f_S$ has every term interacted with S. The d dummies absorb the games in K, so f is the counterfactual fitted from S = 0 games outside K, and f + $f_S$ + κ the one from S = 1 games outside K. The window is ±25 because the dip below R reaches about −23 (`../03_analysis_stop/stop_hazard_split.md`).
- **$\phi_k$:** S = 0 stop rate at d = k minus its counterfactual. **$\theta_k$:** the S = 1 minus S = 0 difference at d = k, so the S = 1 effect is $\phi_k + \theta_k$. S = 0 is the reference group because the interactions are 0 there; no S = 0 dummy is included.
- **Common support (K₀).** A loss costs at least about 4 points (median 6), so a failed push from below R can't land just below R. Per d, there are 18 (d = −1), 158, 426, 1,810, 9,082 and 35,168 (d = −6) failed pushes, against about 91,000 wins at every d and about 87,000 failed pushes at d = −25 … −16. $\theta_k$ is estimated only where S = 0 has at least half its count far below R: d = −25 … −7 and every d above R. At d = −6 … −1, the 46,662 S = 0 games are dropped and only the S = 1 effect is estimated.

**Reported** (linear combinations, SEs from the clustered covariance), over the common support below R (19 points, d = −25 … −7):
- **Dip after a failed push** = $\sum \phi_k$: the stop rate after a loss minus its counterfactual, added up over the points below R.
- **Dip after a successful push** = $\sum (\phi_k + \theta_k)$: the same after a win, against the win counterfactual.
- **Difference** = $\sum \theta_k$. Negative means players push harder after a win.

Each is also given as a mean per rating point (sum / 19), the average change in the probability of stopping. The same sums over d = 0 … 24 measure the extra stopping above R.

**Sample.** 17,319,118 games from 756,729 players after dropping 126,577 games of players with one game. 8,369,239 games are in K and 8,949,879 outside.

**Output.** `figures/pushing_depth/pushing_depth_d04_gap10_bw25_deg3.png`. The run takes about 5 minutes and 6.4 GB. Options: `--gap`, `--bw` (25), `--deg` (3), `--min-share` (0.5), `--check`.

### Results (10-minute cutoff, K = ±25, degree 3)

Raw stop rates. Outside K: 0.303 after a win, 0.358 after a loss. Below R in K: 0.287 after a win, 0.351 after a loss. At or above R in K: 0.317 and 0.362.

| | Sum (SE) | Mean per rating point (SE) |
|---|---|---|
| **Below R, d = −25 … −7** | | |
| Dip after a failed push (S = 0), Σφ | −0.062 (0.013) | **−0.0033** (0.0007) |
| Dip after a successful push (S = 1), Σ(φ+θ) | −0.166 (0.013) | **−0.0088** (0.0007) |
| Difference, Σθ | −0.104 (0.018) | **−0.0055** (0.0010) |
| **Just below R, d = −6 … −1** (S = 1 only) | −0.157 (0.005) | −0.0262 (0.0009) |
| **At or above R, d = 0 … 24** | | |
| After a loss (S = 0) | +0.061 (0.017) | +0.0024 (0.0007) |
| After a win (S = 1) | +0.304 (0.017) | +0.0122 (0.0007) |
| Difference | +0.243 (0.024) | +0.0097 (0.0009) |

κ = −0.055 (SE 0.001): far from R, players are 5.5 pp less likely to stop after a win than after a loss. This is absorbed into the counterfactuals, so it doesn't show up in the dips.

- **Players push harder after a successful step.** From 7 to 25 points below R, a win lowers the probability of stopping by 0.88 pp per point relative to its counterfactual, and a loss by 0.33 pp. The difference, −0.55 pp per point (SE 0.10), is clearly below 0. It grows toward R: $\theta_k$ is about −0.004 at d = −15 … −13 and about −0.011 at d = −10 … −7.
- **A failed push still leaves some pull.** The S = 0 dip is small but different from 0 (−0.33 pp per point, t ≈ 4.8). It's clearest at d = −16 … −7 (φ between −0.003 and −0.009). After a loss, players are somewhat less likely to stop near R than far from it, but much less so than after a win. That's more "momentum" than "chasing the loss".
- **The pull is strongest just below R.** The few points just below R can only be reached with a win, and there the stop rate is 2.3–2.8 pp below the counterfactual (d = −6 … −1).
- **The extra stopping above R comes from wins.** After a win that lands at or above R, the probability of stopping is up to 3.8 pp above the counterfactual (d = +2) and stays above it until about d = +16. After a loss that leaves the player just above R, it's only up to 0.85 pp above (d = 0). Players stop at R when a win puts them there, not when a loss leaves them just above it.

**Limits.** S = 0 and S = 1 can't be compared within 6 points below R. At d ≥ 0, S = 1 mixes wins that crossed R with wins from already above it; splitting those is a next step.

---

## Measure 3: `pushing_persistence.py`

### Question

Among players who get within X points below a threshold T during a session, what share reach T before the session ends, for a **real round number** (T = R) vs a **placebo** (T = R + 50)?

Without round-number effects the shares should be equal: a rating moves the same way at 1550 as at 1600. With X = 25, the placebo band R + 25 … R + 49 is above where the excess above R fades (about +17) and more than 50 points below the next round number, so it's outside the dip too.

### Episodes

An episode = (session, rating pool, T). It starts at the first game of the session, in that pool, whose post-game rating lands in [T − X, T − 1].
- **reached** = 1 if a later game in the same session and pool has a post-game rating ≥ T.
- **games after** = games played in that session and pool after the entry game, up to the one that reaches T (or to the end of the session).

Episodes are per pool because ratings only mean something within a pool. A player who switches pool and stays there counts as not reaching T. Sessions whose last game ends within 10 minutes of the end of the data are dropped (79,351 games), since we can't see whether those players would have reached T. Real T = 600 … 2500 without 1500. Placebo T = 650 … 2450 without 1450 and 1550 (the 1500 hole).

### Equation

$$
\text{reached}_e = \alpha_i + \beta\,\text{Real}_e + \sum_m \gamma_m \mathbf{1}[\text{gap}_e = m] + \text{entry}_e + \lambda_{g(e)} + \text{pool}_e + c(T_e) + \text{own level}_e + \varepsilon_e
$$

- **Real:** 1 for T = R, 0 for a placebo. **β** is the headline: how much more likely players are to reach a round number than a placebo from the same distance.
- **gap:** T − post-game rating at entry, 1 … X (dummies).
- **entry:** from below (pre-game rating < T − X; reference), from above (pre-game ≥ T, i.e. a loss), or already in the band (pre-game in [T − X, T − 1], mostly the session's first game in the pool).
- **λ:** game-in-session dummies at entry. Pool dummies. Player FE; SEs clustered by player.
- **c(T):** a cubic in (T − 1500)/1000, a smooth control for the rating level. Each real R is then compared with the placebos on both sides (R − 50 and R + 50).
- **own level:** the entry rating minus the player's mean pre-game rating in that pool over the data, in 10-point bins (±150 cap).

Also estimated: β by 5-point distance bins (Real × bin), β by entry type, and games after as the outcome.

### A problem in the first version, and the fix

The first version used **100-point band dummies** (floor(T/100)) as the rating-level control. With X = 25 that gave β = +0.045, about four times the raw real-minus-placebo gaps (+0.3 to +1.1 pp by distance), and the same β at every distance. The band dummy pairs each R with the placebo **R + 50**, which is always 50 points higher. With player FE, a player's placebo episodes then happen when that player is rated higher than in their real episodes, and the comparison picks up how a player's chances of climbing depend on where they are. Replacing the band dummies with a smooth cubic in T, which compares R with placebos on both sides, removes most of it:

| Controls (outcome: reached) | X = 25 | X = 15 | X = 10 |
|---|---|---|---|
| Player FE, 100-point band dummies (first version) | +0.0451 (0.0007) | +0.0510 (0.0010) | +0.0550 (0.0013) |
| Player FE, cubic in T | +0.0116 (0.0007) | +0.0147 (0.0009) | +0.0174 (0.0012) |
| **Player FE, cubic in T, own-level bins (main)** | **+0.0113 (0.0006)** | **+0.0145 (0.0009)** | **+0.0173 (0.0012)** |
| No FE, cubic in T | +0.0074 (0.0004) | +0.0103 (0.0006) | +0.0126 (0.0007) |
| No FE, cubic in T, own-level bins | +0.0076 (0.0004) | +0.0105 (0.0006) | +0.0130 (0.0007) |

The own-level bins barely change β once the cubic is in. The versions with and without player FE differ by about 0.004–0.005, which isn't explained yet. Read β as **about +0.7 to +1.2 pp at X = 25**, with the FE version at the top of that range.

### Results (main: X = 25; checks: X = 15, 10)

**Sample (X = 25).** 3,901,027 episodes (2,040,602 real, 1,860,425 placebo) in 3,713,623 sessions. Dropping players with one episode leaves 3,707,449 episodes from 542,556 players. X = 15: 2,439,695 episodes from 437,659 players. X = 10: 1,798,801 from 369,354.

**Raw shares that reach T (X = 25):** 0.160 for real round numbers and 0.152 for placebos. By starting distance, the real share is higher at every distance from 1 to 25 points. For example, 0.374 vs 0.363 from 1 point below, 0.147 vs 0.136 from 10 below, and 0.051 vs 0.045 from 25 below.

| | X = 25 (main) | X = 15 | X = 10 |
|---|---|---|---|
| **β: reached, real − placebo** | **+0.0113** (0.0006) | +0.0145 (0.0009) | +0.0173 (0.0012) |
| Placebo share that reaches T | 0.152 | 0.217 | 0.279 |
| β as a share of the placebo | +7.4% | +6.7% | +6.2% |
| **Games played after entry, real − placebo** | **+0.116** (0.008) | +0.126 (0.010) | +0.127 (0.012) |
| Placebo mean games after entry | 1.72 | 1.64 | 1.57 |

**β by starting distance (X = 25):** 1–5 points below: +0.0122 (0.0012). 6–10: +0.0120 (0.0011). 11–15: +0.0114 (0.0010). 16–20: +0.0107 (0.0009). 21–25: +0.0104 (0.0008).

**β by how the episode started (X = 25):** from below (a win into the band) +0.0116 (0.0009); from above (a loss from at or above T) +0.0073 (0.0012); already in the band +0.0138 (0.0008).

- **Players who get close to a round number are about 1.1 pp more likely to reach it** before stopping than players the same distance below a placebo threshold. That's **7% more** than the placebo share. The figure for X = 15 and X = 10 is 6–7% of a higher base.
- **They get there by playing more.** Real episodes have about 0.12 more games after entry, 7–8% more than placebo episodes. That's the persistence version of the dip in the stop hazard: players keep playing when R is close.
- **The effect is about the same at every distance up to 25 points** (+1.0 to +1.2 pp), slightly larger closer to R. As a share it's much larger far from R, where the base is low: about 16–20% of the placebo share at 16–25 points below, against about 4% at 1–5 points below.
- **It's smaller after falling below R** (+0.7 pp from above vs +1.2 pp from below). This matches measure 1: a loss weakens the pull of R.

**Output.** `figures/pushing_persistence/pushing_persistence_d04_gap10_x{25,15,10}.png`: the raw share that reaches T by starting distance, real vs placebo, with β by distance in the subtitle. Each run takes about 4 minutes.

---

### Check: placebo at R + 60 instead of R + 50 (`--placebo 60`)

Same script and controls, X = 25, with the placebo threshold at T = R + 60 (band R + 35 … R + 59, still clear of the excess above R, which fades by about +17, and of the dip below the next R, which starts about 23 points below it). Placebo T = 660 … 2460 without 1460 and 1560 (the 1500 hole). 3,703,889 episodes after dropping players with one episode (1,938,029 real, 1,765,860 placebo). Figure: `figures/pushing_persistence/pushing_persistence_d04_gap10_x25_p60.png`.

| Outcome: reached (X = 25) | Placebo R + 50 | **Placebo R + 60** |
|---|---|---|
| Raw shares, real / placebo | 0.160 / 0.152 | 0.158 / 0.154 |
| Player FE, 100-point band dummies | +0.0451 (0.0007) | +0.0295 (0.0008) |
| Player FE, cubic in T | +0.0116 (0.0007) | **−0.0102** (0.0006) |
| **Player FE, cubic in T, own-level bins (main)** | **+0.0113** (0.0006), +7.4% | **+0.0067** (0.0006), +4.4% |
| No FE, cubic in T | +0.0074 (0.0004) | +0.0064 (0.0004) |
| No FE, cubic in T, own-level bins | +0.0076 (0.0004) | +0.0072 (0.0004) |
| Games played after entry (main) | +0.116 (0.008), +7% | +0.030 (0.008), +1.7% |
| β by distance 1–5 / 6–10 / 11–15 / 16–20 / 21–25 | +0.012 / +0.012 / +0.011 / +0.011 / +0.010 | +0.005 / +0.010 / +0.008 / +0.007 / +0.006 (SEs 0.0008–0.0012) |
| β from below / from above / in band | +0.012 / +0.007 / +0.014 | +0.002 (0.0009) / −0.001 (0.0011) / +0.015 (0.0008) |

- **β stays positive and significant (t ≈ 11) but falls by 40%**, to +0.67 pp (4.4% of the placebo share), the bottom of the earlier +0.7 to +1.2 pp range. The raw real − placebo gap also halves (0.8 → 0.4 pp).
- **The FE versions are fragile; the no-FE versions aren't.** Without player FE, β is +0.6 to +0.7 pp with either placebo. With player FE, the cubic-only β flips sign (+1.2 → −1.0 pp), and only the own-level bins bring it back. So with FE, β depends on how well the controls handle where a player is relative to their own usual rating, and the placebo position changes that. This is the same unexplained FE vs no-FE gap as above; the R + 60 check suggests the FE value at R + 50 (+1.1 pp) is the high end, and about +0.7 pp is the safer number.
- **The extra games mostly disappear** (+0.12 → +0.03), and the split by entry type changes: the effect now comes almost only from episodes that start already in the band, with none from a win into it (from below) or a loss from above. The finding that a loss weakens the pull doesn't hold here.
- So the existence of a round-number premium in reaching R survives the change of placebo, but its size, the extra games and the breakdowns don't.

---

## Reading the two together

- **Measure 1** says *when* players push: mostly after a win that moved them closer, and most strongly in the last few points below R.
- **Measure 3** says *what it adds up to*: about 1 pp (7%) more players who get within 25 points of a round number make it there in the same session, by playing about 0.1 more games.
- Both find that a loss weakens the pull of R.

## Not done yet

- 30- and 60-minute quitting cutoffs for both measures.
- Measure 1: split S = 1 above R into wins that crossed R and wins from already above it; degrees 1 and 5.
- Measure 3: explain the remaining gap between the FE and no-FE β, which the R + 60 placebo makes larger; other placebo offsets (R + 40, R + 70) and averaging over several; per-R β (B3: do 1000 and 2000 sit above the trend through their neighbours?).
