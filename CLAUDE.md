# CLAUDE.md (fellowship project)

**Separate from the thesis.** This project asks whether Lichess players end a session at round ratings (1500, 1600, ...): do session-ending ratings bunch just above multiples of 100? It lives in the thesis workspace only so it can reuse the thesis's cleaned 10+0 data. Keep its scripts, figures and docs inside this folder.

## Rules
- Read data from the thesis (`../data/`, `../games/`) but never write there and never overwrite those files. If this project needs a changed panel, write it inside this folder.
- Read `DAYS` and file paths from `../01_download_and_build/02_build_panel.py` with `importlib` (see `02_eda/rating_plots.py`) instead of hard-coding them.
- The thesis rules about surprise (XGBoost vs Elo, no current-game surprise) are about the thesis's think-time regressions. They don't apply here unless surprise is used.
- **The main outcome is the post-game rating** = `own_elo` + that game's `white_rating_diff` / `black_rating_diff` (from `games/all_games_*.parquet`). `own_elo` is the rating *before* the game.
- **Ratings belong to a time control.** 10+0 is the Lichess rapid pool. A session's last game can be in a different time control (blitz, bullet), and then its rating isn't comparable. Say which sessions are kept, and why.
- **The 1500 hole.** The thesis panel drops every game where either player was rated exactly 1500 (new-account rule in `02_build_panel.py`'s `REMOVE_ROWS`). That leaves an artificial hole at 1500, the most important round number here. Mention it in every result, and exclude the 1500 window or rebuild from the raw games before you estimate bunching.
- Every folder has a markdown doc (e.g. `02_eda/eda.md`). When adding or changing a script, update its folder's doc: what it does, input/output, sample, why, and results with real numbers from the run. Keep `project_overview.md` (written for an advisor) up to date when the method or the main results change.

## Conventions
- Same as the thesis: Python 3.13, `uv run "zz_FELLOWSHIP PROJECT/<path>"` from the thesis root, `polars` for data, and `statsmodels` / `linearmodels` for regressions. Standard errors are clustered by player unless told otherwise.
- Each script starts with a docstring giving the question, the equation (if any), the input and the usage line.
- Plots reuse the thesis style (`../02_eda/plot_style.py`) and save to this project's own figure folders (`02_eda/figures/`; `02_analysis/bunching_figures/` holds only bunching figures, with the `--below` version in `bunching_figures/belowV/`, `02_analysis/hazard_figures/` only hazard figures).

## Layout
- `02_eda/`: exploratory figures (`rating_plots.py`: every rating plot, i.e. the rating in a session's last game and the last two digits of ratings; `time_control_mixing.py`: printed tables). Doc: `02_eda/eda.md`.
- `02_analysis/`: estimates. Folder doc: `02_analysis/analysis.md`.
  - `bunching.py`: bunching of session-ending ratings above round numbers, all time controls. Options `--gap` (quitting cutoff, minutes), `--width` (bins of interest R … R+width−1) and `--below` (also give R−below … R−1 their own dummies and report the missing mass there; 0 = off). Figures in `02_analysis/bunching_figures/`. Docs: `02_analysis/bunching_analysis.md` (method and parameters), `02_analysis/bunching_results.md` (results across cutoffs and widths).
  - `stop_hazard.py`: discrete-time hazard of stopping after each game, an RD in the post-game rating at R with player FE. Options `--gap` and `--bw` (bandwidth). Figures in `02_analysis/hazard_figures/`. Docs: `02_analysis/stop_hazard_analysis.md` (method), `02_analysis/stop_hazard_results.md` (results).
- `future_ideas.md`: robustness checks and extensions not done yet (e.g. other quitting cutoffs).
- `future_checks.md`: checks and extensions for the stop-hazard model not done yet.
- `project_overview.md`: the whole project explained for an advisor.
