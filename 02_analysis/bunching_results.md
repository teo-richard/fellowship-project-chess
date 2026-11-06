# Bunching results: quitting cutoffs and window widths

Results of `bunching.py` for every combination of:
- **quitting cutoff:** a break of more than 10, 30 or 60 minutes ends the session (`--gap`);
- **bins of interest:** R to R+14 (`--width 15`, main) or R to R+9 (`--width 10`).

Everything else is as in the main version (method: `bunching_analysis.md`):
- 1–4 August 2026, every rated game in every time control;
- 19 round numbers R = 600 … 2500, **without 1500** (new accounts start there, so the 1450–1549 window is never used);
- windows R−50 to R+49 and 1-point bins;
- a degree-3 polynomial counterfactual;
- 500 Poisson bootstrap draws clustered by player.

**b** is the excess number of sessions in the bins of interest as a share of the counterfactual. **B** is the excess in sessions. Standard errors are in brackets. Figures are in `bunching_figures/`, with suffix `_d04_gapGG_wWW`.

**Main version: 10 minutes, R to R+14.** A version that also gives the bins just below R their own dummies (`--below 15`) is at the end.

## Summary

| Quitting cutoff | Window | Sessions in windows | B (SE) | **b (SE)** | Raw ratio | Placebo b (SE) |
|---|---|---|---|---|---|---|
| 10 min | **R to R+14 (main)** | 6,324,852 | 44,613 (1,745) | **0.047 (0.002)** | 1.082 | 0.002 (0.001) |
| 10 min | R to R+9 | 6,324,852 | 35,005 (1,184) | **0.056 (0.002)** | 1.100 | 0.003 (0.001) |
| 30 min | R to R+14 | 5,222,660 | 38,229 (1,507) | **0.049 (0.002)** | 1.084 | 0.002 (0.001) |
| 30 min | R to R+9 | 5,222,660 | 30,239 (1,028) | **0.058 (0.002)** | 1.104 | 0.003 (0.001) |
| 60 min | R to R+14 | 4,427,510 | 33,042 (1,336) | **0.050 (0.002)** | 1.086 | 0.001 (0.001) |
| 60 min | R to R+9 | 4,427,510 | 26,509 (907) | **0.060 (0.002)** | 1.107 | 0.003 (0.001) |

- The raw ratio is sessions at R…R+W−1 divided by sessions at R−W…R−1.
- The placebo is the post-game rating after **every** game, whether or not it ends a session.

**What changes and what doesn't.**
- **The finding holds in all six versions.** Session-ending ratings bunch above round numbers, with b between 4.7% and 6.0%, each more than 20 standard errors from 0. Ratings after every game don't bunch (placebo b of 0.001 to 0.003).
- **Longer cutoffs give slightly more bunching.**
  - With R+14, b goes 0.047 → 0.049 → 0.050 for cutoffs of 10 → 30 → 60 minutes. With R+9 it goes 0.056 → 0.058 → 0.060.
  - Fewer sessions end with a longer cutoff: 7.04M → 5.82M → 4.93M kept. That's because short breaks no longer count as quitting.
  - Breaks of 10–60 minutes are less likely to be real decisions to stop, so removing them from the "quit" group sharpens the effect a little. The differences between cutoffs (0.002–0.004) are about one or two standard errors, so the effect is about the same size whichever cutoff is used.
- **The narrower window gives a higher b and a lower B.**
  - The excess is concentrated just above R: it is highest at d = 0…5 and fades by d ≈ 14 (see the figures). So R to R+9 holds the densest part of the excess, and b, a share of the counterfactual, rises to 5.6–6.0%.
  - B falls (44,613 → 35,005 at 10 minutes) because d = 10…14 is no longer counted as excess. Those bins are still slightly above the curve, and they now help fit the counterfactual, which nudges it up a little.
  - Both widths tell the same story: a win that takes a player over R makes them more likely to stop.

## Comparison samples

Same estimator, other distributions (degree 3):

| Cutoff | Window | Placebo: every game | Mirror: non-final games | Pre-game rating, last game |
|---|---|---|---|---|
| 10 min | R+14 | 0.002 (0.001) | −0.021 (0.002) | 0.009 (0.002) |
| 10 min | R+9 | 0.003 (0.001) | −0.023 (0.002) | 0.010 (0.002) |
| 30 min | R+14 | 0.002 (0.001) | −0.016 (0.002) | 0.009 (0.002) |
| 30 min | R+9 | 0.003 (0.001) | −0.018 (0.002) | 0.009 (0.002) |
| 60 min | R+14 | 0.001 (0.001) | −0.013 (0.002) | 0.008 (0.002) |
| 60 min | R+9 | 0.003 (0.001) | −0.015 (0.002) | 0.008 (0.002) |

- **Placebo.** It is close to 0 everywhere. With R+9 the SE (0.001) makes 0.003 statistically different from 0, but it is about 1/20th of the main effect.
- **Mirror.** It shrinks with a longer cutoff (−0.021 → −0.013 for R+14) because more games count as non-final. The same deficit is then spread over more games.
- **Pre-game rating.** It stays small in every version (0.008–0.010). The pre-game hump is just *below* R, where players stood before the win that took them over.

## Sensitivity to the polynomial degree

Main sample, b (SE):

| Cutoff | Window | p = 1 | p = 3 | p = 5 |
|---|---|---|---|---|
| 10 min | R+14 | 0.044 (0.002) | 0.047 (0.002) | 0.055 (0.002) |
| 10 min | R+9 | 0.052 (0.002) | 0.056 (0.002) | 0.061 (0.002) |
| 30 min | R+14 | 0.045 (0.002) | 0.049 (0.002) | 0.057 (0.002) |
| 30 min | R+9 | 0.054 (0.002) | 0.058 (0.002) | 0.064 (0.002) |
| 60 min | R+14 | 0.046 (0.002) | 0.050 (0.002) | 0.058 (0.002) |
| 60 min | R+9 | 0.056 (0.002) | 0.060 (0.002) | 0.066 (0.002) |

Every version stays between 4.4% and 6.6%. A higher degree gives a slightly higher b in every version, because a more flexible curve follows the dip just below R more closely.

## By round number

Main sample, b (SE), degree 3. Figures: `bunching_by_round_d04_gapGG_wWW.png`.

| R | 10 min, R+14 | 10 min, R+9 | 30 min, R+14 | 30 min, R+9 | 60 min, R+14 | 60 min, R+9 |
|---|---|---|---|---|---|---|
| 600 | 0.001 (0.027) | 0.004 (0.028) | −0.002 (0.028) | 0.008 (0.028) | 0.001 (0.029) | 0.012 (0.030) |
| 700 | 0.008 (0.018) | 0.023 (0.020) | 0.007 (0.019) | 0.021 (0.020) | 0.004 (0.019) | 0.022 (0.021) |
| 800 | 0.030 (0.014) | 0.042 (0.015) | 0.037 (0.014) | 0.049 (0.015) | 0.036 (0.014) | 0.055 (0.016) |
| 900 | 0.030 (0.011) | 0.028 (0.011) | 0.029 (0.011) | 0.029 (0.011) | 0.022 (0.011) | 0.028 (0.011) |
| 1000 | 0.030 (0.008) | 0.029 (0.009) | 0.028 (0.008) | 0.031 (0.009) | 0.028 (0.009) | 0.035 (0.009) |
| 1100 | 0.020 (0.007) | 0.019 (0.008) | 0.023 (0.007) | 0.022 (0.008) | 0.026 (0.008) | 0.027 (0.008) |
| 1200 | 0.022 (0.007) | 0.027 (0.007) | 0.020 (0.007) | 0.026 (0.007) | 0.020 (0.007) | 0.027 (0.008) |
| 1300 | 0.025 (0.006) | 0.029 (0.006) | 0.026 (0.006) | 0.030 (0.007) | 0.027 (0.007) | 0.032 (0.007) |
| 1400 | 0.024 (0.006) | 0.026 (0.006) | 0.024 (0.006) | 0.027 (0.006) | 0.024 (0.006) | 0.026 (0.007) |
| 1600 | 0.032 (0.006) | 0.038 (0.006) | 0.035 (0.006) | 0.041 (0.006) | 0.035 (0.006) | 0.042 (0.006) |
| 1700 | 0.047 (0.006) | 0.051 (0.006) | 0.049 (0.006) | 0.053 (0.006) | 0.049 (0.006) | 0.053 (0.007) |
| 1800 | 0.042 (0.006) | 0.050 (0.006) | 0.044 (0.006) | 0.054 (0.007) | 0.048 (0.007) | 0.056 (0.007) |
| 1900 | 0.062 (0.007) | 0.080 (0.007) | 0.061 (0.007) | 0.079 (0.008) | 0.063 (0.007) | 0.082 (0.008) |
| 2000 | 0.099 (0.008) | 0.117 (0.008) | 0.112 (0.008) | 0.131 (0.009) | 0.114 (0.009) | 0.138 (0.009) |
| 2100 | 0.091 (0.010) | 0.104 (0.010) | 0.103 (0.010) | 0.114 (0.011) | 0.103 (0.011) | 0.116 (0.011) |
| 2200 | 0.106 (0.012) | 0.142 (0.012) | 0.115 (0.012) | 0.155 (0.013) | 0.126 (0.013) | 0.169 (0.013) |
| 2300 | 0.169 (0.016) | 0.190 (0.017) | 0.190 (0.017) | 0.213 (0.019) | 0.203 (0.018) | 0.231 (0.020) |
| 2400 | 0.186 (0.021) | 0.221 (0.022) | 0.207 (0.022) | 0.239 (0.024) | 0.235 (0.023) | 0.276 (0.026) |
| 2500 | 0.281 (0.032) | 0.334 (0.033) | 0.287 (0.034) | 0.356 (0.035) | 0.290 (0.035) | 0.348 (0.036) |

- **The pattern is the same in all six versions.**
  - There's no detectable bunching at 600 and 700.
  - b is about 2–3% from 800 to 1400.
  - It is about 3–6% from 1600 to 1900.
  - It is about 10–17% from 2000 to 2200.
  - It is 17–36% from 2300 to 2500.
- **2000 stands out.** Its b is above 1900's and 2100's in every version.
- **Where longer cutoffs matter.** The increase in b with a longer cutoff comes almost entirely from R ≥ 1900 (e.g. 2000: 0.099 → 0.112 → 0.114 with R+14). Below 1500, b moves by less than one standard error across cutoffs.

## By rating pool

Main sample, b (SE), degree 3. Ultrabullet has too few sessions to fit (5,247–7,764).

| Pool | 10 min, R+14 | 10 min, R+9 | 30 min, R+14 | 30 min, R+9 | 60 min, R+14 | 60 min, R+9 |
|---|---|---|---|---|---|---|
| Bullet | 0.071 (0.004) | 0.084 (0.004) | 0.075 (0.004) | 0.090 (0.004) | 0.078 (0.004) | 0.093 (0.004) |
| Blitz | 0.041 (0.003) | 0.048 (0.003) | 0.043 (0.003) | 0.050 (0.003) | 0.044 (0.003) | 0.054 (0.003) |
| Rapid | 0.032 (0.004) | 0.038 (0.004) | 0.034 (0.004) | 0.041 (0.004) | 0.034 (0.004) | 0.041 (0.004) |
| Classical | 0.051 (0.018) | 0.029 (0.018) | 0.046 (0.018) | 0.023 (0.019) | 0.048 (0.018) | 0.027 (0.019) |

- In every version, bunching is largest in bullet, then blitz, then rapid.
- Classical has about 50,000–62,000 sessions. Its estimate is noisy, and with R+9 it isn't significant.

## Samples

Sessions dropped because their last game:

| | 10 min | 30 min | 60 min |
|---|---|---|---|
| All sessions | 7,494,285 | 6,186,568 | 5,277,409 |
| Tournament / arena / swiss | 357,620 | 282,164 | 247,771 |
| A bot played | 29,309 | 14,501 | 8,442 |
| Correspondence | 15,207 | 13,715 | 12,774 |
| No rating change | 28,607 | 24,078 | 21,378 |
| Ends within the cutoff of the end of the data | 20,883 | 34,717 | 54,744 |
| **Kept** | **7,042,659** | **5,817,393** | **4,932,300** |
| In a window (R = 600…2500, no 1500) | 6,324,852 | 5,222,660 | 4,427,510 |

All three come from the same 23,951,640 player-games by 1,024,941 players.

**Cross-check against the EDA.** For 10+0 sessions only, the x00–x09 / x90–x99 ratio is 1.073, 1.076 and 1.080 for the 10, 30 and 60 minute cutoffs. The EDA got 1.078 from the thesis panel, which includes the 1500 region.

## Excluding the bins just below R (`--below 15`)

Main version (10 minutes, R to R+14), with the 15 bins R−15 … R−1 also given their own dummies. The polynomial is fitted on the other 70 bins. **M** is the missing mass below R (sessions), **m** is M as a share of the counterfactual there, and **net** = B + M. Method: `bunching_analysis.md`. Figures: `bunching_figures/below15/` (suffix `_d04_gap10_w15_below15`).

**Pooled (degree 3).**

| Sample | b without below dummies | **b (SE)** | B (SE) | **m (SE)** | M (SE) | Net (SE) |
|---|---|---|---|---|---|---|
| **Post-game rating, last game (main)** | 0.047 | **0.032 (0.002)** | 30,978 (2,037) | **−0.034 (0.002)** | −32,344 (1,853) | −1,366 (3,396) |
| Placebo: every game | 0.002 | 0.002 (0.002) | 6,481 (4,728) | 0.002 (0.002) | 4,905 (4,810) | 11,386 (8,462) |
| Mirror: non-final games | −0.021 | −0.013 (0.002) | −24,498 (3,628) | 0.020 (0.002) | 37,249 (3,794) | 12,752 (6,558) |
| Pre-game rating, last game | 0.009 | 0.012 (0.002) | 11,769 (2,050) | 0.003 (0.002) | 2,458 (1,990) | 14,227 (3,540) |

- **The excess above R falls by about a third.** b goes from 0.047 to 0.032 (B from 44,613 to 30,978). In the main version the dip below R pulled the counterfactual down near R. With those bins excluded, the curve sits higher at d = 0 … 14, so less of the bump counts as excess. b is still 16 standard errors from 0.
- **The missing mass below R is about as large as the excess above it.** m = −0.034: 3.4% fewer sessions end at R−15 … R−1 than the curve predicts, which is 32,344 sessions. The net, −1,366 (SE 3,396), is not distinguishable from 0. So the sessions that end just above R are about as many as those missing just below it. That fits players who would have stopped just below R playing on until they cross it, rather than extra sessions ending at R. This balance comes out of the data; it isn't imposed.
- **Placebo.** Neither b nor m differs from 0 (0.002 and 0.002, SE 0.002).
- **Mirror.** The signs reverse: non-final games are scarce above R (b = −0.013) and plentiful below it (m = +0.020). Fewer players continue from just above R, and more continue from just below it.
- **Pre-game.** b is small (0.012) and m is 0.003 (SE 0.002).

**Sensitivity to the polynomial degree** (pooled, SE in brackets).

| Sample | p = 1: b / m | p = 3: b / m | p = 5: b / m |
|---|---|---|---|
| Main | 0.037 (0.002) / −0.041 (0.002) | 0.032 (0.002) / −0.034 (0.002) | 0.031 (0.002) / −0.032 (0.002) |
| Placebo | 0.004 (0.002) / 0.002 (0.002) | 0.002 (0.002) / 0.002 (0.002) | 0.001 (0.002) / 0.001 (0.002) |
| Mirror | −0.013 (0.002) / 0.024 (0.002) | −0.013 (0.002) / 0.020 (0.002) | −0.014 (0.002) / 0.017 (0.002) |
| Pre-game | 0.012 (0.002) / −0.005 (0.002) | 0.012 (0.002) / 0.003 (0.002) | 0.008 (0.002) / 0.007 (0.002) |

b now depends much less on the degree: 0.031–0.037 here, compared with 0.044–0.055 without the below dummies. With the dip excluded, a more flexible curve has nothing near R left to bend towards.

**By round number** (main sample, degree 3).

| R | b (SE) | m (SE) | Net (SE) |
|---|---|---|---|
| 600 | −0.002 (0.031) | −0.011 (0.033) | −33 (154) |
| 700 | −0.002 (0.021) | −0.033 (0.022) | −232 (260) |
| 800 | 0.023 (0.016) | −0.015 (0.015) | 156 (410) |
| 900 | 0.022 (0.013) | −0.020 (0.013) | 127 (633) |
| 1000 | 0.018 (0.010) | −0.028 (0.009) | −348 (734) |
| 1100 | 0.012 (0.009) | −0.020 (0.008) | −447 (854) |
| 1200 | 0.019 (0.008) | −0.008 (0.008) | 827 (987) |
| 1300 | 0.019 (0.007) | −0.014 (0.007) | 470 (1,070) |
| 1400 | 0.013 (0.007) | −0.025 (0.007) | −1,119 (1,134) |
| 1600 | 0.020 (0.007) | −0.029 (0.007) | −1,021 (1,236) |
| 1700 | 0.036 (0.007) | −0.024 (0.007) | 1,227 (1,154) |
| 1800 | 0.020 (0.007) | −0.052 (0.006) | −3,039 (1,101) |
| 1900 | 0.043 (0.008) | −0.042 (0.008) | 20 (1,101) |
| 2000 | 0.071 (0.009) | −0.059 (0.008) | 665 (895) |
| 2100 | 0.067 (0.011) | −0.049 (0.009) | 650 (764) |
| 2200 | 0.070 (0.013) | −0.072 (0.011) | −132 (608) |
| 2300 | 0.130 (0.018) | −0.075 (0.015) | 815 (482) |
| 2400 | 0.106 (0.023) | −0.152 (0.017) | −531 (343) |
| 2500 | 0.222 (0.036) | −0.103 (0.027) | 579 (280) |

- **m is negative at every R**, and its 95% CI excludes 0 at 1000, 1100, 1300, 1400 and every R from 1600 up.
- **b is smaller at every R** than without the below dummies, but it keeps the same pattern: about 1–2% below 1500, 2–4% from 1600 to 1900, about 7% from 2000 to 2200, and 11–22% from 2300 to 2500. Its 95% CI excludes 0 at 1200, 1300 and every R from 1600 up.
- **The net is within 2 SEs of 0 at every R except 1800** (−3,039, SE 1,101) and, just, 2500 (+579, SE 280).
- **2000 is still well above 1900** (0.071 vs 0.043), as in the main version (0.099 vs 0.062). It is about level with 2100 and 2200 (0.067, 0.070).

**By rating pool** (main sample, degree 3).

| Pool | b (SE) | m (SE) | Net (SE) |
|---|---|---|---|
| Bullet | 0.050 (0.004) | −0.047 (0.004) | 1,130 (1,889) |
| Blitz | 0.026 (0.003) | −0.034 (0.003) | −3,487 (2,495) |
| Rapid | 0.022 (0.005) | −0.022 (0.004) | 121 (1,643) |
| Classical | 0.055 (0.020) | 0.009 (0.019) | 565 (289) |

Ultrabullet has too few sessions to fit (7,764). Bullet still bunches the most, then blitz and rapid. Classical has no detectable missing mass below R.

## Caveats

- These are histogram comparisons with no controls. Controls go in the planned stop-hazard model, not here.
- The bins just below R (d ≈ −7…−1) are low in every version. The six-version tables above don't exclude them from the counterfactual fit; the `--below 15` section does, for the main version only.
- The 1500 window is left out.
- There are only 4 days of data.
