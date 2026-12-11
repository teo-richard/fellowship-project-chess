# Fellowship project: exploratory plots

Separate from the thesis. The question is whether players end sessions at round ratings (1500, 1600, ...). It uses the thesis's 10+0 panel and game files, and reads `DAYS` and paths from `01_download_and_build/02_build_panel.py`.

## `rating_plots.py`

Every rating plot lives in this script (it replaces `final_game_rating.py`). It draws two groups of figures.

### 1. Rating in the last game of a session

**What it does.** Plots the distribution of a player's rating in the last game of each session, with 1-point bins and dotted lines at every multiple of 100.

**Input.** `data/panel_10_0_aug2026_d04.parquet` and `games/all_games_aug2026_d04.parquet` (for each game's rating change).

**Output** (in `figures/`):
- `final_game_rating_post_d04.png`: post-game rating, i.e. the rating the player stops on (`own_elo` + that game's `white_rating_diff` / `black_rating_diff`).
- `final_game_rating_pre_d04.png`: pre-game rating (`own_elo`).
- `final_game_rating_post_bin10_d04.png`, `final_game_rating_pre_bin10_d04.png`: the same with 10-point bins. The bins start at multiples of 10 (1500–1509, 1510–1519, ...), and the bin starting at each multiple of 100 is orange. Using 10-point bins smooths out the 1-point noise, so the step at each round number is easier to see.

**Sample.** Sessions whose last game, counting every time control, is a 10+0 game that is also a panel row (`game_in_session == session_n_games`). That is 1,065,873 of the 1,132,582 sessions that have a 10+0 panel game. The other sessions end in another time control (or on a removed row). Their last rating belongs to a different Lichess pool (blitz, bullet, ...), so they are left out. 7,158 of the kept sessions have no recorded rating change and are missing from the post-game plot.

**Why post-game.** If players stop once they reach a round number, the bunching shows up in the rating they end on, which is the post-game rating. The pre-game plot is a comparison: it shouldn't bunch much.

**Caveat.** The panel drops every game where either player was rated exactly 1500, so the pre-game plot has a hole at 1500, and the post-game plot has fewer sessions near 1500.

**Results (d04, 1–4 Aug 2026).**
- Post-game: the histogram steps up just to the right of several multiples of 100 (most clearly at 900, 1000, 1200, 1500, 1900 and 2000). Across all hundreds, 109,521 sessions end with a rating from x00 to x09, against 101,568 from x90 to x99. That's a ratio of 1.078.
- 10-point bins, post-game: the orange x00–x09 bin is taller than the bin just to its left at nearly every hundred from 900 to 2000. The jump is clearest at 1200, 1500, 1600, 1700 and 2000.
- Pre-game: the same ratio is 0.992, so there's no step. With 10-point bins, the orange bins look like their neighbours, except 1500–1509, which is low because of the 1500 removal.
- Mean rating change in the last game is −0.68 (median −1).
- This is only a rough check. A proper bunching estimate would fit a smooth counterfactual and leave out the 1500 region.

### 2. Last two digits of the post-game rating, pooled across centuries

**What it does.** Plots a histogram of `post_elo mod 100` (1234 and 1834 both count as 34), with 00–09 in orange and a dashed line at the uniform count. The y-axis is zoomed and doesn't start at zero.

**Output** (in `figures/`):
- `last_two_digits_all_games_d04.png`: one value per 10+0 panel row (player-game), i.e. the rating after every game.
- `last_two_digits_snapshot_d04.png`: one value per player, i.e. the rating after their most recent 10+0 panel game (latest `start_utc`). This is the most recent rating we observe for each player.

**Sample.** All 2,451,082 panel rows. 15,671 have no recorded rating change and are dropped (for the snapshot, the latest game *with* a rating change is used, which gives 225,320 players). Two rating ranges are left out:
- below 500 (2,279 games, 551 players): Lichess's floor of 400 piles players up on exactly 400, so it would inflate digit 00;
- from 1450 to 1549 (242,158 games, 21,770 players): the 1500 hole. The panel drops games with a player rated exactly 1500, which thins post-game ratings near 1500. Dropping a window 100 points wide keeps every last-two-digit value equally exposed.

**Why.** Pooling across centuries gives a single test for round-number bunching. The all-games plot is the comparison: if rating changes alone made ratings pile up on 00–09, it would show up there too. The snapshot is closest to "the rating a player leaves on".

**Results (d04, 1–4 Aug 2026).**

| Post-game ratings | n | x00–x09 | x90–x99 | Ratio | Digit 00 / mean digit |
|---|---|---|---|---|---|
| Every game | 2,190,974 | 220,408 | 219,442 | 1.004 | 1.012 |
| Latest per player | 202,999 | 21,453 | 19,370 | 1.108 | 1.112 |

- Every game: the digits are close to uniform, with no visible step at 00. Bars wobble by about ±2% (e.g. a dip around 43–49).
- Latest per player: 00 is the tallest bar, all of 00–09 sit above the uniform line, and 90–99 sit below it. The ratio (1.108) is a bit larger than the session-end ratio in part 1 (1.078, which includes the 1500 region). The digits also slope gently downward from 00 to 99. Some of that could come from the overall rating distribution, which isn't flat within each century.

## `rating_plots_all_pools.py`

**What it does.** The session-ending rating plots of `rating_plots.py`, but over **every rated time control** instead of only sessions ending on a 10+0 panel game. No regression. Each session contributes the post-game rating of its last game, in that game's own pool, so the pools are stacked as in the bunching estimate.

**Input.** `games/all_games_aug2026_d04.parquet`. The sample code (sessions, pool, post-game rating, drops) is loaded from `../02_analysis_bunching/bunching.py`, so the sample is exactly the bunching sample. Paths and `DAYS` come from `02_build_panel.py`.

**Output** (`figures/`): `final_game_rating_post_bin10_all_pools_d04.png` (10-point bins, the 1450–1549 window shaded) and `last_two_digits_final_all_pools_d04.png` (rating mod 100, without ratings below 500 and 1450–1549).

**Sample (d04, 10-minute break).** 7,494,285 sessions; dropped if the last game is a tournament / arena / swiss game (357,620), involves a bot (29,309), is correspondence (15,207), has no rating change (28,607), or ends within 10 minutes of the end of the data (20,883). That leaves **7,042,659 sessions**: blitz 49%, bullet 27%, rapid 23%, classical 1%, ultrabullet 0.1%. Unlike the 10+0 panel, the raw games keep players rated exactly 1500, so the 1450–1549 window is shaded in the histogram and left out of the digit plot.

**Why.** The deck's data slide showed the 10+0-only figure while every analysis uses all pools. This is the same picture on the sample the analyses use.

**Results.** 6,362,156 sessions in the digit plot. 667,146 end on x00–x09 against 604,974 on x90–x99 (ratio **1.103**, against 1.078 for 10+0 sessions in `rating_plots.py`); 00 is 1.069 × the mean digit. The excess fades over x00–x05, and the digits drift down from 00 to 99 (the rating distribution's slope within each century, which the bunching estimate's polynomial absorbs). There is also a small bump at x50–x55. In the histogram the orange bin (R … R+9) sits above its neighbours at most R from 800 up.

## `time_control_mixing.py`

**What it does.** Prints how often players mix time controls within a session. It reports (1) the share of sessions that include more than one time control, and more than one rating pool, and (2) for 10+0 games that aren't the last game of their session, how often the next game is in a different time control or rating pool, and which ones.

**Input.** `games/all_games_aug2026_d04.parquet`. Output: printed tables only.

**Sample.** All player-games in every time control, before any of the panel's removals. Sessions are built with the thesis code (`player_games` + `add_sessions`, 10-minute break). Rating pools follow Lichess's rule: estimated duration = base + 40 × increment, with cutoffs at 30 / 180 / 480 / 1500 seconds for ultrabullet / bullet / blitz / rapid / classical. Every figure is printed twice: for all sessions, and without sessions in which a bot account played.

**Why.** Lichess keeps a separate rating for each pool. If players often switched pools during a session, the rating they quit on would often be in another pool, and keeping only sessions that end on a 10+0 game would select an unusual sample.

**Results (d04, 1–4 Aug 2026, non-bot sessions; including bots barely changes anything).**

| Sessions | n | More than one time control | More than one rating pool |
|---|---|---|---|
| All | 7,469,446 | 3.6% | 2.4% |
| With 2+ games | 3,973,742 | 6.8% | 4.6% |
| With a 10+0 game | 1,241,857 | 5.4% | 4.6% |
| With a 10+0 game and 2+ games | 638,657 | 10.6% | 9.0% |

- Of the sessions with a 10+0 game, 97.1% end on a 10+0 game. In `rating_plots.py` it was 94%, because some sessions end on a game that the panel removes.
- Of the 2,938,156 10+0 player-games, 41.0% are the last game of their session.
- Of the 1,732,718 10+0 games followed by another game, the next game is in a different time control 2.4% of the time and in a different rating pool 2.0% of the time.
- The most common switches are to 1+0 bullet (0.5%), 5+0 blitz (0.5%), 3+0 blitz (0.4%), 10+5 rapid (0.2%) and 3+2 blitz (0.2%).
- So 10+0 players almost always stay in 10+0. Leaving out sessions that end in another time control drops only about 3% of sessions.
