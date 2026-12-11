# Elasticity: quick findings

A one-page summary of `elasticity.md`. Method, equations and every table are there.

**Question.** Do players push less toward a round number R when pushing costs more time?
**Price.** m = the game's maximum length, 2 × (base + 40 × increment) minutes, entered as m̃ = ln m − m̄, where m̄ is the mean of ln m (over the sample, or within the pool). m̃ = 0 is the geometric-mean max length.
**Elasticity.** % change in pushing for a 1% longer game, at the average price (a point elasticity at m̃ = 0, not an arc).
**Data.** 1–4 Aug 2026, every rated time control, 10-minute session break, R = 600 … 2500 without 1500 (1450–1549 never used: new accounts start at 1500).

**Main specification (since 2 Dec 2026): within pool, each pool its own dip and its own price slope** (`--pool-slopes` in both scripts). Only faster vs slower games inside a pool count (e.g. 3+0 vs 5+0 blitz), each pool gets its own straight line in m̃, and the headline averages the pools: the elasticity of the game-weighted average dip (or premium), with the game-weighted slope. Two comparisons:
- **One slope for all pools** (within pool, `--pool-dips` / one β_m): the earlier headline. It holds for persistence but not for the dip (section 3).
- **All variation** (mostly bullet vs rapid, one slope): mixes the price with other differences between players of different pools.

---

## 1. Headline: pushing falls when games take longer, in bullet and blitz

Elasticity of R's effect **in percentage points** (no base):

| Measure | R's effect (in pp) | **Slope per pool, averaged** | Bullet | Blitz | Rapid | One slope | All variation |
|---|---|---|---|---|---|---|---|
| **The dip below R** | Extra continuing just below R vs a smooth counterfactual (every game, all results) | **−0.41** (0.18) | −0.52 (0.19) | −0.80 (0.26) | +1.15 (0.82) | −0.55 (0.16) | −0.14 (0.06) |
| **Persistence** | The premium β: extra share who reach R vs a placebo threshold R + 50 (1.1 pp) | **−0.87** (0.21) | −0.55 (0.18) | −0.98 (0.35) | −1.25 (0.78) | −0.83 (0.18) | −0.35 (0.07) |

Equal slopes across bullet, blitz and rapid: dip **p = 0.047**, persistence p = 0.92.

- Averaged over pools, a 1% longer game makes the dip 0.41% shallower and the round-number premium in reaching 0.87% smaller.
- **Bullet and blitz respond on both measures.** Blitz 3+0 → 5+0 on blitz's own line: the dip is about 41% shallower, the persistence premium about 50% smaller.
- **Rapid's dip doesn't respond**: it gets deeper with game length (+1.15, not significant), so it pulls the averaged dip elasticity toward 0. Rapid's persistence premium does fall (−1.25, imprecise).
- **One slope for all pools** gives −0.55 for the dip, but rapid then borrows bullet's and blitz's slope (it would show −0.66). For persistence one slope is harmless (−0.83 vs −0.87).
- Within-pool elasticities are 2–4 times the all-variation ones, and noisier (m̃ varies less within pool: SD 0.33 vs 0.88).

## 2. Is it more than "players play less in general"? Persistence yes; the dip depends on the scale

Longer games also change behaviour in general, with no round number involved. Elasticities of the general rates (within pool):

| Base | Level | Elasticity | Why |
|---|---|---|---|
| Stop rate | 33% | +0.23 (+0.24 with a slope per pool) | players stop more after a longer game |
| Continue rate | 67% | −0.11 (−0.12) | … so they continue less |
| Reach rate (placebo T) | 15% | −0.26 | fewer games per session, fewer chances to reach any threshold |
| Not-reach rate | 85% | +0.05 | … so more episodes end short of T |

So R's effect is also expressed as a **share** of each base. Its elasticity is then the elasticity in pp minus the base's. Each base gives a different, equally valid number, because the bases differ (e.g. 33% stopping vs 67% continuing). The table shows **R's effect as a share of the base**, not the bases themselves:

| Measure | Scale (R's effect as a share of …) | **Slope per pool** | One slope | All variation |
|---|---|---|---|---|
| Dip | … the stop rate | **−0.66** (0.18) | −0.77 (0.15) | −0.37 (0.06) |
| Dip | … the continue rate (cautious) | **−0.29** (0.18) | −0.43 (0.16) | −0.03 (0.06) ≈ 0 |
| Persistence | … the reach rate (cautious) | (−0.57, one slope) | −0.57 (0.18) | −0.08 (0.07) ≈ 0 |
| Persistence | … the not-reach rate | (−0.87, one slope) | −0.87 (0.18) | −0.40 (0.07) |

(Persistence's benchmarks weren't computed for the slope-per-pool fit; its slopes are equal across pools and its pp elasticity barely moves, so the one-slope numbers stand in. In `elasticity.md` the base elasticity is called the benchmark.)

- **Persistence: R's pull weakens with the price on both scales**, beyond the general fall in reaching.
- **Dip: clearly on the stop scale (−0.66), not clearly on the cautious continue scale (−0.29, 1.6 SEs)** once rapid has its own slope. Under one slope both were clearly negative.
- **With all variation, it depends on the scale:** on each measure's cautious scale there's no change, on the other there is.
- Zero would mean the dip or premium shrinks only because general stopping / reaching changes; negative means the round-number motive itself responds to the price.

## 3. Robustness

- **One slope vs a slope per pool.** Persistence: the slopes are the same in every pool (about −0.008 to −0.010 per unit of m̃, p = 0.92), so one slope is harmless; the pools' elasticities differ only because bullet's premium is larger. Dip: the slopes differ (p = 0.047); blitz responds more than one slope says (−0.80 vs −0.53), rapid not at all.
- **A dip per pool vs one dip** (both with one slope): the same elasticity to three decimals (−0.545, SE 0.155), so centring the price within pool already kept bullet-vs-rapid differences in the dip's level out of the slope.
- **Without the straight line** (`elasticity_arc.py`: each time control its own dip / premium, midpoint arc elasticities between real time controls):

| Arc | Dip | Persistence |
|---|---|---|
| Bullet 1+0 → 2+1 | −0.67 (0.31) | −0.68 (0.26) |
| Blitz 3+0 → 5+0 | −0.92 (0.38) | −1.31 (0.55) |
| Blitz 3+0 → 5+3 | −0.99 (0.45) | −1.04 (0.55) |
| Rapid 10+0 → 10+5 | +1.53 (1.13) | −0.67 (1.69) |
| Rapid 10+0 → 15+10 | +0.75 (0.64) | −1.79 (2.39) |

  The arcs agree with each pool's own point elasticity: bullet and blitz fall, rapid's dip rises (imprecise). A straight line in m̃ (ln m) isn't rejected in any pool (p = 0.28–0.79), and on the long steps each pool's own line gives nearly the same arcs (bullet dip −0.66 vs −0.67; blitz 3+0 → 5+3 −0.93 vs −0.99).

![Point vs arc elasticities: each time control's own value, the arcs, and each pool's own straight line](figures/elasticity_arc/elasticity_arc_d04_gap10_bw25_x25.png)

  **Reading the figure.** Top row the dip, bottom row the persistence premium, one panel per pool. Blue: each time control's own estimate. Arrows: arcs between two time controls. Grey dashed: the pool's own straight line (own level and slope), with its point elasticity at the diamond (m̃ = 0).
- **Not an extrapolation:** m̃ = 0 (each pool's geometric-mean length) lies inside the range of time controls people play (`elasticity_support.py`).
- **Extra stopping just above R** also shrinks with longer games: −0.62 (0.27) with a slope per pool (−0.29, SE 0.22, with one slope).

## 4. Caveats

- **Price is nominal** maximum length, and the current game's time control stands in for the next one's.
- **Choosing a time control is a choice**: within a pool, someone playing 5+0 tonight vs 3+0 tomorrow may differ in time or mood; player FE removes only fixed differences.
- **Not only switchers**: player FE absorbs a player's stop rate, not their dip, so the slope also compares different players at different time controls (3+0-only vs 5+0-only). Only about 10% of player-pool pairs switch. A switcher-only version hasn't been run.
- **Straight line in m̃**: not rejected (p ≥ 0.28), but tests have little power (2–4 time controls per pool). Rapid's per-pool numbers rest on 10+0, 10+5 and 15+10 and are imprecise.
- **The dip here is not measure 1** of `pushing.md` (successful vs failed push); that split hasn't been interacted with the price.

## Bottom line

Within pool, pushing toward round numbers responds to its time price in bullet and blitz: averaged over pools, elasticities of about −0.4 (dip) and −0.9 (persistence). Persistence falls beyond the general fall in reaching on both scales; the dip does on the stop scale but not clearly on the continue scale, because rapid's dip doesn't respond. Between pools (bullet vs rapid), the evidence depends on the scale.
