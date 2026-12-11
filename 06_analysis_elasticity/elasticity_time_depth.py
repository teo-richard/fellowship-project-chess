"""
Elasticity of pushing with respect to time per game, using the dip below R: the dip delta
of ../03_analysis_stop/stop_hazard_split.py, every game whatever its result (not measure 1
of ../05_analysis_pushing/pushing.md, which splits it by a successful vs a failed push).
Does the dip in stopping below a round number R get shallower when one more game takes
longer? The elasticity of pushing with respect to
the maximum time per game.

Price: m = log of the game's maximum length in minutes, 2 x (base + 40 x increment)
(pushing_common.max_minutes; e.g. 1+0 -> 2, 3+0 -> 6, 5+0 -> 10, 10+0 -> 20), of the
game just played, a stand-in for the next game's (players mostly repeat a time
control). Centered at the sample mean, so theta_k is the effect at the average price.
--within-pool: m minus its mean within the rating pool, so only variation inside a pool
counts (e.g. 3+0 vs 5+0 blitz), not bullet vs rapid.
--pool-dips (implies --within-pool): each rating pool also gets its own dip and its own
counterfactual shape, sum_k psi_{p,k} 1[d=k] 1[pool=p] + 1[pool=p] f_p(d) for every pool p
but the reference (bullet). Then phi_k can only come from comparing faster and slower
games within the same pool, by construction. theta_k is the reference pool's effect; the
elasticity's denominator is the game-weighted average dip over pools,
sum_k (theta_k + sum_p share_p psi_{p,k}).
--pool-slopes (implies --pool-dips): each pool also gets its own price slope, of the dip
and of the counterfactual: + sum_k phi_{p,k} 1[d=k] m 1[pool=p] + m 1[pool=p] (kappa_p
+ f_{m,p}(d)) for every pool p but bullet. Without it, phi is one slope for all pools
(a weighted average of the within-pool slopes) and the per-pool elasticities differ only
through each pool's base dip. With it, pool p's slope is phi_k + phi_{p,k}, its
elasticity at its average length is sum (phi_k + phi_{p,k}) / sum (theta_k + psi_{p,k}),
and a Wald test asks whether the slopes below R are equal across pools. The pooled
elasticity is then that of the game-weighted average dip, using the game-weighted slope
sum_k (phi_k + sum_p share_p phi_{p,k}).

Equation (linear probability model, every game with -50 <= d <= 49, d = post-game
rating - nearest R; window K = -BW ... BW-1):
  stop_ij = alpha_i + lambda_g(j) + sum_{k in K} theta_k 1[d=k] + sum_{k in K} phi_k 1[d=k] m
            + f(d) + m f_m(d) + kappa m + result + pool + R + e
  f, f_m    polynomials in d/50 of degree DEG (f_m: every term times m). The d dummies
            absorb the games in K, so the counterfactual and its slope in m are fitted
            from games outside K.
  theta_k     stop rate at d = k minus the counterfactual, at the average price
  phi_k   how that effect changes per unit of log(max minutes)
The dip below R at price m is sum_{k<0} (theta_k + phi_k m), so
  elasticity of the dip w.r.t. max minutes = sum_{k<0} phi_k / sum_{k<0} theta_k
(SE by the delta method). Negative: a 1% longer game makes the dip shallower by that %.
The same for the excess above R (k >= 0). Player FE absorbed by demeaning; SEs
clustered by player.

Mechanical benchmark (as for measure 3): the dip is a difference in stop probabilities,
and the counterfactual stop rate p_k itself moves with m (slope kappa + f_m(k)). If round
numbers changed stopping by a fixed proportion, the dip would move with p_k even with no
price response. Two versions, since a hazard has two natural scales:
  stop scale      dip_k proportional to p_k:       benchmark = dip-weighted avg of  p_k'/p_k
  continue scale  dip_k proportional to 1 - p_k:   benchmark = dip-weighted avg of -p_k'/(1-p_k)
The price response beyond the mechanical one = elasticity - benchmark (delta method).

Sample: the stop-hazard sample (pushing_common.py), every rated pool except
ultrabullet (one time control, 15+0), R = 600 ... 2500 without 1500 (new accounts
start there, so 1450-1549 is never used). Players with one game are dropped.

Input:  the session file (00_sessions/sessions.py: d04, or June-August with PANEL_SAMPLE=daily)
Notation: m here is the centred log price m~ = ln(max minutes) - m_bar, m_bar = the mean of
ln(max minutes) (overall, or within the pool).
Per pool (--pool-dips): pool p's dip at price m is sum_{k<0} (theta_k + psi_{p,k} + phi_k m)
(no psi for bullet, the reference), so its elasticity is
  eps_p(m) = sum phi_k / (sum theta_k + sum psi_{p,k} + m sum phi_k),
reported at each pool's average length (m = 0) and at common time controls
(m = ln(max minutes) - the pool's mean log max minutes). Also the game-weighted average
of the pools' elasticities, sum_p share_p eps_p(0). All with delta-method SEs.

Output: zz_FELLOWSHIP PROJECT/06_analysis_elasticity/figures/elasticity_time_depth/elasticity_time_depth_dNN_gapGG_bwBB[_withinpool|_pooldips|_poolslopes].png;
        zz_FELLOWSHIP PROJECT/06_analysis_elasticity/results/elasticity_time_depth_<same tag>.npz
        (coefficients, clustered covariance, names, pool shares and mean log minutes, so any
        other ratio can be computed without refitting);
        tables printed.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_time_depth.py"                 # all variation
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_time_depth.py" --within-pool   # within pool only
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_time_depth.py" --pool-dips     # + a dip per pool
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_time_depth.py" --pool-slopes   # + a price slope per pool
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_time_depth.py" --check
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import polars as pl
from scipy.stats import chi2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "05_analysis_pushing"))
import pushing_common as pc  # noqa: E402  (shared sample and chunked FE regression)
from plot_style import plt  # noqa: E402

FIG_DIR = Path(__file__).resolve().parent / "figures" / "elasticity_time_depth"
RES_DIR = Path(__file__).resolve().parent / "results"
# common time controls for the per-pool table: (pool, label, max minutes)
TIME_CONTROLS = [("bullet", "1+0", 2.0), ("bullet", "2+1", 16 / 3), ("blitz", "3+0", 6.0),
                 ("blitz", "3+2", 26 / 3), ("blitz", "5+0", 10.0), ("blitz", "5+3", 14.0),
                 ("rapid", "10+0", 20.0), ("rapid", "10+5", 80 / 3), ("rapid", "15+10", 130 / 3)]

_args = argparse.ArgumentParser()
_args.add_argument("--gap", type=int, default=10, help="quitting cutoff (minutes)")
_args.add_argument("--bw", type=int, default=25, help="window K = -bw ... bw-1")
_args.add_argument("--deg", type=int, default=3, help="degree of f and f_m")
_args.add_argument("--within-pool", action="store_true", help="m relative to its pool mean")
_args.add_argument("--pool-dips", action="store_true",
                   help="each pool its own dip and counterfactual (implies --within-pool)")
_args.add_argument("--check", action="store_true", help="5%% of players vs statsmodels")
_args.add_argument("--pool-slopes", action="store_true",
                   help="each pool also its own price slope of the dip and the counterfactual "
                        "(implies --pool-dips)")
ARGS = _args.parse_args()
if ARGS.pool_slopes:
    ARGS.pool_dips = True
if ARGS.pool_dips:
    ARGS.within_pool = True

BW, DEG = ARGS.bw, ARGS.deg
NEAR = list(range(-BW, BW))
TAG = (f"d{pc.DAYS:02d}_gap{ARGS.gap}_bw{BW}"
       + ("_poolslopes" if ARGS.pool_slopes else "_pooldips" if ARGS.pool_dips
          else "_withinpool" if ARGS.within_pool else ""))
POOLS = [p for p in pc.POOLS if p != "ultrabullet"]


class Design:
    def __init__(self, df):
        self.d = df["d"].to_numpy().astype(np.int64)
        self.m = df["m"].to_numpy().astype(np.float64)
        self.g = np.minimum(df["game_in_session"].to_numpy(), pc.G_CAP)
        self.score = df["score"].to_numpy()
        self.pool = df["pool"].to_numpy()
        self.R = df["R"].to_numpy()
        self.pools = [p for p in POOLS if (df["pool"] == p).any()]
        self.names = ([f"theta[{k}]" for k in NEAR] + [f"phi[{k}]" for k in NEAR]
                      + [f"(d/50)^{p}" for p in range(1, DEG + 1)]
                      + [f"m x (d/50)^{p}" for p in range(1, DEG + 1)] + ["kappa (m)"]
                      + [f"game {j}" for j in range(2, pc.G_CAP + 1)] + ["draw", "loss"]
                      + [f"pool {p}" for p in self.pools[1:]] + [f"R {r}" for r in pc.ROUNDS[1:]])
        if ARGS.pool_dips:
            self.psi_start = len(self.names)
            for p in self.pools[1:]:
                self.names += [f"psi[{p},{k}]" for k in NEAR]
            for p in self.pools[1:]:
                self.names += [f"{p} x (d/50)^{q}" for q in range(1, DEG + 1)]
            self.share = {p: float((self.pool == p).mean()) for p in self.pools}
        if ARGS.pool_slopes:
            self.php_start = len(self.names)
            for p in self.pools[1:]:
                self.names += [f"phi[{p},{k}]" for k in NEAR]
            self.kp_start = len(self.names)
            for p in self.pools[1:]:
                self.names += [f"{p} x kappa (m)"] + [f"{p} x m x (d/50)^{q}" for q in range(1, DEG + 1)]
        self.k, self.n = len(self.names), len(self.d)

    def block(self, sl):
        d, m = self.d[sl], self.m[sl]
        near = [d == k for k in NEAR]
        x = d / pc.HALF
        poly = [x ** p for p in range(1, DEG + 1)]
        s = self.score[sl]
        cols = (near + [c * m for c in near] + poly + [c * m for c in poly] + [m]
                + [self.g[sl] == j for j in range(2, pc.G_CAP + 1)] + [s == 0.5, s == 0.0]
                + pc.dummies(self.pool[sl], self.pools) + pc.dummies(self.R[sl], pc.ROUNDS))
        if ARGS.pool_dips:
            pool = self.pool[sl]
            ind = [pool == p for p in self.pools[1:]]
            cols += [i & c for i in ind for c in near]
            cols += [i * c for i in ind for c in poly]
        if ARGS.pool_slopes:
            cols += [(i & c) * m for i in ind for c in near]
            for i in ind:
                cols += [i * m] + [i * c * m for c in poly]
        return np.column_stack(cols).astype(np.float64)

    def w_dip(self, k):
        """Weights giving the (game-weighted, across pools) effect at d = k at the average price."""
        w = np.zeros(self.k)
        j = NEAR.index(k)
        w[j] = 1
        if ARGS.pool_dips:
            for i, p in enumerate(self.pools[1:]):
                w[self.psi_start + i * len(NEAR) + j] = self.share[p]
        return w

    def w_phi(self, k, mix=None):
        """Weights for the price slope of the effect at d = k: phi_k, plus with --pool-slopes
        the pools' own slopes weighted by mix (default: each pool's share of games)."""
        mix = self.share if mix is None and ARGS.pool_slopes else mix
        w = np.zeros(self.k)
        j = NEAR.index(k)
        w[len(NEAR) + j] = 1
        if ARGS.pool_slopes:
            for i, p in enumerate(self.pools[1:]):
                w[self.php_start + i * len(NEAR) + j] = mix[p]
        return w

    def w_phi_pool(self, i, k):
        """Weights for pool i's own price slope at d = k (phi_k + phi_{p,k})."""
        w = np.zeros(self.k)
        j = NEAR.index(k)
        w[len(NEAR) + j] = 1
        if ARGS.pool_slopes and i > 0:
            w[self.php_start + (i - 1) * len(NEAR) + j] = 1
        return w


def build_sample():
    print(f"Building sessions (break > {ARGS.gap} min ends a session) ...", flush=True)
    s = pc.add_window(pc.drop_steps(pc.player_games(ARGS.gap), ARGS.gap))
    s = s.filter(pl.col("pool").is_in(POOLS) & pl.col("max_min").is_not_null() & (pl.col("max_min") > 0))
    print(f"In a window (R = {pc.ROUNDS[0]}–{pc.ROUNDS[-1]}, no 1500), no ultrabullet: {s.height:,}")
    s = s.with_columns(lm=pl.col("max_min").log())
    # pool means of log max minutes, the same ones m is centered on with --within-pool
    POOL_MEAN_LM.update(s.group_by("pool").agg(pl.col("lm").mean()).iter_rows())
    if ARGS.within_pool:
        s = s.with_columns(m=pl.col("lm") - pl.col("lm").mean().over("pool"))
    else:
        s = s.with_columns(m=pl.col("lm") - pl.col("lm").mean())
    s, n1 = pc.drop_singletons(s)
    print(f"  dropped {n1:,} games of players with one game; kept {s.height:,} from "
          f"{s['player_id'].max() + 1:,} players")
    print(f"  max minutes: mean {s['max_min'].mean():.1f}, geometric mean {np.exp(s['lm'].mean()):.1f}; "
          f"sd of m {s['m'].std():.3f}")
    # within-player variation in m
    w = s.select((pl.col("m") - pl.col("m").mean().over("player_id")).std()).item()
    print(f"  sd of m within player: {w:.3f}")
    print("  by pool: " + "; ".join(
        f"{p} {n:,} games, geometric mean {np.exp(lm):.1f} min"
        for p, n, lm in s.group_by("pool").agg(pl.len(), pl.col("lm").mean()).sort("len", descending=True).iter_rows()))
    # per-d means near R, for the mechanical benchmark: stop rate, m and pool mix in each bin
    # (with the d dummies and player FE, residuals sum to zero within each bin, so the mean
    # fitted value in bin k equals its mean stop rate)
    b = (s.filter(pl.col("d").is_between(-BW, BW - 1)).group_by("d")
         .agg(pl.col("stop").mean().alias("y"), pl.col("m").mean().alias("m"),
              *[(pl.col("pool") == p).mean().alias(p) for p in POOLS]).sort("d"))
    for row in b.iter_rows(named=True):
        BIN[row["d"]] = row
    return s.select("player_id", "game_in_session", "stop", "score", "pool", "R", "d", "m")


POOL_MEAN_LM = {}
BIN = {}  # d -> {"y": mean stop, "m": mean m, pool: share of the bin's games}


def benchmark(des, beta, V):
    """Mechanical benchmark for the dip's elasticity.

    The dip is a difference in stop probabilities. If round numbers changed stopping by a
    fixed proportion, the dip would move with the counterfactual stop rate p_k by itself:
      stop scale:      dip_k = c_k p_k        ->  elasticity of dip_k = dp_k/dm / p_k
      continue scale:  dip_k = -c_k (1 - p_k) ->  elasticity of dip_k = -dp_k/dm / (1 - p_k)
    and the elasticity of the summed dip is the dip-weighted average over k. dp_k/dm =
    kappa + f_m(k) (the counterfactual's slope in m). p_k (at m = 0) = mean stop in bin k
    minus the fitted dip terms there, minus dp_k/dm x mean m in the bin.
    The bins' mean stop rates are treated as known (about 9 million games below R)."""
    nk = len(NEAR)
    ik = des.names.index("kappa (m)")
    ifm = [des.names.index(f"m x (d/50)^{q}") for q in range(1, DEG + 1)]

    def w_bin_dip(k):
        """Weights for the dip at d = k for the bin's own pool mix (at m = 0)."""
        w = np.zeros(des.k)
        j = NEAR.index(k)
        w[j] = 1
        if ARGS.pool_dips:
            for i, p in enumerate(des.pools[1:]):
                w[des.psi_start + i * nk + j] = BIN[k][p]
        return w

    def w_slope(k):
        """Counterfactual slope in m at d = k, for the bin's own pool mix."""
        w = np.zeros(des.k)
        w[ik] = 1
        for q, i in enumerate(ifm, start=1):
            w[i] = (k / pc.HALF) ** q
        if ARGS.pool_slopes:
            for i, p in enumerate(des.pools[1:]):
                base = des.kp_start + i * (DEG + 1)
                w[base] = BIN[k][p]
                for q in range(1, DEG + 1):
                    w[base + q] = BIN[k][p] * (k / pc.HALF) ** q
        return w

    out = {}
    for side, ks in [("below R", [k for k in NEAR if k < 0]), ("at or above R", [k for k in NEAR if k >= 0])]:
        wd = [des.w_dip(k) for k in ks]
        wbd = [w_bin_dip(k) for k in ks]
        ws = [w_slope(k) for k in ks]
        wth = [des.w_phi(k, BIN[k]) if ARGS.pool_slopes else des.w_phi(k) for k in ks]
        wtg = [des.w_phi(k) for k in ks]  # game-weighted slope, for the elasticity

        def parts(b):
            dip = np.array([w @ b for w in wd])
            slope = np.array([w @ b for w in ws])
            p = np.array([BIN[k]["y"] - (wb @ b) - (wt @ b + sl) * BIN[k]["m"]
                          for k, wb, wt, sl in zip(ks, wbd, wth, slope)])
            return dip, slope, p

        def eps(b):
            return sum(w @ b for w in wtg) / sum(w @ b for w in wd)

        def bench_stop(b):
            dip, slope, p = parts(b)
            return float((dip * slope / p).sum() / dip.sum())

        def bench_cont(b):
            dip, slope, p = parts(b)
            return float((dip * -slope / (1 - p)).sum() / dip.sum())

        dip, slope, p = parts(beta)
        res = {"p": float(p.mean()), "slope": float(slope.mean()),
               "eps": delta(eps, beta, V), "stop": delta(bench_stop, beta, V),
               "cont": delta(bench_cont, beta, V),
               "eps-stop": delta(lambda b: eps(b) - bench_stop(b), beta, V),
               "eps-cont": delta(lambda b: eps(b) - bench_cont(b), beta, V)}
        out[side] = res
        print(f"  {side}: counterfactual stop rate (avg over d, m = 0) {res['p']:.4f}, "
              f"its slope in m {res['slope']:+.4f}")
        print(f"    elasticity of the effect, Σφ/Σθ                          {res['eps'][0]:+.3f} ({res['eps'][1]:.3f})")
        print(f"    benchmark, effect proportional to the stop rate          {res['stop'][0]:+.3f} ({res['stop'][1]:.3f})")
        print(f"    benchmark, effect proportional to the continue rate      {res['cont'][0]:+.3f} ({res['cont'][1]:.3f})")
        print(f"    elasticity minus stop-scale benchmark                    {res['eps-stop'][0]:+.3f} ({res['eps-stop'][1]:.3f})")
        print(f"    elasticity minus continue-scale benchmark                {res['eps-cont'][0]:+.3f} ({res['eps-cont'][1]:.3f})")
    return out


def delta(fun, beta, V, h=1e-7):
    """Value of a scalar function of the coefficients and its delta-method SE (numerical
    gradient; the functions here are ratios of linear combinations, smooth near beta)."""
    f0 = fun(beta)
    g = np.zeros_like(beta)
    nz = np.flatnonzero(np.abs(V).sum(axis=0) > 0)
    for i in nz:
        b = beta.copy()
        b[i] += h
        g[i] = (fun(b) - f0) / h
    return f0, float(np.sqrt(g @ V @ g))


def ratio(wn, wd, beta, V):
    """num/den and its delta-method SE."""
    a, b = wn @ beta, wd @ beta
    gvec = wn / b - wd * a / b ** 2
    return a / b, float(np.sqrt(gvec @ V @ gvec))


def plot(des, beta, V, out_rows):
    nk = len(NEAR)
    ks = np.array(NEAR)
    avg = [pc.lincom(des.w_dip(k), beta, V) for k in NEAR]
    theta, sp = np.array([e for e, _ in avg]), np.array([s for _, s in avg])
    tavg = [pc.lincom(des.w_phi(k), beta, V) for k in NEAR]
    th, st = np.array([e for e, _ in tavg]), np.array([s for _, s in tavg])
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), facecolor=pc.plot_style.SURFACE)
    for ax, y, se, color, lab in [(axes[0], theta, sp, pc.plot_style.SERIES, "θₖ: effect at the average max time"),
                                  (axes[1], th, st, pc.plot_style.SERIES_2, "φₖ: change per unit of $\\tilde{m}$" + (" (game-weighted over pools)" if ARGS.pool_slopes else ""))]:
        ax.set_facecolor(pc.plot_style.SURFACE)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.axhline(0, color=pc.plot_style.TEXT_MUTED, linewidth=0.8)
        ax.axvline(-0.5, color=pc.plot_style.TEXT_MUTED, linewidth=0.8, linestyle=":")
        ax.errorbar(ks, y, yerr=1.96 * se, fmt="o", ms=3, color=color, elinewidth=0.9, capsize=0)
        ax.set_title(lab, fontsize=10, color=pc.plot_style.TEXT, loc="left")
        ax.set_xlabel("d = post-game rating − R", color=pc.plot_style.TEXT_MUTED, fontsize=9)
        ax.tick_params(colors=pc.plot_style.TEXT_MUTED, labelsize=8)
        ax.grid(axis="y", color=pc.plot_style.GRID, linewidth=0.8)
    axes[0].set_ylabel("Change in P(stop) vs counterfactual", color=pc.plot_style.TEXT_MUTED, fontsize=9)
    which = ("within pool, a dip and a slope per pool" if ARGS.pool_slopes else
             "within pool, a dip per pool" if ARGS.pool_dips else
             "within pool" if ARGS.within_pool else "all variation")
    fig.suptitle(f"Pushing toward a round number and the time one more game takes ({which})",
                 x=0.01, ha="left", fontsize=12, fontweight="bold", color=pc.plot_style.TEXT)
    fig.text(0.01, 0.925, f"{des.n:,} player-games, {pc.DATES}; stop = break > {ARGS.gap} min. "
             f"Player FE; degree-{DEG} counterfactual outside d = −{BW} … {BW - 1}. 95% CIs.\n"
             "Elasticity of the effect w.r.t. max minutes (Σφ / Σθ): " + out_rows,
             fontsize=8.5, color=pc.plot_style.TEXT_MUTED, va="top", linespacing=1.5)
    fig.tight_layout(rect=(0, 0, 1, 0.85))
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    out = FIG_DIR / f"elasticity_time_depth_{TAG}.png"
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
                                s["player_id"].to_numpy(), [NEAR.index(-5), len(NEAR) + NEAR.index(-5)]
                                + ([des.php_start + NEAR.index(-5)] if ARGS.pool_slopes else []))
        return
    y = s["stop"].to_numpy().astype(np.float64)
    pid = s["player_id"].to_numpy()
    des = Design(s)
    del s
    print(f"Fitting ({des.k} regressors) ...", flush=True)
    beta, V = pc.fit_chunked(des.block, des.k, des.n, y, pid,
                             chunk=200_000 if ARGS.pool_dips else 500_000)

    nk = len(NEAR)
    lines = []
    print("\nSums over d (SEs clustered by player); elasticity = Σφ / Σθ (delta method)")
    for side, ks in [("below R", [k for k in NEAR if k < 0]), ("at or above R", [k for k in NEAR if k >= 0])]:
        wp, wt = np.zeros(des.k), np.zeros(des.k)
        for k in ks:
            wp += des.w_dip(k)
            wt += des.w_phi(k)
        (ep, sp), (et, st) = pc.lincom(wp, beta, V), pc.lincom(wt, beta, V)
        el, se = ratio(wt, wp, beta, V)
        print(f"  {side:<14} Σθ {ep:+.4f} ({sp:.4f})   Σφ {et:+.4f} ({st:.4f})   "
              f"elasticity {el:+.3f} ({se:.3f})")
        lines.append(f"{side}: elasticity {el:+.2f} ({se:.2f})")
    if ARGS.pool_dips:
        print("  dip below R by pool at the average price (Σ over d < 0):")
        below = [k for k in NEAR if k < 0]
        for i, p in enumerate(des.pools):
            w = np.zeros(des.k)
            for k in below:
                w[NEAR.index(k)] = 1
                if i > 0:
                    w[des.psi_start + (i - 1) * nk + NEAR.index(k)] = 1
            e, s_ = pc.lincom(w, beta, V)
            print(f"    {p:<10} {e:+.4f} ({s_:.4f})   share of games {des.share[p]:.3f}")
    i = des.names.index("kappa (m)")
    print(f"  kappa (stopping per unit log max minutes, far from R): {beta[i]:+.4f} ({np.sqrt(V[i, i]):.4f})")
    print("Per-d effects: θ_k (average price, game-weighted over pools), φ_k (per unit of m"
          + (", game-weighted over pools" if ARGS.pool_slopes else "") + "):")
    for j, k in enumerate(NEAR):
        e, s_ = pc.lincom(des.w_dip(k), beta, V)
        et, st_ = pc.lincom(des.w_phi(k), beta, V)
        print(f"  d = {k:+3d}: θ {e:+.4f} ({s_:.4f})   φ {et:+.4f} ({st_:.4f})")
    if ARGS.pool_dips:
        below = [k for k in NEAR if k < 0]
        wts = [sum(des.w_phi_pool(i, k) for k in below) for i in range(len(des.pools))]

        def w_pool_dip(i):
            w = np.zeros(des.k)
            for k in below:
                w[NEAR.index(k)] = 1
                if i > 0:
                    w[des.psi_start + (i - 1) * nk + NEAR.index(k)] = 1
            return w

        wdips = [w_pool_dip(i) for i in range(len(des.pools))]

        def eps(i, m):
            return lambda b: (wts[i] @ b) / (wdips[i] @ b + m * (wts[i] @ b))

        print("\nElasticity of the dip below R by pool (delta-method SEs):")
        if ARGS.pool_slopes:
            print("  at each pool's average max length (m = 0): eps_p = Σ(φ + φ_p) / Σ(θ + ψ_p), "
                  "each pool its own slope")
        else:
            print("  at each pool's average max length (m = 0): eps_p = Σφ / (Σθ + Σψ_p), "
                  "one slope Σφ for all pools")
        for i, p in enumerate(des.pools):
            e, se = delta(eps(i, 0.0), beta, V)
            sl, sls = pc.lincom(wts[i], beta, V)
            print(f"    {p:<10} {e:+.3f} ({se:.3f})   slope Σφ {sl:+.4f} ({sls:.4f})   "
                  f"share of games {des.share[p]:.3f}, "
                  f"pool mean max length {np.exp(POOL_MEAN_LM[p]):.1f} min")
        shares = np.array([des.share[p] for p in des.pools])
        e, se = delta(lambda b: sum(sh * eps(i, 0.0)(b) for i, sh in enumerate(shares)), beta, V)
        print(f"  game-weighted average of the pool elasticities: {e:+.3f} ({se:.3f})")
        e, se = delta(lambda b: sum(sh * (wts[i] @ b) for i, sh in enumerate(shares))
                      / sum(sh * (wdips[i] @ b) for i, sh in enumerate(shares)), beta, V)
        print(f"  elasticity of the game-weighted average dip:    {e:+.3f} ({se:.3f})")
        if ARGS.pool_slopes:
            # Wald test: the pools' slopes below R (Σφ_p, the difference from bullet) are all 0
            Rm = np.array([wts[i] - wts[0] for i in range(1, len(des.pools))])
            for lab, rows in [("all pools", list(range(len(Rm)))),
                              ("bullet, blitz, rapid", [i - 1 for i, p in enumerate(des.pools)
                                                        if p in ("blitz", "rapid")])]:
                r = Rm[rows] @ beta
                W = float(r @ np.linalg.solve(Rm[rows] @ V @ Rm[rows].T, r))
                print(f"  Wald test, equal slopes below R ({lab}): chi2({len(rows)}) = {W:.2f}, "
                      f"p = {chi2.sf(W, len(rows)):.3f}")
        print("  at common time controls: eps_p(m), m = ln(max minutes) - pool mean log max minutes")
        for p, lab, mm in TIME_CONTROLS:
            if p not in des.pools:
                continue
            i = des.pools.index(p)
            m = np.log(mm) - POOL_MEAN_LM[p]
            dip, dse = pc.lincom(wdips[i] + m * wts[i], beta, V)
            e, se = delta(eps(i, m), beta, V)
            print(f"    {p:<7} {lab:<6} {mm:5.1f} min  m {m:+.2f}  dip {dip:+.4f} ({dse:.4f})  "
                  f"elasticity {e:+.3f} ({se:.3f})")

    print("\nMechanical benchmark: the elasticity the effect would have if it were a fixed "
          "proportion of the counterfactual stop rate (or continue rate); delta-method SEs")
    benchmark(des, beta, V)

    RES_DIR.mkdir(parents=True, exist_ok=True)
    out = RES_DIR / f"elasticity_time_depth_{TAG}.npz"
    np.savez(out, beta=beta, V=V, names=np.array(des.names),
             shares=np.array([des.share.get(p, np.nan) for p in des.pools]) if ARGS.pool_dips else np.array([]),
             pools=np.array(des.pools), pool_mean_lm=np.array([POOL_MEAN_LM.get(p, np.nan) for p in des.pools]))
    print(f"Wrote {out.relative_to(pc.ROOT)}")
    plot(des, beta, V, "; ".join(lines) + ".")


if __name__ == "__main__":
    main()
