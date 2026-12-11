"""
Pushing, measure 1: depth of the dip in stopping below a round number R, after a
successful push (a win from below R) vs a failed push (a loss from below R).

Question: at the same distance below R, do players keep playing more after a game
that moved them closer to R than after one that moved them further away, beyond the
general difference between stopping after wins and after losses?

S_ij = 1 if game j was a win, 0 if a loss (draws dropped). Below R both are pushes,
since the pre-game rating was below R too. Losses that took the player from at or
above R to below it ("fell below R": pre >= R > post) are a different situation and
are dropped.

Common support. A loss costs at least about 4 points (median 6), so a failed push from
below R can't land just below R: at d = -1 ... -5 there are 18 ... 9,082 such losses
against about 91,000 wins. theta_k is estimated only at the k where S = 0 has at
least MIN_SHARE (default 0.5) of its mean count at d = -BW ... -BW+9 (K0; with the
main settings d = -25 ... -7 below R and every k above R). At the other k (just below
R) the few S = 0 games are dropped and only the S = 1 effect is estimated.

Equation (linear probability model, every game with -50 <= d <= 49,
d = post-game rating - nearest R; window K = -BW ... BW-1):
  stop_ij = alpha_i + lambda_g(j) + sum_{k in K} phi_k 1[d=k] + sum_{k in K0} theta_k 1[d=k] S
            + f(d) + S f_S(d) + kappa S + pool + R + e
  f, f_S    polynomials in d/50 of degree DEG (f_S: every term interacted with S).
            The d dummies absorb the games in K, so f is fitted from S = 0 games
            outside K and f + f_S + kappa from S = 1 games outside K.
  phi_k     S = 0 (failed push): stop rate at d = k minus its counterfactual f(k)
  theta_k   S = 1 minus S = 0 at d = k (k in K0); the S = 1 effect is phi_k + theta_k.
            For k outside K0 only S = 1 games remain, and phi_k is the S = 1 effect.
Reported (linear combinations; SEs from the clustered covariance):
  over the common support below R (k in K0, k < 0):
    Dip_{S=0} = sum phi_k, Dip_{S=1} = sum (phi_k + theta_k), Delta Dip = sum theta_k,
    each also as a mean per rating point;
  S = 1 only: the sum over the k just below R outside K0, and over all k < 0;
  the same three sums over k = 0 ... BW-1 (extra stopping at or above R).
Player FE absorbed by demeaning; SEs clustered by player.

Sample: the stop-hazard sample (pushing_common.py), R = 600 ... 2500 without 1500
(new accounts start there, so 1450-1549 is never used), minus draws and falls below R.
Players with one game left are dropped.

Input:  the session file (00_sessions/sessions.py: d04, or June-August with PANEL_SAMPLE=daily)
Output: zz_FELLOWSHIP PROJECT/05_analysis_pushing/figures/pushing_depth/pushing_depth_dNN_gapGG_bwBB_degP.png;
        tables printed.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/05_analysis_pushing/pushing_depth.py"            # main: 10 min, bw 25, degree 3
  uv run "zz_FELLOWSHIP PROJECT/05_analysis_pushing/pushing_depth.py" --deg 1
  uv run "zz_FELLOWSHIP PROJECT/05_analysis_pushing/pushing_depth.py" --check    # 5% of players vs statsmodels
"""

import argparse

import numpy as np
import polars as pl

import pushing_common as pc
from plot_style import plt

_args = argparse.ArgumentParser()
_args.add_argument("--gap", type=int, default=10, help="quitting cutoff (minutes)")
_args.add_argument("--bw", type=int, default=25, help="window K = -bw ... bw-1")
_args.add_argument("--deg", type=int, default=3, help="degree of f and f_S")
_args.add_argument("--min-share", type=float, default=0.5,
                   help="theta_k only where S = 0 has this share of its count far below R")
_args.add_argument("--check", action="store_true", help="5%% of players vs statsmodels")
ARGS = _args.parse_args()

BW, DEG = ARGS.bw, ARGS.deg
NEAR = list(range(-BW, BW))
TAG = f"d{pc.DAYS:02d}_gap{ARGS.gap}_bw{BW}_deg{DEG}"


SUPPORT = list(NEAR)  # set in build_sample: the k with both groups (K0)


class Design:
    def __init__(self, df):
        self.d = df["d"].to_numpy().astype(np.int64)
        self.S = df["S"].to_numpy().astype(np.float64)
        self.g = np.minimum(df["game_in_session"].to_numpy(), pc.G_CAP)
        self.pool = df["pool"].to_numpy()
        self.R = df["R"].to_numpy()
        self.pools = [p for p in pc.POOLS if (df["pool"] == p).any()]
        self.names = ([f"phi[{k}]" for k in NEAR] + [f"theta[{k}]" for k in SUPPORT]
                      + [f"(d/50)^{p}" for p in range(1, DEG + 1)]
                      + [f"S x (d/50)^{p}" for p in range(1, DEG + 1)] + ["kappa (S)"]
                      + [f"game {j}" for j in range(2, pc.G_CAP + 1)]
                      + [f"pool {p}" for p in self.pools[1:]]
                      + [f"R {r}" for r in pc.ROUNDS[1:]])
        self.k, self.n = len(self.names), len(self.d)

    def block(self, sl):
        d, S = self.d[sl], self.S[sl]
        near = [d == k for k in NEAR]
        x = d / pc.HALF
        poly = [x ** p for p in range(1, DEG + 1)]
        cols = (near + [near[NEAR.index(k)] * S for k in SUPPORT] + poly + [c * S for c in poly] + [S]
                + [self.g[sl] == j for j in range(2, pc.G_CAP + 1)]
                + pc.dummies(self.pool[sl], self.pools) + pc.dummies(self.R[sl], pc.ROUNDS))
        return np.column_stack(cols).astype(np.float64)


def w_s1(des, k):
    """Weights giving the S = 1 effect at d = k: phi_k (+ theta_k where estimated)."""
    w = np.zeros(des.k)
    w[NEAR.index(k)] = 1
    if k in SUPPORT:
        w[len(NEAR) + SUPPORT.index(k)] = 1
    return w


def build_sample():
    print(f"Building sessions (break > {ARGS.gap} min ends a session) ...", flush=True)
    s = pc.add_window(pc.drop_steps(pc.player_games(ARGS.gap), ARGS.gap))
    print(f"In a window (R = {pc.ROUNDS[0]}–{pc.ROUNDS[-1]}, no 1500): {s.height:,}")
    n = s.height
    s = s.filter(pl.col("score") != 0.5)
    print(f"  dropped {n - s.height:,} draws")
    n = s.height
    s = s.filter(~((pl.col("pre_elo") >= pl.col("R")) & (pl.col("post_elo") < pl.col("R"))))
    print(f"  dropped {n - s.height:,} falls below R (pre >= R > post)")
    s = s.with_columns(S=(pl.col("score") == 1.0).cast(pl.Int8))
    # common support: k where S = 0 has at least MIN_SHARE of its mean count far below R
    c0 = dict(s.filter((pl.col("S") == 0) & pl.col("d").is_between(-BW, BW - 1))
              .group_by("d").len().iter_rows())
    ref = np.mean([c0.get(k, 0) for k in range(-BW, -BW + 10)])
    SUPPORT[:] = [k for k in NEAR if c0.get(k, 0) >= ARGS.min_share * ref]
    gap = [k for k in NEAR if k not in SUPPORT]
    print(f"  S = 0 games per d far below R (d = −{BW} … −{BW - 9}): {ref:,.0f} on average; "
          f"θ_k estimated at {len(SUPPORT)} of {len(NEAR)} d values")
    print(f"  only S = 1 at d = {gap} (S = 0 games there: "
          f"{', '.join(f'{c0.get(k, 0):,}' for k in gap)}; dropped)")
    n = s.height
    s = s.filter(~((pl.col("S") == 0) & pl.col("d").is_in(gap)))
    print(f"  dropped {n - s.height:,} S = 0 games outside the common support")
    s, n1 = pc.drop_singletons(s)
    s = s.select("player_id", "session_id", "game_in_session", "stop", "S", "pool", "R", "d")
    print(f"  dropped {n1:,} games of players with one game; kept {s.height:,} games from "
          f"{s['player_id'].max() + 1:,} players")
    return s


def plot(des, beta, V, sums):
    nk = len(NEAR)
    ks = np.array(NEAR)
    s1 = [pc.lincom(w_s1(des, k), beta, V) for k in NEAR]
    sup = np.array([k in SUPPORT for k in NEAR])
    e1, se1 = np.array([e for e, _ in s1]), np.array([v for _, v in s1])
    phi, se0 = beta[:nk][sup], np.sqrt(np.diag(V)[:nk])[sup]
    fig, ax = pc.plot_style.new_figure()
    fig.set_size_inches(10, 5.6)
    muted = pc.plot_style.TEXT_MUTED
    ax.axhline(0, color=muted, linewidth=0.8)
    ax.axvline(-0.5, color=muted, linewidth=0.8, linestyle=":")
    for x, y, se, color, lab, off in [
            (ks, e1, se1, pc.plot_style.SERIES, "S = 1: after a win (successful push below R)", -0.15),
            (ks[sup], phi, se0, pc.plot_style.SERIES_2, "S = 0: after a loss (failed push below R)", 0.15)]:
        ax.errorbar(x + off, y, yerr=1.96 * se, fmt="o", ms=3.5, color=color, elinewidth=0.9,
                    capsize=0, label=lab)
    lo = max(k for k in NEAR if k < 0 and k not in SUPPORT) if any(
        k < 0 and k not in SUPPORT for k in NEAR) else None
    if lo is not None:
        hi = min(k for k in NEAR if k < 0 and k not in SUPPORT)
        ax.axvspan(hi - 0.5, lo + 0.5, color=pc.plot_style.GRID, alpha=0.6, zorder=0)
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    m = sums["below"]
    nb = sum(1 for k in SUPPORT if k < 0)
    notes = [f"{des.n:,} player-games (wins and losses), all time controls, {pc.DATES}; "
             f"stop = break > {ARGS.gap} min. R = {pc.ROUNDS[0]}–{pc.ROUNDS[-1]} (no 1500).",
             f"Each point: stop rate at d minus its group's counterfactual (degree-{DEG} polynomial",
             f"fitted to d < −{BW} or d > {BW - 1}). Player FE, game-number, pool, R dummies. 95% CIs.",
             f"Below R, d = {min(SUPPORT)} … {max(k for k in SUPPORT if k < 0)}, mean per point: "
             f"S = 1 {m['S=1'][0] / nb:+.4f}, S = 0 {m['S=0'][0] / nb:+.4f}, difference "
             f"{m['diff'][0] / nb:+.4f} (SE {m['diff'][1] / nb:.4f}).",
             "Grey: a loss from below R can't land this close to R, so only S = 1 is shown."]
    pc.plot_style.add_titles(ax, "The pull of a round number after a successful vs a failed push",
                             notes, "Post-game rating minus nearest round number R (d)",
                             "Change in P(stop) vs counterfactual")
    (pc.FIG_DIR / "pushing_depth").mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    out = pc.FIG_DIR / "pushing_depth" / f"pushing_depth_{TAG}.png"
    fig.savefig(out, dpi=200, facecolor=pc.plot_style.SURFACE)
    plt.close(fig)
    print(f"Wrote {out.relative_to(pc.ROOT)}")


def main():
    s = build_sample()
    if ARGS.check:
        s = s.filter(pl.col("player_id") % 20 == 0).with_columns(
            player_id=pl.col("player_id").rank("dense").cast(pl.Int64) - 1)
        des = Design(s)
        print("\nCheck on 5% of players:")
        pc.check_vs_statsmodels(des.block, des.k, des.n, s["stop"].to_numpy().astype(np.float64),
                                s["player_id"].to_numpy(), [NEAR.index(-10), len(NEAR) + SUPPORT.index(-10)])
        return

    y = s["stop"].to_numpy().astype(np.float64)
    d, S = s["d"].to_numpy(), s["S"].to_numpy()
    near = (d >= -BW) & (d <= BW - 1)
    print(f"\nWindow K = −{BW} … {BW - 1}: {near.sum():,} games; outside: {(~near).sum():,}")
    print("Raw stop rates:")
    for lab, m in [("outside K", ~near), ("below R in K", near & (d < 0)),
                   ("at/above R in K", near & (d >= 0))]:
        print(f"  {lab:<16} S = 1 (win) {y[m & (S == 1)].mean():.4f} "
              f"(n = {(m & (S == 1)).sum():,}),  S = 0 (loss) {y[m & (S == 0)].mean():.4f} "
              f"(n = {(m & (S == 0)).sum():,})")

    des = Design(s)
    pid = s["player_id"].to_numpy()
    del s
    print(f"Fitting ({des.k} regressors, degree {DEG}) ...", flush=True)
    beta, V = pc.fit_chunked(des.block, des.k, des.n, y, pid)

    nk = len(NEAR)
    sums = {}
    below_sup = [k for k in SUPPORT if k < 0]
    for side, ks in [("below", below_sup), ("above", [k for k in NEAR if k >= 0])]:
        w0, wd = np.zeros(des.k), np.zeros(des.k)
        for k in ks:
            w0[NEAR.index(k)] = 1
            wd[nk + SUPPORT.index(k)] = 1
        sums[side] = {"S=0": pc.lincom(w0, beta, V), "S=1": pc.lincom(w0 + wd, beta, V),
                      "diff": pc.lincom(wd, beta, V), "n": len(ks)}

    print(f"\nSums of the per-d effects (and means per rating point); SEs clustered by player")
    for side, lab in [("below", f"below R, common support (d = {below_sup[0]} … {below_sup[-1]})"),
                      ("above", f"at or above R (d = 0 … {BW - 1})")]:
        print(f"  {lab}")
        nb = sums[side]["n"]
        for key, name in [("S=0", "Dip, S = 0 (after a loss)  Σφ"),
                          ("S=1", "Dip, S = 1 (after a win)   Σ(φ+θ)"),
                          ("diff", "Difference S=1 − S=0      Σθ")]:
            e, se = sums[side][key]
            print(f"    {name:<34} {e:+.4f} ({se:.4f})   mean per point {e / nb:+.5f} ({se / nb:.5f})")
    only1 = [k for k in NEAR if k < 0 and k not in SUPPORT]
    for lab, ks in [(f"S = 1 only, d = {only1[0]} … {only1[-1]}" if only1 else None, only1),
                    (f"S = 1, all of d = −{BW} … −1", [k for k in NEAR if k < 0])]:
        if lab:
            e, se = pc.lincom(sum(w_s1(des, k) for k in ks), beta, V)
            print(f"  {lab:<36} sum {e:+.4f} ({se:.4f})   mean per point {e / len(ks):+.5f} ({se / len(ks):.5f})")
    i = des.names.index("kappa (S)")
    print(f"\nkappa (S = 1 vs S = 0 at d = 0 of the counterfactual): {beta[i]:+.4f} ({np.sqrt(V[i, i]):.4f})")
    print("Per-d effects: φ_k (S = 0), φ_k + θ_k (S = 1), θ_k (difference), SEs:")
    for j, k in enumerate(NEAR):
        e1, s1 = pc.lincom(w_s1(des, k), beta, V)
        if k in SUPPORT:
            i = nk + SUPPORT.index(k)
            print(f"  d = {k:+3d}: S=0 {beta[j]:+.4f} ({np.sqrt(V[j, j]):.4f})  S=1 {e1:+.4f} ({s1:.4f})"
                  f"  θ {beta[i]:+.4f} ({np.sqrt(V[i, i]):.4f})")
        else:
            print(f"  d = {k:+3d}: S=0 —                 S=1 {e1:+.4f} ({s1:.4f})")
    plot(des, beta, V, sums)


if __name__ == "__main__":
    main()
