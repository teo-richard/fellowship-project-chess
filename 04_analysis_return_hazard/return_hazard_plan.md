# Return hazard: how long do players stay away after a session?

Plan for a second hazard model. `../03_analysis_stop/stop_hazard.py` asks **whether** a player stops after a game. This one asks **how long they stay away** once they've stopped. Time runs in minutes from the end of a session's last game, and the event is **the next game the player starts**. **Status (6 Nov 2026):** three models are done, each in its own script: Model 1 below is the **hazard model** (`return_hazard_by_bin.py`, fit one bin at a time, so the player effect differs by bin), Model 3 is the **horizon model** (`return_horizon.py`) and the unconditional version is the **unconditional model** (`return_unconditional.py`). Shared code: `return_common.py`. Docs: `return_hazard.md` (folder doc), one doc per model (`return_horizon.md`, `return_hazard_by_bin.md`, `return_unconditional.md`, each at bw 15 and bw 25), `return_hazard_analysis.md` (shared method). Model 2 (Cox) would be a check of the hazard model. Not done yet: the cloglog and Cox checks, `--gap 30/60`, `--event pool`, and the mechanism splits.

## Why

1. **Is stopping at R a real stop or a break?** With a 10-minute cutoff, a "stop" can be a coffee break. If players who stop just above R stay away longer than players who stop just below it, reaching R ends the playing, and the jump τ in `stop_hazard_results.md` is not an artefact of the session definition. This is a sharper check than rerunning with 30- and 60-minute cutoffs, because it uses the whole distribution of time away.
2. **Goal reached vs goal missed.** If R is a goal, a player who reached it should be satisfied and come back later, and a player who stopped just short of it might come back sooner to try again ("chasing across sessions"). The dip below R in the stop hazard shows chasing *within* a session. This would show whether it carries over to the next session.
3. **An input to the dynamic model** (`../looking_at_utility_ideas.md`, Part A). There the value of stopping, U(r), is a one-off payoff. If the time until the next session depends on where the session ended, the stopping payoff has a continuation value, and the model needs it.

## Feasibility (d04, 10-minute cutoff, every session in every time control, before the sample drops)

| | |
|---|---|
| Sessions (= spells away) | 7,494,285 |
| Next game seen before the data ends (5 Aug 00:00 UTC) | 86.3% |
| Time away (observed returns): p10 / p25 / median / p75 / p90 | 17 / 38 / 126 / 523 / 1,182 min |
| Returned within 1 h / 3 h / 6 h / 12 h / 24 h (among spells we can follow that long) | 30.0% / 50.1% / 61.3% / 72.3% / 86.7% |
| Spells we can follow for 24 h / 48 h | 5.53M / 3.60M |

So most returns are seen, the gaps cover a wide range (minutes to a day), and right censoring is real but can be handled. Every spell starts at 10 minutes by construction: a shorter break would not have ended the session.

## Design

**Unit:** a spell = the time between the end of a session's last game and the start of the player's next game.
- **Duration T:** minutes from `end_utc` of the last game to `start_utc` of the next game. T > cutoff by construction, so the hazard starts at 10 minutes (or 30 or 60).
- **Event:** the next game starts. Main version: any game in any pool (coming back to play at all). Variants: the next game in the **same pool** (coming back to the rating that was at R), and the next **rated non-tournament** game.
- **Censoring:** a spell with no later game is censored at the end of the data (`DATA_END`); its time at risk is `DATA_END − end_utc`. The start of the spell is always observed, so left truncation only matters through the session drops already in `stop_hazard.py`.

**Running variable and sample:** the same as the stop hazard, so the two can be read together. d = post-game rating of the session's **last** game − nearest R, for R = 600 … 2500 without 1500 (the 1500 hole stays out). Main bandwidth d = −15 … 14, with the same drops (tournament, bot, correspondence, no rating change, left-censored sessions).

### Model 1 (main): discrete-time hazard with an RD at R

Cut time away at 10, 20, 30, 60, 90 and 120 minutes, 6 h and 24 h, so the bins k are 10–20, 20–30, 30–60, 60–90 and 90–120 min, 2–6 h, 6–24 h and 24 h+ (8 bins; the first starts at the quitting cutoff). The bins are short where most returns happen (a quarter of returns come within 38 minutes) and wide where they thin out. Expand each spell into one row per bin it survives to (the person-period file). In bin k:

$$
\text{return}_{ik} = \alpha_i + \mu_k + \mu_k \times \left( \tau_0 \, \mathbf{1}[d \ge 0] + \beta_1 d + \beta_2 \, \mathbf{1}[d \ge 0]\, d \right) + \text{hour-of-day} \times \text{weekday of the session end} + \text{result of the last game} + \text{pool} + R + \text{session length (games, minutes)} + e_{ik}
$$

- $\tau_k$: the jump at R in the probability of coming back in bin k, given away until then. With 8 bins, each $\tau_k$ can be reported on its own: under 30 min reads as a break, 30–120 min as a pause, 2–24 h as stopping for the day, and 24 h+ as staying away longer.
- **Player FE:** the same player, after sessions that ended just above vs just below R. Many players have several spells in 4 days, so this is feasible.
- LPM as in the stop hazard, with a **cloglog** version without player FE as the check. A cloglog on time bins is the discrete form of a proportional-hazards model.
- SEs clustered by player.

Size: about 2.2M sessions in the bandwidth × about 5 bins on average (most spells reach the 30–60 min bin, about 40% reach 6–24 h) ≈ 11M rows. That fits, as the stop hazard's 5.5M rows did with all the dummies.

### Model 2: stratified Cox model (check)

Cox proportional hazards on the spell in minutes, **stratified by player** (each player has their own baseline hazard, the Cox version of player FE), with 1[d ≥ 0], d, 1[d ≥ 0] × d and the same controls. One number: the hazard ratio of coming back at R. Test proportional hazards (Schoenfeld residuals, or τ by time bin from Model 1). If the ratio changes over time, Model 1 is the main result. `lifelines` handles this on a sample of players. Fitting it on all 2M spells may be slow.

### Model 3: simple fixed-horizon versions (for the figure and the overview)

Among spells we can follow for h hours, the share that come back within h, for h = 1, 6, 24, by d from −50 to 49. This is the same kind of figure as `stop_hazard_by_d_*.png` and the same RD with player FE. Also the **restricted mean time away** up to 24 h (the area under the survival curve), which handles censoring and is in minutes.

### The selection problem, and an unconditional version

Spells exist only for players who stopped, and the stop hazard jumps at R. So the stoppers just above R include marginal players who would have kept playing if they'd been at R − 3, and the two sides of the cutoff differ in who stopped. The RD in Models 1–3 is a comparison **conditional on stopping**, and it should be described that way.

To get around this, also estimate the **unconditional time to the next game** from every game in the bandwidth (stopping and continuing together). For game j, $G_{ij}$ = minutes from its end to the start of the player's next game. Then estimate the RD in P(G > t) at the same cut points as Model 1 (t = 10, 20, 30, 60, 90, 120 min, 6 h, 24 h): a distribution regression. At t = 10 min this is the stop hazard. Above it, it shows whether reaching R moves time away beyond the session cutoff. No conditioning on stopping, so no selection. This is the cleanest answer to "does reaching R make people stay away longer?" With a 10-minute cutoff, the jump in P(G > 10 min) at R is τ from the stop hazard, so the stop hazard becomes one point on this curve.

## Controls that matter here (and not much in the stop hazard)

- **Time of day.** A session ending at 23:00 local time is followed by sleep. Times are UTC and the players' time zones are unknown. Use hour-of-day (UTC) × weekday dummies of the session end. Where the player's activity is known, also the player's own usual playing hours (e.g. the hour of their first game each day) as a rough time-zone stand-in.
- **Day of the data.** Spells starting on 4 Aug can only be followed for a short time. The hazard handles it, but add day dummies and check that $\tau_k$ is stable by start day.
- **How the session went:** result of the last game, games and minutes in the session, rating change over the session (net up or down). These also stand in for the reference-point story (rating at the start of the session), which is a competitor to R.

## Mechanism splits (after the main result)

- **Crossed R upward in the last game vs was already above R.** Reaching a goal should matter more than being above it.
- **Stopped just below R after a loss that took them below R** (a failed push): do they come back fastest?
- **On return:** does the first game back start in the same pool? Is the rating still above R at the end of the next session (did they protect it by staying away, or lose it again)?
- **By pool and by R,** as in the stop hazard (`../03_analysis_stop/future_checks.md`, Heterogeneity).

## Limits

- **4 days of data.** Any spell that starts on the last day is followed for less than 24 h, and long absences (days or weeks), which may be where "satisfied" players show up, aren't seen at all. More days of data would help here more than anywhere else in the project.
- **Players who play elsewhere** (another site, offline) look like they stayed away. That's noise in T, not bias at R, unless reaching R changes where people play.
- **Accounts:** a player with two accounts looks like two players.

## Order of work

1. The scripts in this folder (now one per model: `return_horizon.py`, `return_hazard_by_bin.py`, `return_unconditional.py`, with `return_common.py`) (option `--gap`, as in `../03_analysis_stop/stop_hazard.py`, reusing its sample code). Build the spell file and print the sample table and censoring numbers above for the estimation sample.
2. Model 3: figure of P(return within 1 / 6 / 24 h) by d, and the RD with player FE. Figures in this folder's `figures/`.
3. The unconditional version (distribution regression of G on the RD).
4. Model 1, then the cloglog check, then Model 2 on a sample.
5. 30- and 60-minute cutoffs; mechanism splits.

Docs (as built): one doc per model with its method and results, `return_hazard_analysis.md` for the shared method, the folder doc `return_hazard.md`, and `../project_overview.md`.

## References

- Jenkins (1995), "Easy estimation methods for discrete-time duration models." *Oxford Bulletin of Economics and Statistics*. The person-period LPM / cloglog setup.
- Chernozhukov, Fernández-Val & Melly (2013), "Inference on counterfactual distributions." *Econometrica*. Distribution regression.
- Card, Chetty & Weber (2007), "Cash-on-hand and competing models of intertemporal behavior: new evidence from the labor market." *QJE*. An RD on the hazard of leaving unemployment, with the hazard by time bin; the closest template for Model 1.
