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
Controls as in pushing_persistence.py: starting distance (gap) dummies, entry type,
game-in-session dummies, pool dummies, cubic in (T - 1500)/1000, own-level bins.
Player FE absorbed by demeaning; SEs clustered by player.

Sample: the persistence episodes (pushing_common.persistence_episodes): every rated
pool, sessions not cut off by the end of the data; real T = 600 ... 2500 without 1500,
placebo T = 650 ... 2450 without 1450 and 1550 (the 1500 hole: new accounts start at
1500). Players with one episode are dropped.

Input:  games/all_games_aug2026_dNN.parquet
Output: tables printed.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_time_persistence.py"           # X = 25
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_time_persistence.py" --x 15
  uv run "zz_FELLOWSHIP PROJECT/06_analysis_elasticity/elasticity_time_persistence.py" --check
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "05_analysis_pushing"))
import pushing_common as pc  # noqa: E402  (episodes and chunked FE regression)

_args = argparse.ArgumentParser()
_args.add_argument("--gap", type=int, default=10, help="quitting cutoff (minutes)")
_args.add_argument("--x", type=int, default=25, help="band below T: T - x ... T - 1")
_args.add_argument("--check", action="store_true", help="5%% of players vs statsmodels")
ARGS = _args.parse_args()

X = ARGS.x
ENTRY = ["from below", "from above", "in band"]


class Design:
    def __init__(self, ep, mcol):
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
        self.k, self.n = len(self.names), len(self.real)

    def block(self, sl):
        r, m = self.real[sl], self.m[sl]
        cols = ([r, r * m, m] + [self.gap[sl] == g for g in range(2, X + 1)]
                + pc.dummies(self.entry[sl], ENTRY)
                + [self.g[sl] == j for j in range(2, pc.G_CAP + 1)]
                + pc.dummies(self.pool[sl], self.pools)
                + [self.t[sl] ** q for q in (1, 2, 3)]
                + [self.dev[sl] == v for v in range(-15, 16) if v != 0])
        return np.column_stack(cols).astype(np.float64)


def main():
    ep = pc.persistence_episodes(ARGS.gap, X)
    if ARGS.check:
        e5 = ep.filter(pl.col("player_id") % 20 == 0).with_columns(
            player_id=pl.col("player_id").rank("dense").cast(pl.Int64) - 1)
        des = Design(e5, "m_all")
        print("\nCheck on 5% of players:")
        pc.check_vs_statsmodels(des.block, des.k, des.n, e5["reached"].to_numpy().astype(np.float64),
                                e5["player_id"].to_numpy(), [0, 1])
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



if __name__ == "__main__":
    main()
