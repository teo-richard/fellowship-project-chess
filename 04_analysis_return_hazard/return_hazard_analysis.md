# How the return models work: shared method

This note covers what the three return models in this folder have in common: the question, the survival setup, the RD, the selection problem, the controls, the estimation and the parameters. Each model has its own doc with its equation, sample and results:

| Model | Script | Doc |
|---|---|---|
| Horizon model: back within 1 / 6 / 24 h | `return_horizon.py` | `return_horizon.md` |
| Hazard model: hazard of coming back, by bin of time away | `return_hazard_by_bin.py` | `return_hazard_by_bin.md` |
| Unconditional model: every game, next game more than t later | `return_unconditional.py` | `return_unconditional.md` |

Shared code (options, sample, RD fit, plot helpers): `return_common.py`. Folder overview and the main finding: `return_hazard.md`. The original plan, with the parts not done yet: `return_hazard_plan.md`.

## The idea

The stop hazard (`../03_analysis_stop/stop_hazard_analysis.md`) asks **whether** a player stops after a game, where a stop means a break of more than 10 minutes. It finds that landing at or just above a round number R raises the probability of stopping by 4.5 pp. That leaves two questions open:
1. **Are those real stops?** A "stop" can be a coffee break of 15 minutes. If the extra stops at R are short breaks, the stop-hazard result says little about quitting.
2. **Does reaching R change how long players stay away?** A player who reached a goal might be satisfied and stay away longer; one who stopped just short might come back sooner to try again.

The return models follow the player **after** the game. Time is measured in minutes, and the event is **the next game the player starts**.

## Survival setup

| Survival concept | Here |
|---|---|
| Spell | The time from the end of a session's last game to the start of the player's next game (horizon and hazard models). The unconditional model uses the time from the end of *every* game to the next one, G |
| Time | Minutes away. Every spell is longer than 10 minutes, because a shorter break wouldn't have ended the session |
| Event | The player starts a game: any game in any pool, including tournament and bot games (coming back to play at all). With `--event pool`: the next game in the same rating pool |
| Right censoring | No later game before the end of the data (5 Aug 00:00 UTC). The spell is censored at that time. Each model handles it in its own way (see its doc) |
| Left truncation | None for the spell itself (its start is always seen). Sessions that start in the first 10 minutes of the data are dropped, as in the stop hazard |

## The RD (all three models)

The running variable is the same as in the stop hazard: d = post-game rating − nearest R (for the horizon and hazard models, the rating after the session's **last** game), with R = 600 … 2500 stacked and 1500 left out. Each model is a sharp regression discontinuity at d = 0, estimated as a linear probability model:

$$
y = \alpha_i + \tau \, \mathbf{1}[d \ge 0] + \beta_1 d + \beta_2 \, \mathbf{1}[d \ge 0] \, d + \text{controls} + \varepsilon, \qquad -\text{bw} \le d \le \text{bw} - 1
$$

- **Local linear, uniform kernel:** a separate straight line in d on each side of R, every observation in the window weighted equally.
- **τ** is the gap between the two lines at d = 0. It is a change in probability, so τ = 0.0388 means **+3.88 percentage points**, not 3.88 percent. The printed `tau/below` column gives τ as a percent of the level just below R.
- **τ compares just above R with just below it**, not the average of d = 0 … bw−1 with the average of d = −bw … −1.
- **Player fixed effect $\alpha_i$** and the controls (below). They aren't needed for identification, which comes from the cutoff, but they reduce noise.

## The selection problem

The horizon and hazard models use only spells, so only players who stopped. Stopping itself jumps at R. So the two sides of the cutoff hold different mixes of stoppers: above R, the extra stoppers who stopped because of R; below R, players who stopped even though R was close. An RD needs the people on each side of the cutoff to be comparable, and here they aren't. These two models therefore **describe the stoppers** on each side of R; they don't give the causal effect of reaching R on time away.

The unconditional model avoids this by using **every game** in the bandwidth, stopped after or not. It is the main result for "does reaching R change time away".

## Controls

| Block | Horizon and hazard models (spells) | Unconditional model |
|---|---|---|
| Player fixed effect | yes (absorbed by demeaning within player) | yes |
| Hour × date of the session end (UTC, 96 dummies) | yes | no |
| Result of the last game (draw, loss vs win) | yes | yes |
| Pool and R dummies | yes | yes |
| Games in the session (1 … 19, 20+) | yes | yes (game-in-session = the baseline hazard) |
| Log minutes in the session; net rating change in the session in the last game's pool (capped at ±100, per 100 points) | yes | no |

- **Hour × date** matters for time away: a session that ends at 23:00 is followed by sleep. Times are in UTC and players' time zones are unknown, so this is only a rough control. In an RD it isn't needed for identification (time of day should be smooth in d), but it removes a lot of noise. The hour × date dummies also fix the follow-up time almost exactly, since the data end at a known moment.
- **Net session rating change** stands in for the "back to where I started" reference point, a competitor to R.
- **The unconditional model keeps the stop hazard's right-hand side** so that its first τ (t = 10 min) matches the stop hazard exactly.

## Estimation

- **Linear probability models with player fixed effects**, for the same reasons as in the stop hazard (no incidental-parameters problem with many players; τ reads as a change in probability). The cloglog and Cox checks in the plan are not done yet.
- **Frisch–Waugh.** The player FE is absorbed by demeaning within player. The controls are then partialled out of the outcome and the three RD terms, and a clustered OLS is run on the residualised RD terms. This gives the same τ and, up to a tiny degrees-of-freedom term, the same SE as the full regression, while using far less memory.
- **No full matrix of dummies (14 Dec 2026).** Until this date `fit_rd` built every control as a column. The hour × date dummies alone are up to 24 × days columns (2,208 for June–August), so the spell models would have needed hundreds of GB there. Now:
  - **The sample is read one part of the session file at a time** (`load(where)`; a part is a chunk of players with all their games). The time to the next game and the session's rating change are computed inside a part, the drops are counted over all parts, and only the rows a model uses (`where`: the bandwidth, or the session ends) and 12 columns are kept.
  - **X'X is added up a block of 500,000 rows at a time**, after demeaning by player.
  - **The hour × date dummies never become columns.** Their cross-products with the other regressors are sums within each hour. Their cross-products with each other are the hour counts minus the players' hour-by-hour counts (a sparse matrix, `scipy.sparse`).
  - **Same fit.** On d04 (every 12th player), the new and old `fit_rd` agree to 16 decimals in τ and its SE, for a spell model (133,423 spells) and the unconditional model (458,990 games). All three scripts reproduce their d04 tables exactly.
  - An iterative version (alternating projections over every set of dummies) was tried first and dropped: it needed about 3,100 sweeps and 5 minutes per fit on d04; the exact version takes 8 seconds.
- **Players with one observation** in a regression add nothing once the FE is absorbed and are dropped from that regression.
- **SEs clustered by player.**

## Parameters

| Parameter | Value | Why |
|---|---|---|
| Quitting cutoff | 10 minutes (`--gap 10`) | Same as the stop hazard and bunching. 30 and 60 are the robustness versions; the first bin and first t then start at 30 or 60 |
| Bandwidth | d = −15 … 14 (`--bw 15`, main); d = −25 … 24 (`--bw 25`, check) | 15 is the stop hazard's bandwidth: about one win's worth of rating on each side. 25 is the width `../03_analysis_stop/stop_hazard_split.md` recommends, the narrowest whose far region is flat: the dip in stopping below R reaches about d = −25, and the extra stopping above R ends by about d = +17. A wider window uses more data but leans more on the straight lines being right |
| Time cuts | 10, 20, 30, 60, 90, 120 min, 6 h, 24 h | Short bins where most returns happen, wider where they thin out. Cuts at or below the quitting cutoff are dropped |
| Horizons (horizon model) | 1 h, 6 h, 24 h; restricted mean capped at 24 h | A pause, the rest of the day, the next day. 4 days of data allow following most spells for 24 h but few for 48 h |
| Event | any game (`--event any`); `--event pool` = same pool | Main: coming back to play at all. The pool version asks about coming back to the rating that was near R |

## Limits

- **4 days of data.** Spells from the last day can't be followed for 24 h, and absences of several days aren't seen at all.
- **Selection in the horizon and hazard models** (above).
- **Time zones are unknown**, so hour of day is a rough control.
- **Playing elsewhere** (another site, another account) looks like staying away. That's noise, not bias at R, unless reaching R changes where people play.
- **Linear fits.** Within ±15 the curves look close to linear on each side (`return_horizon.md`, figure). A local quadratic is not run yet.
