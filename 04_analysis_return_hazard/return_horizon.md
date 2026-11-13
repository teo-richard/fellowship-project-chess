# Return horizon model (`return_horizon.py`)

**Question.** Among players who stopped, are those whose session ended at or just above a round number R less likely to be back within 1, 6 or 24 hours than those whose session ended just below it?

Shared method (survival setup, the RD, the selection problem, controls, estimation, parameters): `return_hazard_analysis.md`. Folder overview: `return_hazard.md`.

## Model

A sharp RD at R in the rating after the session's last game (d = rating − nearest R), local linear, uniform kernel, player FE, SEs clustered by player. For each horizon h = 1 h, 6 h, 24 h:

$$
\mathbf{1}[\text{back within } h]_s = \alpha_i + \tau_h \mathbf{1}[d \ge 0] + \beta_1 d + \beta_2 \mathbf{1}[d \ge 0] d + \text{controls}_s + \varepsilon_s
$$

plus the same with y = min(minutes away, 24 h), the **restricted mean time away**, among spells followed for 24 h.

- **Unit:** a spell, i.e. one session end. The time away runs from the end of the session's last game to the start of the player's next game (any pool).
- **Censoring:** for each h, only spells the data can follow for at least h are used (the session ended at least h before 5 Aug 00:00 UTC). So no outcome is censored.
- **Controls:** hour × date of the session end, result of the last game, pool, R, games in the session, log minutes in the session, net session rating change.
- **Reading τ:** $\tau_h$ = −0.0113 means players who stopped just above R are **1.13 percentage points** less likely to be back within h than those who stopped just below it.
- **Selection:** only players who stopped are in the sample, and stopping jumps at R. So τ describes how the stoppers on each side of R differ; it isn't the causal effect of reaching R (`return_hazard_analysis.md`, "The selection problem").

**Usage.** `uv run "zz_FELLOWSHIP PROJECT/04_analysis_return_hazard/return_horizon.py" [--bw 25] [--gap 30] [--event pool]`. About 4 minutes, 6.5 GB.

## Sample (d04, quitting = break > 10 min)

6,311,780 spells (session ends) in a window around R; 86.9% have a later game in the data. Time away for observed returns: p10 / p25 / median / p75 / p90 = 18 / 39 / 127 / 517 / 1,170 minutes.

| | All spells in a window | Back within h | In the regression, bw 15 (players) | In the regression, bw 25 (players) |
|---|---|---|---|---|
| Followed ≥ 1 h | 6,275,374 | 29.6% | 1,711,102 (305,973) | 2,937,313 (438,386) |
| Followed ≥ 6 h | 5,897,966 | 61.6% | 1,600,991 (293,862) | 2,751,628 (423,821) |
| Followed ≥ 24 h | 4,652,773 | 87.1% | 1,236,201 (250,826) | 2,135,622 (371,058) |

Spells in the bandwidth: 1,890,575 at bw 15, 3,152,221 at bw 25. The regression drops players with one spell in it.

## Results

| Outcome | Below R (bw 15) | τ, bw 15 (SE) | τ / below | Below R (bw 25) | τ, bw 25 (SE) | τ / below |
|---|---|---|---|---|---|---|
| Back within 1 h | 0.316 | **−0.0113** (0.0015) | −3.6% | 0.312 | **−0.0092** (0.0011) | −2.9% |
| Back within 6 h | 0.655 | **−0.0110** (0.0015) | −1.7% | 0.648 | **−0.0099** (0.0012) | −1.5% |
| Back within 24 h | 0.920 | **−0.0048** (0.0010) | −0.5% | 0.914 | **−0.0049** (0.0008) | −0.5% |
| Minutes away, capped at 24 h | 397.5 | **+12.5** (1.6) | +3.1% | 407.0 | **+12.0** (1.3) | +2.9% |

- **Players who stopped just above R come back a little later** than those who stopped just below it: about 1 pp less likely to be back within 1 h or 6 h, 0.5 pp less within 24 h, and away about 12 minutes longer in the first 24 hours. Every estimate is far from zero (t-statistics 4–10).
- **The effect is small** next to the jump in stopping itself (−1.1 pp on a base of 32%, against +4.5 pp on 31% in the stop hazard).
- **bw 25 gives the same picture.** τ for 6 h, 24 h and minutes away barely moves. For 1 h it shrinks from −0.0113 to −0.0092. The figure shows why: above R the share dips sharply at d = 0 … 4 and recovers by about d = +13. A straight line over d = 0 … 24 can't follow that, so it starts above the lowest points and the gap at d = 0 is smaller. bw 15 follows the dip more closely.

## Figures

`figures/return_horizon/return_within_by_d_d04_gap10_bw15.png` and `…_bw25.png`: the share back within 1 h, 6 h and 24 h at each d from −50 to 49, raw (blue) and within player (orange), with the fitted lines in the bandwidth (grey band) and τ in each panel's title.

- **The dip above R:** within 1 h and 6 h, the share falls right at d = 0 … 4 (to about 0.289–0.291 within 1 h, from about 0.296 further out) and recovers by about d = +13. That's the same place the extra stopping fades in the stop hazard.
- **Just below R** the share is slightly *higher* (about 0.300 at d = −5 … −1 within 1 h, against about 0.296 further down). That would fit "stopped one win short, came back sooner", but the slope below R isn't tested separately.
- **At 24 h** the pattern is weak.
- **Raw and within-player means are almost the same**, as in the stop hazard.
