# Do chess players quit at round ratings?

*Project overview: Teo Richard. Status: first bunching, stop-hazard and return-hazard estimates (November 2026).*

## The question

On Lichess, a player's rating appears next to their name after every game. Round numbers like 1500 or 2000 may serve as reference points: personal goals that feel meaningfully different from 1497 or 1993. If so, players should be more likely to **stop playing for the day once they reach a round number**, and less likely to stop just below one.

This project tests that by looking at the rating players hold when they end a playing session. Without reference-point effects, the distribution of ending ratings should be smooth across multiples of 100. With them, there should be **excess mass just above each multiple of 100 and missing mass just below it**.

The design follows the reference-dependence literature on goal-setting and round numbers. Marathon finishing times bunch just under round times (Allen, Dechow, Pope & Wu, 2017). Baseball batting averages bunch at or just above .300 (Pope & Simonsohn, 2011). Chess has unusual advantages for this question:
- The "score" updates after every game.
- Each player decides when to stop.
- Millions of sessions are observable.

## Data

The project reuses the cleaned data from my senior thesis (a separate project on think time in chess).

- **Source:** every rated game played on Lichess on 1–4 August 2026, from the public Lichess database.
- **Games:** for each game, the data has both players' ratings before the game and the rating change from the game. Sessions are always built from a player's games in all time controls. The exploratory figures (below) use only sessions ending in a 10-minute game with no increment (10+0, part of Lichess's "rapid" rating pool). The bunching estimate uses sessions ending in a rated game in **any** time control (bullet, blitz, rapid, classical).
- **Sessions:** a session is a run of games by one player with no break longer than 10 minutes between one game's end and the next game's start. The rating a player "quits on" is their rating after the last game of the session.
- **Removals (exploratory figures):** the thesis panel removes these games:
  - tournament and arena games, where the tournament, not the player, decides when the next game starts
  - games involving bots
  - games where a player was rated exactly 1500 (explained under Known issues below)
  - a few others with unreliable data

## Sample for the first figure

I keep sessions whose final game is a 10+0 game in the panel. That's **1,065,873 sessions**, out of 1,132,582 that contain at least one 10+0 game. Sessions that end on a blitz or bullet game are left out, because Lichess keeps a separate rating for each time control, so those players' last rating is on a different scale. 7,158 sessions have no recorded rating change and are left out of the post-game figure.

## Measure

For each session I take the player's rating in the final game in two versions:

- **Post-game rating** (the outcome of interest): the rating before the final game plus the points won or lost in it. This is the number on the screen when the player decides to stop.
- **Pre-game rating** (a comparison): the rating before the final game. Reference-point quitting works on the rating *after* the game, so this distribution should show little or no bunching. If it did bunch, that would suggest something else, such as the data construction, was causing the pattern.

## First results

*Figures: `01_eda/figures/final_game_rating_{post,pre}_d04.png` (1-point bins) and `final_game_rating_{post,pre}_bin10_d04.png` (10-point bins).*

The figures are histograms from 400 to 2800, with 1-point bins and with 10-point bins. In the 10-point version, the bins start at multiples of 10, and the bin from each multiple of 100 to 9 points above it (e.g. 1500–1509) is highlighted.

- **Post-game rating:** the histogram visibly steps up just to the right of several multiples of 100 (most clearly at 900, 1000, 1200, 1500, 1900 and 2000).
- **10-point bins:** the pattern is easier to see here. In the post-game histogram, the highlighted x00–x09 bin is taller than the bin just below it at nearly every hundred from 900 to 2000.
- **Pre-game rating:** there's no comparable step.

A simple summary across all multiples of 100:

| Rating in the session's last game | Sessions ending at x00–x09 | Sessions ending at x90–x99 | Ratio |
|---|---|---|---|
| Post-game | 109,521 | 101,568 | **1.078** |
| Pre-game | | | 0.992 |

So about 8% more sessions end just above a round number than just below it. That fits the hypothesis, and the pre-game comparison shows no such asymmetry. The average rating change in a session's last game is −0.68 points (median −1), so sessions end slightly more often after a loss.

**Last two digits, pooled across centuries.** *Figures: `01_eda/figures/last_two_digits_{all_games,snapshot}_d04.png`.* These histograms count the last two digits of the post-game rating (1234 and 1834 both count as 34). Ratings below 500 (the rating floor at 400) and from 1450 to 1549 (the 1500 hole, below) are left out.

| Post-game ratings | n | x00–x09 | x90–x99 | Ratio |
|---|---|---|---|---|
| After every 10+0 game | 2,190,974 | 220,408 | 219,442 | 1.004 |
| Each player's most recent rating | 202,999 | 21,453 | 19,370 | **1.108** |

Across all games, the last two digits are almost uniform. So ratings don't naturally pile up just above round numbers as games are played. Each player's latest rating (after their last 10+0 game in the four days) does bunch on 00–09. The 00 digit alone is 11% above the uniform level. So the bunching comes from when players stop, not from how ratings move.

These are descriptive results only. The ratio doesn't account for the downward slope of the distribution at high ratings or the upward slope at low ratings, and it includes the 1500 region, which is affected by the data issue below.

## Bunching estimate

*Script: `02_analysis_bunching/bunching.py`. Method and parameter choices: `02_analysis_bunching/bunching_analysis.md`. Full tables: `02_analysis_bunching/bunching.md`. Figures: `02_analysis_bunching/figures/bunching_*_d04_gap10_w15.png`. Robustness to the quitting cutoff and window width: `02_analysis_bunching/bunching_results.md`.*

**Sample.** Every rated Lichess game from 1–4 August 2026, in every time control. A session is dropped if its last game is a tournament, arena or swiss game, involves a bot, is correspondence, has no rating change, or ends within 10 minutes of the end of the data. That leaves 7.04 million sessions. The outcome is the post-game rating in the session's last game, in that game's own rating pool.

**Method.**
- Each rating is assigned to its nearest multiple of 100, R, and measured as its distance d from R (−50 to +49).
- The 19 round numbers from 600 to 2500 are used. 1500 is left out because new accounts start there.
- The windows are stacked into one histogram with 1-point bins.
- A cubic polynomial is fit to it, leaving out the bins of interest **R to R+14**. The polynomial is the counterfactual: the distribution without round-number effects.
- b = the extra sessions in the bins of interest as a share of the counterfactual.
- Standard errors come from a bootstrap that resamples players.

No controls yet.

**Results.**

| Rating distribution | b (SE) |
|---|---|
| **Rating after a session's last game** (6.32M sessions) | **0.047 (0.002)** |
| Rating after every game (placebo, 18.9M games) | 0.002 (0.001) |
| Rating after games that don't end a session (12.6M games) | −0.021 (0.002) |

- **About 4.7% more sessions end just above a round number than a smooth distribution predicts.** That's about 44,600 extra sessions over 4 days.
- Ratings after every game show no bunching. So the pattern comes from when players stop, not from how ratings move.
- Games that *don't* end a session show the mirror image: fewer players keep playing from just above R.
- The bins just below R are also low in the main histogram, which fits players continuing until they cross R.
- b is positive with a 95% CI excluding 0 at every round number from 800 to 2500. It grows with rating: about 2–3% from 800 to 1400, about 10% at 2000–2200 and 17–28% at 2300–2500. 2000 stands out from its neighbours.
- Every rating pool bunches: bullet 7.1%, blitz 4.1%, rapid 3.2%, classical 5.1%.
- The estimate moves from 4.4% to 5.5% across polynomial degrees 1 to 5.
- **Robustness** (`02_analysis_bunching/bunching_results.md`):
  - With a 30 or 60 minute quitting cutoff, b is 0.049 and 0.050.
  - With R to R+9 as the bins of interest, b is 0.056, 0.058 and 0.060 for 10, 30 and 60 minutes. It's higher because the excess is concentrated just above R.
  - The placebo stays at 0.001–0.003 in every version, and the pattern by round number is the same.
- **Excluding the dip below R** (`--below 15`: the bins R−15 … R−1 also get their own dummies, so the counterfactual is fitted on the other 70 bins; figures in `02_analysis_bunching/figures/below15/`):
  - b falls to **0.032 (0.002)**, about 31,000 extra sessions. About a third of the main estimate came from the dip pulling the counterfactual down.
  - 3.4% fewer sessions end just below R than predicted (m = −0.034, SE 0.002), about 32,300 sessions. The net, −1,366 (SE 3,396), is not distinguishable from 0. So reaching R mostly moves where sessions end: players near R play on until they cross it.
  - The estimate varies less with the polynomial degree (0.031–0.037). The placebo stays at 0, and b still rises with rating.

## Stop-hazard estimate

*Script: `03_analysis_stop/stop_hazard.py`. Method: `03_analysis_stop/stop_hazard_analysis.md`. Results: `03_analysis_stop/stop_hazard_results.md`. Figure: `03_analysis_stop/figures/stop_hazard/stop_hazard_by_d_d04_gap10_bw15.png`. Checks not done yet: `03_analysis_stop/future_checks.md`.*

The bunching estimate counts how many sessions end at each rating. The hazard model instead asks, **after every game**, how likely the player is to stop, and whether that probability jumps when the game has just put their rating at or above a round number.

**Sample.** Every rated game from 1–4 August 2026, in every time control. Dropped:
- tournament, bot and correspondence games;
- games with no rating change;
- sessions that start in the first 10 minutes of the data (earlier games may be missing);
- session-ending games in the last 10 minutes (we can't see whether the player came back).

Games are kept if their post-game rating is within 15 points of a round number R from 600 to 2500 (d = −15 … 14), with 1500 left out. That's 5.55 million games from 424,000 players.

**Method.** A discrete-time survival model, estimated as a linear probability model:
- **Outcome:** whether the game is the last of its session.
- **Running variable:** the post-game rating relative to R, with a regression discontinuity at R.
- **Controls:**
  - dummies for the game's number in the session (the baseline hazard);
  - the game's result;
  - rating pool and round-number dummies;
  - **player fixed effects**, so each player is compared with themselves.
- **Standard errors** clustered by player.

**Results.**
- **Landing at or just above a round number raises the probability of stopping by 4.5 percentage points** (SE 0.08 pp). That's 14% of the stop rate just below R (31.2%).
- The estimate is 4.3 pp with no controls but game number, and 4.5 pp with player fixed effects. Controls hardly move it, as expected if which side of R a game lands on is close to random.
- The stop rate also **dips** in the 8 points just below R: players one win short of R keep playing. The 4.5 pp jump combines both effects.
- The extra stopping above R fades out by about R+13, the same place the bunching excess fades.
- A loss raises the probability of stopping by 5.2 pp compared with a win.

**Splitting the jump.** *Script: `03_analysis_stop/stop_hazard_split.py`. Doc and results: `03_analysis_stop/stop_hazard_split.md`.* The 4.5 pp jump compares just above R with just below it, and both sides move. To separate them, the model uses every game within 50 points of R (18.75M games, 783,000 players), gives each d near R its own dummy, and fits a cubic in d to the games further away as the counterfactual (the bunching method applied to the stop rate). Same controls and player fixed effects.
- Right below R players are about **2 pp less likely to stop** than the counterfactual (−0.021 at d = −3), and right at R about **2 pp more likely** (+0.021 at d = +1), each about 6% of the counterfactual stop rate (0.33). So the jump splits roughly evenly between a pull toward R and stopping once there.
- The extra stopping fades by about R+17. The dip below R is wider: it starts about 23 points below R, roughly two wins away.
- The effect at each d barely changes with the width of the excluded region (±10 to ±25) or the polynomial degree. The averages δ and τ do shrink as the region widens, because more near-zero bins are averaged in. The gap at the cutoff (d = 0 vs d = −1) is 3.9 pp (SE 0.14 pp) in every version.
- Because the dip reaches beyond 15 points, the far region should start at ±25, not ±15.

## Return-hazard estimate: how long players stay away

*Scripts: `04_analysis_return_hazard/return_horizon.py`, `return_hazard_by_bin.py`, `return_unconditional.py` (one per model). Shared method: `04_analysis_return_hazard/return_hazard_analysis.md`. Each model's method and results: `return_horizon.md`, `return_hazard_by_bin.md`, `return_unconditional.md`; overview `return_hazard.md`. Figures: one folder per model in `04_analysis_return_hazard/figures/` (`return_horizon/`, `return_hazard_by_bin/`, `return_unconditional/`).*

The stop hazard shows that more players stop after landing at a round number. But a "stop" is any break longer than 10 minutes, so it could be a short pause. This analysis follows players **after** they stop and measures, in minutes, how long until they start another game. Same sample, same RD at R in the rating after the session's last game, player fixed effects, SEs clustered by player.

**Results.**
- **The extra stops at R are real stops.** Using every game near R (so not only those who stopped), the 4.5 pp extra players who stop at R are mostly still away later: 3.4 pp after an hour, 1.9 pp after 6 hours, 0.5 pp after 24 hours. That's 76%, 43% and 11% of the extra stoppers, against 69%, 34% and 8% for ordinary stoppers just below R. So stopping at a round number tends to end play for the day, rather than start a short break.
- **Among players who stopped, those who stopped just above R come back slightly later:** 1.1 pp less likely to be back within an hour (base 32%) and 12.5 minutes longer away on average in the first 24 hours. The hazard of coming back is 4–5% lower in each bin of the first hour. This comparison conditions on stopping, so it describes the stoppers rather than measures a causal effect.
- **Bandwidth check (d = −25 … 24).** Every jump is somewhat smaller (e.g. the extra stopping at R is 4.0 pp instead of 4.5 pp), because straight lines over a wider window can't follow the sharp changes right at R. The shares still away are unchanged: 75%, 42% and 11% after 1 h, 6 h and 24 h.

## Pushing toward a round number

*Scripts: `05_analysis_pushing/pushing_depth.py` and `pushing_persistence.py`. Method and results: `05_analysis_pushing/pushing.md`. Figures: `05_analysis_pushing/figures/pushing_depth/` and `figures/pushing_persistence/`.*

Two measures of how hard players push toward a round number when it's close below them. Same sample, player fixed effects, SEs clustered by player.

**Measure 1: does the pull of R depend on the last game?** The split model above, with separate effects after a win from below R (a successful push) and after a loss from below R (a failed push), each against its own counterfactual fitted 26–50 points from R.
- From 7 to 25 points below R, a win lowers the probability of stopping by 0.88 pp per rating point relative to its counterfactual, and a loss by 0.33 pp. The difference, 0.55 pp (SE 0.10), means **players push harder after a successful step**. A failed push still leaves a weaker pull toward R.
- The two can't be compared within 6 points of R: a loss costs at least about 4 points, so a failed push can't land there. After a win, the pull there is strongest, 2.3–2.8 pp.
- The extra stopping above R comes almost entirely from wins: up to 3.8 pp after a win that lands at or above R, against under 1 pp after a loss that leaves the player just above R.

**Measure 3: persistence.** Among players who get within 25 points below a threshold during a session, the share who reach it before the session ends, for real round numbers vs placebo thresholds 50 points away (1550, 1650, …).
- **About 1.1 pp more players reach a round number than a placebo** from the same distance (SE 0.06 pp), on a placebo share of 15.2%: 7% more. They play about 0.12 more games after getting close (7% more).
- The effect is similar at every starting distance up to 25 points, and smaller after falling below the threshold with a loss (0.7 pp) than after approaching it with a win (1.2 pp).
- Within 15 and 10 points: 1.45 pp and 1.73 pp, 6–7% of the placebo share.
- **A correction.** The first version controlled for rating level with 100-point band dummies, which with player fixed effects compared each round number only with the placebo 50 points above it, and gave 4.5 pp. A smooth control for rating level that compares with placebos on both sides gives 1.1 pp. Without player fixed effects it's 0.7 pp, so read the effect as about 0.7–1.2 pp.

## The time price of pushing

*Scripts: `06_analysis_elasticity/elasticity_time_depth.py` and `elasticity_time_persistence.py`. Method and results: `06_analysis_elasticity/elasticity.md`.*

If round numbers are goals players trade off against other things, they should push less when reaching R costs more. The price here is the time one more game takes: the nominal maximum game length, 2 × (base + 40 × increment) minutes (2 min for 1+0, 6 for 3+0, 10 for 5+0, 20 for 10+0). Call that m. Both pushing measures are interacted with m̃ = ln m − m̄, where m̄ is the mean of ln m (overall, or within the pool), so m̃ = 0 is the geometric-mean max length, and the elasticity is the percent change in pushing for a 1% longer game. The cleaner version uses only variation within a rating pool (e.g. 3+0 vs 5+0 blitz), since bullet and rapid players differ in other ways.

| | Elasticity, all variation | Elasticity, within pool, one slope | **Within pool, a slope per pool (main), averaged** | Bullet | Blitz | Rapid |
|---|---|---|---|---|---|---|
| Depth of the dip below R (the `stop_hazard_split.py` dip, all results) | −0.14 (SE 0.06) | −0.55 (0.16) | **−0.41** (0.18) | −0.52 (0.19) | −0.80 (0.26) | +1.15 (0.82) |
| Extra share reaching R vs a placebo (measure 3) | −0.35 (SE 0.07) | −0.83 (0.18) | **−0.87** (0.21) | −0.55 (0.18) | −0.98 (0.35) | −1.25 (0.78) |

The main specification (since 2 Dec 2026) gives each pool its own dip (or premium) and its own straight line in m̃, and averages the pools: the elasticity of the game-weighted average dip (or premium), with the game-weighted slope. Equal slopes across bullet, blitz and rapid: dip p = 0.047, persistence p = 0.92.

- **Players push less when a game takes longer, in bullet and blitz.** On blitz's own line, going from 3+0 to 5+0 makes the dip below R about 41% shallower and the extra share who reach R about 50% smaller.
- **Rapid's dip doesn't respond**: it deepens with game length (+1.15, not significant), and its arcs agree. With one slope for all pools it would show −0.66, borrowed from bullet and blitz; that's why the averaged dip elasticity is −0.41 rather than one slope's −0.55. For persistence the slopes are equal, so one slope is harmless (−0.83 vs −0.87).
- The within-pool elasticities are larger and noisier, since m̃ varies less within pool (SD 0.33 vs 0.88). The slope compares the same player across time controls (about 10% of player-pool pairs switch) and also different players at different time controls of the same pool: player FE absorbs each player's stop rate, not their dip. A switcher-only version hasn't been run. Giving each pool its own dip but one slope leaves the one-slope dip elasticity unchanged (−0.545), so centring the price within pool already kept differences in the dip's level out of the slope.
- **Without the straight line in m̃** (`elasticity_arc.py`: each time control its own dip / premium, midpoint arc elasticities between real time controls): bullet 1+0 → 2+1 −0.67 (SE 0.31) for the dip and −0.68 (0.26) for persistence; blitz 3+0 → 5+0 −0.92 (0.38) and −1.31 (0.55). These agree with each pool's own point elasticity, including rapid's positive dip arcs (very imprecise). The straight line isn't rejected in any pool (p ≥ 0.28).
- **Is the persistence fall more than "fewer games"?** Longer games leave fewer games per session, so players reach any threshold less often: the placebo reach rate (15%) has an elasticity of −0.26 (within pool), and the not-reach rate (85%) +0.05. The premium can be read as a share of either base, and the two give different numbers because the bases differ. Within pool, R's effect shrinks on both: −0.57 (SE 0.18) as a share of reaching, −0.87 (0.18) as a share of not reaching (one slope; the slopes are equal across pools). With all variation, it doesn't change as a share of reaching (−0.08, SE 0.07) but falls as a share of not reaching (−0.40, SE 0.07).
- **The same check for the dip.** Longer games raise the stop rate itself (from 0.33, κ ≈ +0.075), so a dip that is a fixed proportion of it would move by itself: +0.24 if proportional to the stop rate, −0.12 if proportional to the continue rate (slope per pool). Net of these, the dip still shrinks as a share of stopping (−0.66, SE 0.18) but not clearly as a share of continuing (−0.29, SE 0.18). With one slope both were clearly negative (−0.77, −0.43). With all variation, −0.14 is close to the continue-scale benchmark (difference −0.03, SE 0.06), the same pattern as persistence.
- Caveats: the price is nominal, the next game's time control is proxied by the current one's, and choosing a time control is itself a choice.

## Known issues

1. **The 1500 hole.** New Lichess accounts start at 1500, and their ratings are unreliable at first. So the thesis panel removes every game where either player was rated exactly 1500. That leaves an artificial gap at 1500, which is one of the most interesting round numbers here. The bunching estimate is built from the raw games and leaves out the whole 1450–1549 window. Bringing 1500 back in needs a new-account rule, for example based on the number of games played.
2. **Only 4 days of data.** A session's start or end may be cut off at the edges of the data, and the four days include a weekend. More days are easy to download.
3. **Pooling rating pools.** The exploratory figures use only sessions ending on a 10+0 game. The bunching estimate uses every pool and stacks them. A per-pool table is reported, but the pools aren't yet analysed separately in full.
4. **What counts as quitting.** The 10-minute break rule is a choice. Results should be checked with longer cutoffs (e.g. 30 or 60 minutes), and with "last game of the day" (`02_analysis_bunching/future_ideas.md`).
5. **Missing mass below R.** The main counterfactual is fit with the bins just below R included, even though they are visibly low. `--below 15` excludes them and measures the missing mass (above). The integration constraint (excess above = missing mass below) is not imposed yet.

## Planned next steps

1. **Bunching estimation (first version and the below-R window done, above).** Next: impose the integration constraint (Kleven, 2016), and run the below-R version for the other cutoffs and widths.
2. **Hazard of stopping (first version done, above).** Next: placebo cutoffs and pre-game ratings, other bandwidths and quitting cutoffs, separating upward crossings from staying above R, and the effect at each round number (`03_analysis_stop/future_checks.md`).
3. **Time away after stopping (first version done, above).** Next: 30- and 60-minute cutoffs, coming back to the same pool, a Cox check, and whether players who stopped one win short of R come back sooner (`04_analysis_return_hazard/return_hazard_plan.md`).
4. **Heterogeneity:**
   - Is the effect larger at "rounder" numbers (1000s vs 100s)?
   - Is it larger when the player has just reached a new personal best?
   - Is it larger at ratings the player hasn't reached before?
   - Does it differ for winning versus losing streaks?
5. **Robustness:** use more days of data, other session cutoffs, each pool separately, and other bin and window widths (list in `02_analysis_bunching/future_ideas.md`).

## Files

| File | What it is |
|---|---|
| `01_eda/rating_plots.py` | Builds the samples above and draws every rating histogram |
| `01_eda/eda.md` | Technical notes on the EDA scripts: inputs, sample, results |
| `02_analysis_bunching/bunching.py` | The bunching estimate (pooled, by round number, by pool, placebos) |
| `02_analysis_bunching/bunching.md` | Technical notes on the bunching script: inputs, sample, full results |
| `02_analysis_bunching/bunching_analysis.md` | How the bunching estimate works and why each parameter was chosen |
| `02_analysis_bunching/bunching_results.md` | Bunching results for 10/30/60-minute quitting cutoffs and R+14/R+9 windows |
| `02_analysis_bunching/future_ideas.md` | Bunching robustness checks and extensions not done yet |
| `03_analysis_stop/stop_hazard.py` | The stop-hazard model (RD at round numbers, player fixed effects) |
| `03_analysis_stop/stop_hazard.md` | Technical notes on the stop-hazard script: inputs, sample, full results |
| `03_analysis_stop/stop_hazard_analysis.md` | How the hazard model works and why each parameter was chosen |
| `03_analysis_stop/stop_hazard_results.md` | Hazard model results |
| `03_analysis_stop/future_checks.md` | Checks and extensions for the hazard model not done yet |
| `03_analysis_stop/rd_diagram.py` | Diagram of what the RD coefficients (τ, β₁, β₂) mean |
| `03_analysis_stop/stop_hazard_split.py` | Splits the stop-hazard jump into extra continuing below R and extra stopping above it |
| `03_analysis_stop/stop_hazard_split.md` | Method, sample and results of the split |
| `04_analysis_return_hazard/return_horizon.py` | Return horizon model: back within 1 / 6 / 24 h after a session, by where it ended relative to R |
| `04_analysis_return_hazard/return_hazard_by_bin.py` | Return hazard model: hazard of coming back, by bin of time away |
| `04_analysis_return_hazard/return_unconditional.py` | Return unconditional model: time to the next game after every game near R (no conditioning on stopping) |
| `04_analysis_return_hazard/return_common.py` | Shared code for the three return models |
| `04_analysis_return_hazard/return_hazard.md` | Folder doc for the return models: scripts, sample, main finding |
| `04_analysis_return_hazard/return_horizon.md`, `return_hazard_by_bin.md`, `return_unconditional.md` | One doc per return model: method and results at bandwidths 15 and 25 |
| `04_analysis_return_hazard/return_hazard_analysis.md` | The method the three return models share, and why each choice was made |
| `04_analysis_return_hazard/return_hazard_plan.md` | The original plan, with the parts not done yet |
| `05_analysis_pushing/pushing_depth.py` | Measure 1: the dip in stopping below R after a successful vs a failed push |
| `05_analysis_pushing/pushing_persistence.py` | Measure 3: share of players near a threshold who reach it, real round numbers vs placebos |
| `05_analysis_pushing/pushing_common.py` | Shared sample and chunked fixed-effects regression for the two measures |
| `05_analysis_pushing/pushing.md` | Method, sample and results of both measures |
| `06_analysis_elasticity/elasticity_time_depth.py` | Elasticity of the dip below R with respect to max time per game |
| `06_analysis_elasticity/elasticity_time_persistence.py` | Elasticity of the extra share reaching R with respect to max time per game |
| `06_analysis_elasticity/elasticity.md` | Method, sample and results of the time-price elasticities |
| `looking_at_utility_ideas.md` | Plan: a dynamic stopping model with round-number utility, and price elasticities of pushing past R |
| `CLAUDE.md` | Working rules for the project |
