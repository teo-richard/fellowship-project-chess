"""
Arc elasticities of pushing with respect to time per game, between time controls that
people actually play, without assuming that pushing is a straight line in log max minutes.

The point elasticities (elasticity_time_depth.py, elasticity_time_persistence.py) are
measured at the pool's geometric-mean length: the slope of a straight line in
m~ = ln m - m_bar (m = max minutes, m_bar = the pool's mean of ln m), divided by the
line's height at m~ = 0. Here each common
time control c gets its own dip (depth) or its own real - placebo premium (persistence),
and two time controls A and B of the same pool are compared directly with the MIDPOINT
(arc) elasticity:

  eps_AB = [(Y_B - Y_A) / ((Y_A + Y_B) / 2)] / [(M_B - M_A) / ((M_A + M_B) / 2)]

  Y_c   the dip below R (depth) or the premium (persistence) at time control c
  M_c   max minutes of c, 2 x (base + 40 x increment) / 60 (pushing_common.max_minutes)
Both % changes use the average of the two ends as their base, so A -> B and B -> A give
the same number. Delta-method SEs from the player-clustered covariance.
An arc needs Y_A and Y_B of the same sign: if they differ, the average is near 0 and the
% change means nothing (flagged in the table).

Time-control groups (TIME_CONTROLS, by pool and max minutes): bullet 1+0, 2+1; blitz 3+0,
3+2, 5+0, 5+3; rapid 10+0, 10+5, 15+10; every other time control (all pools, incl.
classical) is one group "other", which gets its own dips but no arcs.

Depth (the dip below R of elasticity_time_depth.py; every game with -50 <= d <= 49,
window K = -BW ... BW-1):
  stop_ij = alpha_i + lambda_g(j) + sum_c sum_{k in K} theta_{k,c} 1[d=k] 1[tc=c]
            + sum_c 1[tc=c] f_c(d) + tc + pool + result + R + e
  f_c   a cubic in d/50 per group (its own counterfactual, fitted from games outside K)
  Y_c = sum_{k<0} theta_{k,c}: the dip below R at time control c.
Persistence (measure 3 of ../05_analysis_pushing/pushing.md; episodes of
pushing_common.persistence_episodes, X = 25):
  reached_e = alpha_i + sum_c beta_c Real_e 1[tc_e=c] + tc + gap + entry + lambda_g(e)
              + pool + c(T_e) + own level_e + e_e
  tc_e is the time control of the episode's entry game. Y_c = beta_c: the extra share
  who reach a real round number vs a placebo threshold at time control c.
Player FE absorbed by demeaning; SEs clustered by player.

Checks, per pool:
  - Linearity: H0 that the Y_c lie on a straight line in ln M_c (Wald, J - 2 restrictions
    for J time controls; none in bullet, which has 2).
  - The same arcs read off the straight-line fits with a slope per pool (depth: the
    --pool-slopes .npz of elasticity_time_depth.py; persistence: the --pool-slopes .npz of
    elasticity_time_persistence.py). Equal numbers = the line isn't doing the work. The
    one-slope within-pool persistence line (Real x m) is still fitted and saved here, and
    used only if the --pool-slopes .npz is missing.
    Each pool's line and point elasticity (the grey line and diamond in the figure) are
    pool p's own: dip_p(m) = sum_{k<0} (theta_k + psi_{p,k}) + m sum_{k<0} (phi_k + phi_{p,k}),
    premium_p(m) = (beta + beta_p) + (beta_m + beta_{m,p}) m (bullet the reference).

Input:  the session file (00_sessions/sessions.py: d04, or June-August with PANEL_SAMPLE=daily; via pushing_common.py);
        results/elasticity_time_depth_dNN_gapGG_bwBB_poolslopes.npz (line-based depth arcs),
        results/elasticity_time_persistence_dNN_gapGG_xXX_poolslopes.npz (line-based persistence arcs)
Output: figures/elasticity_arc/elasticity_arc_dNN_gapGG_bwBB_xXX.png;
        results/elasticity_arc_depth_<tag>.npz, results/elasticity_arc_persistence_<tag>.npz
        (coefficients, covariance, names); tables printed.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_arc.py"
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_arc.py" --measure depth
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_arc.py" --measure persistence --x 15
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_arc.py" --reuse  # tables + figure from saved fits
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_arc.py" --test   # 5% of players, files get _test
"""

import argparse
import itertools
import sys
from pathlib import Path

import numpy as np
import polars as pl
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "05_analysis_pushing"))
import pushing_common as pc  # noqa: E402  (shared sample and chunked FE regression)
from plot_style import plt  # noqa: E402

ps = pc.plot_style
HERE = Path(__file__).resolve().parent
FIG_DIR = HERE / "figures" / "elasticity_arc"
RES_DIR = HERE / "results"

_args = argparse.ArgumentParser()
_args.add_argument("--gap", type=int, default=10, help="quitting cutoff (minutes)")
_args.add_argument("--bw", type=int, default=25, help="depth: window K = -bw ... bw-1")
_args.add_argument("--deg", type=int, default=3, help="depth: degree of each f_c")
_args.add_argument("--x", type=int, default=25, help="persistence: band below T")
_args.add_argument("--measure", choices=["both", "depth", "persistence"], default="both")
_args.add_argument("--reuse", action="store_true",
                   help="read the saved estimates (results/*.npz) instead of refitting")
_args.add_argument("--test", action="store_true", help="5%% of players, nothing saved (a quick run)")
ARGS = _args.parse_args()

BW, DEG, X = ARGS.bw, ARGS.deg, ARGS.x
NEAR = list(range(-BW, BW))
TAG = f"d{pc.DAYS:02d}_gap{ARGS.gap}"
SAVE_TAG = "_test" if ARGS.test else ""
POOLS = [p for p in pc.POOLS if p != "ultrabullet"]
# (pool, label, max minutes): the time controls that get arcs, in order of max minutes
TIME_CONTROLS = [("bullet", "1+0", 2.0), ("bullet", "2+1", 16 / 3),
                 ("blitz", "3+0", 6.0), ("blitz", "3+2", 26 / 3), ("blitz", "5+0", 10.0),
                 ("blitz", "5+3", 14.0),
                 ("rapid", "10+0", 20.0), ("rapid", "10+5", 80 / 3), ("rapid", "15+10", 130 / 3)]
GROUPS = [lab for _, lab, _ in TIME_CONTROLS] + ["other"]
SHOW = ["bullet", "blitz", "rapid"]
ENTRY = ["from below", "from above", "in band"]


def add_group(df):
    """tc = the time-control group (a TIME_CONTROLS label, or 'other')."""
    expr = pl.lit("other")
    for p, lab, mm in reversed(TIME_CONTROLS):
        expr = pl.when((pl.col("pool") == p) & ((pl.col("max_min") - mm).abs() < 1e-6)).then(pl.lit(lab)).otherwise(expr)
    return df.with_columns(tc=expr)


def subsample(df):
    """--test: keep 5% of players (re-indexed)."""
    if not ARGS.test:
        return df
    return df.filter(pl.col("player_id") % 20 == 0).with_columns(
        player_id=pl.col("player_id").rank("dense").cast(pl.Int64) - 1)


def delta(fun, beta, V, h=1e-7):
    """Value of a scalar function of the coefficients and its delta-method SE."""
    f0 = fun(beta)
    g = np.zeros_like(beta)
    for i in np.flatnonzero(np.abs(V).sum(axis=0) > 0):
        b = beta.copy()
        b[i] += h
        g[i] = (fun(b) - f0) / h
    return f0, float(np.sqrt(g @ V @ g))


def midpoint(wa, wb, ma, mb):
    """Midpoint arc elasticity of Y (= w'beta) between A and B, as a function of beta."""
    pm = (mb - ma) / ((ma + mb) / 2)
    return lambda b: ((wb @ b - wa @ b) / ((wa @ b + wb @ b) / 2)) / pm


def linearity(W, lnm, beta, V):
    """Wald test that the J values W @ beta lie on a line in lnm. Returns (stat, df, p)."""
    J = len(lnm)
    if J < 3:
        return None
    Xl = np.column_stack([np.ones(J), lnm])
    Mx = np.eye(J) - Xl @ np.linalg.solve(Xl.T @ Xl, Xl.T)
    val, vec = np.linalg.eigh(Mx)
    R = vec[:, val > 0.5].T  # J - 2 rows spanning the deviations from the line
    r = R @ (W @ beta)
    S = R @ W @ V @ W.T @ R.T
    stat = float(r @ np.linalg.solve(S, r))
    return stat, J - 2, float(stats.chi2.sf(stat, J - 2))


def arc_table(name, w_of, beta, V, line_value=None):
    """Print each pool's Y_c, the midpoint arcs between every pair, the linearity test, and
    (if line_value is given) the same arcs from the straight-line fit. Returns rows."""
    rows = []
    print(f"\n{name}: value at each time control (SE)")
    for p in SHOW:
        tcs = [(lab, mm) for q, lab, mm in TIME_CONTROLS if q == p]
        for lab, mm in tcs:
            e, s = pc.lincom(w_of(lab), beta, V)
            line = f"   straight line {line_value(p, mm):+.4f}" if line_value else ""
            print(f"  {p:<7} {lab:<6} {mm:5.1f} min  {e:+.4f} ({s:.4f}){line}")
        W = np.array([w_of(lab) for lab, _ in tcs])
        t = linearity(W, np.log([mm for _, mm in tcs]), beta, V)
        if t:
            print(f"  {p}: on a straight line in ln max minutes? Wald {t[0]:.2f}, df {t[1]}, p = {t[2]:.3f}")
        else:
            print(f"  {p}: 2 time controls, no linearity test")
    print(f"\n{name}: midpoint arc elasticities (delta-method SE)")
    print(f"  {'pool':<7} {'A → B':<13} {'%Δ max min':>10} {'Y_A':>8} {'Y_B':>8} {'%Δ Y':>7} "
          f"{'arc ε':>14}" + (f" {'line arc ε':>11}" if line_value else ""))
    for p in SHOW:
        tcs = [(lab, mm) for q, lab, mm in TIME_CONTROLS if q == p]
        for (la, ma), (lb, mb) in itertools.combinations(tcs, 2):
            wa, wb = w_of(la), w_of(lb)
            ya, yb = wa @ beta, wb @ beta
            e, s = delta(midpoint(wa, wb, ma, mb), beta, V)
            pm = (mb - ma) / ((ma + mb) / 2)
            py = (yb - ya) / ((ya + yb) / 2)
            extra = ""
            if line_value:
                la_, lb_ = line_value(p, ma), line_value(p, mb)
                el = ((lb_ - la_) / ((la_ + lb_) / 2)) / pm
                extra = f" {el:+11.3f}"
            rows.append(dict(pool=p, a=la, b=lb, ma=ma, mb=mb, ya=ya, yb=yb, eps=e, se=s))
            print(f"  {p:<7} {la + ' → ' + lb:<13} {pm:+10.3f} {ya:+8.4f} {yb:+8.4f} {py:+7.3f} "
                  f"{e:+8.3f} ({s:.3f})" + extra
                  + ("   <- signs differ: no meaningful % change" if ya * yb <= 0 else ""))
    return rows


# --- depth --------------------------------------------------------------------------

class DepthDesign:
    def __init__(self, df):
        self.d = df["d"].to_numpy().astype(np.int64)
        self.g = np.minimum(df["game_in_session"].to_numpy(), pc.G_CAP)
        self.score = df["score"].to_numpy()
        self.pool = df["pool"].to_numpy()
        self.R = df["R"].to_numpy()
        self.tc = df["tc"].to_numpy()
        self.pools = [p for p in POOLS if (df["pool"] == p).any()]
        self.names = ([f"theta[{c},{k}]" for c in GROUPS for k in NEAR]
                      + [f"{c} x (d/50)^{q}" for c in GROUPS for q in range(1, DEG + 1)]
                      + [f"tc {c}" for c in GROUPS[1:]] + [f"pool {p}" for p in self.pools[1:]]
                      + [f"game {j}" for j in range(2, pc.G_CAP + 1)] + ["draw", "loss"]
                      + [f"R {r}" for r in pc.ROUNDS[1:]])
        self.k, self.n = len(self.names), len(self.d)

    def block(self, sl):
        d, tc = self.d[sl], self.tc[sl]
        ind = [tc == c for c in GROUPS]
        near = [d == k for k in NEAR]
        x = d / pc.HALF
        poly = [x ** q for q in range(1, DEG + 1)]
        s = self.score[sl]
        cols = ([i & c for i in ind for c in near] + [i * c for i in ind for c in poly]
                + ind[1:] + pc.dummies(self.pool[sl], self.pools)
                + [self.g[sl] == j for j in range(2, pc.G_CAP + 1)] + [s == 0.5, s == 0.0]
                + pc.dummies(self.R[sl], pc.ROUNDS))
        return np.column_stack(cols).astype(np.float64)

    def w_dip(self, c):
        w = np.zeros(self.k)
        for k in range(-BW, 0):
            w[self.names.index(f"theta[{c},{k}]")] = 1
        return w


def depth_line():
    """Pool p's straight-line dip of elasticity_time_depth.py --pool-slopes at max minutes mm
    (each pool its own dip and its own slope, bullet the reference)."""
    f = RES_DIR / f"elasticity_time_depth_{TAG}_bw{BW}_poolslopes.npz"
    if not f.exists():
        print(f"  ({f.name} not found: no line-based arcs for depth)")
        return None
    z = np.load(f)
    b, names = z["beta"], [str(n) for n in z["names"]]
    pools = [str(p) for p in z["pools"]]
    mean_lm = dict(zip(pools, z["pool_mean_lm"]))

    def value(p, mm):
        m = np.log(mm) - mean_lm[p]
        v = 0.0
        for k in range(-BW, 0):
            v += b[names.index(f"theta[{k}]")] + m * b[names.index(f"phi[{k}]")]
            if p != pools[0]:
                v += b[names.index(f"psi[{p},{k}]")] + m * b[names.index(f"phi[{p},{k}]")]
        return v

    # pool p's point elasticity at m~ = 0: eps_p(0) = sum (phi + phi_p) / sum (theta + psi_p)
    value.point = {}
    for p in pools:
        own = p != pools[0]
        wt = w_names(names, [f"phi[{k}]" for k in range(-BW, 0)]
                     + ([f"phi[{p},{k}]" for k in range(-BW, 0)] if own else []))
        wd = w_names(names, [f"theta[{k}]" for k in range(-BW, 0)]
                     + ([f"psi[{p},{k}]" for k in range(-BW, 0)] if own else []))
        value.point[p] = delta(lambda bb, wt=wt, wd=wd: (wt @ bb) / (wd @ bb), b, z["V"])
    value.mean_mm = {p: float(np.exp(mean_lm[p])) for p in pools}
    return value


def w_names(names, keys):
    """Weights summing the coefficients named in keys."""
    w = np.zeros(len(names))
    for key in keys:
        w[names.index(key)] = 1
    return w


def run_depth():
    print(f"\n=== Depth: a dip per time control (window ±{BW}, degree-{DEG} counterfactual per group) ===")
    out = RES_DIR / f"elasticity_arc_depth_{TAG}_bw{BW}{SAVE_TAG}.npz"
    if ARGS.reuse and out.exists():
        z = np.load(out)
        beta, V, names = z["beta"], z["V"], [str(n) for n in z["names"]]
        print(f"  (--reuse: estimates read from {out.name})")
    else:
        s = pc.add_window(pc.drop_steps(pc.player_games(ARGS.gap), ARGS.gap))
        s = s.filter(pl.col("pool").is_in(POOLS) & pl.col("max_min").is_not_null() & (pl.col("max_min") > 0))
        s = subsample(s)
        s, n1 = pc.drop_singletons(add_group(s))
        print(f"  dropped {n1:,} games of players with one game; kept {s.height:,} from "
              f"{s['player_id'].max() + 1:,} players")
        print("  games by group: " + ", ".join(f"{c} {n:,}" for c, n in
                                               s.group_by("tc").len().sort("len", descending=True).iter_rows()))
        y = s["stop"].to_numpy().astype(np.float64)
        pid = s["player_id"].to_numpy()
        des = DepthDesign(s)
        del s
        print(f"Fitting ({des.k} regressors) ...", flush=True)
        beta, V = pc.fit_chunked(des.block, des.k, des.n, y, pid, chunk=100_000)
        names = des.names
        RES_DIR.mkdir(parents=True, exist_ok=True)
        np.savez(out, beta=beta, V=V, names=np.array(names))
        print(f"Wrote {out.relative_to(pc.ROOT)}")

    def w_dip(c):
        return w_names(names, [f"theta[{c},{k}]" for k in range(-BW, 0)])
    line = depth_line()
    rows = arc_table("Dip below R (Σ over d < 0)", w_dip, beta, V, line)
    pts = {c: pc.lincom(w_dip(c), beta, V) for c in GROUPS[:-1]}
    return rows, pts, line

# --- persistence --------------------------------------------------------------------

class PersistDesign:
    def __init__(self, ep, mcol=None):
        self.real = ep["real"].to_numpy().astype(np.float64)
        self.tc = ep["tc"].to_numpy()
        self.m = ep[mcol].to_numpy().astype(np.float64) if mcol else None
        self.gap = ep["gap"].to_numpy()
        self.entry = ep["entry"].to_numpy()
        self.g = np.minimum(ep["g0"].to_numpy(), pc.G_CAP)
        self.pool = ep["pool"].to_numpy()
        self.t = (ep["T"].to_numpy() - 1500) / 1000
        self.dev = ep["dev"].to_numpy()
        self.pools = [p for p in pc.POOLS if (ep["pool"] == p).any()]
        head = (["Real (beta)", "Real x m (beta_m)", "m (kappa)"] if mcol
                else [f"beta[{c}]" for c in GROUPS])
        self.names = (head + ([] if mcol else [f"tc {c}" for c in GROUPS[1:]])
                      + [f"gap {g}" for g in range(2, X + 1)] + [f"entry {e}" for e in ENTRY[1:]]
                      + [f"game {j}" for j in range(2, pc.G_CAP + 1)]
                      + [f"pool {p}" for p in self.pools[1:]]
                      + [f"((T-1500)/1000)^{q}" for q in (1, 2, 3)]
                      + [f"own level {v * 10:+d}" for v in range(-15, 16) if v != 0])
        self.k, self.n = len(self.names), len(self.real)

    def block(self, sl):
        r, tc = self.real[sl], self.tc[sl]
        ind = [tc == c for c in GROUPS]
        head = [r, r * self.m[sl], self.m[sl]] if self.m is not None else [r * i for i in ind]
        cols = (head + ([] if self.m is not None else ind[1:]) + [self.gap[sl] == g for g in range(2, X + 1)]
                + pc.dummies(self.entry[sl], ENTRY)
                + [self.g[sl] == j for j in range(2, pc.G_CAP + 1)]
                + pc.dummies(self.pool[sl], self.pools)
                + [self.t[sl] ** q for q in (1, 2, 3)]
                + [self.dev[sl] == v for v in range(-15, 16) if v != 0])
        return np.column_stack(cols).astype(np.float64)

    def w_beta(self, c):
        w = np.zeros(self.k)
        w[self.names.index(f"beta[{c}]")] = 1
        return w


def run_persistence():
    print(f"\n=== Persistence: a premium per time control of the entry game (X = {X}) ===")
    out = RES_DIR / f"elasticity_arc_persistence_{TAG}_x{X}{SAVE_TAG}.npz"
    if ARGS.reuse and out.exists() and "line" in np.load(out):
        z = np.load(out)
        beta, V, names = z["beta"], z["V"], [str(n) for n in z["names"]]
        bl, blV = z["line"], z["line_V"]
        pool_mean_lm = dict(zip([str(p) for p in z["pools"]], z["pool_mean_lm"]))
        print(f"  (--reuse: estimates read from {out.name})")
    else:
        ep = add_group(subsample(pc.persistence_episodes(ARGS.gap, X)))
        print("  episodes by group: " + ", ".join(f"{c} {n:,}" for c, n in
                                                  ep.group_by("tc").len().sort("len", descending=True).iter_rows()))
        y = ep["reached"].to_numpy().astype(np.float64)
        pid = ep["player_id"].to_numpy()
        pool_mean_lm = dict(ep.group_by("pool").agg(pl.col("max_min").log().mean()).iter_rows())
        p0 = float(ep.filter(pl.col("real") == 0)["reached"].mean())
        print(f"  mean share that reaches a placebo T: {p0:.4f}")

        des = PersistDesign(ep)
        print(f"Fitting the premium per time control ({des.k} regressors) ...", flush=True)
        beta, V = pc.fit_chunked(des.block, des.k, des.n, y, pid)
        names = des.names
        lin = PersistDesign(ep, "m_pool")
        print("Fitting the straight line in m (within pool, the elasticity_time_persistence.py "
              "specification) ...", flush=True)
        bl, Vl = pc.fit_chunked(lin.block, lin.k, lin.n, y, pid)
        blV = Vl[:2, :2]
        e, se = delta(lambda b: b[1] / b[0], bl, Vl)
        print(f"  line: beta {bl[0]:+.4f} ({np.sqrt(Vl[0, 0]):.4f}), beta_m {bl[1]:+.4f} "
              f"({np.sqrt(Vl[1, 1]):.4f}), point elasticity at m = 0, beta_m / beta = {e:+.3f} ({se:.3f})")
        RES_DIR.mkdir(parents=True, exist_ok=True)
        pools = sorted(pool_mean_lm)
        np.savez(out, beta=beta, V=V, names=np.array(names), line=bl[:2], line_V=blV,
                 pools=np.array(pools), pool_mean_lm=np.array([pool_mean_lm[q] for q in pools]))
        print(f"Wrote {out.relative_to(pc.ROOT)}")

    def w_beta(c):
        return w_names(names, [f"beta[{c}]"])

    fs = RES_DIR / f"elasticity_time_persistence_{TAG}_x{X}_poolslopes.npz"
    if fs.exists():
        # pool p's own line from elasticity_time_persistence.py --pool-slopes (bullet the reference):
        # premium_p(m) = (beta + beta_p) + (beta_m + beta_{m,p}) m, eps_p(0) = (beta_m + beta_{m,p}) / (beta + beta_p)
        zs = np.load(fs)
        bs, Vs, ns = zs["beta"], zs["V"], [str(n) for n in zs["names"]]
        ref = "bullet"
        lm_s = dict(zip([str(q) for q in zs["pools"]], zs["pool_mean_lm"]))

        def w_pp(p, slope):
            keys = ["Real x m (beta_m)" if slope else "Real (beta)"]
            if p != ref:
                keys.append(f"Real x m x {p}" if slope else f"Real x {p}")
            return w_names(ns, [k for k in keys if k in ns])

        def line(p, mm):
            return w_pp(p, False) @ bs + w_pp(p, True) @ bs * (np.log(mm) - lm_s[p])
        line.point = {q: delta(lambda bb, q=q: (w_pp(q, True) @ bb) / (w_pp(q, False) @ bb), bs, Vs)
                      for q in lm_s if q != "ultrabullet"}
        line.mean_mm = {q: float(np.exp(v)) for q, v in lm_s.items()}
        print(f"  (straight lines: each pool its own slope, from {fs.name})")
    else:
        print(f"  ({fs.name} not found: straight line with one slope for all pools)")

        def line(p, mm):
            return bl[0] + bl[1] * (np.log(mm) - pool_mean_lm[p])
        # the point elasticity at m~ = 0, beta_m / beta (one slope and level for all pools)
        eps0 = delta(lambda b: b[1] / b[0], np.asarray(bl, float), np.asarray(blV, float))
        line.point = {q: eps0 for q in pool_mean_lm}
        line.mean_mm = {q: float(np.exp(v)) for q, v in pool_mean_lm.items()}
    rows = arc_table("Persistence premium (real − placebo share reaching T)", w_beta, beta, V, line)
    pts = {c: pc.lincom(w_beta(c), beta, V) for c in GROUPS[:-1]}
    return rows, pts, line

# --- figure -------------------------------------------------------------------------

# the arcs drawn on the figure: long steps from the pool's shortest common time control
# (neighbouring time controls are close in max minutes, so their arcs are noisy; all pairs are printed)
ARCS = {"bullet": [("1+0", "2+1")], "blitz": [("3+0", "5+0"), ("3+0", "5+3")],
        "rapid": [("10+0", "10+5"), ("10+0", "15+10")]}
ARC_COLORS = [ps.SERIES_2, ps.SERIES_3]


def plot(panels):
    """panels: list of (row title, y label, pts, rows, line). Blue: each time control's own
    value; orange: the arc elasticities between two of them; grey: the straight line and its
    point elasticity at m~ = 0."""
    fig, axes = plt.subplots(len(panels), 3, figsize=(13, 4.4 * len(panels) + 1.2), facecolor=ps.SURFACE,
                             squeeze=False)
    for r, (title, ylab, pts, rows, line) in enumerate(panels):
        for j, p in enumerate(SHOW):
            ax = axes[r, j]
            ax.set_facecolor(ps.SURFACE)
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
            ax.tick_params(colors=ps.TEXT_MUTED, labelsize=8)
            ax.grid(axis="y", color=ps.GRID, linewidth=0.8)
            ax.set_axisbelow(True)
            tcs = [(lab, mm) for q, lab, mm in TIME_CONTROLS if q == p]
            xs = np.log([mm for _, mm in tcs])
            ys = np.array([pts[lab][0] for lab, _ in tcs])
            ses = np.array([pts[lab][1] for lab, _ in tcs])
            at = {lab: (xv, yv) for (lab, _), xv, yv in zip(tcs, xs, ys)}
            txt = []
            if line:
                xx = np.linspace(xs.min() - 0.1, xs.max() + 0.1, 50)
                ax.plot(xx, [line(p, np.exp(v)) for v in xx], color=ps.TEXT_MUTED, linewidth=1.2,
                        linestyle=(0, (3, 2)), label=r"straight line in $\tilde{m}$ (point-elasticity fit, each pool its own slope)")
                if hasattr(line, "point") and p in line.point:
                    x0 = np.log(line.mean_mm[p])
                    ax.plot(x0, line(p, line.mean_mm[p]), marker="D", ms=6, color=ps.TEXT_MUTED,
                            linestyle="none", zorder=6, label=r"$\tilde{m}$ = 0 (pool's geometric-mean length): point ε")
                    e0, s0 = line.point[p]
                    txt.append(rf"Point ε at $\tilde{{m}}$ = 0 ({line.mean_mm[p]:.1f} min): {e0:+.2f} ({s0:.2f})")
            ax.errorbar(xs, ys, yerr=1.96 * ses, fmt="o", ms=6, color=ps.SERIES, elinewidth=1.2, capsize=0,
                        label="own estimate per time control, 95% CI", zorder=5)
            for lab, (xv, yv) in at.items():
                ax.annotate(lab, (xv, yv), xytext=(-7, -3), textcoords="offset points", fontsize=7.5,
                            color=ps.TEXT, fontweight="bold", ha="right", va="top", zorder=8,
                            bbox=dict(facecolor=ps.SURFACE, edgecolor="none", pad=0.5, alpha=0.9))
            txt.append("Midpoint arc ε (SE):")
            colored = []  # (text, colour) lines of the box, top to bottom
            for n, (a, b) in enumerate(ARCS[p]):
                rw = next(rw for rw in rows if rw["pool"] == p and rw["a"] == a and rw["b"] == b)
                lab = (f"{rw['eps']:+.2f} ({rw['se']:.2f})" if rw["ya"] * rw["yb"] > 0
                       else "n/a, signs differ")
                col = ARC_COLORS[n]
                rad = 0.0 if len(ARCS[p]) == 1 else (-0.15 if n == 0 else 0.15)
                ax.annotate("", xy=at[b], xytext=at[a], zorder=4,
                            arrowprops=dict(arrowstyle="-|>", color=col, linewidth=1.8, shrinkA=5,
                                            shrinkB=5, connectionstyle=f"arc3,rad={rad}"))
                colored.append((f"  {a} → {b}: {lab}", col))
            lines = [(t, ps.TEXT) for t in txt] + colored
            lo_, hi_ = ax.get_ylim()
            ax.set_ylim(lo_ - 0.45 * (hi_ - lo_), hi_)
            for n, (t, col) in enumerate(reversed(lines)):
                ax.annotate(t, (0.02, 0.03), xycoords="axes fraction", xytext=(0, 11.5 * n),
                            textcoords="offset points", ha="left", va="bottom", fontsize=7.5, color=col,
                            fontweight="bold" if col != ps.TEXT else "normal",
                            bbox=dict(facecolor=ps.SURFACE, edgecolor="none", pad=1))
            ax.set_xticks(xs)
            ax.set_xticklabels([f"{mm:.1f}" if mm % 1 else f"{mm:.0f}" for _, mm in tcs])
            ax.set_xlim(xs.min() - 0.25 * (np.ptp(xs) or 1), xs.max() + 0.2 * (np.ptp(xs) or 1))
            ax.set_xlabel("max minutes (log scale)", color=ps.TEXT_MUTED, fontsize=9)
            ax.set_title(f"{title}: {p}", loc="left", fontsize=10, color=ps.TEXT, fontweight="bold")
            if j == 0:
                ax.set_ylabel(ylab, color=ps.TEXT_MUTED, fontsize=9)

    h, l_ = axes[0, 0].get_legend_handles_labels()
    h.append(plt.Line2D([], [], color=ps.SERIES_2, linewidth=1.8, marker=">", markersize=5))
    l_.append("arc between two time controls (ε in the box, same colour)")
    fig.legend(h, l_, fontsize=8, frameon=False, loc="upper right", ncol=2,
               bbox_to_anchor=(0.99, 1 - 0.9 / fig.get_figheight()))
    fig.suptitle("Point vs arc elasticities of pushing with respect to max minutes per game",
                 x=0.01, ha="left", fontsize=12, fontweight="bold", color=ps.TEXT)
    fig.text(0.01, 1 - 0.55 / fig.get_figheight(),
             "Blue: each time control's own dip / premium (no straight line). Coloured arrow: midpoint arc ε = "
             "%Δ(value) / %Δ(max minutes) between its two ends, both against their average.\n"
             r"Grey: the pool's own straight line in $\tilde{m} = \ln m - \bar{m}$ (own level and slope) and, at the diamond, its point elasticity (slope / height at $\tilde{m}$ = 0). "
             f"{pc.DATES}; stop = break > {ARGS.gap} min; player FE, SEs clustered by player.",
             fontsize=8.5, color=ps.TEXT_MUTED, va="top", linespacing=1.5)
    fig.tight_layout(rect=(0, 0, 1, 1 - 1.35 / fig.get_figheight()))
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    out = FIG_DIR / f"elasticity_arc_{TAG}_bw{BW}_x{X}{SAVE_TAG}.png"
    fig.savefig(out, dpi=200, facecolor=ps.SURFACE)
    plt.close(fig)
    print(f"\nWrote {out.relative_to(pc.ROOT)}")


def main():
    panels = []
    if ARGS.measure in ("both", "depth"):
        rows, pts, line = run_depth()
        panels.append(("Dip below R", "Dip below R, Σ over d < 0", pts, rows, line))
    if ARGS.measure in ("both", "persistence"):
        rows, pts, line = run_persistence()
        panels.append(("Persistence premium", "Real − placebo share reaching T", pts, rows, line))
    plot(panels)


if __name__ == "__main__":
    main()
