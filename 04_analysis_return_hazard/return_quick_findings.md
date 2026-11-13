# Return: quick findings

A one-page summary of `return_hazard.md` and the three model docs (`return_unconditional.md`, `return_horizon.md`, `return_hazard_by_bin.md`). Shared method in `return_hazard_analysis.md`.

**Question.** Are the extra stops at a round number real stops, or short breaks? And do players who stopped at R stay away longer?
**Method.** Sharp RDs at R in the post-game rating (d = −15 … 14 main, −25 … 24 check), local linear, player FE, SEs clustered by player. Event = the player's next game, in any pool.
**Data.** 1–4 Aug 2026, every rated time control, a break of more than 10 minutes ends a session. **R = 1500 is left out** (new accounts start there, so 1450–1549 is never used).
**Units.** Every τ is in **percentage points**; "% of level" is τ divided by the rate just below R.

---

## 1. Headline: the extra stops at R are real stops (unconditional model, the main one)

Every game near R, stopped after or not. Jump at R in P(next game starts more than t later):

| Still away after | Jump at R, bw 15 | Share of the 4.5 pp still away | Same share, ordinary stoppers below R |
|---|---|---|---|
| 10 min | **+4.5 pp** (= the stop hazard's τ) | 100% | 100% |
| 1 h | **+3.4 pp** | **76%** | 69% |
| 6 h | **+1.9 pp** | **43%** | 34% |
| 24 h | **+0.5 pp** | **11%** | 8% |

- Most of the extra stoppers at R are still away an hour later, and many after 6 hours.
- **They stay away longer than ordinary stoppers** at every t. Stopping at a round number tends to end play for the day.
- No conditioning on stopping, so no selection problem. That's why this is the main result.
- bw 25: every jump is 10–13% smaller, the shares still away are unchanged.

## 2. Among stoppers, those at R come back slightly later (horizon model)

| Outcome | Just below R | Jump at R, bw 15 | % of level |
|---|---|---|---|
| Back within 1 h | 31.6% | **−1.1 pp** | −3.6% |
| Back within 6 h | 65.5% | **−1.1 pp** | −1.7% |
| Back within 24 h | 92.0% | **−0.5 pp** | −0.5% |
| Minutes away (capped at 24 h) | 397.5 | **+12.5 min** | +3.1% |

Small next to the 4.5 pp jump in stopping, but every estimate is far from 0 (t = 4–10).

## 3. When the slower return happens (hazard by bin)

The chance of coming back in each time bin, given still away at its start:
- **First hour:** 3–5% lower above R (e.g. −0.45 pp in 10–20 min, base 11.3%).
- **1–2 h:** no clear difference.
- **2–24 h:** 1–2% lower.
- No bin has a higher hazard above R.

## 4. Caveats

- The horizon and hazard models condition on having stopped, so they describe stoppers, not the effect of R on everyone. The unconditional model doesn't have this problem.
- Not done yet: 30- and 60-minute cutoffs, `--event pool`, a local quadratic, cloglog / Cox checks, and mechanism splits (crossed R in the last game vs already above it).

## Bottom line

Stopping at a round number isn't a short break. Of the extra 4.5 pp who stop at R, three quarters are still away an hour later and 11% a full day later, more than for ordinary stops. Reaching R tends to end the day's play.
