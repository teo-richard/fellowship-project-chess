# Future checks: stop-hazard model

Checks and extensions for the discrete-time hazard model (`stop_hazard.py`; method `stop_hazard_analysis.md`, results `stop_hazard_results.md`) that aren't done yet. Ideas for the bunching estimate are in `future_ideas.md`.

Main estimate to compare against: τ = 0.0451 (SE 0.0008), d04, quitting = break > 10 min, bandwidth d = −15 … 14, player FE.

## Placebos (should give τ ≈ 0)

- **Pre-game rating as the running variable.** Put the rating *before* the game in place of the post-game rating to define d. Players decide after seeing the new rating, so there should be no jump at R in the pre-game rating. A jump there would point to something mechanical.
- **Fake round numbers.** Put the cutoff at R + 50 (650, 750, …; leave out 1450 and 1550, which fall inside the 1500 window). It should give τ ≈ 0. Also try other offsets (R + 25, R + 75).
- **Covariate balance at R.** Run the same RD with a pre-game characteristic as the outcome, e.g. the opponent's rating, the game number, minutes already played in the session, the pre-game rating change in the previous game. None should jump at R.

## Robustness of the main estimate

- **Bandwidth:** ±10, ±25, ±50 (the full window), with a quadratic at ±50. `--bw` already exists.
- **Quitting cutoff:** 30 and 60 minutes (`--gap 30`, `--gap 60`), as in the bunching. Also "last game of the day".
- **Donut. Done** in `stop_hazard_split.py` (a dummy per d near R against a counterfactual fitted outside it). The jump splits about evenly into extra continuing below R and extra stopping above it.
- **Nonlinear models:** a cloglog discrete-time hazard (the discrete version of a proportional-hazards model) without player FE, and a conditional (fixed-effects) logit on a sample of players. Compare the implied jump in probability with the LPM.
- **Triangular kernel** instead of uniform.
- **Clustering:** two-way by player and by date, as a check on day-level shocks.
- **Time in minutes instead of games:** add minutes already played in the session (`min_played_before`) and hour-of-day dummies to the baseline hazard.
- **More days of data.**

## Mechanism: reaching R or being above R?

- **Crossing direction.** Split games within the bandwidth into four groups: crossed R upward in this game (pre < R ≤ post), already above and stayed above, crossed down (pre ≥ R > post), stayed below. If round numbers work as goals, the jump should come mainly from upward crossings. Is a player who stays above R after a small loss also more likely to stop?
- **Wins only.** Rerun the RD on wins only. Everyone near the cutoff then has the same result, and only the few rating points of opponent strength decide which side of R they land on. This is the cleanest comparison.
- **Falling below R.** After a loss that takes a player from above R to below it, do they keep playing to win it back? The dip just below R suggests yes.

## Heterogeneity

- **By round number.** τ for each R (interact 1[d ≥ 0] with R dummies). Does it grow with rating, as the bunching b does (about 2–3% from 800 to 1400, about 10% at 2000–2200)? Is 2000 special?
- **Rounder numbers.** Multiples of 1000 vs 500 vs other 100s.
- **By pool.** Bullet, blitz, rapid, classical separately (the bunching b differs by pool: 7.1%, 4.1%, 3.2%, 5.1%).
- **New highs.** Is τ larger when the post-game rating is the player's highest in the data? With only 4 days, that's a weak stand-in for a personal best.
- **Session history.** Does τ depend on the game number, on a winning or losing streak just before, or on how long the session has run?
- **First time at R.** Is τ larger the first time a player reaches a given R in the data than on later visits?

## Presentation

- An event-study style figure: a dummy per d with player and game-number FE. **Done** in `stop_hazard_split.py` (`figures/stop_hazard_split/stop_hazard_split_*.png`).

## Time away after stopping

A separate model for how long players stay away once they stop (event = coming back to play), with the same RD at R: `../04_analysis_return_hazard/return_hazard_plan.md`.
