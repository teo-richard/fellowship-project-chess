# How the bunching analysis works

This note explains the method in `bunching.py`: what it estimates, how, and why each parameter has the value it does. Results for the main version are in `analysis.md`. Results across quitting cutoffs and window widths, and for the version that also excludes the bins just below R (`--below 15`), are in `bunching_results.md`.

## The idea

If a round rating (1600, 2000, ...) works as a goal, some players who reach it stop playing for the day. More sessions then end with a rating just above a round number than would without that goal. A bunching estimate measures that extra mass. It works in three steps:

1. **Draw the histogram.** Count sessions by the rating they end on.
2. **Build a counterfactual.** Fit a smooth curve to the histogram, leaving out the bins where we expect the effect (the "bins of interest"). That curve is our guess of how many sessions would end at each rating if round numbers didn't matter.
3. **Measure the excess.** Compare the actual count in the bins of interest with the curve.

The main references are Saez (2010), Chetty, Friedman, Olsen & Pistaferri (2011) and Kleven (2016). The closest applications are marathon times (Allen, Dechow, Pope & Wu, 2017) and batting averages (Pope & Simonsohn, 2011).

## Unit of observation and the rating used

- **Session.** A run of one player's games, in any time control, with no break longer than `QUIT_GAP_MIN` = 10 minutes between one game's end and the next game's start. Sessions come from the thesis code (`02_build_panel.py`: `player_games` and `add_sessions`). The game's end time is its start plus Lichess's estimated duration.
- **Quitting.** The last game of a session. The player's next game, if any, starts more than 10 minutes after it ends.
- **Rating.** The **post-game rating** in that last game: `own_elo` plus that game's `white_rating_diff` / `black_rating_diff`. This is the number on the screen when the player decides to stop. It is a rating in that game's own Lichess pool (bullet, blitz, rapid, classical). Each pool shows its own round numbers, so a blitz session ending at 1703 is compared with other ratings around 1700, regardless of pool.

## Stacking the round numbers

Each rating is assigned to its **nearest** round number R. Its window runs from R−50 to R+49, and its distance from R is d = rating − R, from −50 to 49. For example:
- 1703 → R = 1700, d = +3;
- 1688 → R = 1700, d = −12;
- 1649 → R = 1600, d = +49.

The main estimate **stacks** all round numbers: it adds up the counts at each d across every R. The result is a single 100-bin histogram, one bin per rating point (d = −50, −49, …, 49), and the estimate is the average effect per round number. The same method is also run separately for each R and for each rating pool.

![Stacking the round numbers](bunching_figures/bunching_stacking_d04_gap10_w15.png)

*Figure: `bunching_figures/bunching_stacking_d04_gap10_w15.png` (main sample: d04, 10-minute quitting rule, bins of interest R to R+14).*

- **Top row:** n_d, the number of sessions ending at each rating, for 4 of the 19 windows (R = 900, 1300, 1700 and 2100), on the actual rating scale. Each window has its own level and slope:
  - it rises at 900, where the overall rating distribution is still climbing;
  - it is flat around 1300 and 1700;
  - it falls at 2100.
  The step at R is visible in each, but it is noisy in a single window.
- **Bottom row:** each window is re-centred so that R sits at d = 0, and n_d is added up across all 19 windows (6,324,852 sessions). The different slopes mostly cancel. What's left is a nearly flat histogram, about 60,000–65,000 sessions per bin, with:
  - a dip just below R (d ≈ −7 … −1, about 59,500–60,000);
  - a jump at d = 0 (about 67,500 at d = 0 … 2);
  - a decline back to the surrounding level by d ≈ 14.
  This stacked n_d is what the polynomial in the next section is fitted to.
- Every y-axis starts at zero, so the excess looks small next to the total. `bunching_pooled_*` zooms in on the same stacked counts and adds the fitted counterfactual.

## The equation

Bins are 1 rating point wide: bin d holds the sessions that end exactly d points from R. With $n_d$ the number of sessions in bin d (stacked over all R), the regression is

$$
n_d = \sum_{k=0}^{p} \beta_k \left(\frac{d}{50}\right)^{k} + \sum_{j=0}^{14} \gamma_j \, \mathbf{1}[d = j] + \varepsilon_d, \qquad d = -50, \dots, 49
$$

and it is estimated by OLS on the 100 bins. Here j indexes the bins of interest, not games.

- The **polynomial** (degree p) is the smooth counterfactual. Dividing d by 50, the window's half-width, keeps every power of d between −1 and 1. Without it, $d^3$ would reach 125,000 next to a constant column of 1, and OLS could lose numerical precision. The rescaling changes only the $\beta_k$; the fitted curve, and so $c_j$, B and b, are the same.
- The **bins of interest** are the 15 one-point bins d = 0, 1, …, 14 (R to R+14). The 15 is the number of bins in the region where we expect bunching, set by `--width`. It is not the width of a bin.
- There is one **dummy per bin of interest**, so each dummy fits its own bin exactly. Those bins then have no influence on the polynomial, which is fitted only on the other 85 bins. A single dummy $\mathbf{1}[0 \le d \le 14]$ would do something different: it would force the excess to be the same in all 15 bins, and the shape of the bump would still pull the polynomial around. The bump isn't flat (it is largest at d = 0 … 2), so separate dummies are the standard choice (Chetty et al., 2011; Kleven, 2016).
- **Counterfactual** in bin j: $c_j = \sum_{k=0}^{p} \beta_k (j/50)^k$.
- **Excess mass B** $= \sum_{j=0}^{14} \gamma_j = \sum_{j=0}^{14} (n_j - c_j)$. This is the number of extra sessions that end from R to R+14, summed over all round numbers.
- **Relative excess mass b** $= B \big/ \sum_{j=0}^{14} c_j$. For example, b = 0.05 means 5% more sessions end in the bins of interest than the counterfactual predicts. This is our main number. (Kleven 2016 divides by the *average* counterfactual bin instead, which gives 15 × our b.)
- **Raw ratio** = sessions at d = 0…14 / sessions at d = −15…−1. It needs no model and is printed for comparison with the EDA's x00–x09 / x90–x99 ratio.

## Excluding the bins just below R (`--below`)

The stacked histogram dips just below R (d ≈ −7 … −1). In the main equation those bins help fit the polynomial, so they pull the counterfactual down near R, and that makes the excess above R look bigger. `--below V` gives each of the V bins just below R (d = −V … −1) its own dummy too:

$$
n_d = \sum_{k=0}^{p} \beta_k \left(\frac{d}{50}\right)^{k} + \sum_{j=0}^{14} \gamma_j \, \mathbf{1}[d = j] + \sum_{j=-V}^{-1} \delta_j \, \mathbf{1}[d = j] + \varepsilon_d, \qquad d = -50, \dots, 49
$$

The run uses V = 15, so the region below R is the same size as the region above (R−15 to R−1 vs R to R+14). That covers the whole visible dip (d ≈ −7 … −1) with room to spare, for the same reason the region above is 15 points wide: one win moves a rating by about 6–9 points, so a player one win short of R is within R−15 … R−1. The polynomial is then fitted only on the 70 bins outside R−15 … R+14, 35 on each side.

- **B and b** are defined as before (the γ block). They change only because the counterfactual changes.
- **Missing mass M** $= \sum_{j=-15}^{-1} \delta_j$, in sessions. It is negative if fewer sessions end just below R than the curve predicts.
- **Relative missing mass m** $= M \big/ \sum_{j=-15}^{-1} c_j$, the same kind of share as b.
- **Net** $= B + M$. If net ≈ 0, the sessions that end above R are about as many as those missing below it, so reaching R *moves* where sessions end rather than adding extra ending sessions. Net is estimated freely, without imposing net = 0. Kleven's (2016) integration constraint would impose it, and is listed in `../future_ideas.md`.

Every sample, grouping and degree is run with the same design. The bootstrap gives SEs for B, b, M, m and net. Its figures go in their own folder, `bunching_figures/below15/`, and their file names carry `_below15`. The bins below R are shown in green.

![Bunching with the bins below R excluded](bunching_figures/below15/bunching_pooled_d04_gap10_w15_below15.png)

*Figure: `bunching_figures/below15/bunching_pooled_d04_gap10_w15_below15.png`.* With the green bins excluded, the counterfactual no longer bends down towards the dip. It rises gently from about 62,500 at d = −15 to about 63,900 at d = +15 (read off the figure), so the orange bump above it is smaller (b = 0.032 instead of 0.047). The green bins sit below it by about as much as the orange bins sit above it (m = −0.034; net −1,366, SE 3,396). Full results: `bunching_results.md`.

## Parameters and why

| Parameter | Value | Why |
|---|---|---|
| Quit gap | 10 minutes | Same session definition as the thesis. A longer break is a natural sign that the player stopped. 30 and 60 minutes are run as robustness checks (`--gap`; results in `bunching_results.md`). Last game of the day is still to do (`../future_ideas.md`). Output file names carry `gapNN`. |
| Bins of interest | d = 0 … 14 (R to R+14) | Set by the project. A win gains a median of 6 points, and 9 at the 90th percentile (every rated game, d04). So a player who crosses R with a win almost always lands within R to R+14, and 15 points stays well short of the window edge. R to R+9 (`--width 10`) is the robustness check: it covers about the 90th-percentile win and is closer to the EDA's x00–x09 comparison. Output file names carry `wWW`. |
| Window | R−50 to R+49 | Half the distance to the next round number on each side, so windows never overlap and every rating belongs to exactly one R. |
| Round numbers | 600, 700, …, 2500, without 1500 (19 values) | Below 600 the window would reach Lichess's 400 rating floor, where players pile up. Above 2500, data is thin. |
| 1500 left out | the whole 1450–1549 window | New accounts start at 1500, and their first ratings move by large amounts. Mass at 1500 comes from account creation, not quitting. This is the same window the EDA drops. |
| Bin width | 1 rating point | Ratings are integers, so this is the finest possible. |
| Bins below R with their own dummies | none (main); d = −15 … −1 with `--below 15` | Off in the main version, which follows the standard one-sided design. `--below 15` is the check: the same width as the bins of interest, enough to cover the dip at d ≈ −7 … −1. Output goes to `bunching_figures/below15/`, with file names carrying `_below15`. |
| Polynomial degree | p = 3 (sensitivity: 1, 3, 5) | The stacked histogram is fairly flat with gentle curvature over 100 points, and a cubic follows it without overfitting. Degrees 1 and 5 are reported to show how much the answer depends on this choice. |
| Standard errors | Poisson bootstrap, 500 draws, clustered by player, seed 42 | Players contribute many sessions, so sessions aren't independent. Each draw gives every player a Poisson(1) weight, rebuilds the histograms with those weights, and refits. This is a fast, standard way to resample whole players. The SE is the standard deviation across draws. B and the counterfactual are linear in the counts, so every refit is a matrix product. |

## Sample

Every rated game on Lichess, 1–4 August 2026 (`games/all_games_aug2026_d04.parquet`), in every time control. All games still count when building sessions. Then a session is **dropped if its last game**:
- is a **tournament, arena or swiss** game, because the event decides when play stops, not the player;
- has a **bot** on either side;
- is **correspondence**, which has no real session;
- has **no recorded rating change**, so there's no post-game rating;
- **ends within 10 minutes of the end of the data**, so we can't see whether the player came back.

Unlike the thesis panel, this sample does **not** drop games with a player rated exactly 1500. The whole 1500 window is left out instead.

Ultrabullet has too few sessions in the windows (7,764) to fit on its own. It stays in the pooled estimate.

## Comparison samples

The same estimator is run on three other distributions.

1. **Placebo: post-game rating after every game** (last game or not). If ratings drifted onto round numbers just because of how rating changes work, this would bunch too. It should give b ≈ 0. This is the most important check.
2. **Mirror: post-game rating after games that are *not* the last of their session.** Every game is either a session's last game or not. So if the every-game distribution is smooth and the last games bunch above R, the non-final games must have a matching dip there. This doesn't test anything new. It shows the same effect from the other side: fewer players *continue* from just above R.
3. **Pre-game rating of the last game.** A player who crosses R in their last game had a rating just *below* R before it. If the effect works through crossing, this distribution should have a hump at d < 0, not at d = 0…14. So its b (measured on d = 0…14) should be small.

With `--below 15`, the comparison samples also give m. The placebo should give m ≈ 0. The mirror should give m > 0: if fewer sessions end just below R, more games there are followed by another game.

## Limitations of this first version

- **No excluded window below R in the main version.** If some players keep playing because they are *just below* a round number, those bins are missing mass. In the main histogram, the bins at d ≈ −7 … −1 are visibly low, and they are used to fit the counterfactual, which pulls the curve down near d = 0. `--below 15` excludes them (section above): b falls from 0.047 to 0.032. The integration constraint (excess above = missing mass below) is still not imposed (`../future_ideas.md`).
- **No controls.** This is a pure histogram comparison. It can't separate "reaching R makes people stop" from "people who stop near R differ in other ways". The stop-hazard model with player fixed effects (`stop_hazard.py`, `stop_hazard_analysis.md`) handles that.
- **Pools are pooled.** Bullet, blitz and rapid are stacked together. The per-pool table shows they all bunch, but by different amounts.
- **4 days of data.** The quitting rule has been varied (30 and 60 minutes, `bunching_results.md`), but `--below 15` has only been run with the main 10-minute rule and R to R+14.
