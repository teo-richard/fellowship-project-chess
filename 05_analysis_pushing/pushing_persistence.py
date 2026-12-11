"""
Pushing, measure 3: persistence. Among players who get within X points below a
threshold T during a session, what share reach T before they stop, for a real round
number (T = R) vs a placebo threshold nobody cares about (T = R + 50; --placebo P
gives T = R + P, e.g. 60, with placebo T = R + P for R = 600 ... 2400 without 1400 + P
and 1500 + P, and figures tagged _pP)?

Without round-number effects the two shares should be equal: a rating moves the same
way at 1550 as at 1600. The placebo band (R+50-X ... R+49) is outside both the dip
below the next round number (it reaches about 23 points below R) and the excess
above the last one (it fades by about R+17), for X <= 25.

Episode e = (session, rating pool, T): starts at the first game of the session in that
pool whose post-game rating lands in [T - X, T - 1]. Outcomes:
  reached_e     = 1 if a later game in the same session and pool has post-game rating >= T
  games_after_e = games played in that session and pool after the entry game, up to and
                  including the one that reaches T (or to the end of the session)
Switching to another pool and staying there counts as not reaching T.

Equation (linear probability model; player FE absorbed by demeaning; SEs clustered by player):
  reached_e = alpha_i + beta Real_e + sum_m gamma_m 1[gap_e = m] + entry type_e
              + lambda_g(e) + pool_e + c(T) + own-level bins_e + e_e
  Real      1 if T is a round number R, 0 if T = R + 50
  gap       T - post-game rating at entry, 1 ... X (dummies)
  entry     from below (pre-game rating < T - X; reference), from above (pre-game >= T, a
            loss), or already in the band before the game (pre-game in [T - X, T - 1])
  lambda    game-in-session dummies at entry (1 ... 19, 20+)
  c(T)      cubic in (T - 1500)/1000: a smooth control for the rating level, so each
            real R is compared with the placebos on both sides (R - 50 and R + 50)
  own level the entry rating minus the player's mean pre-game rating in that pool over
            the data, in 10-point bins (capped at +-150)
Why the last two (and not 100-point band dummies, the first version): with player FE,
a band dummy pairs R with R + 50, so the placebo episodes of a player happen when the
player is rated about 50 points higher than in the real ones. A player rated above
their own level tends to fall back (mean reversion), which makes the placebo look
harder to reach. The script reports beta under the band version, with and without the
new controls, and without player FE, to show this.
beta: how much more likely players are to reach a round number than a placebo
threshold from the same distance. Also: Real x 5-point gap bins (beta by distance),
Real x entry type, and games_after as the outcome.

Sample: the stop-hazard sample (pushing_common.py), every rated pool, without the
sessions whose last game ends within the quitting cutoff of the end of the data (we
can't see whether they would have reached T). Real T = 600 ... 2500 without 1500;
placebo T = 650 ... 2450 without 1450 and 1550 (the 1500 hole: new accounts start at
1500, so ratings near it are left out). Players with one episode are dropped.

Input:  the session file (00_sessions/sessions.py: d04, or June-August with PANEL_SAMPLE=daily)
Output: zz_FELLOWSHIP PROJECT/05_analysis_pushing/figures/pushing_persistence/pushing_persistence_dNN_gapGG_xXX.png;
        tables printed.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/05_analysis_pushing/pushing_persistence.py"           # main: 10 min, X = 25
  uv run "zz_FELLOWSHIP PROJECT/05_analysis_pushing/pushing_persistence.py" --x 15
  uv run "zz_FELLOWSHIP PROJECT/05_analysis_pushing/pushing_persistence.py" --placebo 60  # placebo R + 60
  uv run "zz_FELLOWSHIP PROJECT/05_analysis_pushing/pushing_persistence.py" --check   # 5% of players vs statsmodels
"""

import argparse
from datetime import timedelta

import numpy as np
import polars as pl

import pushing_common as pc
from plot_style import plt

_args = argparse.ArgumentParser()
_args.add_argument("--gap", type=int, default=10, help="quitting cutoff (minutes)")
_args.add_argument("--x", type=int, default=25, help="band below T: T - x ... T - 1")
_args.add_argument("--placebo", type=int, default=50, help="placebo T = R + placebo (50 main)")
_args.add_argument("--check", action="store_true", help="5%% of players vs statsmodels")
ARGS = _args.parse_args()

X = ARGS.x
P = ARGS.placebo
TAG = f"d{pc.DAYS:02d}_gap{ARGS.gap}_x{X}" + ("" if P == 50 else f"_p{P}")
GAP_BINS = [(a, min(a + 4, X)) for a in range(1, X + 1, 5)]
ENTRY = ["from below", "from above", "in band"]


def episodes():
    return pc.persistence_episodes(ARGS.gap, X, P)


class Design:
    """spec 'main': Real; 'bins': Real x gap bins; 'entry': Real x entry type."""

    def __init__(self, ep, spec, level="poly", dev=True):
        self.spec, self.level, self.use_dev = spec, level, dev
        self.t = (ep["T"].to_numpy() - 1500) / 1000
        self.dev = ep["dev"].to_numpy()
        self.devs = list(range(-15, 16))
        self.real = ep["real"].to_numpy().astype(np.float64)
        self.gap = ep["gap"].to_numpy()
        self.entry = ep["entry"].to_numpy()
        self.g = np.minimum(ep["g0"].to_numpy(), pc.G_CAP)
        self.pool = ep["pool"].to_numpy()
        self.band = ep["band"].to_numpy()
        self.pools = [p for p in pc.POOLS if (ep["pool"] == p).any()]
        self.bands = sorted(set(self.band.tolist()))
        head = {"main": ["Real (beta)"],
                "bins": [f"Real x gap {a}-{b}" for a, b in GAP_BINS],
                "entry": [f"Real x {e}" for e in ENTRY]}[spec]
        lev = ([f"band {b}" for b in self.bands[1:]] if level == "band"
               else [f"((T-1500)/1000)^{q}" for q in (1, 2, 3)])
        self.names = (head + [f"gap {m}" for m in range(2, X + 1)] + [f"entry {e}" for e in ENTRY[1:]]
                      + [f"game {j}" for j in range(2, pc.G_CAP + 1)]
                      + [f"pool {p}" for p in self.pools[1:]] + lev
                      + ([f"own level {v * 10:+d}" for v in self.devs if v != 0] if dev else []))
        self.k, self.n = len(self.names), len(self.real)

    def block(self, sl):
        r, gap, entry = self.real[sl], self.gap[sl], self.entry[sl]
        if self.spec == "main":
            head = [r]
        elif self.spec == "bins":
            head = [r * ((gap >= a) & (gap <= b)) for a, b in GAP_BINS]
        else:
            head = [r * (entry == e) for e in ENTRY]
        cols = (head + [gap == m for m in range(2, X + 1)] + pc.dummies(entry, ENTRY)
                + [self.g[sl] == j for j in range(2, pc.G_CAP + 1)]
                + pc.dummies(self.pool[sl], self.pools)
                + (pc.dummies(self.band[sl], self.bands) if self.level == "band"
                   else [self.t[sl] ** q for q in (1, 2, 3)])
                + ([self.dev[sl] == v for v in self.devs if v != 0] if self.use_dev else []))
        return np.column_stack(cols).astype(np.float64)


def plot(ep, bins_res):
    gaps = np.arange(1, X + 1)
    t = (ep.group_by(["real", "gap"]).agg(pl.col("reached").mean(), pl.len()).sort("gap"))
    fig, ax = pc.plot_style.new_figure()
    fig.set_size_inches(9, 5)
    for real, color, lab in [(1, pc.plot_style.SERIES, "real round number (T = R)"),
                             (0, pc.plot_style.SERIES_2, f"placebo (T = R + {P})")]:
        sub = t.filter(pl.col("real") == real)
        ax.plot(sub["gap"], sub["reached"], "o-", ms=3.5, color=color, label=lab, linewidth=1.2)
    ax.set_xticks([1, 5, 10, 15, 20, 25][: 1 + X // 5])
    ax.invert_xaxis()
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    b = "; ".join(f"{a}–{c}: {e:+.3f} ({s:.3f})" for (a, c), (e, s) in zip(GAP_BINS, bins_res))
    notes = [f"{ep.height:,} episodes, all rated pools, {pc.DATES}; stop = break > {ARGS.gap} min.",
             f"An episode starts the first time in a session a post-game rating lands 1–{X} points below T.",
             "Raw shares. Regression gap real − placebo (player FE, gap, entry, game-number, pool,",
             "cubic in T, own-level bins), by points below T:",
             b]
    pc.plot_style.add_titles(ax, "Players near a round number are more likely to reach it",
                             notes, "Points below T at the start of the episode",
                             "Share that reach T before the session ends")
    (pc.FIG_DIR / "pushing_persistence").mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    out = pc.FIG_DIR / "pushing_persistence" / f"pushing_persistence_{TAG}.png"
    fig.savefig(out, dpi=200, facecolor=pc.plot_style.SURFACE)
    plt.close(fig)
    print(f"Wrote {out.relative_to(pc.ROOT)}")


def main():
    ep = episodes()
    if ARGS.check:
        e5 = ep.filter(pl.col("player_id") % 20 == 0).with_columns(
            player_id=pl.col("player_id").rank("dense").cast(pl.Int64) - 1)
        des = Design(e5, "main")
        print("\nCheck on 5% of players:")
        pc.check_vs_statsmodels(des.block, des.k, des.n, e5["reached"].to_numpy().astype(np.float64),
                                e5["player_id"].to_numpy(), [0])
        return

    print("\nRaw shares that reach T (and episodes):")
    for real, lab in [(1, "real"), (0, "placebo")]:
        sub = ep.filter(pl.col("real") == real)
        print(f"  {lab:<8} reached {sub['reached'].mean():.4f}, games after entry "
              f"{sub['games_after'].mean():.3f}, n = {sub.height:,}")
        for e in ENTRY:
            s2 = sub.filter(pl.col("entry") == e)
            print(f"    entry {e:<11} reached {s2['reached'].mean():.4f}, n = {s2.height:,}")
    print("  by gap (real / placebo):")
    t = ep.group_by(["gap", "real"]).agg(pl.col("reached").mean(), pl.len()).sort("gap")
    for m in range(1, X + 1):
        r = t.filter((pl.col("gap") == m) & (pl.col("real") == 1))
        p = t.filter((pl.col("gap") == m) & (pl.col("real") == 0))
        print(f"    {m:>2}: {r['reached'][0]:.4f} ({r['len'][0]:,})  /  {p['reached'][0]:.4f} ({p['len'][0]:,})")

    pid = ep["player_id"].to_numpy()
    y = ep["reached"].to_numpy().astype(np.float64)
    print("\nbeta (Real) under different controls, outcome reached:")
    for lab, level, dev, fe in [("player FE, 100-point band dummies (first version)", "band", False, True),
                                ("player FE, cubic in T", "poly", False, True),
                                ("player FE, cubic in T, own-level bins (main)", "poly", True, True),
                                ("no FE, cubic in T", "poly", False, False),
                                ("no FE, cubic in T, own-level bins", "poly", True, False)]:
        des = Design(ep, "main", level, dev)
        beta, V = pc.fit_chunked(des.block, des.k, des.n, y, pid, fe=fe)
        print(f"  {lab:<52} {beta[0]:+.4f} ({np.sqrt(V[0, 0]):.4f})", flush=True)

    res = {}
    for spec, yname in [("main", "reached"), ("bins", "reached"), ("entry", "reached"),
                        ("main", "games_after")]:
        des = Design(ep, spec)
        y = ep[yname].to_numpy().astype(np.float64)
        print(f"Fitting {spec}, outcome {yname} ({des.k} regressors) ...", flush=True)
        beta, V = pc.fit_chunked(des.block, des.k, des.n, y, pid)
        nh = {"main": 1, "bins": len(GAP_BINS), "entry": len(ENTRY)}[spec]
        res[(spec, yname)] = [(beta[i], np.sqrt(V[i, i])) for i in range(nh)]
        print(f"  {yname}: " + "; ".join(f"{des.names[i]} {beta[i]:+.4f} ({np.sqrt(V[i, i]):.4f})"
                                          for i in range(nh)))
        if spec == "main":
            for e in ENTRY[1:]:
                i = des.names.index(f"entry {e}")
                print(f"    entry {e} vs from below: {beta[i]:+.4f} ({np.sqrt(V[i, i]):.4f})")

    pm = ep.filter(pl.col("real") == 0)
    base_r, base_g = pm["reached"].mean(), pm["games_after"].mean()
    (b, s), = res[("main", "reached")]
    (bg, sg), = res[("main", "games_after")]
    print(f"\nMain: beta = {b:+.4f} ({s:.4f}) = {100 * b:+.2f} pp on a placebo share of {base_r:.4f} "
          f"({100 * b / base_r:+.1f}%)")
    print(f"      games after entry: {bg:+.4f} ({sg:.4f}) on a placebo mean of {base_g:.3f} "
          f"({100 * bg / base_g:+.1f}%)")
    plot(ep, res[("bins", "reached")])


if __name__ == "__main__":
    main()
