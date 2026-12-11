# Pushing: quick findings

A one-page summary of `pushing.md`, where the method and every table are.

**Question.** Do players push toward a round number R: keep playing harder when it's close, and does that make them reach it?
**Data.** 1–4 Aug 2026, every rated time control, a break of more than 10 minutes ends a session. **R = 1500 is left out** (new accounts start there, so 1450–1549 is never used). Player FE, SEs clustered by player.

Two measures:
- **Measure 1, depth** (`pushing_depth.py`): per game. Is the dip in stopping below R deeper after a **successful push** (a win from below R) than after a **failed push** (a loss from below R)?
- **Measure 3, persistence** (`pushing_persistence.py`): per episode. Of players who get within 25 points below a threshold, how many more reach it when it's a **real round number** than a **placebo** 50 points away?

---

## 1. Measure 1: players push harder after a win

**How it's estimated.** One linear probability model of stop (the session ends after the game) on **every game**, not just those near R. d = post-game rating − nearest R:
- **Sample:** every game with d = −50 … 49, which is every game in the stop-hazard sample, since every rating is within 50 points of some R. Draws are dropped, and so are losses that took the player from R or above to below it ("fell below R").
- **Dummies near R:** every d in the window d = −25 … 24 gets its own dummy, φ_k, for losses. A second dummy at each d, θ_k, is for wins only: the win − loss difference at that d. A win's own effect is φ_k + θ_k. θ_k is estimated only at d = −25 … −7 below R (and every d above R), because a loss costs at least about 4 points and almost never lands at d = −6 … −1.
- **Counterfactual:** the games further out (25 to 50 points from R) have no dummies, so they alone fit a cubic in d: one for losses, and for wins the same cubic plus its own shift and terms. Each result is measured against its own smooth curve, since players stop more after losses everywhere.
- **Controls:** player FE, game-in-session dummies, pool and R dummies.
- **Reported numbers:** averages of the dummies over d = −25 … −7. After a win: mean of φ_k + θ_k. After a loss: mean of φ_k. Difference: mean of θ_k. They are in percentage points of P(stop), not percent of the counterfactual.

Stop rate minus its own counterfactual (fitted far from R), mean per rating point, 7–25 points below R:

| After … | Change in P(stop) per point (SE) |
|---|---|
| **a successful push (win)** | **−0.88 pp** (0.07) |
| a failed push (loss) | −0.33 pp (0.07) |
| **Difference** | **−0.55 pp** (0.10) |

- **The pull of R is much stronger after a win**, and grows closer to R.
- **A loss still leaves some pull** (−0.33 pp, t ≈ 4.8): more "momentum" than "chasing the loss".
- **Strongest just below R:** at 1–6 points below (only reachable with a win), stopping is 2.3–2.8 pp below the counterfactual.
- **The extra stopping above R comes from wins:** up to +3.8 pp after a win that lands at or above R, only up to +0.85 pp after a loss that leaves the player just above R.

## 2. Measure 3: more players reach round numbers

| X = 25 (main) | Estimate (SE) |
|---|---|
| Placebo share that reaches T | 15.2% |
| **β: real − placebo** | **+1.1 pp** (0.0006), **+7%** of the placebo share |
| **Extra games played after entry** | **+0.12** (0.008), 7–8% more |

- Players close to a round number are **1.1 pp more likely to reach it** than players the same distance below a placebo, and they do it by **playing more**.
- **About the same at every distance** up to 25 points (+1.0 to +1.2 pp).
- **Smaller after falling below R:** +0.7 pp when entering from above (a loss) vs +1.2 pp from below.
- X = 15 / 10: +1.5 pp / +1.7 pp (6–7% of a higher base).

## 3. Caveats

- **Measure 3's controls matter.** 100-point band dummies gave β = +4.5 pp, a bias from always comparing R with R + 50; a smooth cubic in T fixes it. Without player FE, β is +0.7 pp. Read β as **+0.7 to +1.2 pp**.
- **Placebo at R + 60 instead of R + 50** (`--placebo 60`): β = **+0.67 pp** (0.06), +4.4% of the placebo share, still clearly positive but 40% smaller. Without FE it barely moves (+0.64 to +0.72 pp). Extra games fall to +0.03 (0.008), and the effect comes almost only from episodes that start already in the band, so the entry-type split (smaller after a loss) doesn't hold. The premium exists; **about +0.7 pp is the safer size**.
- Measure 1 can't compare wins and losses within 6 points below R (a loss can't land there).
- Not done yet: 30- and 60-minute cutoffs; splitting wins above R into those that crossed R and those already above it; per-R β.

## Bottom line

Players push toward round numbers. Near R, a win makes them much more likely to keep going than a loss does (measure 1), and that pushing pays off: about 1 pp (7%) more players who get within 25 points of a round number reach it in the same session, by playing about 0.1 more games (measure 3). A loss weakens the pull in both.
