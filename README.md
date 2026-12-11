# Do chess players quit at round ratings? A map of the project

*Teo Richard. Fellowship project, separate from the senior thesis (it reuses the thesis's Lichess data). State as of 10 November 2026.*

This page tells the story of the project so far in order: what each analysis asks, how, and what it found, with links to the docs that have the details. For a longer narrative with more numbers in one place, see [project_overview.md](project_overview.md). Working rules for the code are in [CLAUDE.md](CLAUDE.md).

---

## The question and the short answer

After every game on Lichess, a player sees their new rating. Do round numbers (1600, 1700, 2000, …) act as **goals**? If so, players should be **more likely to stop** once a game puts them at or just above a round number R, and **more likely to keep playing** when R is just out of reach.

**Short answer so far: yes, and it behaves like a goal players trade off against time.**

1. Sessions **end** just above round numbers more often than a smooth distribution predicts, and less often just below them ([02](#2-bunching-do-sessions-end-just-above-round-numbers)).
2. Per game, players are about **2 pp less likely to stop just below R** and **2 pp more likely just above it** ([03](#3-the-stop-hazard-the-decision-behind-the-bunching)).
3. Those extra stops are **real**: most players who stop at R are still away an hour later ([04](#4-return-models-are-the-extra-stops-real)).
4. Players push hardest **after a win** that brought them closer, and about **7% more** players who get within 25 points of R reach it than reach a placebo threshold ([05](#5-pushing-how-hard-do-players-push-toward-r)).
5. Pushing **falls when one more game takes longer**, in bullet and blitz: within a rating pool, with each pool its own slope, a 1% longer game reduces pushing by about 0.4% (dip) to 0.9% (persistence); rapid's dip doesn't respond ([06](#6-elasticity-does-pushing-respond-to-its-price)).

---

## Data and key definitions

- **Data:** every rated game on Lichess on **1–4 August 2026**, all time controls (`games/all_games_aug2026_d04.parquet`, from the thesis). About 24 million player-games.
- **Session:** a run of one player's games with no break longer than **10 minutes**. **Stopping** = the session's last game. 30- and 60-minute cutoffs are robustness checks.
- **Rating pools:** Lichess keeps a separate rating for bullet, blitz, rapid and classical. Every rating is used in its own pool.
- **Post-game rating:** rating before the game + that game's rating change. It's the number on screen when the player decides whether to keep going.
- **R and d:** each post-game rating is assigned to its nearest multiple of 100, R, and **d = post-game rating − R** (−50 … 49). R = 600 … 2500.
- **The 1500 hole:** new accounts start at 1500, so the whole 1450–1549 window is left out of every estimate.
- **Common drops:** tournament, arena and swiss games (the event decides when the next game starts), bot and correspondence games, games with no rating change, sessions cut off at either edge of the data.

---

## 1. Exploratory figures

**Doc:** [01_eda/eda.md](01_eda/eda.md)

Histograms of the rating players stop on (10+0 games only). The post-game histogram steps up just to the right of many multiples of 100. About 8% more sessions end at x00–x09 than at x90–x99 (ratio 1.078). The pre-game rating shows no step (0.992). Ratings after *every* game have uniform last two digits, so the pattern comes from **when players stop**, not from how ratings move.

## 2. Bunching: do sessions end just above round numbers?

**Docs:** [bunching_analysis.md](02_analysis_bunching/bunching_analysis.md) (method), [bunching.md](02_analysis_bunching/bunching.md) (full tables), [bunching_results.md](02_analysis_bunching/bunching_results.md) (robustness), [future_ideas.md](02_analysis_bunching/future_ideas.md)

**Method.** Stack the windows around all 19 round numbers into one histogram of session-ending ratings, fit a cubic counterfactual leaving out R … R+14, and measure the excess as a share of the counterfactual (b). Player-level bootstrap SEs. All pools.

**Findings.**
- **b = 0.047 (SE 0.002):** about 4.7% more sessions end just above a round number than predicted (about 44,600 sessions in 4 days).
- **Placebo:** ratings after every game don't bunch (0.002).
- **Missing mass below R:** when the bins just below R are also left out of the fit (`--below 15`), the excess is 3.2% and **3.4% of sessions are missing just below R**. The two cancel (net −1,366, SE 3,396): players near R play on until they cross it.
- The excess rises with rating (2–3% at 800–1400, 17–28% at 2300–2500), appears in every pool, and holds at 30- and 60-minute cutoffs.

## 3. The stop hazard: the decision behind the bunching

**Docs:** [stop_hazard_analysis.md](03_analysis_stop/stop_hazard_analysis.md) (method), [stop_hazard_results.md](03_analysis_stop/stop_hazard_results.md), [stop_hazard_split.md](03_analysis_stop/stop_hazard_split.md), [future_checks.md](03_analysis_stop/future_checks.md); folder doc [stop_hazard.md](03_analysis_stop/stop_hazard.md)

**The RD** (`stop_hazard.py`). After each game, does the probability of stopping jump when the game lands at or just above R? A discrete-time hazard (one row per game, outcome = stop) estimated as a regression discontinuity in d, with player fixed effects, game-number dummies (the baseline hazard), result, pool and R dummies, and SEs clustered by player.
- **Landing at or just above R raises the probability of stopping by 4.5 pp** (SE 0.08), 14% of the stop rate just below R. Controls barely move it.
- But that's a gap between two sides that both move. A diagram of the RD coefficients is `figures/stop_hazard/rd_diagram_*.png`.

**The split** (`stop_hazard_split.py`). Every d near R gets its own dummy, measured against a polynomial counterfactual fitted only from games far from R (the bunching method applied to the stop rate).
- **About 2 pp less stopping right below R** (players pushing toward it) and **about 2 pp more right above it** (stopping once there), each about 6% of the counterfactual stop rate.
- The extra stopping fades by about **R+17**. The dip below R is wider, starting about **23 points below** R, roughly two wins away. So the counterfactual should be fitted outside **±25**, not ±15.

## 4. Return models: are the extra stops real?

**Docs:** [return_hazard.md](04_analysis_return_hazard/return_hazard.md) (folder doc and main finding), [return_hazard_analysis.md](04_analysis_return_hazard/return_hazard_analysis.md) (shared method), [return_unconditional.md](04_analysis_return_hazard/return_unconditional.md), [return_horizon.md](04_analysis_return_hazard/return_horizon.md), [return_hazard_by_bin.md](04_analysis_return_hazard/return_hazard_by_bin.md), [return_hazard_plan.md](04_analysis_return_hazard/return_hazard_plan.md)

A "stop" is any break over 10 minutes, so it could be a coffee break. These models follow players **after** the game, with the event = their next game.

- **Unconditional model (main, every game):** of the 4.5 pp extra stoppers at R, **76% are still away after 1 hour, 43% after 6 hours and 11% after 24 hours**, more than for ordinary stoppers (69%, 34%, 8%). Stopping at a round number tends to end play for the day.
- **Horizon and hazard models (only players who stopped):** those who stopped just above R come back slightly *later* (1.1 pp less likely back within an hour). These condition on stopping, so they describe the stoppers rather than give a causal effect.

## 5. Pushing: how hard do players push toward R?

**Doc:** [pushing.md](05_analysis_pushing/pushing.md)

Two measures of "pushing" (continuing to play when R is close below), from Part B of [looking_at_utility_ideas.md](looking_at_utility_ideas.md).

**Measure 1, depth of the dip, after a successful vs a failed push** (`pushing_depth.py`). The split model with separate effects after a win from below R (S = 1) and a loss from below R (S = 0), each against its own counterfactual.
- From 7 to 25 points below R, the stop rate is lowered by **0.88 pp per rating point after a win** and **0.33 pp after a loss** (difference 0.55 pp, SE 0.10): players push harder after progress (momentum), and a failed push leaves only a weak pull.
- The extra stopping above R comes almost entirely from wins that land there.
- A loss costs at least about 4 points, so a failed push can't land within 6 points of R; the comparison is limited to d ≤ −7.

**Measure 3, persistence** (`pushing_persistence.py`). Among players who get within 25 points below a threshold in a session, how many reach it before stopping: real round numbers vs placebo thresholds 50 points away (1550, 1650, …)?
- **About 1.1 pp more players reach a round number** (SE 0.06) on a placebo share of 15.2%: **7% more**. They play about 0.12 more games after getting close.
- **A correction worth knowing:** the first version controlled for rating level with 100-point band dummies, which compared each R only with the placebo 50 points *above* it and gave 4.5 pp. A smooth cubic in the threshold, which compares with placebos on both sides, gives 1.1 pp (0.7 pp without player fixed effects).

## 6. Elasticity: does pushing respond to its price?

**Doc:** [elasticity.md](06_analysis_elasticity/elasticity.md)

If round numbers are goals traded off against other things, players should push less when reaching R costs more. **Price:** the time one more game takes, the nominal maximum game length 2 × (base + 40 × increment) minutes, in logs. Both pushing measures are interacted with it. The **elasticity** is the percent change in pushing for a 1% longer game, reported at the average game length, with delta-method SEs. The cleaner version uses only variation **within** a rating pool (e.g. 3+0 vs 5+0 blitz), since pool dummies only shift levels and bullet and rapid players differ in other ways.

| Elasticity | All variation | Within pool, one slope | **Within pool, a slope per pool (main), averaged** | Bullet | Blitz | Rapid |
|---|---|---|---|---|---|---|
| Depth of the dip below R (the `stop_hazard_split.py` dip, all results) | −0.14 (SE 0.06) | −0.55 (0.16) | **−0.41** (0.18) | −0.52 (0.19) | −0.80 (0.26) | +1.15 (0.82) |
| Extra share reaching R vs a placebo (measure 3) | −0.35 (SE 0.07) | −0.83 (0.18) | **−0.87** (0.21) | −0.55 (0.18) | −0.98 (0.35) | −1.25 (0.78) |

The main specification (since 2 Dec 2026) gives each pool its own dip (or premium) and its own straight line in m̃, and averages the pools: the elasticity of the game-weighted average dip (or premium), with the game-weighted slope. Equal slopes across bullet, blitz and rapid: dip p = 0.047, persistence p = 0.92.

- **Players push less when a game takes longer, in bullet and blitz.** On blitz's own line, going from 3+0 to 5+0 makes the dip below R about 41% shallower and the extra share who reach R about 50% smaller.
- **Rapid's dip doesn't respond**: it deepens with game length (+1.15, not significant), and its arcs agree. With one slope for all pools it would show −0.66, borrowed from bullet and blitz; that's why the averaged dip elasticity is −0.41 rather than one slope's −0.55. For persistence the slopes are equal, so one slope is harmless (−0.83 vs −0.87).
- **Is the persistence fall more than "fewer games"?** Longer games leave fewer games per session, so players reach any threshold less often: the placebo reach rate (15%) has an elasticity of −0.26 (within pool), and the not-reach rate (85%) +0.05. The premium can be read as a share of either base, and the two give different numbers because the bases differ. Within pool, R's effect shrinks on both: −0.57 (SE 0.18) as a share of reaching, −0.87 (0.18) as a share of not reaching (one slope; the slopes are equal across pools). With all variation, it doesn't change as a share of reaching (−0.08, SE 0.07) but falls as a share of not reaching (−0.40, SE 0.07).
- **The same check for the dip.** Longer games raise the stop rate itself (from 0.33, κ ≈ +0.075), so a dip that is a fixed proportion of it would move by itself: +0.24 if proportional to the stop rate, −0.12 if proportional to the continue rate (slope per pool). Net of these, the dip still shrinks as a share of stopping (−0.66, SE 0.18) but not clearly as a share of continuing (−0.29, SE 0.18). With one slope both were clearly negative (−0.77, −0.43). With all variation, −0.14 is close to the continue-scale benchmark (difference −0.03, SE 0.06), the same pattern as persistence.
- **Without the straight line in m̃** (`elasticity_arc.py`: each time control its own dip / premium, midpoint arc elasticities between real time controls): bullet 1+0 → 2+1 −0.67 (SE 0.31) for the dip and −0.68 (0.26) for persistence; blitz 3+0 → 5+0 −0.92 (0.38) and −1.31 (0.55). These agree with each pool's own point elasticity, including rapid's positive dip arcs (very imprecise). The straight line isn't rejected in any pool (p ≥ 0.28).

---

## Methods used throughout

| Tool | Where | Where it's explained |
|---|---|---|
| **Counterfactual fitted away from R** (dummies near R, a polynomial fitted only from the far region and extrapolated across it) | bunching, stop split, measure 1, depth elasticity (the stop-split dip × m̃) | [bunching_analysis.md](02_analysis_bunching/bunching_analysis.md), [stop_hazard_split.md](03_analysis_stop/stop_hazard_split.md) |
| **Regression discontinuity at R** (local linear, a line on each side) | stop hazard, return models | [stop_hazard_analysis.md](03_analysis_stop/stop_hazard_analysis.md) |
| **Discrete-time hazard as a linear probability model** | stop hazard, return hazard by bin | [stop_hazard_analysis.md](03_analysis_stop/stop_hazard_analysis.md), [return_hazard_analysis.md](04_analysis_return_hazard/return_hazard_analysis.md) |
| **Player fixed effects** (each player compared with themselves) | every regression | the folder docs |
| **SEs clustered by player** (a player's games aren't independent); **delta method** for elasticities (ratios of coefficients) | every regression; `06` | [elasticity.md](06_analysis_elasticity/elasticity.md) ("Standard errors") |
| **Chunked fixed-effects OLS** for designs too big for memory, checked against `statsmodels` on 5% of players (`--check`) | `03` split, `05`, `06` | [pushing.md](05_analysis_pushing/pushing.md) |

## Known issues

1. **The 1500 hole:** 1500, one of the most interesting round numbers, is left out everywhere. Bringing it back needs a rule for spotting new accounts.
2. **Only 4 days of data** (including a weekend): sessions at the edges are cut off, and "personal best" or "first time at R" can't be measured well. More days are easy to download.
3. **What counts as stopping:** the 10-minute rule is a choice. Bunching holds at 30 and 60 minutes; the later analyses haven't been rerun at those cutoffs yet.
4. **Persistence with and without player FE** differs (1.1 vs 0.7 pp), and the reason isn't pinned down yet.
5. **The time price is nominal** and comes from the current game's time control; choosing a time control is itself a choice.

## What's next

- **Robustness:** 30- and 60-minute cutoffs for `03`–`06`; other polynomial degrees and window widths where not done; the per-R and per-pool versions ([future_checks.md](03_analysis_stop/future_checks.md), [future_ideas.md](02_analysis_bunching/future_ideas.md), [return_hazard_plan.md](04_analysis_return_hazard/return_hazard_plan.md)).
- **Mechanism:** upward crossings vs staying above R; rounder numbers (1000, 2000) against the trend through their neighbours; players who stopped one win short coming back sooner.
- **Other prices:** minutes already played in the session, hour of day.
- **A structural model** of when to stop, with round-number utility (notch, loss aversion, or both), estimated to match the patterns above, and a counterfactual without round numbers ([looking_at_utility_ideas.md](looking_at_utility_ideas.md), Part A). The width of the dip below R (about two wins) is the key evidence for telling those stories apart.

## Doc map

| Folder | Scripts | Docs |
|---|---|---|
| [01_eda/](01_eda/) | `rating_plots.py`, `time_control_mixing.py` | [eda.md](01_eda/eda.md) |
| [02_analysis_bunching/](02_analysis_bunching/) | `bunching.py` | [bunching.md](02_analysis_bunching/bunching.md), [bunching_analysis.md](02_analysis_bunching/bunching_analysis.md), [bunching_results.md](02_analysis_bunching/bunching_results.md), [future_ideas.md](02_analysis_bunching/future_ideas.md) |
| [03_analysis_stop/](03_analysis_stop/) | `stop_hazard.py`, `stop_hazard_split.py`, `rd_diagram.py` | [stop_hazard.md](03_analysis_stop/stop_hazard.md), [stop_hazard_analysis.md](03_analysis_stop/stop_hazard_analysis.md), [stop_hazard_results.md](03_analysis_stop/stop_hazard_results.md), [stop_hazard_split.md](03_analysis_stop/stop_hazard_split.md), [future_checks.md](03_analysis_stop/future_checks.md) |
| [04_analysis_return_hazard/](04_analysis_return_hazard/) | `return_unconditional.py`, `return_horizon.py`, `return_hazard_by_bin.py`, `return_common.py` | [return_hazard.md](04_analysis_return_hazard/return_hazard.md), [return_hazard_analysis.md](04_analysis_return_hazard/return_hazard_analysis.md), [return_unconditional.md](04_analysis_return_hazard/return_unconditional.md), [return_horizon.md](04_analysis_return_hazard/return_horizon.md), [return_hazard_by_bin.md](04_analysis_return_hazard/return_hazard_by_bin.md), [return_hazard_plan.md](04_analysis_return_hazard/return_hazard_plan.md) |
| [05_analysis_pushing/](05_analysis_pushing/) | `pushing_depth.py`, `pushing_persistence.py`, `pushing_common.py` | [pushing.md](05_analysis_pushing/pushing.md) |
| [06_analysis_elasticity/](06_analysis_elasticity/) | `elasticity_time_depth.py`, `elasticity_time_persistence.py`, `elasticity_support.py`, `elasticity_arc.py` | [elasticity.md](06_analysis_elasticity/elasticity.md) |
| Project root | | [overall_results.md](overall_results.md) (short summary and interpretation of 02–06), [project_overview.md](project_overview.md) (long narrative for an advisor), [looking_at_utility_ideas.md](looking_at_utility_ideas.md) (structural model and elasticity plan), [CLAUDE.md](CLAUDE.md) (working rules) |
