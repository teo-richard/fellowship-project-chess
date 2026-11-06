# How the stop-hazard analysis works

This note explains the method in `stop_hazard.py`: what it estimates, how, and why each parameter has the value it does. Results are in `stop_hazard_results.md`. Checks and extensions not done yet are in `../future_checks.md`.

## The idea

The bunching estimate (`bunching_analysis.md`) looks at the **stock** of sessions that end at each rating. It shows that too many end just above a round number R. The hazard model looks at the **flow** instead. After every game, a player either plays again or stops. We ask whether the probability of stopping jumps when the game has just put the player's rating at or above R.

This has two advantages over the bunching histogram:
- **It uses every game**, not just the last one in each session. A game that a player continued from is information too.
- **It compares a player with themselves.** Player fixed effects remove differences in how often different people stop. The question becomes: is *this* player more likely to stop when they land at R+3 than when they land at R−3?

## Survival setup: a discrete-time hazard

| Survival concept | Here |
|---|---|
| Spell | A session: a run of one player's games, in any time control, with no break longer than `QUIT_GAP_MIN` = 10 minutes between one game's end and the next game's start (same sessions as `bunching.py`, built by `02_build_panel.py`'s `player_games` and `add_sessions`) |
| Time | The game's position in the session (`game_in_session`) = 1, 2, 3, … |
| Event | `stop` = 1 if game j is the session's last game (the next game starts more than 10 minutes after it ends) |
| Risk set at j | Every session that is still going at game j |
| Right censoring | The session's last game ends within 10 minutes of the end of the data, so we can't see whether the player came back |
| Left truncation | The session starts within 10 minutes of the start of the data, so earlier games may be missing and `game_in_session` may be wrong |

Time is counted in games, not minutes. Players decide whether to stop *between* games, so each game is one chance to stop. With discrete time, the hazard h(j) = P(stop after game j | still playing at j) is just the mean of `stop` over the risk set. So a regression of `stop` on covariates, run over every player-game, is a hazard model. This is the standard discrete-time survival model (Allison, 1982; Jenkins, 1995). It also lets us use player fixed effects and clustered SEs, which a Cox model can't easily do with a million players.

## The equation

Each post-game rating is assigned to its nearest round number R, and d = post-game rating − R, as in the bunching. The main specification is a **regression discontinuity in the post-game rating at R**, estimated as a linear probability model:

$$
\begin{aligned}
\text{stop}_{ij} = {} & \alpha_i + \lambda_{g(j)} + \tau \, \mathbf{1}[d_{ij} \ge 0] + \beta_1 d_{ij} + \beta_2 \, \mathbf{1}[d_{ij} \ge 0] \, d_{ij} \\
& + \text{result}_{ij} + \text{pool}_{ij} + R_{ij} + \varepsilon_{ij}, \qquad -15 \le d_{ij} \le 14
\end{aligned}
$$

- $\alpha_i$: a player fixed effect.
- $\lambda_{g(j)}$: dummies for the game number in the session (1, 2, …, 19, 20+). These are the **baseline hazard**: the probability of stopping changes as a session goes on, and these dummies let it change freely.
- $\tau$: the jump in the probability of stopping at R. This is the main number. It is also reported as a share of the stop rate just below R.
- $\beta_1, \beta_2$: a separate linear slope in d on each side of R (local linear RD). d is divided by the bandwidth in the code, so the slopes are per 15 points.
- $\text{result}_{ij}$: dummies for draw and loss, with win as the reference.
- $\text{pool}_{ij}$: rating-pool dummies (bullet, blitz, rapid, classical, ultrabullet).
- $R_{ij}$: round-number dummies, so a different stop rate at 2300 than at 900 can't show up as a jump.

The script reports three columns, so the reader can see what each block of controls does to τ:
1. game-number dummies only;
2. adding result, pool and R dummies;
3. adding the player fixed effect (**main**).

### Why this identifies the effect of reaching R

- **Players can't choose their exact rating.** One game moves a rating by about 5–10 points, in a direction set by the result. So whether a game ends at R+2 or R−2 is close to random: it depends on the opponent's rating and on a few points of rating change. That's the RD's key condition: no precise control over the running variable at the cutoff.
- **The density check has already been done.** The bunching placebo shows that post-game ratings after *every* game don't pile up above R (b = 0.002, `analysis.md`). So the running variable is smooth at the cutoff, and the jump in the hazard doesn't come from a change in who lands just above R.
- **Composition is smooth at R.** A player at d = +1 either won from just below R or lost a little from above it. A player at d = −1 either won from further below or lost from just above. The mix of wins and losses changes smoothly with d. The result dummies control for whatever difference remains.

### Why a linear probability model with player FE

A logit with a million player dummies suffers from the incidental-parameters problem: each player has only a few games, so the player effects are poorly estimated and that biases τ. A linear probability model with fixed effects doesn't have that problem, and τ reads directly as a change in probability. The stop rate in the bandwidth is around 0.31–0.35, well inside (0, 1), where the LPM approximates a nonlinear model well. A conditional logit or cloglog is listed as a check in `../future_checks.md`.

## How it is computed

- **Player fixed effect.** It's absorbed by subtracting each player's mean from `stop` and from every regressor, then running OLS on the demeaned data (Frisch–Waugh–Lovell). This is the same estimator as `linearmodels`' `AbsorbingLS` with the player absorbed, but it uses far less memory with 5.5 million rows. **Check:** on a 5% sample of players (`player_id` divisible by 20; 279,002 games), demeaning plus `statsmodels` OLS and `AbsorbingLS` give the same τ (0.046457 in both) and the same clustered SE (0.003376 vs 0.003376).
- **Singletons.** Players with only one game in the bandwidth contribute nothing once their mean is removed. They are dropped from all three columns so that every column uses the same sample (127,904 games).
- **Standard errors** are clustered by player (`statsmodels` `cov_type="cluster"`). Every player is in a single cluster, so the fixed effects are nested in the clusters. The usual small-sample correction then doesn't count them, which is what `reghdfe` and `AbsorbingLS` do too.

## Parameters and why

| Parameter | Value | Why |
|---|---|---|
| Quit gap | 10 minutes (`--gap`) | Same session rule as the thesis and the main bunching estimate. Output file names carry `gapNN`. |
| Bandwidth | d = −15 … 14 (`--bw 15`) | Equal to the bunching's bins of interest (R to R+14). A winning game almost always lands within 15 points of where it started (median win +6, 90th percentile +9), so this covers the players who just crossed R and the players who just missed it. Other bandwidths are a check (`../future_checks.md`). Output file names carry `bwBB`. |
| Functional form in d | Linear on each side, uniform kernel | Local linear is the standard RD choice (Gelman & Imbens, 2019, warn against high-order polynomials). With 30 integer values of d, a uniform kernel keeps it simple. |
| Window, round numbers | R−50 … R+49; R = 600, …, 2500, without 1500 | Same as `bunching.py`. 1500 is left out because new accounts start there, so the whole 1450–1549 window is never used. |
| Game-number dummies | 1 … 19 and 20+ | Few sessions last more than 20 games, so those are pooled into one group. |
| Rating | Post-game, in the game's own pool | The number the player sees when deciding whether to play again (`CLAUDE.md`). |

## Sample

Every rated Lichess game from 1–4 August 2026 (`games/all_games_aug2026_d04.parquet`), in every time control. Sessions are built from **all** games first, so a tournament game still counts as part of a session and in `game_in_session`. Then player-games are dropped, in this order, if:

1. the game is a **tournament, arena or swiss** game, because the event decides when the next game starts;
2. a **bot** played;
3. it's **correspondence**, which has no real session;
4. there's **no rating change or result**, so there's no post-game rating;
5. the session **starts within 10 minutes of the start of the data** (left truncation): the player may have been playing before midnight, so the game numbers are wrong (all of that session's games are dropped);
6. it is the session's **last game and ends within 10 minutes of the end of the data** (right censoring): we don't know if the player stopped. The session's earlier games stay in, because we do see that the player continued after them.

Then each game is kept if its post-game rating is inside one of the 19 windows and its pool is one of the five rated pools, and finally if −15 ≤ d ≤ 14.

**How this sample differs from the bunching sample.** `bunching.py` drops a *session* based on its last game. Here the unit is a game, so each game is dropped on its own characteristics. The left-truncation drop is new here, because the hazard model uses the game number and the bunching doesn't.

**Ratings and pools.** A session can mix pools (for example blitz, then rapid). The rating used for each game is in that game's pool. If the next game is in a different pool, the player still continued the session, so `stop` = 0.

## Output

- Printed tables: sample drops, stop rates on each side of R, the three RD columns, the result and game-number coefficients.
- `hazard_figures/stop_hazard_by_d_d04_gap10_bw15.png`: the stop rate at each d over the full window (−50 … 49), raw and within player (the player's mean removed and the overall mean added back), with linear fits on each side within the bandwidth. This is the hazard version of the bunching figure.

The script takes about 3 minutes and peaks at about 6.5 GB of memory.

## Limitations of this first version

- **Both sides of R are affected.** The figure shows the stop rate *dipping* from about d = −8 to −1: players within one win of R keep playing. The local-linear fit on the left follows that dip. So τ compares just above R with a just-below that is itself pushed down. It measures the gap between "just reached R" and "almost there", not the excess over a world without round numbers. A donut or a counterfactual fitted outside ±15 would split the two (`../future_checks.md`).
- **Dynamic selection.** Players who are still in a session at game 10 are a selected group. The game-number dummies and the player fixed effect absorb most of this, but not differences that change within a player over the day.
- **No heterogeneity yet.** τ is pooled over round numbers and pools. Per-R and per-pool estimates are in `../future_checks.md`.
- **4 days of data** and one quitting rule.

## References

- Allison, P. D. (1982). Discrete-time methods for the analysis of event histories. *Sociological Methodology*, 13, 61–98.
- Gelman, A., & Imbens, G. (2019). Why high-order polynomials should not be used in regression discontinuity designs. *Journal of Business & Economic Statistics*, 37(3), 447–456.
- Jenkins, S. P. (1995). Easy estimation methods for discrete-time duration models. *Oxford Bulletin of Economics and Statistics*, 57(1), 129–138.
