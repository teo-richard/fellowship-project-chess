# Return unconditional model (`return_unconditional.py`)

**Question.** Does landing at or just above a round number R change how long until the player's next game, without conditioning on whether they stopped? And are the extra stops at R (the stop hazard's τ) short breaks or the end of play?

This is the **main return result**: unlike the horizon and hazard models, it doesn't select on stopping. Shared method (the RD, the selection problem, controls, estimation, parameters): `return_hazard_analysis.md`. Folder overview: `return_hazard.md`.

## Model

Unit = **every player-game** in the bandwidth, stopped after or not. G = minutes from the game's end to the start of the player's next game (any pool). For t = 10, 20, 30, 60, 90, 120 min, 6 h, 24 h, a sharp RD at R in the game's post-game rating (local linear, uniform kernel, player FE, SEs clustered by player):

$$
\mathbf{1}[G_{ij} > t] = \alpha_i + \lambda_{g(j)} + \tau_t \mathbf{1}[d_{ij} \ge 0] + \beta_1 d_{ij} + \beta_2 \mathbf{1}[d_{ij} \ge 0] d_{ij} + \text{result}_{ij} + \text{pool}_{ij} + R_{ij} + \varepsilon_{ij}
$$

- **The right-hand side is exactly the stop hazard's** (`../03_analysis_stop/stop_hazard.py`): player FE, game-in-session dummies, result, pool, R.
- **At t = 10 min, 1[G > 10] is `stop`**, so $\tau_{10}$ is the stop hazard's τ. At bw 15 the script reproduces it exactly (0.0451, SE 0.0008, N = 5,546,524), which checks that the sample and the code match.
- **Reading $\tau_t$:** players who land at R are $\tau_t$ more likely (in percentage points) than players who land just below R to not play again within the next t minutes. It is the jump at d = 0 between the two fitted lines, within the same player, not an average over the window. The sample is every game in the window, so this is not a comparison of stoppers above R with stoppers below R. Example (bw 15, t = 30 min): τ = 0.0388, so players who land at R are 3.9 pp more likely than players who land just below R to not play again within the next 30 minutes (about 29.4% against 25.6%, a 15% increase).
- **$\tau_t / \tau_{10}$ = the share of the extra stoppers at R still away after t.** $\tau_{10}$ is the extra stops at R; $\tau_t$ is the part of them still away after t. Read as a share of the extra stoppers, it assumes that landing at R doesn't lengthen the breaks of players who would have stopped anyway (if it does, the ratio is an upper bound). Comparing it with the same ratio for the level just below R shows whether the extra stops at R last longer or shorter than ordinary stops.
- **Censoring:** a game whose G is unknown at t (no later game, and the data end less than t after it) is left out at that t. At bw 15 that removes 1.3% of games at 6 h and 2.8% at 24 h.

**Usage.** `uv run "zz_FELLOWSHIP PROJECT/04_analysis_return_hazard/return_unconditional.py" [--bw 25] [--gap 30] [--event pool]`. About 4 minutes, 6.5 GB. With `--event pool`, G is the time to the next game in the same pool, so $\tau_{10}$ is no longer the stop hazard's τ.

## Sample (d04, quitting = break > 10 min)

The stop hazard's drops (`../03_analysis_stop/stop_hazard_results.md`). Player-games in the bandwidth: 5,674,428 at bw 15 and 9,450,009 at bw 25. After dropping players with one game: 5,546,524 games from 423,799 players at bw 15 and 9,313,948 games from 561,767 players at bw 25 (at t = 10 min), falling to 5,393,957 and 9,056,018 at t = 24 h.

## Results

| t | P(G > t) below R (bw 15) | $\tau_t$, bw 15 (SE) | $\tau_t / \tau_{10}$ | Same ratio, below R | $\tau_t$, bw 25 (SE) | $\tau_t / \tau_{10}$ | Same ratio, below R |
|---|---|---|---|---|---|---|---|
| 10 min | 0.312 | **+0.0451** (0.0008) | 1 | 1 | **+0.0396** (0.0006) | 1 | 1 |
| 20 min | 0.278 | **+0.0412** (0.0007) | 0.91 | 0.89 | **+0.0359** (0.0006) | 0.91 | 0.89 |
| 30 min | 0.256 | **+0.0388** (0.0007) | 0.86 | 0.82 | **+0.0339** (0.0006) | 0.86 | 0.82 |
| 60 min | 0.215 | **+0.0341** (0.0007) | 0.76 | 0.69 | **+0.0296** (0.0005) | 0.75 | 0.69 |
| 90 min | 0.190 | **+0.0304** (0.0007) | 0.67 | 0.61 | **+0.0265** (0.0005) | 0.67 | 0.61 |
| 120 min | 0.172 | **+0.0278** (0.0006) | 0.62 | 0.55 | **+0.0243** (0.0005) | 0.61 | 0.55 |
| 6 h | 0.107 | **+0.0192** (0.0005) | 0.43 | 0.34 | **+0.0167** (0.0004) | 0.42 | 0.35 |
| 24 h | 0.024 | **+0.0050** (0.0003) | 0.11 | 0.08 | **+0.0045** (0.0002) | 0.11 | 0.08 |

- **Most of the extra stops at R last.** At bw 15, players who land at R are 4.5 pp more likely than players who land just below R to not play again within the next 10 minutes (that is, to stop). They are 3.4 pp more likely to not play again within the next hour, 1.9 pp within the next 6 hours and 0.5 pp within the next 24 hours. So 76%, 43% and 11% of the extra stops at R are still going after 1, 6 and 24 hours. Every jump is far from zero (t-statistics from 17 to 59 at bw 15, 22 to 66 at bw 25).
- **They last longer than ordinary stops.** Among players just below R, 69% of those who stop are still away after an hour, 34% after 6 hours and 8% after 24 hours. At every t, the share for the extra stoppers at R is higher. So the stop-hazard jump is not short breaks: a player who stops because they reached R is, if anything, more likely than a typical stopper to be done for the day.
- **As a share of the level, the jump grows with t:** at bw 15, 14% of P(G > t) below R at 10 min, 16% at 1 h, 18% at 6 h and 21% at 24 h.
- **bw 25: every $\tau_t$ is 10–13% smaller, and the ratios are unchanged** (0.75, 0.42, 0.11 at 1 h, 6 h, 24 h, against 0.76, 0.43, 0.11). $\tau_{10}$ at bw 25 is 0.0396 (SE 0.0006), which by construction is what the stop hazard would give at bw 25 (it hasn't been run at that width). The smaller τ is the straight lines averaging over a wider window: the extra stopping is sharpest at d = 0 … 2 and fades by about d = +13, so a line over d = 0 … 24 starts lower at d = 0; and the dip below R starts at about d = −8, so a line over d = −25 … −1 ends higher at d = −1. The main finding, that the extra stops last as long as or longer than ordinary stops, doesn't depend on the bandwidth.

## Figures

`figures/return_unconditional/return_unconditional_by_t_d04_gap10_bw15.png` and `…_bw25.png`: $\tau_t$ with a 95% CI for each t.
