# Presentation

A beamer deck (16:9) for presenting the fellowship project's findings. For now it's a skeleton: the structure, the stop-hazard equation and one figure per analysis are in place. Every number still to fill in shows as a red **[TBD]** on the slide.

## Build

```
cd "zz_FELLOWSHIP PROJECT/07_presentation" && latexmk
```

The PDF goes to `build/main.pdf` (44 pages including section dividers). `build/` is git-ignored (`.gitignore` in this folder). `latexmk -c` removes the auxiliary files.

## Files

- `main.tex`: title page, outline, and one `\input` per section. Comment out an `\input` to drop that section.
- `preamble.tex`: theme (plain beamer, UCD blue, same as the thesis deck), packages (`booktabs`, `siunitx`, `threeparttable`, `array`, `multirow`) and macros:
  - `\TBD` or `\TBD[text]`: red placeholder
  - `\Rpost`, `\dR`, `\stopig`: post-game rating, distance to the nearest R, stop indicator
  - `\fig{name}`: a figure sized to fit under a frame title with room for a note
  - `\fignote{...}`: small grey note under a figure
- `sections/`: one file per section: motivation, data (with the 1500 hole), bunching (`02`), stop hazard (`03`), return (`04`), pushing (`05`), elasticity (`06`), conclusion (summary table, next steps), appendix (backup slides after `\appendix`, not counted in the main slide numbers).
- `figures/`: figures made just for the deck. Figures in every analysis folder's `figures/` (and its per-model subfolders) can be used by file name without copying (`\graphicspath` in the preamble). Add a line there when a new figure subfolder appears.

## Status

The figures in the deck are the d04 versions (1–4 August 2026, 10-minute cutoff, main bandwidths). The data slide's counts are filled in from `02_analysis_bunching/bunching.md` (23,951,640 player-games, 1,024,941 players, 7,494,285 sessions before drops; 7,042,659 sessions after). The data section's figures are the all-pools versions from `01_eda/rating_plots_all_pools.py` (the bunching sample, 7.04M sessions): the 10-point histogram and the last two digits. The other [TBD] cells and the literature slide still need filling in. The stop-hazard equation on its slide is a sketch; check it against `03_analysis_stop/stop_hazard_analysis.md`.

The stop-hazard split slides use **bw 25** (`stop_hazard_split_d04_gap10_bw25`, δ = −0.95 pp, τ = +0.66 pp, θ₋₃ = −2.2 pp, θ₁ = +2.0 pp), the version `03_analysis_stop/stop_hazard_split.md` recommends, since at bw 15 the far region still holds part of the dip.

**Notation in the equations:** i = player, g = game (the `\Rpost`, `\dR`, `\stopig` macros), λ_{n(g)} = dummies for the game's number in the session, X′π = the controls and their coefficients, u = the error term (ε is kept for elasticities), s = a spell (return horizon), e = an episode (persistence).

**θ_k means a different thing in each section**, and each slide that uses it says which: in the stop-hazard split it is the stop rate at d = k minus the counterfactual (the dip / excess); in pushing depth it is the win − loss difference at d = k; in the elasticity section it is the dip at d = k at the average game length, as in the split, and φ_k is its change per unit of m̃. The elasticity scripts, docs, saved results (`results/*.npz` coefficient names `theta[k]`, `phi[k]`) and figures in `06_analysis_elasticity/` use the same labels.

The elasticity section (`sections/07_elasticity.tex`) is filled in: the price and the two measures, the point elasticity (equation, the within-pool coefficient figure, the support figure with dip(0) and the slope), the arc elasticity (midpoint formula with the bullet 1+0 → 2+1 worked example), the point-vs-arc figure from `elasticity_arc.py`, a table of point and arc elasticities, and takeaways. Its row of the conclusion's summary table is filled in too. The table's per-pool point elasticities come from the `--pool-slopes` fits (each pool its own price slope), as `06_analysis_elasticity/elasticity.md` recommends: dip bullet −0.52 (0.19), blitz −0.80 (0.26), rapid +1.15 (0.82), pooled −0.41 (0.18), equal slopes p = 0.047; persistence bullet −0.55 (0.18), blitz −0.98 (0.35), rapid −1.25 (0.78), pooled −0.87 (0.21), p = 0.92. The one-slope headline (−0.55 dip, −0.83 persistence) stays on the first row. The point-elasticity slide (since 2 Dec 2026) shows the slope-per-pool fit (`--pool-slopes` in both scripts), written with bullet as the reference, as the script fits it: shared θ_k and φ_k (bullet's dip and slope at d = k) plus each other pool's differences ψ_{p,k} (dip) and φ_{p,k} (slope), counterfactual f_p(d) + m̃ f_{m,p}(d) + κ_p m̃ (one bullet says why it must move with price); ε_p(0) = Σ(φ_k + φ_{p,k})/Σ(θ_k + ψ_{p,k}) (only the value at m̃ = 0 is shown, to fit; the bullet on where the slope comes from moved to the takeaways' caveats), averaged over pools as the ratio of the game-weighted slope to the game-weighted dip; persistence β + β_p, β_m + β_{m,p}. That slide's bullets are `\footnotesize` to fit. The table lists the per-pool point elasticities, their average over pools, the equal-slopes test and then the one-slope fit (φ_{p,k} = 0). The support figure slide ("read off the line", one slope) was removed from the deck. The takeaways lead with the slope-per-pool numbers (averaged over pools: dip −0.41 (0.18), persistence −0.87 (0.21)), then bullet and blitz vs rapid, one slope vs a slope per pool (−0.55 only as the one-slope comparison), and the net-of-benchmark numbers (dip −0.66 stop scale, −0.29 continue scale, slope per pool; persistence −0.57 and −0.87, one slope, since its per-pool benchmarks weren't computed). All numbers checked against `06_analysis_elasticity/results/*.npz` on 2 Dec 2026.

The return section (`sections/05_return.tex`) has four slides: the horizon model (spec and findings, `return_within_by_d` figure; only stoppers, so descriptive) and the unconditional model (spec and findings, `return_unconditional_by_t` figure; every game, the causal version: +3.4 pp not back within 1 h, 76 / 43 / 11% of the extra stops still going after 1 / 6 / 24 h). All bw 15.

The pushing section (`sections/06_pushing.tex`) has a specification slide before each figure: depth (the per-d dummies φ_k and θ_k, the win/loss counterfactuals f and f_S, common support down to d = −7, Σθ as the reported difference; S is win vs loss, a successful/failed push only below R, while at or above R wins mix crossers with players already above and every loss started above R) and persistence (episodes, Real vs placebo R + 50, β, gap and entry dummies, the cubic in T). After the depth figure, a slide "Depth: wins vs losses in levels" gives the raw stop rates after a win and after a loss far from R, just below and just above R (gaps −5.5, −6.4, −4.5 pp): wins stop less everywhere, and the figure's above-R bump is the gap narrowing, not winners stopping more. The two findings slides still have [TBD] notes.

The one LaTeX warning (`Token not allowed in a PDF string … \translate`) comes from beamer's `\appendix` and is harmless.

The conclusion (`sections/08_conclusion.tex`, filled in 2 Dec 2026): the summary table has one headline per analysis, taken from `overall_results.md` and the section slides (bunching +3.2% / −3.4% with the dip excluded; stop hazard +4.5 pp, δ = −0.95 pp, τ = +0.66 pp at ±25; return 76% / 43% still away after 1 h / 6 h vs 69% / 34%; pushing −0.88 vs −0.33 pp per point, +1.1 pp persistence; elasticity −0.41 and −0.87 with a slope per pool), and a one-line interpretation (round ratings act as goals). Next steps: the structural stopping model, bringing back 1500, more days, 30/60-minute breaks for 03–06 and a switcher-only price slope, other prices (README's list).

The point-vs-arc figure (`elasticity_arc_d04_gap10_bw25_x25.png`) was redrawn on 2 Dec 2026 (`elasticity_arc.py --reuse`, no refit) so its grey lines are each pool's own line from the `--pool-slopes` fits, matching the specification slide; the diamonds now give the table's per-pool point elasticities (dip −0.52, −0.80, +1.15; persistence −0.55, −0.98, −1.25). Its note on the slide says so.
