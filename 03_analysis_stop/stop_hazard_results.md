# Stop-hazard results

Results of `stop_hazard.py` (method: `stop_hazard_analysis.md`). Main version: d04 (1–4 Aug 2026), quitting = break > 10 minutes, bandwidth d = −15 … 14. Figure: `figures/stop_hazard/stop_hazard_by_d_d04_gap10_bw15.png`.

**The 1500 hole.** R = 1500 is left out, so no game rated 1450–1549 after the game is used. New accounts start at 1500, so mass there comes from account creation, not from stopping.

## Sample

| Step | Player-games |
|---|---|
| All player-games, all time controls | 23,951,640 (7,494,285 sessions) |
| − tournament / arena / swiss game | 2,758,606 |
| − a bot played | 99,612 |
| − correspondence | 23,084 |
| − no rating change or result recorded | 75,698 |
| − session starts within 10 min of the start of the data (left truncation) | 69,402 |
| − last game ends within 10 min of the end of the data (right censoring) | 20,883 |
| Kept | 20,904,355 |
| Post-game rating in a window (R = 600–2500, no 1500) | 18,875,807 (stop rate 0.334) |
| Within the bandwidth, d = −15 … 14 | 5,674,428 |
| − players with only one game in the bandwidth | 127,904 |
| **Estimation sample** | **5,546,524 games, 2,234,037 sessions, 423,799 players** |

## Main result

**Stop rates in the estimation sample:** 0.312 when the post-game rating is just below R (d = −15 … −1), 0.338 at or just above R (d = 0 … 14). In the bins next to the cutoff: 0.310 at d = −1, 0.347 at d = 0.

**Jump in the probability of stopping at R** (local linear on each side; SEs clustered by player, in brackets):

| | (1) Game-number dummies | (2) + result, pool, R | (3) + player FE (**main**) |
|---|---|---|---|
| **τ: 1[d ≥ 0]** | **0.0434** (0.0008) | **0.0434** (0.0008) | **0.0451** (0.0008) |
| Slope below R (per 15 points) | −0.0164 (0.0010) | −0.0165 (0.0010) | −0.0117 (0.0009) |
| Change in slope above R | −0.0134 (0.0014) | −0.0133 (0.0014) | −0.0114 (0.0014) |
| N | 5,546,524 | 5,546,524 | 5,546,524 |

- **A player whose game puts them at or just above a round number is 4.5 percentage points more likely to stop than one who lands just below it.** That's **14.4%** of the stop rate below R (0.312). The t-statistic is above 50.
- **τ barely moves with controls:** 0.043 with nothing but the game number, 0.043 after adding result, pool and round-number dummies, 0.045 with player fixed effects. That's what an RD should look like. If landing just above R were driven by who the player is or what kind of game it was, the controls would change τ.
- **The comparison is within player.** Column (3) compares the same player after games that landed just above versus just below a round number.

## What the figure shows

*Figure: `figures/stop_hazard/stop_hazard_by_d_d04_gap10_bw15.png`. It shows the stop rate at each d from −50 to 49 (18.9M games), raw and within player.* The values below are read off the figure:

- **Away from R, the stop rate is smooth.** It drifts from about 0.34 at d = −50 to about 0.33 at d = −20, and from about 0.34 at d = +20 to about 0.33 at d = +49.
- **Just below R, it dips.** From about d = −8, the stop rate falls to about 0.314 at d = −3 … −1. Those players are within one win of R, and more of them keep playing. That's the hazard version of the missing mass just below R in the bunching histogram.
- **At R, it jumps.** At d = 0 … 2 the stop rate is about 0.353–0.355, the highest anywhere in the window.
- **Above R, it fades out by about d = 13.** That's where the bunching excess also fades. By d ≈ 15 it's back to the level of the surrounding ratings (about 0.338).
- **Raw and within-player rates are almost the same.** So the pattern isn't caused by which players happen to be near round numbers.

**Reading τ.** Because both sides move, τ = 4.5 pp is the gap between "just reached R" and "one win short of R". It is not the effect relative to a world without round numbers. Read off the figure, about 1.5–2 pp of the jump is the extra stopping above the surrounding level (0.353 vs about 0.336). About 2 pp is the reduced stopping just below R (0.314 vs about 0.330). `stop_hazard_split.md` estimates the two parts separately: about 2 pp less stopping right below R and about 2 pp more right above it, against a counterfactual fitted far from R.

## Other coefficients (column 3)

- **Result of the game:** compared with a win, a loss raises the probability of stopping by **5.2 pp** (0.0518, SE 0.0006), and a draw by **1.9 pp** (0.0185, SE 0.0010). So players are more likely to stop after a loss, and a round number makes a win (which is how R is usually reached) a stopping point.
- **Baseline hazard (game-number dummies, relative to game 1):**

| Game in session | 2 | 3 | 4 | 5 | 6 | 7 | 10 | 15 | 20+ |
|---|---|---|---|---|---|---|---|---|---|
| Change in P(stop) | +0.030 | +0.052 | +0.060 | +0.065 | +0.069 | +0.072 | +0.074 | +0.074 | +0.073 |

  Within a player, the chance of stopping rises over the first six or seven games of a session and is flat after that.

## Link to the bunching estimate

The two analyses agree in shape:
- The bunching estimate found excess *session-ending* ratings at R…R+14 and missing mass just below R.
- The hazard model shows that the same window has a higher *probability* of stopping per game, with a lower one just below R.

The numbers measure different things. The bunching b (0.047) is extra sessions relative to a smooth histogram. τ (0.045) is a jump in a per-game probability, relative to the dipped side below R. They shouldn't be compared one for one.

## Not done yet

Robustness checks (bandwidths, quitting cutoffs, placebo cutoffs, nonlinear models) and extensions (per-R, per-pool, crossing direction, wins only) are listed in `future_checks.md`.
