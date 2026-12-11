"""
Elasticity of pushing with respect to time per game, measure 3 (persistence; see
../05_analysis_pushing/pushing.md): is the extra share of players who reach a round
number, compared with a placebo threshold, smaller when one more game takes longer?

Price: m = log of the entry game's maximum length in minutes, 2 x (base + 40 x
increment) (pushing_common.max_minutes), centered. Two versions: centered overall (all
variation) and centered within the rating pool (only e.g. 3+0 vs 5+0 blitz counts).

Equation (linear probability model over episodes, as in pushing_persistence.py, plus m):
  reached_e = alpha_i + beta Real_e + beta_m Real_e m_e + kappa m_e
              + sum_g gamma_g 1[gap_e = g] + entry_e + lambda_g(e) + pool_e + c(T_e)
              + own level_e + e_e
  beta      real - placebo gap in the chance of reaching T at the average max time
  beta_m    how that gap changes per unit of log(max minutes)
  kappa     how the chance of reaching any threshold changes with max minutes
  elasticity of the real - placebo gap w.r.t. max minutes = beta_m / beta (delta method)
Two scales (p0 = mean share of placebo episodes that reach T). Longer games mean fewer
games per session, so the placebo reach rate p0 falls (kappa < 0) and the not-reach rate
1 - p0 rises. The premium beta can be read as a share of either base:
  reach scale      beta / p0:       elasticity beta_m / beta - kappa / p0
                   (R raises the chance of reaching by a % of the ordinary reach rate)
  not-reach scale  beta / (1 - p0): elasticity beta_m / beta + kappa / (1 - p0)
                   (R cuts the chance of not reaching by a % of the ordinary not-reach rate)
Each is the elasticity of the premium in pp minus the elasticity of its base. Also printed:
the total elasticity of reaching a real threshold, (kappa + beta_m) / p1. Delta-method
SEs, with p0 and p1 treated as known.
--pool-slopes (within pool only): each pool its own premium and its own price slopes,
  + sum_p [beta_p Real_e + beta_{m,p} Real_e m_e + kappa_p m_e] 1[pool_e = p]
for every pool p but bullet (the reference). Pool p's premium is beta + beta_p, its slope
beta_m + beta_{m,p}, and its elasticity at its average length (m = 0)
  eps_p = (beta_m + beta_{m,p}) / (beta + beta_p).
Pools where m never varies (ultrabullet: one time control) get their own premium but no
slopes. A Wald test asks whether the slopes are equal across pools. Without this option,
beta and beta_m are one level and one slope for all pools, so every pool has the same
elasticity. Saves the fit to results/elasticity_time_persistence_<tag>_poolslopes.npz.
Notation: m here is the centred log price m~ = ln(max minutes) - m_bar, m_bar = the mean
of ln(max minutes) (overall, or within the pool).
Controls as in pushing_persistence.py: starting distance (gap) dummies, entry type,
game-in-session dummies, pool dummies, cubic in (T - 1500)/1000, own-level bins.
Player FE absorbed by demeaning; SEs clustered by player.

Sample: the persistence episodes (pushing_common.persistence_episodes): every rated
pool, sessions not cut off by the end of the data; real T = 600 ... 2500 without 1500,
placebo T = 650 ... 2450 without 1450 and 1550 (the 1500 hole: new accounts start at
1500). Players with one episode are dropped.

Input:  the session file (00_sessions/sessions.py: d04, or June-August with PANEL_SAMPLE=daily)
Output: tables printed; with --pool-slopes also
        results/elasticity_time_persistence_dNN_gapGG_xXX_poolslopes.npz.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_time_persistence.py"           # X = 25
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_time_persistence.py" --x 15
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_time_persistence.py" --pool-slopes
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_time_persistence.py" --check
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import polars as pl
from scipy.stats import chi2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "05_analysis_pushing"))
import pushing_common as pc  # noqa: E402  (episodes and chunked FE regression)

_args = argparse.ArgumentParser()
_args.add_argument("--gap", type=int, default=10, help="quitting cutoff (minutes)")
_args.add_argument("--x", type=int, default=25, help="band below T: T - x ... T - 1")
_args.add_argument("--check", action="store_true", help="5%% of players vs statsmodels")
_args.add_argument("--pool-slopes", action="store_true",
                   help="each pool its own premium and price slope (within pool)")
ARGS = _args.parse_args()
RES_DIR = Path(__file__).resolve().parent / "results"
REF_POOL = "bullet"

X = ARGS.x
ENTRY = ["from below", "from above", "in band"]


class Design:
    def __init__(self, ep, mcol, pool_slopes=False):
        self.real = ep["real"].to_numpy().astype(np.float64)
        self.m = ep[mcol].to_numpy().astype(np.float64)
        self.gap = ep["gap"].to_numpy()
        self.entry = ep["entry"].to_numpy()
        self.g = np.minimum(ep["g0"].to_numpy(), pc.G_CAP)
        self.pool = ep["pool"].to_numpy()
        self.t = (ep["T"].to_numpy() - 1500) / 1000
        self.dev = ep["dev"].to_numpy()
        self.pools = [p for p in pc.POOLS if (ep["pool"] == p).any()]
        self.names = (["Real (beta)", "Real x m (beta_m)", "m (kappa)"]
                      + [f"gap {g}" for g in range(2, X + 1)] + [f"entry {e}" for e in ENTRY[1:]]
                      + [f"game {j}" for j in range(2, pc.G_CAP + 1)]
                      + [f"pool {p}" for p in self.pools[1:]]
                      + [f"((T-1500)/1000)^{q}" for q in (1, 2, 3)]
                      + [f"own level {v * 10:+d}" for v in range(-15, 16) if v != 0])
        # --pool-slopes: Real x pool for every pool but bullet; Real x m x pool and m x pool
        # only where m varies inside the pool
        self.ps = pool_slopes
        self.lev_pools = [p for p in self.pools if p != REF_POOL] if pool_slopes else []
        self.slope_pools = [p for p in self.lev_pools
                            if ep.filter(pl.col("pool") == p)[mcol].std() > 1e-9]
        self.lev_start = len(self.names)
        self.names += [f"Real x {p}" for p in self.lev_pools]
        self.slope_start = len(self.names)
        self.names += [f"Real x m x {p}" for p in self.slope_pools]
        self.names += [f"m x {p}" for p in self.slope_pools]
        self.share = {p: float((self.pool == p).mean()) for p in self.pools}
        self.k, self.n = len(self.names), len(self.real)

    def w_level(self, p):
        """Weights for pool p's premium at m = 0 (beta + beta_p)."""
        w = np.zeros(self.k)
        w[0] = 1
        if p in self.lev_pools:
            w[self.lev_start + self.lev_pools.index(p)] = 1
        return w

    def w_slope(self, p):
        """Weights for pool p's slope (beta_m + beta_{m,p}); zero if m never varies in p."""
        w = np.zeros(self.k)
        if self.ps and p != REF_POOL and p not in self.slope_pools:
            return w
        w[1] = 1
        if p in self.slope_pools:
            w[self.slope_start + self.slope_pools.index(p)] = 1
        return w

    def block(self, sl):
        r, m = self.real[sl], self.m[sl]
        cols = ([r, r * m, m] + [self.gap[sl] == g for g in range(2, X + 1)]
                + pc.dummies(self.entry[sl], ENTRY)
                + [self.g[sl] == j for j in range(2, pc.G_CAP + 1)]
                + pc.dummies(self.pool[sl], self.pools)
                + [self.t[sl] ** q for q in (1, 2, 3)]
                + [self.dev[sl] == v for v in range(-15, 16) if v != 0])
        if self.ps:
            pool = self.pool[sl]
            cols += [r * (pool == p) for p in self.lev_pools]
            cols += [r * m * (pool == p) for p in self.slope_pools]
            cols += [m * (pool == p) for p in self.slope_pools]
        return np.column_stack(cols).astype(np.float64)


def main():
    ep = pc.persistence_episodes(ARGS.gap, X)
    if ARGS.check:
        e5 = ep.filter(pl.col("player_id") % 20 == 0).with_columns(
            player_id=pl.col("player_id").rank("dense").cast(pl.Int64) - 1)
        des = (Design(e5, "m_pool", pool_slopes=True) if ARGS.pool_slopes else Design(e5, "m_all"))
        print("\nCheck on 5% of players:")
        pc.check_vs_statsmodels(des.block, des.k, des.n, e5["reached"].to_numpy().astype(np.float64),
                                e5["player_id"].to_numpy(),
                                [0, 1] + ([des.slope_start] if ARGS.pool_slopes else []))
        return

    print(f"\nsd of m: all {ep['m_all'].std():.3f}, within pool {ep['m_pool'].std():.3f}; "
          f"within player (all) "
          f"{ep.select((pl.col('m_all') - pl.col('m_all').mean().over('player_id')).std()).item():.3f}")
    print("Raw share that reaches T, real / placebo, by pool:")
    t = ep.group_by("pool", "real").agg(pl.col("reached").mean(), pl.len()).sort("pool", "real")
    for p in pc.POOLS:
        r = t.filter((pl.col("pool") == p) & (pl.col("real") == 1))
        q = t.filter((pl.col("pool") == p) & (pl.col("real") == 0))
        if r.height and q.height:
            print(f"  {p:<12} real {r['reached'][0]:.4f} ({r['len'][0]:,})  placebo {q['reached'][0]:.4f} "
                  f"({q['len'][0]:,})  gap {r['reached'][0] - q['reached'][0]:+.4f}")

    pid = ep["player_id"].to_numpy()
    y = ep["reached"].to_numpy().astype(np.float64)
    if ARGS.pool_slopes:
        pool_slopes(ep, y, pid)
        return
    # mean reach rates (treated as known: 1.8-1.9 million episodes each)
    p0 = float(ep.filter(pl.col("real") == 0)["reached"].mean())
    p1 = float(ep.filter(pl.col("real") == 1)["reached"].mean())
    print(f"\nMean share that reaches T: placebo {p0:.4f}, real {p1:.4f}")
    print("\nReal x m, SEs clustered by player; elasticity = beta_m / beta (delta method)")
    bench = []
    for mcol, lab in [("m_all", "all variation"), ("m_pool", "within pool")]:
        des = Design(ep, mcol)
        beta, V = pc.fit_chunked(des.block, des.k, des.n, y, pid)
        b, bm = beta[0], beta[1]
        gv = np.zeros(des.k)
        gv[0], gv[1] = -bm / b ** 2, 1 / b
        se = float(np.sqrt(gv @ V @ gv))
        print(f"  {lab:<14} beta {b:+.4f} ({np.sqrt(V[0, 0]):.4f})   beta_m {bm:+.4f} "
              f"({np.sqrt(V[1, 1]):.4f})   kappa {beta[2]:+.4f} ({np.sqrt(V[2, 2]):.4f})   "
              f"elasticity {bm / b:+.3f} ({se:.3f})", flush=True)
        # elasticities of the two bases: the placebo reach rate p0 (kappa / p0) and the
        # placebo not-reach rate 1 - p0 (-kappa / (1 - p0))
        wp = np.zeros(des.k)
        wp[2] = 1 / p0
        wq = np.zeros(des.k)
        wq[2] = -1 / (1 - p0)
        wr = np.zeros(des.k)
        wr[1], wr[2] = 1 / p1, 1 / p1
        e_p, s_p = pc.lincom(wp, beta, V)
        e_q, s_q = pc.lincom(wq, beta, V)
        e_r, s_r = pc.lincom(wr, beta, V)
        gd = gv - wp  # gradient of beta_m / beta - kappa / p0 (premium as a share of p0)
        e_d, s_d = bm / b - beta[2] / p0, float(np.sqrt(gd @ V @ gd))
        gn = gv - wq  # gradient of beta_m / beta + kappa / (1 - p0) (share of 1 - p0)
        e_n, s_n = bm / b + beta[2] / (1 - p0), float(np.sqrt(gn @ V @ gn))
        bench.append(
            f"  {lab}:\n"
            f"    premium in pp, beta_m / beta                                   {bm / b:+.3f} ({se:.3f})\n"
            f"    placebo reach rate p0, kappa / p0                              {e_p:+.3f} ({s_p:.3f})\n"
            f"    placebo not-reach rate 1 - p0, -kappa / (1 - p0)               {e_q:+.3f} ({s_q:.3f})\n"
            f"    premium as a share of reaching, beta / p0                      {e_d:+.3f} ({s_d:.3f})\n"
            f"    premium as a share of not reaching, beta / (1 - p0)            {e_n:+.3f} ({s_n:.3f})\n"
            f"    (total elasticity of reaching a real T, (kappa + beta_m) / p1  {e_r:+.3f} ({s_r:.3f}))")
    print("\nElasticities w.r.t. max minutes at the average price (delta method; mean reach "
          f"rates p0 = {p0:.4f}, p1 = {p1:.4f} treated as known):")
    print("\n".join(bench))



def ratio(wn, wd, beta, V):
    """(wn'beta) / (wd'beta) and its delta-method SE."""
    a, b = wn @ beta, wd @ beta
    g = wn / b - wd * a / b ** 2
    return a / b, float(np.sqrt(g @ V @ g))


def pool_slopes(ep, y, pid):
    """Within pool, each pool its own premium and slope: per-pool elasticities and a Wald test."""
    des = Design(ep, "m_pool", pool_slopes=True)
    print(f"\nWithin pool, a premium and a slope per pool ({des.k} regressors; reference {REF_POOL}; "
          f"no slope for {', '.join(p for p in des.lev_pools if p not in des.slope_pools) or 'none'})",
          flush=True)
    beta, V = pc.fit_chunked(des.block, des.k, des.n, y, pid)
    mean_lm = dict(ep.group_by("pool").agg(pl.col("max_min").log().mean()).iter_rows())
    print("  pool         share   premium β_p (SE)      slope β_m,p (SE)     elasticity (SE)   avg max length")
    pools = [p for p in des.pools if p == REF_POOL or p in des.slope_pools]
    for p in des.pools:
        lv, lse = pc.lincom(des.w_level(p), beta, V)
        if p in pools:
            sl, sse = pc.lincom(des.w_slope(p), beta, V)
            e, se = ratio(des.w_slope(p), des.w_level(p), beta, V)
            tail = f"{sl:+.4f} ({sse:.4f})     {e:+.3f} ({se:.3f})"
        else:
            tail = "no variation in m within the pool"
        print(f"  {p:<11} {des.share[p]:.3f}   {lv:+.4f} ({lse:.4f})      {tail}   "
              f"{np.exp(mean_lm[p]):.1f} min")
    # pooled: elasticity of the episode-weighted average premium (pools with a slope)
    sh = {p: des.share[p] for p in pools}
    tot = sum(sh.values())
    wn = sum(sh[p] / tot * des.w_slope(p) for p in pools)
    wd = sum(sh[p] / tot * des.w_level(p) for p in pools)
    e, se = ratio(wn, wd, beta, V)
    print(f"  elasticity of the episode-weighted average premium ({', '.join(pools)}): {e:+.3f} ({se:.3f})")
    # Wald tests: equal slopes
    for lab, ps in [("all pools with a slope", pools),
                    ("bullet, blitz, rapid", [p for p in pools if p in ("bullet", "blitz", "rapid")])]:
        Rm = np.array([des.w_slope(p) - des.w_slope(REF_POOL) for p in ps if p != REF_POOL])
        r = Rm @ beta
        W = float(r @ np.linalg.solve(Rm @ V @ Rm.T, r))
        print(f"  Wald test, equal slopes ({lab}): chi2({len(Rm)}) = {W:.2f}, p = {chi2.sf(W, len(Rm)):.3f}")
    RES_DIR.mkdir(parents=True, exist_ok=True)
    out = RES_DIR / f"elasticity_time_persistence_d{pc.DAYS:02d}_gap{ARGS.gap}_x{X}_poolslopes.npz"
    np.savez(out, beta=beta, V=V, names=np.array(des.names), pools=np.array(des.pools),
             shares=np.array([des.share[p] for p in des.pools]),
             pool_mean_lm=np.array([mean_lm[p] for p in des.pools]))
    print(f"Wrote {out.relative_to(pc.ROOT)}")


if __name__ == "__main__":
    main()
