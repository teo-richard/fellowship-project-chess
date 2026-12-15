# 00_sessions: the session file

`sessions.py` builds one file that every analysis in this project reads: each player-game of every time control, with its session, rating pool and rating change.

## Why

Each analysis used to rebuild every player's whole history itself, with the thesis's `player_games` + `add_sessions` on all games and a join of the rating changes. On d04 that takes about 1 minute and 5–6 GB per script. On the June–August data (about 23 times d04) it would take about 120 GB per script, which is too much for the shared server. This step does the work once, one chunk of players at a time, and keeps only the columns the analyses use.

## What it does

- **Unit:** one row per player per game, all time controls. Nothing is dropped; each analysis applies its own sample drops afterwards, as before.
- **Sessions:** the thesis's definition (`02_build_panel.py`'s `add_sessions`). A break longer than `--gap` minutes between the end of one game and the start of the player's next game starts a new session. Each break has its own file, because the analyses take `--gap` as an option.
- **Chunks:** players are split as in the thesis's panel build (hash of the lowercased name; `PANEL_CHUNKS`, 1 for d04 and 16 for the daily files), so all of a player's games are in one chunk. Each chunk is written to its own part file. A run that stops is continued by running the same command again; finished parts are kept.
- **IDs:** `player_id` and `session_id` are labels. They are numbered within a chunk and continued across chunks, so they are unique in the file.

## Columns

| Column | Meaning |
|---|---|
| `player_id`, `session_id` | labels, unique across the file |
| `game_in_session`, `session_n_games` | position of the game in its session, and the session's length |
| `start_utc`, `end_utc` | start of the game and its estimated end |
| `session_start`, `session_end` | first start and last end in the session |
| `time_control` | `base+inc` in seconds (`-` = correspondence) |
| `pool` | Lichess rating pool of the time control |
| `score` | 1 / 0.5 / 0; empty if the game has no result |
| `own_elo` | rating before the game |
| `rating_diff` | the player's rating change; post-game rating = `own_elo + rating_diff` |
| `is_tournament`, `is_bot`, `opp_is_bot` | flags used by the sample drops |

## Input, output, usage

- **Input:** the thesis's games (`ALL_GAMES` of `02_build_panel.py`): d04 by default, the June–August daily files with `PANEL_SAMPLE=daily`. `PANEL_START` and `PANEL_END` pick a shorter range.
- **Output:** `00_sessions/data/sessions_<DATA_TAG>_gap<G>/part_*.parquet`, plus `done.json` once every part is written. The folder is not in git.
- **Usage:** `uv run "zz_FELLOWSHIP PROJECT/00_sessions/sessions.py" --gap 10 30`. The analyses call `sessions.load(gap, columns)`, which builds a missing file first, so on the laptop nothing needs to be run by hand. On the server, build the file ahead, and don't start two analyses at once while it is missing (both would build it).

**Run time and peak memory (11 Dec 2026).** Every script that imports `sessions.py` prints `Run took … s; peak memory … GB` as its last line, also when it stops with an error. The build prints the peak after each part as well. These lines are what the one-month test on the server is read from.

## Results (d04, laptop, 8 Dec 2026)

| Break | Player-games | Players | Sessions | Time | Peak memory | Size |
|---|---|---|---|---|---|---|
| 10 min | 23,951,640 | 1,024,941 | 7,494,285 | 62 s | 6.1 GB | 372 MB |
| 30 min | 23,951,640 | 1,024,941 | 6,186,568 | 57 s | 6.5 GB | 378 MB |

**Check against the old code.** The sample each script builds was compared with the one the script built before this change (old code from git, same d04 data), column by column and row by row: `bunching.py`, `stop_hazard.py`, `stop_hazard_split.py`, `return_common.py` (`--event any` and `pool`), `pushing_common.py` (breaks of 10 and 30 minutes) and `time_control_mixing.py`. All 23,951,640 rows are identical in every column the scripts use. `stop_hazard.py` was then run in full: the same counts and estimates (τ = 0.0451, SE 0.0008) and a byte-identical figure.

**Check of the chunks.** d04 built in 3 chunks has the same 23,951,640 rows as the one-piece file, and the same players and sessions (1,024,941 and 7,494,285); only the ID labels differ.

## Results (June 2026, server, 11 Dec 2026)

One month as a timing test (`PANEL_START=2026-06-01`, `PANEL_END=2026-06-30`, `MAX_CORES=2`, 16 chunks):

| Break | Player-games | Players | Sessions | Time | Peak memory | Size |
|---|---|---|---|---|---|---|
| 10 min | 172,966,656 | 1,927,082 | 56,535,525 | 744 s (about 47 s per chunk) | 9.7 GB | about 2.5 GB |

June is 7.2 times d04 in player-games. One chunk of 16 holds about 10.8 million player-games, so building takes about 0.9 GB per million player-games in a chunk.

## June–August (not run yet; estimates scaled from the June test)

- **Size:** 535,368,148 player-games, 3.1 times June, so about 8 GB per break.
- **Memory to build:** each of the 16 chunks is 3.1 times June's, so about 25–30 GB (not the 8–9 GB guessed before the June test). About 40 minutes at 2 cores.
- **Memory to analyse:** an analysis that loads the whole stop-hazard sample peaked at 37.8 GB on June (`elasticity_time_depth.py --pool-dips`), nearly all of it the loaded table and its sample drops, so about 115–130 GB for June–August. That is below the server's 256 GB guide but not well below it; filtering while the file is read (before `collect`) would cut it and isn't done yet.
- **Regressions on the whole design matrix don't scale.** `stop_hazard.py` with statsmodels took 135.4 GB on June (see `../03_analysis_stop/stop_hazard.md`); it now adds up X'X in blocks. `04_analysis_return_hazard/return_common.py` does the same since 14 Dec 2026, and reads the session file one part at a time with `sessions.parts(gap)` (each part holds every game of a chunk of players); it hasn't been timed on a month yet.
