"""
Stop hazard, split: how much of the jump in stopping at a round number R is extra
stopping just above R (tau), and how much is extra continuing just below R (delta)?

The RD in stop_hazard.py measures one gap: the stop rate just above R minus just
below it. Both sides move (players one win short of R keep playing; players who just
reached R stop), so this script measures each side against a counterfactual fitted
from games far from R, as in the bunching estimate.

Equation (linear probability model, every game with -50 <= d <= 49,
d = post-game rating - nearest R):
  stop_ij = alpha_i + lambda_g(j) + sum_{k=-BW}^{BW-1} theta_k * 1[d_ij = k]
            + sum_{p=1}^{DEG} gamma_p * (d_ij / 50)^p
            + result_ij + pool_ij + R_ij + e_ij
  alpha_i   player fixed effect (absorbed by demeaning within player)
  lambda_g  game-in-session dummies 1, 2, ..., 19, 20+ (the baseline hazard)
  theta_k   one dummy per d near R; each absorbs its own games, so the polynomial
            f(d) = sum gamma_p (d/50)^p is fitted only from the far region
            (d < -BW or d > BW-1) and is the counterfactual near R
  result    draw, loss (ref: win); pool = rating pool; R = round-number dummies
Reported (linear combinations of the theta_k; SEs from the clustered covariance):
  delta = mean of theta_k, k = -BW ... -1   (dip just below R; expected < 0)
  tau   = mean of theta_k, k = 0 ... BW-1   (excess just above R; expected > 0)
  tau - delta  (gap above vs below, comparable with stop_hazard.py's tau)
  theta_0 - theta_-1  (the gap right at the cutoff)
each with equal weights (main) and with weights = number of games at each d.
Fitted for polynomial degrees 1, 3 (main) and 5. SEs clustered by player.

Sample: same drops as stop_hazard.py (tournament/arena/swiss, bot, correspondence,
no rating change, left-truncated sessions, right-censored last games), every rated
player-game in every time control, post-game rating within R-50 ... R+49 for
R = 600, ..., 2500 without 1500 (new accounts start there, so 1450-1549 is never
used). Players with one game in the sample are dropped (nothing left after demeaning).

The design matrix (about 19M rows x 80 columns) is too big for memory, so X'X, X'y
and the cluster scores are built in chunks of rows. --check compares this with
statsmodels OLS on a 5% sample of players.

Input:  games/all_games_aug2026_dNN.parquet
Output: zz_FELLOWSHIP PROJECT/03_analysis_stop/figures/stop_hazard_split/stop_hazard_split_dNN_gapGG_bwBB.png
        (theta_k with 95% CIs near R, mean residual by d far from R); tables printed.

Usage:
  uv run "zz_FELLOWSHIP PROJECT/03_analysis_stop/stop_hazard_split.py"           # main: 10 min, bw 15
  uv run "zz_FELLOWSHIP PROJECT/03_analysis_stop/stop_hazard_split.py" --bw 10
  uv run "zz_FELLOWSHIP PROJECT/03_analysis_stop/stop_hazard_split.py" --check   # 5% sample, vs statsmodels
"""

import argparse
import importlib.util
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
import polars as pl
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_eda"))
import plot_style  # noqa: E402
from plot_style import plt  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "build_panel", ROOT / "01_download_and_build" / "02_build_panel.py")
build_panel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_panel)

_args = argparse.ArgumentParser()
_args.add_argument("--gap", type=int, default=10,
                   help="a break longer than this (minutes) ends the session = stopping")
_args.add_argument("--bw", type=int, default=15,
                   help="each d in -bw ... bw-1 gets its own dummy; the rest is the far region")
_args.add_argument("--check", action="store_true",
                   help="5%% sample of players: compare the chunked fit with statsmodels")
ARGS = _args.parse_args()

QUIT_GAP_MIN = ARGS.gap
build_panel.SESSION_GAP_MIN = QUIT_GAP_MIN  # add_sessions reads this global
BW = ARGS.bw
DAYS = build_panel.DAYS
DATES = "1 Aug 2026" if DAYS == 1 else f"1–{DAYS} Aug 2026"
TAG = f"d{DAYS:02d}_gap{QUIT_GAP_MIN}_bw{BW}"
FIG_DIR = Path(__file__).resolve().parent / "figures" / "stop_hazard_split"

ROUNDS = [r for r in range(600, 2501, 100) if r != 1500]  # same as bunching.py
HALF = 50  # window R-50 ... R+49
POOLS = ["ultrabullet", "bullet", "blitz", "rapid", "classical"]
G_CAP = 20  # game-in-session dummies 1 ... 19, 20+
DEGREES = [1, 3, 5]
MAIN_DEG = 3
NEAR = list(range(-BW, BW))  # d values with their own dummy
CHUNK = 1_000_000


# --- Sample: same as stop_hazard.py ------------------------------------------------

def rating_pool(tc):
    """Lichess rating pool from a 'base+inc' time-control string (same as bunching.py)."""
    base = tc.str.split("+").list.get(0, null_on_oob=True).cast(pl.Int64, strict=False)
    inc = tc.str.split("+").list.get(1, null_on_oob=True).cast(pl.Int64, strict=False)
    est = base + 40 * inc
    return (pl.when(tc == "-").then(pl.lit("correspondence"))
            .when(est < 30).then(pl.lit("ultrabullet"))
            .when(est < 180).then(pl.lit("bullet"))
            .when(est < 480).then(pl.lit("blitz"))
            .when(est < 1500).then(pl.lit("rapid"))
            .when(est.is_not_null()).then(pl.lit("classical")))


def player_games():
    """Every player-game (all time controls) with sessions, pool, post-game rating and stop."""
    pg = build_panel.add_sessions(build_panel.player_games(build_panel.ALL_GAMES))
    diffs = pl.read_parquet(build_panel.ALL_GAMES,
                            columns=["game_id", "white_rating_diff", "black_rating_diff"])
    pg = pg.join(diffs, on="game_id", how="left").with_columns(
        rating_diff=pl.when(pl.col("color") == "white")
        .then(pl.col("white_rating_diff")).otherwise(pl.col("black_rating_diff")),
        pool=rating_pool(pl.col("time_control")),
        stop=(pl.col("game_in_session") == pl.col("session_n_games")).cast(pl.Int8),
        session_start=pl.col("start_utc").min().over("session_id"),
        player_id=pl.col("player").rank("dense").cast(pl.Int64) - 1,
    )
    return pg.select("player_id", "session_id", "game_in_session", "stop", "score", "pool",
                     "own_elo", "rating_diff", "end_utc", "session_start", "is_tournament",
                     "is_bot", "opp_is_bot").with_columns(
        post_elo=pl.col("own_elo") + pl.col("rating_diff"))


def drop_steps(df):
    """Apply the sample drops in order, printing how many player-games each removes."""
    gap = timedelta(minutes=QUIT_GAP_MIN)
    steps = [
        ("tournament / arena / swiss game", pl.col("is_tournament")),
        ("a bot played", pl.col("is_bot") | pl.col("opp_is_bot")),
        ("correspondence", pl.col("pool") == "correspondence"),
        ("no rating change or result recorded",
         pl.col("rating_diff").is_null() | pl.col("score").is_null()),
        (f"session starts within {QUIT_GAP_MIN} min of the start of the data (left-censored)",
         pl.col("session_start") < build_panel.DATA_START + gap),
        (f"last game ends within {QUIT_GAP_MIN} min of the end of the data (right-censored)",
         (pl.col("stop") == 1) & (pl.col("end_utc") > build_panel.DATA_END - gap)),
    ]
    print(f"\nplayer-games: {df.height:,}")
    for why, cond in steps:
        n = df.height
        df = df.filter(~cond.fill_null(False))
        print(f"  dropped {n - df.height:>11,}  {why}")
    print(f"  kept    {df.height:>11,}")
    return df


def add_window(df):
    """Nearest round number R and distance d of the post-game rating; keep R in ROUNDS."""
    r = ((pl.col("post_elo") + HALF) // 100) * 100
    return df.with_columns(R=r, d=pl.col("post_elo") - r).filter(
        pl.col("R").is_in(ROUNDS) & pl.col("pool").is_in(POOLS))


# --- Design, built in chunks of rows -----------------------------------------------

class Design:
    """Holds the small per-row arrays; builds any block of rows of X on demand."""

    def __init__(self, df, deg):
        self.d = df["d"].to_numpy().astype(np.int64)
        self.g = np.minimum(df["game_in_session"].to_numpy(), G_CAP)
        self.score = df["score"].to_numpy()
        self.pool = df["pool"].to_numpy()
        self.R = df["R"].to_numpy()
        self.pools = [p for p in POOLS if (df["pool"] == p).any()]
        self.deg = deg
        self.names = ([f"theta[{k}]" for k in NEAR]
                      + [f"(d/50)^{p}" for p in range(1, deg + 1)]
                      + [f"game {j}" for j in range(2, G_CAP + 1)]
                      + ["draw", "loss"]
                      + [f"pool {p}" for p in self.pools[1:]]
                      + [f"R {r}" for r in ROUNDS[1:]])
        self.k = len(self.names)
        self.n = len(self.d)

    def block(self, sl):
        d = self.d[sl]
        cols = [d == k for k in NEAR]
        x = d / HALF
        cols += [x ** p for p in range(1, self.deg + 1)]
        g = self.g[sl]
        cols += [g == j for j in range(2, G_CAP + 1)]
        s = self.score[sl]
        cols += [s == 0.5, s == 0.0]
        pool = self.pool[sl]
        cols += [pool == p for p in self.pools[1:]]
        R = self.R[sl]
        cols += [R == r for r in ROUNDS[1:]]
        return np.column_stack(cols).astype(np.float64)


def chunks(n):
    for a in range(0, n, CHUNK):
        yield slice(a, min(a + CHUNK, n))


def fit_chunked(des, y, pid):
    """OLS with player FE (demeaning) and player-clustered SEs, built chunk by chunk.

    Small-sample factor as statsmodels' cluster default: G/(G-1) * (N-1)/(N-K), with K
    the number of regressors (the FE are nested in the clusters, so not counted).
    Returns coefficients, covariance, residual sums and counts by d.
    """
    n_p = pid.max() + 1
    cnt = np.bincount(pid, minlength=n_p).astype(np.float64)
    # pass 1: player means of y and of every column
    ybar = np.bincount(pid, weights=y, minlength=n_p) / cnt
    M = np.zeros((n_p, des.k))
    for sl in chunks(des.n):
        X = des.block(sl)
        p = pid[sl]
        for j in range(des.k):
            M[:, j] += np.bincount(p, weights=X[:, j], minlength=n_p)
    M /= cnt[:, None]
    # pass 2: X'X and X'y on demeaned data
    XtX = np.zeros((des.k, des.k))
    Xty = np.zeros(des.k)
    for sl in chunks(des.n):
        p = pid[sl]
        X = des.block(sl) - M[p]
        yd = y[sl] - ybar[p]
        XtX += X.T @ X
        Xty += X.T @ yd
    beta = np.linalg.solve(XtX, Xty)
    # pass 3: residuals, cluster score sums, residuals by d
    S = np.zeros((n_p, des.k))
    res_by_d = np.zeros(2 * HALF)
    for sl in chunks(des.n):
        p = pid[sl]
        X = des.block(sl) - M[p]
        u = (y[sl] - ybar[p]) - X @ beta
        Xu = X * u[:, None]
        for j in range(des.k):
            S[:, j] += np.bincount(p, weights=Xu[:, j], minlength=n_p)
        res_by_d += np.bincount(des.d[sl] + HALF, weights=u, minlength=2 * HALF)
    bread = np.linalg.inv(XtX)
    G, N, K = n_p, des.n, des.k
    V = bread @ (S.T @ S) @ bread * (G / (G - 1)) * ((N - 1) / (N - K))
    n_by_d = np.bincount(des.d + HALF, minlength=2 * HALF)
    return beta, V, res_by_d / np.maximum(n_by_d, 1), n_by_d


def lincom(w, beta, V):
    return w @ beta, float(np.sqrt(w @ V @ w))


def summaries(des, beta, V, n_by_d):
    """delta, tau, tau - delta and theta_0 - theta_-1 as weight vectors over the coefficients."""
    nk = np.array([n_by_d[k + HALF] for k in NEAR], dtype=np.float64)
    below = np.array([k < 0 for k in NEAR])
    out = {}
    for label, wts in [("equal", np.ones(len(NEAR))), ("games", nk)]:
        wd = np.zeros(des.k)
        wt = np.zeros(des.k)
        wd[:len(NEAR)] = np.where(below, wts, 0) / wts[below].sum()
        wt[:len(NEAR)] = np.where(~below, wts, 0) / wts[~below].sum()
        out[label] = {"delta": lincom(wd, beta, V), "tau": lincom(wt, beta, V),
                      "tau - delta": lincom(wt - wd, beta, V)}
    w0 = np.zeros(des.k)
    w0[NEAR.index(0)], w0[NEAR.index(-1)] = 1, -1
    out["cutoff"] = lincom(w0, beta, V)
    return out


def fmt(est_se):
    e, s = est_se
    return f"{e:+.4f} ({s:.4f})"


# --- Figure --------------------------------------------------------------------------

def plot_theta(des, beta, V, resid_by_d, summ):
    th = beta[:len(NEAR)]
    se = np.sqrt(np.diag(V)[:len(NEAR)])
    ks = np.array(NEAR)
    far = np.array([k for k in range(-HALF, HALF) if k < -BW or k > BW - 1])
    blue, orange, muted = plot_style.SERIES, plot_style.SERIES_2, plot_style.TEXT_MUTED

    fig, ax = plot_style.new_figure()
    fig.set_size_inches(10, 5)
    ax.axhline(0, color=muted, linewidth=0.8)
    ax.axvline(-0.5, color=muted, linewidth=0.8, linestyle=":")
    ax.plot(far, resid_by_d[far + HALF], "o", ms=3, color=muted, alpha=0.7,
            label="far from R: mean residual (the fit of f(d))")
    for side, color, lab in [(ks < 0, blue, "θₖ below R"), (ks >= 0, orange, "θₖ at or above R")]:
        ax.errorbar(ks[side], th[side], yerr=1.96 * se[side], fmt="o", ms=4, color=color,
                    elinewidth=1, capsize=0, label=f"{lab} (95% CI)")
    (dl, _), (tl, _) = summ["equal"]["delta"], summ["equal"]["tau"]
    ax.hlines(dl, -BW, -1, color=blue, linestyle="--", linewidth=1.5)
    ax.hlines(tl, 0, BW - 1, color=orange, linestyle="--", linewidth=1.5)
    ax.text(-BW - 1, dl, f"δ = {dl:+.4f}", color=blue, fontsize=9, ha="right", va="center")
    ax.text(BW, tl, f"τ = {tl:+.4f}", color=orange, fontsize=9, ha="left", va="center")
    ax.set_xlim(-HALF - 0.5, HALF - 0.5)
    ax.legend(frameon=False, fontsize=8.5, loc="lower left")
    notes = [f"{des.n:,} player-games, all time controls, {DATES}; stop = next game starts "
             f"> {QUIT_GAP_MIN} min later. Stacked over R = {ROUNDS[0]}–{ROUNDS[-1]} (no 1500).",
             f"θₖ = stop rate at d = k minus the counterfactual f(d), a degree-{MAIN_DEG} polynomial "
             f"fitted to games with d < −{BW} or d > {BW - 1}. Player FE, game-number,",
             "result, pool and R dummies. Dashed lines: δ and τ (equal-weight means). "
             "SEs clustered by player."]
    plot_style.add_titles(ax, "Just below a round number players stop less; just above, they stop more",
                          notes, "Post-game rating minus nearest round number R (d)",
                          "Change in P(stop) vs counterfactual")
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    out = FIG_DIR / f"stop_hazard_split_{TAG}.png"
    fig.savefig(out, dpi=200, facecolor=plot_style.SURFACE)
    plt.close(fig)
    print(f"Wrote {out.relative_to(ROOT)}")


# --- Main ------------------------------------------------------------------------------

def check(s):
    """5% of players: chunked fit vs statsmodels OLS on the full demeaned matrix."""
    s = s.filter(pl.col("player_id") % 20 == 0).with_columns(
        player_id=pl.col("player_id").rank("dense").cast(pl.Int64) - 1)
    pid = s["player_id"].to_numpy()
    y = s["stop"].to_numpy().astype(np.float64)
    des = Design(s, MAIN_DEG)
    beta, V, _, _ = fit_chunked(des, y, pid)
    X = des.block(slice(0, des.n))
    n_p = pid.max() + 1
    cnt = np.bincount(pid, minlength=n_p)
    Xd = X - np.column_stack([np.bincount(pid, weights=X[:, j], minlength=n_p) / cnt
                              for j in range(des.k)])[pid]
    yd = y - (np.bincount(pid, weights=y, minlength=n_p) / cnt)[pid]
    r = sm.OLS(yd, Xd).fit(cov_type="cluster", cov_kwds={"groups": pid})
    print(f"\nCheck on 5% of players ({des.n:,} games, {n_p:,} players):")
    print(f"  max |coef diff| = {np.abs(beta - r.params).max():.2e}, "
          f"max |SE diff| = {np.abs(np.sqrt(np.diag(V)) - r.bse).max():.2e}")
    for k in (-1, 0):
        i = NEAR.index(k)
        print(f"  theta[{k}]: chunked {beta[i]:+.6f} ({np.sqrt(V[i, i]):.6f}), "
              f"statsmodels {r.params[i]:+.6f} ({r.bse[i]:.6f})")


def main():
    print(f"Building sessions from {build_panel.ALL_GAMES.name} "
          f"(break > {QUIT_GAP_MIN} min ends a session) ...", flush=True)
    pg = player_games()
    print(f"{pg.height:,} player-games, {pg['session_id'].n_unique():,} sessions")
    s = add_window(drop_steps(pg))
    del pg
    n_before = s.height
    s = s.filter(pl.len().over("player_id") > 1).with_columns(
        player_id=pl.col("player_id").rank("dense").cast(pl.Int64) - 1)
    s = s.select("player_id", "session_id", "game_in_session", "stop", "score", "pool", "R", "d")
    print(f"Window R−{HALF} … R+{HALF - 1} (R = {ROUNDS[0]}–{ROUNDS[-1]}, no 1500): "
          f"{n_before:,} player-games; dropped {n_before - s.height:,} from players with one "
          f"game; kept {s.height:,} from {s['player_id'].max() + 1:,} players, "
          f"{s['session_id'].n_unique():,} sessions")

    if ARGS.check:
        check(s)
        return

    pid = s["player_id"].to_numpy()
    y = s["stop"].to_numpy().astype(np.float64)
    d = s["d"].to_numpy()
    near = (d >= -BW) & (d <= BW - 1)
    print(f"Near R (d = −{BW} … {BW - 1}): {near.sum():,} games; far: {(~near).sum():,}")
    print(f"Raw stop rates: far {y[~near].mean():.4f}, below R {y[near & (d < 0)].mean():.4f}, "
          f"at or above R {y[near & (d >= 0)].mean():.4f}")

    results = {}
    for deg in DEGREES:
        print(f"Fitting degree {deg} ...", flush=True)
        des = Design(s, deg)
        beta, V, resid_by_d, n_by_d = fit_chunked(des, y, pid)
        results[deg] = (des, beta, V, resid_by_d, n_by_d, summaries(des, beta, V, n_by_d))

    print(f"\nSplit of the jump at R (excluded region d = −{BW} … {BW - 1}); "
          "SEs clustered by player")
    hdr = f"  {'':<34}" + "".join(f"{'degree ' + str(g):>20}" for g in DEGREES)
    print(hdr)
    rows = [("δ (below R), equal weights", lambda m: m["equal"]["delta"]),
            ("τ (above R), equal weights", lambda m: m["equal"]["tau"]),
            ("τ − δ, equal weights", lambda m: m["equal"]["tau - delta"]),
            ("δ (below R), game weights", lambda m: m["games"]["delta"]),
            ("τ (above R), game weights", lambda m: m["games"]["tau"]),
            ("τ − δ, game weights", lambda m: m["games"]["tau - delta"]),
            ("θ₀ − θ₋₁ (gap at the cutoff)", lambda m: m["cutoff"])]
    for name, get in rows:
        print(f"  {name:<34}" + "".join(f"{fmt(get(results[g][5])):>20}" for g in DEGREES))

    des, beta, V, resid_by_d, n_by_d, summ = results[MAIN_DEG]
    # counterfactual stop rates: raw rate minus the game-weighted effect
    cf_below = y[near & (d < 0)].mean() - summ["games"]["delta"][0]
    cf_above = y[near & (d >= 0)].mean() - summ["games"]["tau"][0]
    print(f"\nMain (degree {MAIN_DEG}): counterfactual stop rate ≈ {cf_below:.4f} below R, "
          f"{cf_above:.4f} above R")
    print(f"  δ = {100 * summ['games']['delta'][0] / cf_below:+.1f}% and "
          f"τ = {100 * summ['games']['tau'][0] / cf_above:+.1f}% of the counterfactual "
          "(game weights)")
    i_draw = des.names.index("draw")
    print(f"  draw {beta[i_draw]:+.4f} ({np.sqrt(V[i_draw, i_draw]):.4f}), "
          f"loss {beta[i_draw + 1]:+.4f} ({np.sqrt(V[i_draw + 1, i_draw + 1]):.4f}) vs win")
    print("  θₖ (SE):")
    for i, k in enumerate(NEAR):
        print(f"    d = {k:+3d}: {beta[i]:+.4f} ({np.sqrt(V[i, i]):.4f})   n = {n_by_d[k + HALF]:,}")
    far = [k for k in range(-HALF, HALF) if k < -BW or k > BW - 1]
    print(f"  far region: mean residual by d ranges {resid_by_d[np.array(far) + HALF].min():+.4f} "
          f"… {resid_by_d[np.array(far) + HALF].max():+.4f}")

    plot_theta(des, beta, V, resid_by_d, summ)


if __name__ == "__main__":
    main()
