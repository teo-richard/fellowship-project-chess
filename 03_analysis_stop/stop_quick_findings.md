# Stopping: quick findings

A one-page summary of `stop_hazard_results.md` (RD) and `stop_hazard_split.md` (the split). Methods in `stop_hazard_analysis.md` and `stop_hazard_split.md`.

**Question.** After each game, is a player more likely to stop when the game leaves their rating at or just above a round number R?
**Unit.** Every game. Outcome: stop = 1 if the session ends after it (a break of more than 10 minutes). d = post-game rating − nearest R.
**Data.** 1–4 Aug 2026, every rated time control. **R = 1500 is left out** (new accounts start there, so 1450–1549 is never used). Player FE, SEs clustered by player. All effects are in **percentage points**.

---

## 1. Headline: the chance of stopping jumps at R (`stop_hazard.py`)

| | τ (SE) |
|---|---|
| **Jump at R, with player FE** (bw 15) | **+4.5 pp** (0.0008), t > 50 |
| Without FE / with result, pool, R dummies | +4.3 pp / +4.3 pp |

- A player who lands at or just above R is **4.5 pp more likely to stop** than one who lands just below it: **14%** of the stop rate below R (31.2%).
- τ barely moves with controls, as an RD should. The comparison is within player.
- For reference: a loss raises stopping by 5.2 pp vs a win, a draw by 1.9 pp.

## 2. Both sides move: half the jump is extra continuing below R (`stop_hazard_split.py`)

Against a counterfactual fitted far from R (one dummy per d near R):

| | Effect |
|---|---|
| **Just below R** (d = −3) | **−2.1 pp**: players one win short keep playing |
| **Just above R** (d = +1) | **+2.1 pp**: players who just reached R stop |
| Gap at the cutoff, θ₀ − θ₋₁ | +3.9 pp (0.0014), the same in every version |

- About 6% of the 33% counterfactual stop rate, each way.
- **The dip below R is wider** than the excess above it. It starts about 23 points below R (about two wins away) and is deepest at d = −3. The excess above R fades by about d = +17.
- **Totals** (bw 25, degree 3): −0.237 below R, +0.166 above R, summed over rating points.
- **Main version should be bw 25**: at bw 15 the far region still contains part of the dip, which pulls the counterfactual down.

## 3. Link to bunching

The same shape as the bunching result with `--below 15`: missing mass below R about equal to the excess above it. Bunching is the session-level version; this is the per-game version.

## 4. Caveats

- τ (4.5 pp) is "just reached R" vs "one win short", not the effect against a world without round numbers. The split gives that.
- δ and τ in the split are averages over the excluded region, so they shrink as it widens. Compare the θ_k or the totals instead.
- Not done yet: 30- and 60-minute cutoffs, placebo cutoffs, nonlinear models, per-R and per-pool versions (`future_checks.md`).

## Bottom line

Round numbers act both as a **pull** (players within about two wins of R keep playing, −2 pp stopping) and as a **stopping point** (once there, +2 pp stopping). Together that's a 4.5 pp jump at R.
