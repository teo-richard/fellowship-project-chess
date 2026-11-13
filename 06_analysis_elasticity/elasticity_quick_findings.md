# Elasticity: quick findings

A one-page summary of `elasticity.md`. Method, equations and every table are there.

**Question.** Do players push less toward a round number R when pushing costs more time?
**Price.** m = log of the game's maximum length, 2 × (base + 40 × increment) minutes.
**Elasticity.** % change in pushing for a 1% longer game, at the average price (a point elasticity at m = 0, not an arc).
**Data.** 1–4 Aug 2026, every rated time control, 10-minute session break, R = 600 … 2500 without 1500 (1450–1549 never used: new accounts start at 1500).

**Two versions of the price variation:**
- **Within pool** (e.g. 3+0 vs 5+0 blitz): the cleaner one, the one to cite.
- **All variation** (mostly bullet vs rapid): mixes the price with other differences between players of different pools.

---

## 1. Headline: pushing falls when games take longer

Elasticity of R's effect **in percentage points** (no base):

| Measure | R's effect (in pp) | Elasticity | Within pool | All variation |
|---|---|---|---|---|
| **The dip below R** | Extra continuing just below R vs a smooth counterfactual (every game, all results) | Σθ/Σφ | **−0.55** (0.16) | −0.14 (0.06) |
| **Persistence** | The premium β: extra share who reach R vs a placebo threshold R + 50 (1.1 pp) | β_m/β | **−0.83** (0.18) | −0.35 (0.07) |

- A 1% longer game makes the dip 0.55% shallower and the round-number premium in reaching 0.83% smaller (within pool).
- Blitz 3+0 → 5+0: the dip is about 28% shallower, the persistence premium about 42% smaller.
- Within-pool elasticities are 2–4 times the all-variation ones, and noisier (only about 10% of player-pool pairs switch time control).

## 2. Is it more than "players play less in general"? Yes, within pool, on every scale

Longer games also change behaviour in general, with no round number involved. Elasticities of the general rates (within pool):

| Base | Level | Elasticity | Why |
|---|---|---|---|
| Stop rate | 33% | +0.23 | players stop more after a longer game |
| Continue rate | 67% | −0.11 | … so they continue less |
| Reach rate (placebo T) | 15% | −0.26 | fewer games per session, fewer chances to reach any threshold |
| Not-reach rate | 85% | +0.05 | … so more episodes end short of T |

So R's effect is also expressed as a **share** of each base. Its elasticity is then the elasticity in pp minus the base's (e.g. dip as a share of continuing: −0.55 − (−0.11) = −0.43). Each base gives a different, equally valid number, because the bases differ (e.g. 33% stopping vs 67% continuing). The table below shows **R's effect as a share of the base**, not the bases themselves:

| Measure | Scale (R's effect as a share of …) | Within pool: pp elasticity − base elasticity | **= Within pool** | All variation |
|---|---|---|---|---|
| Dip | … the stop rate | −0.55 − (+0.23) | **−0.77** (0.15) | −0.37 (0.06) |
| Dip | … the continue rate (cautious) | −0.55 − (−0.11) | **−0.43** (0.16) | −0.03 (0.06) ≈ 0 |
| Persistence | … the reach rate (cautious) | −0.83 − (−0.26) | **−0.57** (0.18) | −0.08 (0.07) ≈ 0 |
| Persistence | … the not-reach rate | −0.83 − (+0.05) | **−0.87** (0.18) | −0.40 (0.07) |

(The subtractions use rounded inputs; the reported numbers come from the unrounded estimates. In `elasticity.md` the base elasticity is called the benchmark.)

- **Within pool, all four are clearly negative:** R's own pull weakens when games get longer, beyond the general fall in play.
- **With all variation, it depends on the scale:** on each measure's cautious scale there's no change, on the other there is.
- Zero would mean the dip or premium shrinks only because general stopping / reaching changes; negative means the round-number motive itself responds to the price.

## 3. Robustness of the dip

- **A dip per pool** (`--pool-dips`): same elasticity to three decimals (−0.545, SE 0.155).
- **By pool**, at each pool's average length: bullet −0.52 (0.15), blitz −0.53 (0.15), rapid −0.66 (0.21), classical −0.66 (0.59, too few games).
- **Not an extrapolation:** arc elasticities between the two most played time controls in each pool are close to the point values: bullet 1+0 → 2+1 −0.47, blitz 3+0 → 5+0 −0.45, rapid 10+0 → 10+5 −0.62.
- **Extra stopping just above R** also shrinks with longer games, but not significantly (−0.29, SE 0.22 within pool).

## 4. Caveats

- **Price is nominal** maximum length, and the current game's time control stands in for the next one's.
- **Choosing a time control is a choice**: within a pool, someone playing 5+0 tonight vs 3+0 tomorrow may differ in time or mood; player FE removes only fixed differences.
- **Straight line in m**: each pool has only 2–4 common time controls, so the linear form can't be tested well.
- **The dip here is not measure 1** of `pushing.md` (successful vs failed push); that split hasn't been interacted with the price.

## Bottom line

Within pool, pushing toward round numbers responds to its time price: elasticities of about −0.5 (dip) and −0.8 (persistence), and R's effect shrinks on every scale, not just because players play less. Between pools (bullet vs rapid), the evidence depends on the scale.
