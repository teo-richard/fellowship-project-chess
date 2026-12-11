"""
Where does the elasticity of the dip with respect to max minutes come from, and where is
it an extrapolation? An illustration, no new regression.

A game's maximum length is fixed by its time control, so "m + 1" or "a 1% longer game"
never happens inside a game. The price m = ln(max minutes) - the pool's mean only takes a
few discrete values (one per time control), and φ is the slope of a straight line through
them. This figure shows, for bullet, blitz and rapid:
  top:    the share of the pool's games at each max length (the data the line is fitted
          on), split into games by players who use one max length in the pool and games
          by players who use two or more. Player FE absorb each player's level of
          stopping, not their dip, so both groups identify φ: the switchers through
          their own dips at different max lengths (within player), everyone through
          the dips of different players at different max lengths (between players);
  bottom: the fitted dip below R at price m, Σ_{k<0} (θ_k + ψ_{p,k} + φ_k m), with a
          95% CI (delta method from the saved clustered covariance), solid where the
          pool has data (from the smallest to the largest time control with >= 5% of
          the pool's games) and dashed outside it, the
          common time controls marked on it, and the headline elasticity drawn on it:
          the base dip(0) = Σ_{k<0} (θ_k + ψ_{p,k}) at m = 0 (the pool average) and the
          slope Σφ (a slope triangle), with ε(0) = Σφ / dip(0) and its delta-method SE.
Arc elasticities between real time controls (without the straight line) are in
elasticity_arc.py.

Equation: none new. The coefficients and covariance come from
  elasticity_time_depth.py --pool-dips (results/elasticity_time_depth_<tag>_pooldips.npz).
The game counts come from the same sample, rebuilt with the same code (no refit).

Input:  the session file (00_sessions/sessions.py: d04, or June-August with PANEL_SAMPLE=daily; via pushing_common.py, to count games);
        results/elasticity_time_depth_dNN_gapGG_bwBB_pooldips.npz
Output: figures/elasticity_support/elasticity_support_dNN_gapGG_bwBB.png; tables printed.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_support.py"
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_support.py" --gap 10 --bw 25
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "05_analysis_pushing"))
import pushing_common as pc  # noqa: E402  (shared sample)
from plot_style import plt  # noqa: E402

ps = pc.plot_style
_args = argparse.ArgumentParser()
_args.add_argument("--gap", type=int, default=10, help="quitting cutoff (minutes)")
_args.add_argument("--bw", type=int, default=25, help="window of the saved fit")
ARGS = _args.parse_args()

TAG = f"d{pc.DAYS:02d}_gap{ARGS.gap}_bw{ARGS.bw}"
RES = Path(__file__).resolve().parent / "results" / f"elasticity_time_depth_{TAG}_pooldips.npz"
FIG_DIR = Path(__file__).resolve().parent / "figures" / "elasticity_support"
MIN_SHARE = 0.05  # a time control counts as "data" from this share of its pool's games
SHOW = ["bullet", "blitz", "rapid"]  # classical: 0.6% of games, too few to say anything
# max minutes -> label, for the common time controls (2 x (base + 40 inc) / 60)
LABELS = {1.0: "½+0", 2.0: "1+0", 16 / 3: "2+1", 4.0: "2+0", 6.0: "3+0", 26 / 3: "3+2",
          10.0: "5+0", 14.0: "5+3", 20.0: "10+0", 80 / 3: "10+5", 130 / 3: "15+10",
          30.0: "15+0", 60.0: "30+0", 7.0 + 1 / 3: "3+1", 44 / 3: "7+0"}


def ratio_se(wn, wd, beta, V):
    """(wn'beta) / (wd'beta) and its delta-method SE."""
    a, b = wn @ beta, wd @ beta
    g = wn / b - wd * a / b ** 2
    return a / b, float(np.sqrt(g @ V @ g))


def label(mm):
    for v, lab in LABELS.items():
        if abs(mm - v) < 1e-6:
            return lab
    return f"{mm:.1f} min"


def support():
    """Games per (pool, max minutes) in the elasticity_time_depth.py sample, split by
    whether the player uses one or several max lengths in that pool."""
    s = pc.add_window(pc.drop_steps(pc.player_games(ARGS.gap), ARGS.gap))
    s = s.filter(pl.col("pool").is_in(SHOW + ["classical"]) & pl.col("max_min").is_not_null()
                 & (pl.col("max_min") > 0))
    s, _ = pc.drop_singletons(s)
    s = s.with_columns(multi=pl.col("max_min").n_unique().over(["player_id", "pool"]) > 1)
    return (s.group_by("pool", "max_min", "multi").agg(n=pl.len())
            .with_columns(share=pl.col("n") / pl.col("n").sum().over("pool")))


def main():
    z = np.load(RES, allow_pickle=True)
    beta, V, names = z["beta"], z["V"], [str(n) for n in z["names"]]
    pools, mean_lm = [str(p) for p in z["pools"]], dict(zip([str(p) for p in z["pools"]], z["pool_mean_lm"]))
    below = range(-ARGS.bw, 0)

    def w_dip(p):
        w = np.zeros(len(beta))
        for k in below:
            w[names.index(f"theta[{k}]")] = 1
            if p != pools[0]:
                w[names.index(f"psi[{p},{k}]")] = 1
        return w

    wt = np.zeros(len(beta))
    for k in below:
        wt[names.index(f"phi[{k}]")] = 1

    def dip(p, m):
        w = w_dip(p) + m * wt
        return w @ beta, float(np.sqrt(w @ V @ w))

    print("Counting games by time control in the elasticity_time_depth.py sample ...", flush=True)
    sup = support()

    fig, axes = plt.subplots(2, 3, figsize=(13, 7.6), facecolor=ps.SURFACE,
                             gridspec_kw={"height_ratios": [1, 1.7]}, sharex="col")
    for j, p in enumerate(SHOW):
        top, bot = axes[0, j], axes[1, j]
        for ax in (top, bot):
            ax.set_facecolor(ps.SURFACE)
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
            for side in ("left", "bottom"):
                ax.spines[side].set_color(ps.TEXT_MUTED)
                ax.spines[side].set_linewidth(0.8)
            ax.tick_params(colors=ps.TEXT_MUTED, labelsize=8)
            ax.grid(axis="y", color=ps.GRID, linewidth=0.8)
            ax.set_axisbelow(True)

        sp = sup.filter(pl.col("pool") == p)
        wide = (sp.pivot(on="multi", index="max_min", values="share").fill_null(0)
                .rename({"true": "multi", "false": "single"}).sort("max_min"))
        mm = wide["max_min"].to_numpy()
        m = np.log(mm) - mean_lm[p]
        single, multi = wide["single"].to_numpy(), wide["multi"].to_numpy()
        tot = single + multi
        # where the line is backed by data: from the smallest to the largest time control
        # with at least MIN_SHARE of the pool's games
        lo, hi = m[tot >= MIN_SHARE].min(), m[tot >= MIN_SHARE].max()

        bw_ = 0.04
        top.bar(m, multi * 100, width=bw_, color=ps.SERIES, label="players with 2+ max lengths in the pool")
        top.bar(m, single * 100, width=bw_, bottom=multi * 100, color=ps.GRID,
                edgecolor=ps.TEXT_MUTED, linewidth=0.4, label="players with one max length")
        for mi, ti, mmi in zip(m, tot, mm):
            if ti >= 0.04:
                top.text(mi, ti * 100 + 1.5, label(mmi), ha="center", va="bottom", fontsize=7.5, color=ps.TEXT)
        top.set_title(f"{p.capitalize()} (average max length {np.exp(mean_lm[p]):.1f} min)",
                      loc="left", fontsize=10, color=ps.TEXT, fontweight="bold")
        top.set_ylim(0, max(tot) * 100 * 1.25)
        print(f"\n{p}: m range with data (time controls with >= {MIN_SHARE:.0%} of games) {lo:+.2f} ... {hi:+.2f}; "
              f"share of games by players with 2+ max lengths {multi.sum():.3f}")
        for mi, mmi, si, mu in zip(m, mm, single, multi):
            if si + mu >= 0.01:
                print(f"  {label(mmi):<8} {mmi:5.1f} min  m {mi:+.2f}  share {si + mu:.3f} "
                      f"(of which by 2+ players {mu:.3f})")

        # fitted dip line
        xs = np.linspace(min(m.min(), -0.6), max(m.max(), 0.9), 200)
        xs = xs[(xs >= -0.75) & (xs <= 1.0)]
        d = np.array([dip(p, x) for x in xs])
        inside = (xs >= lo) & (xs <= hi)
        bot.fill_between(xs, d[:, 0] - 1.96 * d[:, 1], d[:, 0] + 1.96 * d[:, 1],
                         color=ps.SERIES, alpha=0.12, linewidth=0)
        bot.plot(xs[inside], d[inside, 0], color=ps.SERIES, linewidth=2,
                 label=f"fitted dip, between time controls with ≥ {MIN_SHARE:.0%} of games")
        for i, part in enumerate((xs < lo, xs > hi)):
            bot.plot(xs[part], d[part, 0], color=ps.SERIES, linewidth=2, linestyle=(0, (2, 2)),
                     label="straight line only (extrapolated)" if i == 0 else None)
        bot.axvspan(xs.min(), lo, color=ps.GRID, alpha=0.45, linewidth=0)
        bot.axvspan(hi, xs.max(), color=ps.GRID, alpha=0.45, linewidth=0)
        bot.axhline(0, color=ps.TEXT_MUTED, linewidth=0.8)
        bot.set_ylim(-0.42, 0.11)
        bot.axvline(0, color=ps.TEXT_MUTED, linewidth=0.8, linestyle=":")

        # common time controls (>= 4% of the pool's games) on the line
        main = [(mi, mmi, ti) for mi, mmi, ti in zip(m, mm, tot) if ti >= 0.04]
        for mi, mmi, _ in main:
            y, _s = dip(p, mi)
            bot.plot(mi, y, "o", ms=7, color=ps.SERIES, markeredgecolor=ps.SURFACE, markeredgewidth=1.5, zorder=5)
            bot.annotate(label(mmi), (mi, y), xytext=(-7, 7), textcoords="offset points",
                         ha="right", va="bottom", fontsize=7.5, color=ps.TEXT, fontweight="bold")
        # the headline elasticity: base = the dip at m = 0, slope = Σφ, ε(0) = slope / base
        base, base_se = dip(p, 0.0)
        slope, slope_se = float(wt @ beta), float(np.sqrt(wt @ V @ wt))
        e0, e0_se = ratio_se(wt, w_dip(p), beta, V)
        run = 0.25  # slope triangle: a step of 0.25 in m from the base
        bot.plot([0, run], [base, base], color=ps.SERIES_2, linewidth=1.3, zorder=6)
        bot.plot([run, run], [base, base + run * slope], color=ps.SERIES_2, linewidth=1.3, zorder=6)
        bot.text(run / 2, base - 0.008, f"Δm = {run}", ha="center", va="top", fontsize=7, color=ps.SERIES_2)
        bot.text(run + 0.02, base + run * slope / 2, f"Δdip = {run} × Σφ\n= {run * slope:+.3f}",
                 ha="left", va="center", fontsize=7, color=ps.SERIES_2)
        bot.plot(0, base, "o", ms=8, color=ps.SERIES_2, markeredgecolor=ps.SURFACE, markeredgewidth=1.5, zorder=7)
        bot.annotate(f"base: dip(0) = {base:+.3f}", (0, base), xytext=(4, -22), textcoords="offset points",
                     ha="left", va="top", fontsize=7.5, color=ps.SERIES_2, fontweight="bold")
        bot.text(0.02, 0.97,
                 f"At m = 0 ({np.exp(mean_lm[p]):.1f} min, the pool average):\n"
                 f"  ε(0) = Σφ / dip(0) = {slope:+.3f} / {base:+.3f} = {e0:+.2f} ({e0_se:.2f})\n"
                 f"  1% longer: Δm = 0.01, dip moves {0.01 * slope:+.4f} = {e0:+.2f}% of base",
                 transform=bot.transAxes, ha="left", va="top", fontsize=7.5, color=ps.TEXT, linespacing=1.45,
                 bbox=dict(facecolor=ps.SURFACE, edgecolor="none", pad=2))
        bot.set_xlabel("m = ln(max minutes) − pool mean", color=ps.TEXT_MUTED, fontsize=9)
        print(f"  at m = 0: base dip(0) {base:+.4f} ({base_se:.4f}), slope Σφ {slope:+.4f} ({slope_se:.4f}), "
              f"elasticity {e0:+.3f} ({e0_se:.3f})")

    axes[0, 0].set_ylabel("% of the pool's games", color=ps.TEXT_MUTED, fontsize=9)
    axes[1, 0].set_ylabel("Dip below R, Σ over d < 0\n(change in P(stop) vs counterfactual)",
                          color=ps.TEXT_MUTED, fontsize=9)
    h, l_ = axes[0, 0].get_legend_handles_labels()
    axes[0, 1].legend(h, l_, fontsize=7.5, frameon=False, loc="upper right")
    axes[1, 2].legend(fontsize=7.5, frameon=False, loc="lower right")
    fig.suptitle("The price only takes a few values: what “a 1% longer game” is read from",
                 x=0.01, ha="left", fontsize=12, fontweight="bold", color=ps.TEXT)
    fig.text(0.01, 0.935,
             "A game's max length is fixed by its time control, so m only takes one value per time control. "
             "Top: where the data are. Bottom: the fitted straight line in m\n"
             "(elasticity_time_depth.py --pool-dips), 95% CI shaded. Orange: the headline elasticity, the line's slope divided by its height "
             "at m = 0 (the base). Grey bands: the line alone, no games.\n"
             "Arc elasticities between real time controls, without the straight line: elasticity_arc.py. "
             f"{pc.DATES}; stop = break > {ARGS.gap} min.\n"
             "Player FE absorb a player's stop rate, not their dip: φ uses blue games (switchers, within player) and grey ones (between players).",
             fontsize=8.5, color=ps.TEXT_MUTED, va="top", linespacing=1.5)
    fig.tight_layout(rect=(0, 0, 1, 0.84))
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    out = FIG_DIR / f"elasticity_support_{TAG}.png"
    fig.savefig(out, dpi=200, facecolor=ps.SURFACE)
    plt.close(fig)
    print(f"\nWrote {out.relative_to(pc.ROOT)}")


if __name__ == "__main__":
    main()
