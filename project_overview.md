# Do chess players quit at round ratings?

*Project overview: Teo Richard. Status: first bunching and stop-hazard estimates (November 2026).*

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

*Figures: `02_eda/figures/final_game_rating_{post,pre}_d04.png` (1-point bins) and `final_game_rating_{post,pre}_bin10_d04.png` (10-point bins).*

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

**Last two digits, pooled across centuries.** *Figures: `02_eda/figures/last_two_digits_{all_games,snapshot}_d04.png`.* These histograms count the last two digits of the post-game rating (1234 and 1834 both count as 34). Ratings below 500 (the rating floor at 400) and from 1450 to 1549 (the 1500 hole, below) are left out.

| Post-game ratings | n | x00–x09 | x90–x99 | Ratio |
|---|---|---|---|---|
| After every 10+0 game | 2,190,974 | 220,408 | 219,442 | 1.004 |
| Each player's most recent rating | 202,999 | 21,453 | 19,370 | **1.108** |

Across all games, the last two digits are almost uniform. So ratings don't naturally pile up just above round numbers as games are played. Each player's latest rating (after their last 10+0 game in the four days) does bunch on 00–09. The 00 digit alone is 11% above the uniform level. So the bunching comes from when players stop, not from how ratings move.

These are descriptive results only. The ratio doesn't account for the downward slope of the distribution at high ratings or the upward slope at low ratings, and it includes the 1500 region, which is affected by the data issue below.

## Bunching estimate

*Script: `02_analysis/bunching.py`. Method and parameter choices: `02_analysis/bunching_analysis.md`. Full tables: `02_analysis/analysis.md`. Figures: `02_analysis/bunching_figures/bunching_*_d04_gap10_w15.png`. Robustness to the quitting cutoff and window width: `02_analysis/bunching_results.md`.*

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
- **Robustness** (`02_analysis/bunching_results.md`):
  - With a 30 or 60 minute quitting cutoff, b is 0.049 and 0.050.
  - With R to R+9 as the bins of interest, b is 0.056, 0.058 and 0.060 for 10, 30 and 60 minutes. It's higher because the excess is concentrated just above R.
  - The placebo stays at 0.001–0.003 in every version, and the pattern by round number is the same.
- **Excluding the dip below R** (`--below 15`: the bins R−15 … R−1 also get their own dummies, so the counterfactual is fitted on the other 70 bins; figures in `02_analysis/bunching_figures/below15/`):
  - b falls to **0.032 (0.002)**, about 31,000 extra sessions. About a third of the main estimate came from the dip pulling the counterfactual down.
  - 3.4% fewer sessions end just below R than predicted (m = −0.034, SE 0.002), about 32,300 sessions. The net, −1,366 (SE 3,396), is not distinguishable from 0. So reaching R mostly moves where sessions end: players near R play on until they cross it.
  - The estimate varies less with the polynomial degree (0.031–0.037). The placebo stays at 0, and b still rises with rating.

## Stop-hazard estimate

*Script: `02_analysis/stop_hazard.py`. Method: `02_analysis/stop_hazard_analysis.md`. Results: `02_analysis/stop_hazard_results.md`. Figure: `02_analysis/hazard_figures/stop_hazard_by_d_d04_gap10_bw15.png`. Checks not done yet: `future_checks.md`.*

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

## Known issues

1. **The 1500 hole.** New Lichess accounts start at 1500, and their ratings are unreliable at first. So the thesis panel removes every game where either player was rated exactly 1500. That leaves an artificial gap at 1500, which is one of the most interesting round numbers here. The bunching estimate is built from the raw games and leaves out the whole 1450–1549 window. Bringing 1500 back in needs a new-account rule, for example based on the number of games played.
2. **Only 4 days of data.** A session's start or end may be cut off at the edges of the data, and the four days include a weekend. More days are easy to download.
3. **Pooling rating pools.** The exploratory figures use only sessions ending on a 10+0 game. The bunching estimate uses every pool and stacks them. A per-pool table is reported, but the pools aren't yet analysed separately in full.
4. **What counts as quitting.** The 10-minute break rule is a choice. Results should be checked with longer cutoffs (e.g. 30 or 60 minutes), and with "last game of the day" (`future_ideas.md`).
5. **Missing mass below R.** The main counterfactual is fit with the bins just below R included, even though they are visibly low. `--below 15` excludes them and measures the missing mass (above). The integration constraint (excess above = missing mass below) is not imposed yet.

## Planned next steps

1. **Bunching estimation (first version and the below-R window done, above).** Next: impose the integration constraint (Kleven, 2016), and run the below-R version for the other cutoffs and widths.
2. **Hazard of stopping (first version done, above).** Next: placebo cutoffs and pre-game ratings, other bandwidths and quitting cutoffs, separating upward crossings from staying above R, and the effect at each round number (`future_checks.md`).
3. **Heterogeneity:**
   - Is the effect larger at "rounder" numbers (1000s vs 100s)?
   - Is it larger when the player has just reached a new personal best?
   - Is it larger at ratings the player hasn't reached before?
   - Does it differ for winning versus losing streaks?
4. **Robustness:** use more days of data, other session cutoffs, each pool separately, and other bin and window widths (list in `future_ideas.md`).

## Files

| File | What it is |
|---|---|
| `02_eda/rating_plots.py` | Builds the samples above and draws every rating histogram |
| `02_eda/eda.md` | Technical notes on the EDA scripts: inputs, sample, results |
| `02_analysis/bunching.py` | The bunching estimate (pooled, by round number, by pool, placebos) |
| `02_analysis/bunching_results.md` | Bunching results for 10/30/60-minute quitting cutoffs and R+14/R+9 windows |
| `02_analysis/bunching_analysis.md` | How the bunching estimate works and why each parameter was chosen |
| `02_analysis/stop_hazard.py` | The stop-hazard model (RD at round numbers, player fixed effects) |
| `02_analysis/stop_hazard_analysis.md` | How the hazard model works and why each parameter was chosen |
| `02_analysis/stop_hazard_results.md` | Hazard model results |
| `02_analysis/analysis.md` | Technical notes on the analysis scripts: inputs, sample, full results |
| `future_ideas.md` | Robustness checks and extensions not done yet |
| `future_checks.md` | Checks and extensions for the hazard model not done yet |
| `CLAUDE.md` | Working rules for the project |
