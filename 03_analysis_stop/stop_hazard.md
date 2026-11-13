# Fellowship project: stopping scripts

Folder doc for `03_analysis_stop/`: whether players stop after each game, with one script per model.

| Script | What it is | Doc |
|---|---|---|
| `stop_hazard.py` | **Stop hazard:** RD in the probability of stopping at R, player FE | this file; method `stop_hazard_analysis.md`, results `stop_hazard_results.md` |
| `stop_hazard_split.py` | **Split:** the same jump split into extra continuing just below R (δ) and extra stopping just above it (τ), against a counterfactual fitted far from R | `stop_hazard_split.md` (method, sample and results) |
| `rd_diagram.py` | Diagram of the RD coefficients (no data; not a model) | this file, below |

Checks and extensions not done yet: `future_checks.md`. Time away after stopping is in `../04_analysis_return_hazard/`.

## `stop_hazard.py`

**What it does.** A discrete-time hazard model of stopping. Each player-game is one observation, and the outcome is `stop` = 1 if the game is the last of its session. The script estimates a regression discontinuity in the post-game rating at each round number R, stacked over R: a linear probability model with a jump τ at d = 0, a linear slope in d on each side, game-in-session dummies (the baseline hazard), result, pool and R dummies, and player fixed effects. The player FE are absorbed by demeaning within player. SEs are clustered by player. Method and parameter choices: `stop_hazard_analysis.md`. Full results: `stop_hazard_results.md`. Checks not done yet: `future_checks.md`.

**Input.** `games/all_games_aug2026_d04.parquet`, with sessions built by `02_build_panel.py`'s `player_games` and `add_sessions` (as in `bunching.py`). `DAYS` and paths are read from that file.

**Options.** `--gap` sets the quitting cutoff in minutes (default 10). `--bw` sets the bandwidth, keeping d = −bw … bw−1 (default 15).

**Output.** Printed tables, and `figures/stop_hazard/stop_hazard_by_d_d04_gap10_bw15.png`: the stop rate at each d over the full window, raw and within player. The script takes about 3 minutes and peaks at about 6.5 GB of memory.

**Sample (d04, quitting = break > 10 min).** Player-games are dropped if the game is a tournament/arena/swiss game (2,758,606), involves a bot (99,612), is correspondence (23,084), or has no rating change or result (75,698). Also dropped: games in sessions that start within 10 minutes of the start of the data (69,402, left truncation), and session-ending games within 10 minutes of the end of the data (20,883, right censoring). Of the 20,904,355 games left, 18,875,807 have a post-game rating inside a window (1500 left out) and 5,674,428 are within the bandwidth. Dropping players with only one game there (127,904) leaves **5,546,524 games** from 423,799 players.

**Why.** The bunching estimate compares histograms with no controls. The hazard model uses every game, not only session-ending ones, and compares a player with themselves.

### Results

| | (1) Game dummies | (2) + result, pool, R | (3) + player FE (main) |
|---|---|---|---|
| τ: jump in P(stop) at R | 0.0434 (0.0008) | 0.0434 (0.0008) | **0.0451 (0.0008)** |

- Landing at or just above R raises the probability of stopping by **4.5 pp**, which is **14.4%** of the stop rate just below R (0.312).
- τ hardly changes with controls.
- The stop rate also dips from about d = −8 to −1 (players one win short of R keep playing), so τ includes both effects.
- A loss raises the probability of stopping by 5.2 pp compared with a win.
- Check: on a 5% sample of players, the demeaning gives the same τ and SE as `linearmodels` `AbsorbingLS`.

## `rd_diagram.py`

**What it does.** Draws a diagram of what the RD coefficients mean: the two fitted lines, the jump τ at R, the slope β₁ below R, and the slope β₁ + β₂ above R. It reads no data. The slopes and the jump are the column-3 estimates above, typed into the script, so re-enter them if the main run changes.

**Input.** None. **Output.** `figures/stop_hazard/rd_diagram_d04_gap10_bw15.png`.

**Why.** The equation's interaction term β₂·1[d ≥ 0]·d is easy to misread. The figure shows how each coefficient maps onto the picture.

![How the RD coefficients map onto the two fitted lines](figures/stop_hazard/rd_diagram_d04_gap10_bw15.png)

How to read it (controls left out, d per 15 points):

- **Below R** (blue) the model is a + β₁·d. The indicator 1[d ≥ 0] is 0, so τ and β₂ drop out and **β₁ is the slope of the line below R** (−0.0117 per 15 points). It is fitted only from games below R: above R, τ and β₂ adjust to fit those games whatever β₁ is, so they can't pull on it.
- **At or above R** (orange) the model is (a + τ) + (β₁ + β₂)·d. The slope is β₁ + β₂ = −0.0231 per 15 points: the extra stopping is highest right at R and fades as d rises.
- **τ = 0.045** is the gap between the two lines at d = 0, the jump in the probability of stopping at R. It's the only coefficient that measures the effect.
- **Why β₂ is multiplied by d.** A slope always multiplies d. Multiplying by d × 1[d ≥ 0] means β₂ changes the slope only above R, so each side gets its own slope. The dashed blue line is the left line continued past R. The gap between it and the orange line is τ + β₂·d: 0.045 at d = 0, shrinking to 0.034 at d = 14. Without β₂, both sides would share one slope, and if the true slopes differ, τ would absorb the error.
- **The level is for display only.** With player fixed effects the intercept a isn't a single number. The left line is drawn to end at 0.310, the raw stop rate at d = −1.
