# Return hazard model (`return_hazard_by_bin.py`)

**Question.** Among players who stopped, is the hazard of coming back to play lower or higher, at each length of time away, when the session ended at or just above a round number R rather than just below it?

Shared method (survival setup, the RD, the selection problem, controls, estimation, parameters): `return_hazard_analysis.md`. Folder overview: `return_hazard.md`.

## Model

A discrete-time hazard. Time away is cut at 10, 20, 30, 60, 90 and 120 minutes, 6 h and 24 h, giving 8 bins: 10–20, 20–30, 30–60, 60–90, 90–120 min, 2–6 h, 6–24 h and 24 h+. The bins are short where most returns happen (a quarter of returns come within 39 minutes) and wider where they thin out. Each bin k is a separate sharp RD at R (local linear, uniform kernel, player FE, SEs clustered by player):

$$
\text{return}_{ik} = \alpha_{ik} + \tau_k \mathbf{1}[d \ge 0] + \beta_{1k} d + \beta_{2k} \mathbf{1}[d \ge 0] d + \text{controls}_i + \varepsilon_{ik}
$$

- **Risk set of bin k:** spells still away, and still observed, at the start of the bin. $\text{return}_{ik}$ = 1 if the player comes back during bin k.
- **Censoring inside a bin.** A spell censored inside bin k (the data end before the bin does, and the player hasn't come back) is left out of bin k, because its outcome there is unknown. It was in the earlier bins. In the open 24 h+ bin, return = came back before the end of the data.
- **One regression per bin.** All coefficients differ by bin, including the player effect $\alpha_{ik}$. This is more flexible than one stacked regression with a common player effect, and it keeps memory low (the largest bin has 3.0M spells at bw 25, against about 14M rows stacked).
- **Controls:** the same as the horizon model (hour × date of the session end, result, pool, R, games in the session, log session minutes, net session rating change).
- **Reading $\tau_k$:** the change, in percentage points, in the probability of coming back during bin k, given away until its start, for a session that ended just above R rather than just below it.
- **Selection:** only players who stopped, so this describes the stoppers on each side of R (`return_hazard_analysis.md`, "The selection problem").

**Usage.** `uv run "zz_FELLOWSHIP PROJECT/04_analysis_return_hazard/return_hazard_by_bin.py" [--bw 25] [--gap 30] [--event pool]`. About 4 minutes, 6.5 GB.

## Sample (d04, quitting = break > 10 min)

The same spells as the horizon model: 6,311,780 in a window, 1,890,575 in the bandwidth at bw 15 and 3,152,221 at bw 25. The risk set shrinks bin by bin (table below). Players with one spell in a bin's regression are dropped from it.

## Results

| Bin of time away | Risk set, bw 15 (players) | Hazard below R | $\tau_k$, bw 15 (SE) | τ / below | Risk set, bw 25 | $\tau_k$, bw 25 (SE) | τ / below |
|---|---|---|---|---|---|---|---|
| 10–20 min | 1,719,752 (306,875) | 0.113 | **−0.0045** (0.0010) | −4.0% | 2,951,997 | **−0.0036** (0.0008) | −3.2% |
| 20–30 min | 1,514,279 (295,593) | 0.081 | **−0.0040** (0.0010) | −4.9% | 2,609,847 | **−0.0037** (0.0007) | −4.7% |
| 30–60 min | 1,380,368 (287,199) | 0.162 | **−0.0063** (0.0014) | −3.9% | 2,387,646 | **−0.0048** (0.0011) | −3.0% |
| 60–90 min | 1,136,095 (269,207) | 0.119 | −0.0014 (0.0014) | −1.2% | 1,983,023 | −0.0017 (0.0010) | −1.4% |
| 90–120 min | 982,491 (254,658) | 0.096 | −0.0014 (0.0014) | −1.5% | 1,728,535 | −0.0013 (0.0010) | −1.3% |
| 2–6 h | 828,234 (233,420) | 0.373 | **−0.0072** (0.0023) | −1.9% | 1,470,343 | **−0.0065** (0.0017) | −1.8% |
| 6–24 h | 392,574 (148,333) | 0.799 | **−0.0067** (0.0029) | −0.8% | 738,344 | **−0.0067** (0.0021) | −0.8% |
| 24 h+ | 28,059 (13,918) | 0.676 | +0.0116 (0.0102) | +1.7% | 57,606 | +0.0056 (0.0075) | +0.8% |

Bold: |t| > 2. "Hazard below R" is for bw 15; at bw 25 the levels are within 0.007 of these.

- **In the first hour, the hazard of coming back is lower above R**, by about 3–5% of its level in each of the first three bins.
- **Between 1 and 2 hours there's no clear difference** (both bins about −0.0015, not significant at either bandwidth).
- **From 2 to 24 hours it's lower again**, by 1–2% of its level.
- **No bin has a higher hazard above R**, apart from the 24 h+ bin, which has few spells and a wide CI (it includes 0 at both bandwidths).
- **bw 25 gives the same pattern** with smaller SEs. The first-hour estimates shrink a little (as in the horizon model, a straight line over d = 0 … 24 can't follow the sharp dip right above R). The 2–24 h estimates don't move.
- **Consistent with the horizon model:** stoppers at R don't come back sooner in any part of the first day, and they come back a little later early on.

## Figures

`figures/return_hazard_by_bin/return_hazard_by_bin_d04_gap10_bw15.png` and `…_bw25.png`: $\tau_k$ with a 95% CI for each bin.
