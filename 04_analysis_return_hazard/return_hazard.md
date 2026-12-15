# Fellowship project: return models (folder doc)

Separate from the thesis. This folder asks how long players stay away after a game near a round number R: time is in minutes, the event is the next game they start, and the question is whether that time depends on whether the game left the rating at or just above R or just below it. All three models are sharp RDs at R, with the same running variable as `../03_analysis_stop/stop_hazard.py` (d = post-game rating − nearest R), local linear fits, player FE and SEs clustered by player.

| Script | Model | Unit | Conditions on stopping? | Doc and results |
|---|---|---|---|---|
| `return_unconditional.py` | **Unconditional model** (main): 1[next game starts more than t later] | every game in the bandwidth | no | `return_unconditional.md` |
| `return_horizon.py` | **Horizon model:** back within 1 h, 6 h, 24 h; minutes away capped at 24 h | session end, followed at least h | yes | `return_horizon.md` |
| `return_hazard_by_bin.py` | **Hazard model:** hazard of coming back, one LPM per bin of time away | session end × bin, on the bin's risk set | yes | `return_hazard_by_bin.md` |
| `return_common.py` | Shared code, not a model: options, sample, RD fit, print and plot helpers | | | |

Other docs: `return_hazard_analysis.md` (shared method: survival setup, the RD, the selection problem, controls, estimation, parameters, limits) and `return_hazard_plan.md` (the original plan, and what's not done yet).

**Figures:** one folder per model, `figures/<script>/`, with suffix `_d04_gap10_bwBB` (plus `_pool` with `--event pool`). Each model has a bw 15 and a bw 25 version.

## Running

- **Input (all three):** `games/all_games_aug2026_d04.parquet` (every game, all time controls). Sessions come from `02_build_panel.py`'s `player_games` and `add_sessions`; `DAYS`, `DATA_START`, `DATA_END` and paths are read from that file.
- **Options (all three, in `return_common.py`):** `--gap` (quitting cutoff in minutes, default 10; the first bin and first t start there), `--bw` (bandwidth, default 15; 25 is the check), `--event` (`any`, default: next game in any pool; `pool`: next game in the same pool).
- **Time and memory (d04, 14 Dec 2026, after the memory fix in `return_hazard_analysis.md`):** `return_horizon.py` 33 s and 4.1 GB, `return_hazard_by_bin.py` 45 s and 4.7 GB, `return_unconditional.py` 162 s and 4.0 GB (before: 3–4 minutes and about 6.5 GB each). Not yet run on a month or on June–August.

## Sample (d04, quitting = break > 10 min; same in all three)

The drops are those of `stop_hazard.py`: tournament/arena/swiss (2,758,606 player-games), bot (99,612), correspondence (23,084), no rating change or result (75,698), sessions starting in the first 10 minutes of the data (69,402), last games ending in the final 10 minutes (20,883). That keeps 20,904,355 player-games, of which 18,875,807 are inside a window (1500 left out).
- **Spells** (horizon and hazard models): 6,311,780 session ends in a window, 86.9% with a later game in the data. 1,890,575 in the bandwidth at bw 15, 3,152,221 at bw 25.
- **Games** (unconditional model): 5,674,428 in the bandwidth at bw 15, 9,450,009 at bw 25.
- Each regression drops players with one observation in it. The model docs give the exact N for each regression.

## Main finding

**The extra stops at a round number are real stops, not short breaks** (unconditional model). Landing at or just above R raises the probability of stopping by 4.5 pp (bw 15; the stop hazard's τ, reproduced exactly). Of those extra stoppers:

| Still away after | Extra stoppers at R, bw 15 | Share | bw 25 share | Ordinary stoppers just below R |
|---|---|---|---|---|
| 1 h | +3.4 pp | 76% | 75% | 69% |
| 6 h | +1.9 pp | 43% | 42% | 34% |
| 24 h | +0.5 pp | 11% | 11% | 8% |

At every t, the extra stoppers at R are more likely than ordinary stoppers to still be away. So stopping at a round number tends to end play for the day. At bw 25 every jump is 10–13% smaller, because straight lines over a wider window can't follow the sharp changes right at R, but the shares still away are unchanged.

**Among players who stopped, those who stopped just above R come back slightly later** (horizon and hazard models; these describe the stoppers, see `return_hazard_analysis.md`):
- 1.1 pp less likely to be back within 1 h (base 32%) and within 6 h (base 65%), 0.5 pp less within 24 h, and about 12 minutes longer away in the first 24 hours. At bw 25: −0.9, −1.0 and −0.5 pp, and 12 minutes.
- The hazard of coming back is 3–5% lower in each bin of the first hour, about the same at 1–2 h, and 1–2% lower at 2–24 h, at both bandwidths. No bin has a higher hazard above R.
- If the extra stoppers at R were taking short breaks, stoppers above R would come back *sooner*. They come back slightly later, which points the same way as the unconditional model.

## Not done yet

- `--gap 30` and `--gap 60`, and `--event pool` (coming back to the same rating pool).
- A local quadratic as a check on the straight lines.
- The cloglog and stratified Cox checks of the hazard model (`return_hazard_plan.md`, Model 2).
- Mechanism splits: crossed R upward in the last game vs was already above it; stopped just below R after a failed push.
- Whether players who stopped one win short of R come back sooner (the slope just below R in the horizon figure).
