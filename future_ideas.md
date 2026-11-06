# Future ideas (fellowship project)

Robustness checks and extensions that aren't done yet.

## Definition of quitting
The main analysis treats a break of **more than 10 minutes** as quitting (`QUIT_GAP_MIN` in `02_analysis/bunching.py`). Other cutoffs to check:
- ~~a break of more than 30 minutes~~ done (`--gap 30`, `02_analysis/bunching_results.md`);
- ~~a break of more than 60 minutes~~ done (`--gap 60`);
- the last game of the (UTC or local) day.

## Bunching method
- ~~**Missing mass below R.**~~ Done: `--below 15` gives R−15 to R−1 their own dummies (`02_analysis/bunching_results.md`). b falls to 0.032, the missing mass is m = −0.034, and the net is about 0. Still to do: run it for the other cutoffs and widths, and try other below-window sizes.
- **Integration constraint.** Impose that the excess above R equals the missing mass below it (Kleven, 2016), instead of only checking that the net is about 0.
- **Width of the bins of interest.** R to R+9 is done (`--width 10`, `02_analysis/bunching_results.md`). Still to try: R to R+19.
- **Window and degree.** Try other window widths around R and a range of polynomial degrees.
- **Rounder numbers.** Compare 1000s, 500s and other 100s.

## Sample
- **New accounts / provisional ratings.** Instead of leaving out the whole 1500 window, identify new accounts (number of games played, or very large rating changes) and drop only those games. That would bring the most important round number back in.
- **Pools separately.** The pooled estimate stacks bullet, blitz and rapid. Run the per-pool estimate with each pool's own figures.
- **More days of data.**

## Design
- ~~**Stop hazard with player fixed effects.**~~ Done: `02_analysis/stop_hazard.py` (results in `02_analysis/stop_hazard_results.md`). Its own checks and extensions are listed in `future_checks.md`.
