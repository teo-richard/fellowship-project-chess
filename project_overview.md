# Do chess players quit at round ratings?

*Project overview: Teo Richard. Status: early exploratory stage (October 2026).*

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
- **Games:** I use 10-minute games with no increment (10+0, part of Lichess's "rapid" rating pool). For each game, the data has both players' ratings before the game and the rating change from the game. Sessions are built from a player's games in all time controls.
- **Sessions:** a session is a run of games by one player with no break longer than 10 minutes between one game's end and the next game's start. The rating a player "quits on" is their rating after the last game of the session.
- **Removals:** the panel removes these games:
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

## Known issues

1. **The 1500 hole.** New Lichess accounts start at 1500, and their ratings are unreliable at first. So the thesis panel removes every game where either player was rated exactly 1500. That leaves an artificial gap at 1500, which is one of the most interesting round numbers here. Before formal estimation, I need to either leave out a window around 1500 or rebuild the sample from the raw games with a different rule for new accounts (for example, using the number of games played).
2. **Only 4 days of data.** A session's start or end may be cut off at the edges of the data, and the four days include a weekend. More days are easy to download.
3. **Sessions ending in other time controls are excluded.** The thesis panel only has rows for 10+0 games. Using all rapid games, or analysing each rating pool separately, would give a larger and more complete sample.
4. **What counts as quitting.** The 10-minute break rule is a choice. Results should be checked with longer cutoffs (e.g. 30 or 60 minutes), and with "last game of the day".

## Planned next steps

1. **Bunching estimation.** Fit a smooth polynomial to the ending-rating distribution, leaving out a window around each multiple of 100. Then measure the excess mass above and the missing mass below each round number, with bootstrap standard errors (Chetty et al., 2011; Kleven, 2016).
2. **Hazard of stopping.** Use each game in the session (not just the last one) and estimate the probability that a player stops after a game, as a function of whether that game took them across a multiple of 100. Use player fixed effects and standard errors clustered by player. This compares the same player when they do and don't cross a round number.
3. **Heterogeneity:**
   - Is the effect larger at "rounder" numbers (1000s vs 100s)?
   - Is it larger when the player has just reached a new personal best?
   - Is it larger at ratings the player hasn't reached before?
   - Does it differ for winning versus losing streaks?
4. **Robustness:** use more days of data, other session cutoffs, other time controls, and pre-game rating as a placebo.

## Files

| File | What it is |
|---|---|
| `02_eda/rating_plots.py` | Builds the samples above and draws every rating histogram |
| `02_eda/eda.md` | Technical notes on the script: inputs, sample, results |
| `CLAUDE.md` | Working rules for the project |
