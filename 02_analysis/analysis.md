# Fellowship project: analysis

Separate from the thesis. The question is whether players end sessions just above round ratings. Method details and the reason for each parameter: `bunching_analysis.md`. Ideas not done yet: `../future_ideas.md`.

## `bunching.py`

**What it does.** A simple bunching estimate with no controls. For each session it takes the post-game rating in the last game and assigns it to the nearest round number R (window R−50 to R+49). It then stacks the windows and fits a degree-3 polynomial to the counts in 1-point bins, leaving out the bins of interest R to R+14. It reports:
- **B**, the excess mass (in sessions);
- **b**, B as a share of the counterfactual in those bins;
- the raw ratio of sessions at R…R+14 to R−15…R−1.

With `--below 15`, the bins R−15 … R−1 also get their own dummies, so the polynomial is fitted on the remaining 70 bins. The script then also reports:
- **M**, the missing mass just below R (in sessions);
- **m**, M as a share of the counterfactual in those bins;
- **net** = B + M.

SEs come from a Poisson bootstrap clustered by player (500 draws). The estimate is run pooled, for each R, and for each rating pool, plus three comparison samples.

**Input.** `games/all_games_aug2026_d04.parquet` (every game, all time controls). Sessions are built with `02_build_panel.py`'s `player_games` and `add_sessions`. `DAYS` and paths are read from that file.

**Options.** `--gap` sets the quitting cutoff in minutes (default 10), and `--width` sets the width of the bins of interest (default 15, i.e. R to R+14). The six combinations of 10/30/60 minutes and R+14/R+9 are compared in `bunching_results.md`. `--below V` (default 0) also gives the V bins just below R their own dummies, so the dip below R no longer shapes the counterfactual, and reports the missing mass there. Its figures go in `bunching_figures/belowV/` (e.g. `bunching_figures/below15/`) with suffix `_belowV`. The results below are for the main version (10 minutes, R+14), with `--below 15` summarised at the end.

**Output.** Printed tables, and these figures (in `bunching_figures/`, suffix `_d04_gapGG_wWW`, e.g. `_d04_gap10_w15`):
- `bunching_pooled`: the main stacked histogram with the counterfactual;
- `bunching_pooled_all`: placebo, post-game rating after every game;
- `bunching_pooled_nonfinal`: mirror, post-game rating after games that don't end a session;
- `bunching_pooled_pre`: pre-game rating of the last game;
- `bunching_by_round`: b with a 95% CI for each R;
- `bunching_stacking`: how the stacked histogram is built, with n_d for 4 single windows (R = 900, 1300, 1700, 2100) and the sum over all 19 (shown in `bunching_analysis.md`).

With `--below 15`, the same six figures go in `bunching_figures/below15/` (suffix `_d04_gap10_w15_below15`). The bins below R are shown in green, and `bunching_by_round` shows m next to b for each R.

The script takes about 2.5–4 minutes (about 3.5 minutes for each version in the 5 Nov 2026 runs).

**Sample (d04, 1–4 Aug 2026, quitting = break > 10 min).** 23,951,640 player-games form 7,494,285 sessions by 1,024,941 players. Sessions are dropped, in this order, if their last game:

| Reason | Sessions dropped |
|---|---|
| Tournament, arena or swiss | 357,620 |
| A bot played | 29,309 |
| Correspondence | 15,207 |
| No rating change recorded | 28,607 |
| Ends within 10 minutes of the end of the data | 20,883 |

That leaves **7,042,659 sessions**. Of those, **6,324,852** end with a rating inside one of the 19 windows (R = 600…2500, without 1500).

- **The 1500 hole.** This sample does *not* use the thesis panel's 1500 rule. The whole 1450–1549 window is left out instead, because new accounts start at 1500.
- **Non-final games.** The same drops (except the end-of-data one) leave 13,931,098 non-final player-games, of which 12,614,110 are in a window.
- **Cross-check.** For 10+0 sessions only, the x00–x09 / x90–x99 ratio is 1.073. The EDA got 1.078 from the thesis panel, which includes the 1500 region.

**Why.** The EDA only used sessions ending on a 10+0 panel game and compared raw counts. This script:
- uses every pool: 6.3 million sessions inside the windows, against the EDA's 1.07 million 10+0 sessions;
- puts a smooth counterfactual in place of the raw comparison;
- clusters the SEs by player;
- checks that ratings in general don't bunch.

### Results

**Pooled over 19 round numbers (degree 3).**

| Sample | n | B (SE) | b (SE) | Raw ratio |
|---|---|---|---|---|
| **Post-game rating, last game (main)** | 6,324,852 | 44,613 (1,745) | **0.047 (0.002)** | 1.082 |
| Placebo: post-game rating, every game | 18,938,962 | 4,413 (3,896) | 0.002 (0.001) | 1.001 |
| Mirror: post-game rating, non-final games | 12,614,110 | −40,200 (3,010) | −0.021 (0.002) | 0.963 |
| Pre-game rating, last game | 6,303,672 | 8,974 (1,742) | 0.009 (0.002) | 1.019 |

- **Main.** 4.7% more sessions end from R to R+14 than the counterfactual predicts. That's about 44,600 sessions over 4 days. In the figure the jump is sharp at d = 0. The excess is largest at d = 0…5 (read off the figure: about 8% above the curve) and fades by d ≈ 14, which fits players stopping right after crossing R. The bins just below R (d ≈ −7…−1) sit about 4% *under* the curve: players just below a round number keep playing. In this version those bins help fit the curve, so they pull it down near R. `--below 15` excludes them (results below): b falls to 0.032.
- **Placebo.** Ratings after all games show no bunching (b = 0.002), with a raw ratio of 1.001. So the bunching comes from *when* players stop, not from how ratings move.
- **Mirror.** Non-final games have the opposite pattern: a dip at R…R+14 and a bump just below R. Their B (−40,200) nearly cancels the main B (+44,613), which is what we'd expect, since every game is in one of the two samples.
- **Pre-game.** The hump sits at d = −6…−1, where players stood *before* the win that took them over R. At d = 0…14, b is small (0.009) and changes sign across degrees.

**Sensitivity to the polynomial degree** (pooled b, SE in brackets).

| Sample | p = 1 | p = 3 | p = 5 |
|---|---|---|---|
| Main | 0.044 (0.002) | 0.047 (0.002) | 0.055 (0.002) |
| Placebo, every game | 0.003 (0.002) | 0.002 (0.001) | 0.001 (0.001) |
| Mirror, non-final | −0.017 (0.002) | −0.021 (0.002) | −0.026 (0.001) |
| Pre-game | 0.013 (0.002) | 0.009 (0.002) | −0.003 (0.002) |

**By round number** (main sample, degree 3).

| R | n | B (SE) | b (SE) | Raw ratio |
|---|---|---|---|---|
| 600 | 19,253 | 4 (80) | 0.001 (0.027) | 1.141 |
| 700 | 48,221 | 62 (138) | 0.008 (0.018) | 1.199 |
| 800 | 102,367 | 485 (215) | 0.030 (0.014) | 1.165 |
| 900 | 187,124 | 863 (317) | 0.030 (0.011) | 1.134 |
| 1000 | 292,367 | 1,342 (366) | 0.030 (0.008) | 1.116 |
| 1100 | 384,816 | 1,183 (427) | 0.020 (0.007) | 1.069 |
| 1200 | 472,491 | 1,614 (476) | 0.022 (0.007) | 1.071 |
| 1300 | 564,943 | 2,096 (530) | 0.025 (0.006) | 1.066 |
| 1400 | 628,462 | 2,247 (564) | 0.024 (0.006) | 1.057 |
| 1600 | 706,475 | 3,396 (592) | 0.032 (0.006) | 1.062 |
| 1700 | 679,827 | 4,766 (562) | 0.047 (0.006) | 1.064 |
| 1800 | 619,472 | 3,867 (537) | 0.042 (0.006) | 1.068 |
| 1900 | 517,291 | 4,642 (507) | 0.062 (0.007) | 1.074 |
| 2000 | 404,718 | 5,752 (433) | 0.099 (0.008) | 1.114 |
| 2100 | 290,745 | 3,772 (389) | 0.091 (0.010) | 1.080 |
| 2200 | 188,758 | 2,849 (304) | 0.106 (0.012) | 1.103 |
| 2300 | 114,964 | 2,646 (240) | 0.169 (0.016) | 1.153 |
| 2400 | 66,555 | 1,657 (182) | 0.186 (0.021) | 1.222 |
| 2500 | 36,003 | 1,371 (150) | 0.281 (0.032) | 1.290 |

- Every R from 800 up has a positive b, and its 95% CI excludes 0. At 600 and 700 the estimate is near 0.
- b **rises with rating**: about 2–3% from 800 to 1400, then 3–6% from 1600 to 1900, about 10% from 2000 to 2200, and 17–28% from 2300 to 2500.
- 2000 stands out against its neighbours: 0.099 against 0.062 at 1900.
- At low R the raw ratio is high even where b is small. In the 600–1000 windows the rating distribution itself slopes steeply, and the polynomial accounts for that slope, while the raw ratio doesn't.

**By rating pool** (main sample, degree 3).

| Pool | n | B (SE) | b (SE) | Raw ratio |
|---|---|---|---|---|
| Bullet | 1,737,315 | 18,223 (964) | 0.071 (0.004) | 1.122 |
| Blitz | 3,089,287 | 18,829 (1,266) | 0.041 (0.003) | 1.074 |
| Rapid | 1,428,224 | 6,840 (809) | 0.032 (0.004) | 1.053 |
| Classical | 62,262 | 459 (156) | 0.051 (0.018) | 1.031 |
| Ultrabullet | 7,764 | too few to fit | | |

Every pool bunches. Bullet bunches the most. One possible reason is that bullet players play many quick games and can stop the moment they cross R.

**Excluding the bins just below R (`--below 15`).** The 15 bins R−15 … R−1 get their own dummies too, and the polynomial is fitted on the other 70 bins. Full tables: `bunching_results.md`.

| Sample | b (SE) | m (SE) | Net B + M (SE) |
|---|---|---|---|
| **Main** | **0.032 (0.002)** | **−0.034 (0.002)** | −1,366 (3,396) |
| Placebo, every game | 0.002 (0.002) | 0.002 (0.002) | 11,386 (8,462) |
| Mirror, non-final | −0.013 (0.002) | 0.020 (0.002) | 12,752 (6,558) |
| Pre-game | 0.012 (0.002) | 0.003 (0.002) | 14,227 (3,540) |

- b falls from 0.047 to 0.032 (B = 30,978 sessions). About a third of the main excess came from the dip below R pulling the counterfactual down.
- 3.4% fewer sessions end just below R than the curve predicts (M = −32,344). That's about as many as the excess above R: the net is not distinguishable from 0. Players near R seem to play on until they cross it, which moves where sessions end rather than adding extra ending sessions.
- b varies less with the degree (0.031–0.037 for p = 1, 3, 5).
- m is negative at every R, and b keeps its rise with rating (about 1–2% below 1500, up to 22% at 2500).

**Caveats.**
- This is a histogram comparison with no controls.
- The main fit doesn't exclude the dip below R; `--below 15` does.
- The 1500 window is left out.
- There are only 4 days of data.
- Quitting is defined by a single 10-minute rule.

## `stop_hazard.py`

**What it does.** A discrete-time hazard model of stopping. Each player-game is one observation, and the outcome is `stop` = 1 if the game is the last of its session. The script estimates a regression discontinuity in the post-game rating at each round number R, stacked over R: a linear probability model with a jump τ at d = 0, a linear slope in d on each side, game-in-session dummies (the baseline hazard), result, pool and R dummies, and player fixed effects. The player FE are absorbed by demeaning within player. SEs are clustered by player. Method and parameter choices: `stop_hazard_analysis.md`. Full results: `stop_hazard_results.md`. Checks not done yet: `../future_checks.md`.

**Input.** `games/all_games_aug2026_d04.parquet`, with sessions built by `02_build_panel.py`'s `player_games` and `add_sessions` (as in `bunching.py`). `DAYS` and paths are read from that file.

**Options.** `--gap` sets the quitting cutoff in minutes (default 10). `--bw` sets the bandwidth, keeping d = −bw … bw−1 (default 15).

**Output.** Printed tables, and `hazard_figures/stop_hazard_by_d_d04_gap10_bw15.png`: the stop rate at each d over the full window, raw and within player. The script takes about 3 minutes and peaks at about 6.5 GB of memory.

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
