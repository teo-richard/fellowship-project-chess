# Looking at utility: a stopping model and elasticities

Plan for going beyond "sessions bunch above round numbers" to **why**: a utility function that explains why players push past R − a few points to R + a few points, a counterfactual world without round-number utility, and elasticities that show how the pushing responds to its price. Nothing here is run yet.

Two parts:
- **Part A (idea 3): a dynamic stopping model**, estimated by matching the stop hazard by distance to R. Gives the value of a round number in interpretable units and a λ = 0 counterfactual.
- **Part B (idea 4): elasticities**, reduced-form regressions of the decision to keep playing on the "price" of reaching R. They stand on their own, and they also give moments Part A has to match.

Do Part B first: it's cheaper, it extends `03_analysis_stop/stop_hazard.py` directly, and its results tell us which version of the model in Part A is worth estimating.

Numbers to match (d04, 10-minute quitting cutoff, R = 600 … 2500 without 1500):
- Bunching above R: b = 0.047 (SE 0.002); 0.032 once the dip below R is excluded, with m = −0.034 missing mass below R and a net of about 0.
- Stop hazard: τ = 4.5 pp (SE 0.08 pp) jump at R, on a stop rate of 31.2% just below R; the dip covers the 8 points below R; the extra stopping fades by about R + 13.
- Bunching by pool: bullet 7.1%, blitz 4.1%, rapid 3.2%, classical 5.1%. By round number: 2–3% from 800 to 1400, about 10% at 2000–2200, 17–28% at 2300–2500.

---

## Part A: a dynamic stopping model (idea 3)

### The decision

After each game j of a session, player i sees their new rating r and chooses to **stop** or **play another game**.

- **Stop:** get the terminal utility U(r).
- **Play:** pay a cost c for the game. The rating moves to r + Δ, where Δ depends on the result (win, draw, loss) and on how many points a result is worth to this player right now (Glicko-2: larger for players with uncertain ratings). Then decide again.

So the value of being at r is

$$
V(r) = \max\left\{ U(r) + \varepsilon_{\text{stop}},\; -c + E\left[ V(r + \Delta) \right] + \varepsilon_{\text{play}} \right\}
$$

with ε logit shocks, so P(stop | r) has a logit form, as in a Rust-style dynamic discrete choice model.

### Candidate utility functions

Each is a hypothesis about what makes R special; we estimate all of them and compare fit.

1. **Notch:** U(r) = α·r + λ·1[r ≥ R]. Being at or above R is worth a lump λ. Predicts a jump in the stop hazard at R and a dip below it (option value of crossing).
2. **Kink / loss aversion around R:** U(r) = α·r + η·(r − R) for r ≥ R and α·r + η·κ·(r − R) for r < R, with κ > 1. Being below R hurts more per point than being above helps (Kőszegi–Rabin style gain-loss, with R as the reference point). Predicts a change in the slope of the hazard through R rather than a jump.
3. **Notch + kink:** both. Allen, Dechow, Pope & Wu (2017) fit this kind of model to marathon times.
4. **Reference = rating at the start of the session** (as a comparison): gain-loss relative to the starting rating instead of R. This is the "get back to where I started" story. It's a competitor explanation for part of the dip, so it should be in the model even if R is the focus.

α is the weight on rating itself (can be normalised to 1 so λ and c are in rating points). The cost c can be allowed to rise with the game number and minutes already played (fatigue), which the baseline hazard needs anyway.

### What's in the state

The minimum is the distance to R, d = r − R. Add, as far as the computation allows:
- **Points per result:** how many points a win or loss is worth to this player now (see Part B, B1, for how to measure it).
- **Win probability:** from the expected score. For the next game the opponent isn't known yet, so use the average expected score in the player's own games (close to 0.5 on Lichess, because pairing matches ratings).
- **Game number in the session** (for the rising cost).

### Estimation

**Simulated method of moments.** Pick parameters, simulate sessions starting from the observed starting ratings, and match:
- the stop hazard at each d from −15 to +14 (30 moments), overall and by pool;
- the bunching b and the missing mass m;
- the mean session length (in games), so c is pinned down by how long people play, not only by behaviour near R;
- the Part B elasticities (once estimated) as extra moments, especially the slope of continuing in wins-needed.

Alternative: maximum likelihood with a nested fixed point (solve V for each parameter guess, then the logit choice probabilities give the likelihood of every observed stop/continue). With only d, the result and points per result in the state, the state space is small and this is fast.

**Identification, in words:**
- c: how often people stop in general, far from any R (the baseline hazard).
- λ: the size of the jump in stopping at R relative to c.
- κ (loss aversion): the slope of the hazard through R, and how deep and wide the dip below R is.
- The dip's width is the key to telling λ from κ. With only a notch, the dip should end about one result's worth of points below R (beyond that, one win doesn't get you there). With loss aversion, players further below R should also play on more.

### Counterfactuals

Set the round-number terms to 0 (λ = 0, κ = 1) and simulate. Report:
- **Extra games:** how many more games are played per day because of round numbers (in total and per player who comes within 15 points of an R).
- **Rating cost of chasing:** among players who push on from just below R, how many end the session further below R than where they were, and how many points they lose on average.
- **Session length** in games and minutes.
- **The value of a round number,** λ / c: crossing R is worth as much as not having to play λ/c games. Also λ in rating points: how many rating points a player would give up to stand at R instead of R − 1.
- Optional: a counterfactual where Lichess hides the rating after the game (no visible R), which is the same as λ = 0 here.

### Back-of-the-envelope version first

Before the full model, do the Kleven–Waseem notch calculation. The marginal buncher is indifferent between stopping at the bottom of the dip, R − Δ*, and playing on to try to reach R. With win probability p ≈ 0.5, about k points per result, and Δ* ≈ 8 points (the width of the dip):

λ ≈ c · (expected number of extra games to reach R from R − Δ*) / P(reach R before giving up)

This gives a first λ/c in a few lines and a sanity check for the full estimate.

### Data needed (all available)

- Everything already built in `stop_hazard.py`: session, game number, stop indicator, post-game rating, d, pool, result.
- Points per result (B1 below).
- Starting rating of the session (for the reference-point competitor).
- Minutes per game (from start and end times) for the cost in time.

### Risks and open questions

- **Session definition.** With a 10-minute cutoff, "stop" might be a short break. The 30- and 60-minute panels are the check.
- **Heterogeneity in c.** Players who play many games in a row have a low c. Use player types (a finite mixture, e.g. two or three types) or estimate on subgroups by how much they play.
- **The rating floor at 400 and the 1500 hole** stay out, as in the bunching estimate.
- **Players may not know exactly how many points a win gives.** If players think every win is worth about the same, the model should use a rough average instead of the real Glicko-2 change. B1 can test which fits better.

---

## Part B: elasticities (idea 4)

The "price" of crossing R is how much it costs to get there: how many games it takes, how likely each game is to get you there, and how long each game takes. If round numbers are goals, pushing should respond to that price.

Baseline specification for each: the stop hazard from `stop_hazard.py` (LPM, player FE, game-in-session dummies, result, pool, R dummies, SEs clustered by player), restricted to the side of R where pushing happens (d < 0), with the price measure and its interaction with being just below R.

### B1. Points per result → wins needed (the main one)

Two players both at R − 6:
- one gains about 10 points per win: one win away;
- the other gains about 4 points per win: two wins away.

**Measure.** Wins needed: W = ceil((R − r) / g), where g = points a win would give the player now. Lichess uses Glicko-2, so g depends mainly on the player's rating deviation (RD), which isn't in the data. Proxies, in order of preference:
1. The points the player won in their **most recent win** in the same pool (pre-determined, close to the current RD).
2. The absolute rating change in the game just played (available for everyone, but it also reflects the opponent's strength; adjust with the rating gap).
3. The number of games the player has played in the pool in the data (fewer games → higher RD → larger g). Weak with only 4 days.

**Specification.** For games with d from −15 to −1:

$$
\text{continue}_{ij} = \alpha_i + \lambda_{g(j)} + \sum_w \theta_w \, \mathbf{1}[W = w] + f(d) + \text{controls} + e_{ij}
$$

- $\theta_1 - \theta_2$: how much more likely a player is to continue when R is one win away rather than two, **at the same distance in points**. Compare with players above R (d ≥ 0), where W has no meaning: they shouldn't respond to g the same way (a placebo for "large g players just play more").
- **Elasticity:** the percent change in the probability of continuing for a 1% change in the probability of crossing R in the next game. Compute P(cross next game) = P(win) · 1[g ≥ R − r] (+ draws where they help), with P(win) from the expected score. The XGBoost expected score from the thesis is built for 10+0 only, so either restrict to 10+0 or use an Elo-style expected score for the other pools and say so.

**Identification threat.** Players with large g are newer or play less, and may differ in how often they stop. Player FE handles fixed differences; the placebo above R handles "large-g players just play differently near round numbers in general". Also control for g directly, so θ is identified from the distance-in-points × g interaction.

### B2. Time per game

Bunching is larger in bullet (7.1%) than in rapid (3.2%), which fits a lower cost of one more game. But classical (5.1%) doesn't fit, and players choose their pool, so the pool comparison is weak on its own.

**Measure.** Expected minutes for the next game: the player's average game length in the pool (nominal is about 2 min bullet, 6 blitz, 20 rapid, 60 classical; use real durations from start and end times).

**Specification.** The dip below R (continue rate at d = −8 … −1 minus the rate at d = −15 … −9) by pool, and within pool by expected minutes. Elasticity of the dip with respect to minutes per game.

**Within-player version** (cleaner): players who play two pools in the data. Is their dip deeper in the cheaper pool? This removes the "classical players are different" problem.

**Other variation in the cost:** hour of day (late at night, one more game costs sleep), minutes already played in the session, and weekday vs weekend (the 4 days include a weekend).

### B3. The value of the goal

Not a price, but the other side of the trade: if R is worth more, players should pay more to reach it.

- **Rounder numbers:** multiples of 1000 vs 500 vs other 100s. 2000 already stands out.
- **New personal best:** is the post-game rating the player's highest in the data? (Weak with 4 days; more days of data would help a lot here.)
- **First time at R** in the data vs repeat visits.

**Prediction from Part A:** a larger λ should widen the dip (players push from further below R), not just raise the jump at R. Testing that is a check of the model, not only a description.

### B4. Responses to failure

After a game that takes the player from just below R to further below (a failed push), do they:
- keep going (sunk cost, loss aversion: κ > 1), or
- stop (the goal got too expensive: W went up)?

The model in Part A makes a prediction for each utility function, so this separates the notch from the kink.

---

## Order of work

1. **B1 data:** add points per win (proxy 1) and W to the hazard sample in a new script, `03_analysis_stop/utility_prices.py`, writing nothing to `../data/`.
2. **B1 regression and placebo above R.** Then B2 (pool and minutes, within-player version), then B3.
3. **Back-of-the-envelope λ/c** from the dip width, B1's g and the baseline hazard.
4. **Part A, simplest version:** notch only, state = (d, g), one cost c, logit shocks, nested fixed point. Check that it reproduces the hazard by d.
5. **Add the kink, the session-start reference point and player types**; compare fit.
6. **Counterfactuals** with λ = 0.
7. Robustness: 30- and 60-minute quitting cutoffs, more days of data.

Each new script gets a doc in its folder (what it does, input/output, sample, why, results with real numbers), and `project_overview.md` gets updated when results come in.

## References to read

- Allen, Dechow, Pope & Wu (2017), "Reference-dependent preferences: evidence from marathon runners." *Management Science*. Notch and kink at round times, bunching-based.
- Kleven & Waseem (2013), "Using notches to uncover optimization frictions and structural elasticities." *QJE*. Getting a structural parameter from the size and width of bunching at a notch.
- Kleven (2016), "Bunching." *Annual Review of Economics*.
- Camerer, Babcock, Loewenstein & Thaler (1997), "Labor supply of New York City cabdrivers: one day at a time." *QJE*.
- Farber (2008), "Reference-dependent preferences and labor supply: the case of New York City taxi drivers." *AER*. A stopping hazard with a reference point.
- Crawford & Meng (2011), "New York City cab drivers' labor supply revisited." *AER*. Structural Kőszegi–Rabin model of when to stop; the closest template for Part A.
- Thakral & Tô (2021), "Daily labor supply and adaptive reference points." *AER*.
- Kőszegi & Rabin (2006), "A model of reference-dependent preferences." *QJE*.
- Rust (1987), "Optimal replacement of GMC bus engines." *Econometrica*. Nested fixed point estimation of a dynamic discrete choice.
- Pope & Simonsohn (2011), "Round numbers as goals." *Psychological Science*.
