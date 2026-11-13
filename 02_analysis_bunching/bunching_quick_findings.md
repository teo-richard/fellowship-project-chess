# Bunching: quick findings

A one-page summary of `bunching.md` and `bunching_results.md`. Method in `bunching_analysis.md`.

**Question.** Do session-ending ratings bunch just above round numbers (600, 700, …, 2500)?
**Method.** Histogram of the post-game rating in each session's last game, 1-point bins, windows R − 50 … R + 49. A degree-3 polynomial fitted outside R … R + 14 is the counterfactual. **b** = excess sessions in R … R + 14 as a share of the counterfactual. Bootstrap SEs clustered by player.
**Data.** 1–4 Aug 2026, every rated time control, a break of more than 10 minutes ends a session. 6,324,852 sessions in a window. **R = 1500 is left out** (new accounts start there, so 1450–1549 is never used).

---

## 1. Headline: session-ending ratings bunch above round numbers

| | b (SE) |
|---|---|
| **Main: 10 min, R … R + 14** | **+0.047** (0.002): 4.7% more sessions end there than the curve predicts (44,613 sessions) |
| Placebo: rating after **every** game | +0.002 (0.001), no bunching |

- The bunching is specific to **stopping**, not to where ratings happen to be.
- Raw ratio, sessions at R … R + 14 / R − 15 … R − 1: 1.08.

## 2. It holds in every version

| Change | b |
|---|---|
| Quitting cutoff 10 / 30 / 60 min | 0.047 / 0.049 / 0.050 |
| Narrower window R … R + 9 | 0.056 – 0.060 |
| Polynomial degree 1 / 3 / 5 | 0.044 – 0.066 across all versions |

Every version is more than 20 SEs from 0.

## 3. It's players moving from just below R to just above it

With the bins R − 15 … R − 1 also excluded from the curve (`--below 15`):
- **Excess above R:** b = +0.032 (0.002), 30,978 sessions.
- **Missing mass below R:** m = −0.034 (0.002), 32,344 fewer sessions.
- **Net:** −1,366 (SE 3,396), **not different from 0**.

So the extra sessions ending just above R are about as many as those missing just below it: players who would have stopped just short of R play on until they cross it.

## 4. Where it's strongest

- **By R:** none at 600–700, about 2–3% at 800–1400, 3–6% at 1600–1900, 10–17% at 2000–2200, 17–36% at 2300–2500. **2000 stands out** above 1900 and 2100 in every version.
- **By pool:** bullet 7.1% > blitz 4.1% > rapid 3.2% (classical 5.1%, noisy).

## 5. Caveats

- Histograms with no controls (controls are in the stop hazard).
- The dip just below R pulls the main curve down; `--below 15` corrects for that.
- The 1500 window is left out; 4 days of data.

## Bottom line

About 5% more sessions end just above a round number than a smooth curve predicts, and about as many are missing just below it. Players who are close to R keep playing until they reach it, then stop. The effect grows with rating and is strongest in fast time controls.
