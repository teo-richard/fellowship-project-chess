"""
Shared code for the pushing measures (pushing_depth.py, pushing_persistence.py).

- The player-game sample of the stop hazard (stop_hazard.py / stop_hazard_split.py):
  sessions from 02_build_panel.py's player_games + add_sessions over every time
  control, the same drops (tournament/arena/swiss, bot, correspondence, no rating
  change, left-truncated sessions, right-censored last games), pool, pre- and
  post-game rating, stop.
- A chunked OLS with player fixed effects (absorbed by demeaning) and player-clustered
  SEs, for designs too big to hold in memory, and a check against statsmodels.

Not run on its own. DAYS and paths come from 02_build_panel.py.
"""

import importlib.util
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
import polars as pl
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_eda"))
import plot_style  # noqa: E402,F401

_spec = importlib.util.spec_from_file_location(
    "build_panel", ROOT / "01_download_and_build" / "02_build_panel.py")
build_panel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_panel)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "00_sessions"))
import sessions  # noqa: E402  (the session file: every player-game with its session)

DAYS = build_panel.DAYS
DATES = sessions.DATES
ROUNDS = [r for r in range(600, 2501, 100) if r != 1500]  # same as bunching.py
HALF = 50  # window R-50 ... R+49
POOLS = ["ultrabullet", "bullet", "blitz", "rapid", "classical"]
G_CAP = 20  # game-in-session dummies 1 ... 19, 20+
FIG_DIR = Path(__file__).resolve().parent / "figures"  # one subfolder per script


def max_minutes(tc):
    """Maximum game length in minutes from a 'base+inc' string: 2 players x (base + 40
    moves x increment), Lichess's convention for estimating a game's length. With an
    increment there is no hard maximum; this is the nominal one."""
    base = tc.str.split("+").list.get(0, null_on_oob=True).cast(pl.Int64, strict=False)
    inc = tc.str.split("+").list.get(1, null_on_oob=True).cast(pl.Int64, strict=False)
    return 2 * (base + 40 * inc) / 60


def player_games(gap_min):
    """Every player-game (all time controls): sessions, pool, pre/post rating, stop.
    A LazyFrame: nothing is read until the sample drops are applied and it is collected."""
    pg = sessions.scan(gap_min, [
        "player_id", "session_id", "game_in_session", "session_n_games", "score", "pool",
        "time_control", "own_elo", "rating_diff", "end_utc", "session_start", "session_end",
        "is_tournament", "is_bot", "opp_is_bot"])
    return pg.select(
        "player_id", "session_id", "game_in_session",
        (pl.col("game_in_session") == pl.col("session_n_games")).cast(pl.Int8).alias("stop"),
        "score", "pool", max_minutes(pl.col("time_control")).alias("max_min"),
        "own_elo", "rating_diff", "end_utc", "session_start", "session_end",
        "is_tournament", "is_bot", "opp_is_bot").with_columns(
        pre_elo=pl.col("own_elo"), post_elo=pl.col("own_elo") + pl.col("rating_diff"))


def drop_steps(df, gap_min, count=False):
    """The stop hazard's sample drops, in order, printing how many each removes. Takes and
    returns a LazyFrame (with count=True also the number of rows kept)."""
    gap = timedelta(minutes=gap_min)
    steps = [
        ("tournament / arena / swiss game", pl.col("is_tournament")),
        ("a bot played", pl.col("is_bot") | pl.col("opp_is_bot")),
        ("correspondence", pl.col("pool") == "correspondence"),
        ("no rating change or result recorded",
         pl.col("rating_diff").is_null() | pl.col("score").is_null()),
        (f"session starts within {gap_min} min of the start of the data (left-censored)",
         pl.col("session_start") < build_panel.DATA_START + gap),
        (f"last game ends within {gap_min} min of the end of the data (right-censored)",
         (pl.col("stop") == 1) & (pl.col("end_utc") > build_panel.DATA_END - gap)),
    ]
    df, kept = sessions.drop_lazy(df, steps)
    return (df, kept) if count else df


def add_window(df):
    """Nearest round number R and distance d of the post-game rating; keep R in ROUNDS."""
    r = ((pl.col("post_elo") + HALF) // 100) * 100
    return df.with_columns(R=r, d=pl.col("post_elo") - r).filter(
        pl.col("R").is_in(ROUNDS) & pl.col("pool").is_in(POOLS))


def window_sample(gap_min):
    """The stop-hazard sample inside a window around some R, read into memory: only the
    kept rows, and only the columns the analyses use."""
    return add_window(drop_steps(player_games(gap_min), gap_min)).select(
        "player_id", "session_id", "game_in_session", "stop", "score", "pool", "max_min",
        "pre_elo", "post_elo", "R", "d").collect(engine="streaming")


def drop_singletons(df):
    """Players with one row add nothing once the player FE is absorbed; re-index ids."""
    n = df.height
    df = df.filter(pl.len().over("player_id") > 1).with_columns(
        player_id=pl.col("player_id").rank("dense").cast(pl.Int64) - 1)
    return df, n - df.height


def fit_chunked(block, k, n, y, pid, chunk=500_000, fe=True):
    """OLS with player FE (demeaning) and player-clustered SEs, built chunk by chunk.

    block(slice) returns rows of the design (no constant). With fe=False the data are
    demeaned once overall (= a constant) and SEs are still clustered by player. The
    small-sample factor is statsmodels' cluster default, G/(G-1) * (N-1)/(N-K); the FE
    are nested in the clusters, so not counted in K. Returns coefficients and covariance.
    """
    cl = pid
    if not fe:
        pid = np.zeros_like(pid)
    n_p = pid.max() + 1
    cnt = np.bincount(pid, minlength=n_p).astype(np.float64)
    ybar = np.bincount(pid, weights=y, minlength=n_p) / cnt
    M = np.zeros((n_p, k))
    sls = [slice(a, min(a + chunk, n)) for a in range(0, n, chunk)]
    for sl in sls:
        X, p = block(sl), pid[sl]
        for j in range(k):
            M[:, j] += np.bincount(p, weights=X[:, j], minlength=n_p)
    M /= cnt[:, None]
    XtX, Xty = np.zeros((k, k)), np.zeros(k)
    for sl in sls:
        p = pid[sl]
        X = block(sl) - M[p]
        XtX += X.T @ X
        Xty += X.T @ (y[sl] - ybar[p])
    beta = np.linalg.solve(XtX, Xty)
    n_c = cl.max() + 1
    S = np.zeros((n_c, k))
    for sl in sls:
        p = pid[sl]
        X = block(sl) - M[p]
        u = (y[sl] - ybar[p]) - X @ beta
        Xu = X * u[:, None]
        for j in range(k):
            S[:, j] += np.bincount(cl[sl], weights=Xu[:, j], minlength=n_c)
    bread = np.linalg.inv(XtX)
    kk = k if fe else k + 1  # + the constant
    V = bread @ (S.T @ S) @ bread * (n_c / (n_c - 1)) * ((n - 1) / (n - kk))
    return beta, V


def check_vs_statsmodels(block, k, n, y, pid, idx):
    """Chunked fit vs statsmodels OLS on the full demeaned matrix; print the gaps."""
    beta, V = fit_chunked(block, k, n, y, pid)
    X = block(slice(0, n))
    n_p = pid.max() + 1
    cnt = np.bincount(pid, minlength=n_p)
    Xd = X - np.column_stack([np.bincount(pid, weights=X[:, j], minlength=n_p) / cnt
                              for j in range(k)])[pid]
    yd = y - (np.bincount(pid, weights=y, minlength=n_p) / cnt)[pid]
    r = sm.OLS(yd, Xd).fit(cov_type="cluster", cov_kwds={"groups": pid})
    print(f"  {n:,} rows, {n_p:,} players: max |coef diff| = "
          f"{np.abs(beta - r.params).max():.1e}, max |SE diff| = "
          f"{np.abs(np.sqrt(np.diag(V)) - r.bse).max():.1e}")
    for i in idx:
        print(f"    coef {i}: chunked {beta[i]:+.6f} ({np.sqrt(V[i, i]):.6f}), "
              f"statsmodels {r.params[i]:+.6f} ({r.bse[i]:.6f})")


def lincom(w, beta, V):
    """Estimate and SE of w'beta."""
    return float(w @ beta), float(np.sqrt(w @ V @ w))


def dummies(a, levels):
    """0/1 columns for every level but the first (the reference)."""
    return [a == v for v in levels[1:]]


# --- Persistence episodes (pushing_persistence.py, 06_analysis_elasticity) ----------

PERSIST_REAL_T = ROUNDS


def placebo_thresholds(offset=50):
    """Placebo T = r + offset for r = 600 ... 2400, without the two next to the 1500 hole
    (r = 1400, 1500: their band or T itself falls in 1450-1549). offset 50 gives
    650 ... 2450 without 1450 and 1550."""
    return [r + offset for r in range(600, 2401, 100) if r not in (1400, 1500)]


PERSIST_PLACEBO_T = placebo_thresholds(50)


def persistence_episodes(gap_min, X, offset=50):
    """Episodes for the persistence measure (pushing_persistence.py docstring): first game of a
    session, per pool and threshold T, landing 1 ... X below T; reached, games after, gap,
    entry type, own level, max minutes and its log (m_all, m_pool). offset = placebo T - R (50 main)."""
    print(f"Building sessions (break > {gap_min} min ends a session) ...", flush=True)
    g, n = drop_steps(player_games(gap_min), gap_min, count=True)
    g = g.filter(pl.col("pool").is_in(POOLS) & (
        pl.col("session_end") <= build_panel.DATA_END - timedelta(minutes=gap_min)))
    g = g.select("player_id", "session_id", "pool", "game_in_session", "max_min",
                 pl.col("pre_elo").cast(pl.Int32), pl.col("post_elo").cast(pl.Int32)
                 ).collect(engine="streaming")
    print(f"  dropped {n - g.height:,} games in sessions cut off by the end of the data "
          "(or in no rated pool)")
    g = g.with_columns(own_mean=pl.col("pre_elo").mean().over(["player_id", "pool"]))

    post = pl.col("post_elo")
    q = post - offset
    cand = pl.concat([
        g.filter(post % 100 >= 100 - X).with_columns(T=(post // 100 + 1) * 100, real=pl.lit(1, pl.Int8)),
        g.filter(q % 100 >= 100 - X).with_columns(T=(q // 100 + 1) * 100 + offset, real=pl.lit(0, pl.Int8)),
    ])
    cand = cand.filter(((pl.col("real") == 1) & pl.col("T").is_in(PERSIST_REAL_T))
                       | ((pl.col("real") == 0) & pl.col("T").is_in(placebo_thresholds(offset))))
    ep = (cand.sort("game_in_session")
          .group_by(["session_id", "pool", "T"], maintain_order=False)
          .first()
          .rename({"game_in_session": "g0"}))
    later = g.select("session_id", "pool", pl.col("game_in_session").alias("g"), "post_elo")
    out = (ep.select("session_id", "pool", "T", "g0").join(later, on=["session_id", "pool"])
           .filter(pl.col("g") > pl.col("g0"))
           .group_by(["session_id", "pool", "T"])
           .agg(n_later=pl.len(),
                first_reach=pl.col("g").filter(pl.col("post_elo") >= pl.col("T")).min(),
                n_before_reach=(pl.col("g") <= pl.col("g").filter(pl.col("post_elo") >= pl.col("T")).min()).sum()))
    ep = ep.join(out, on=["session_id", "pool", "T"], how="left").with_columns(
        reached=pl.col("first_reach").is_not_null().cast(pl.Int8),
        games_after=pl.when(pl.col("first_reach").is_not_null()).then(pl.col("n_before_reach"))
        .otherwise(pl.col("n_later").fill_null(0)).cast(pl.Int32),
        gap=pl.col("T") - pl.col("post_elo"),
        entry=pl.when(pl.col("pre_elo") >= pl.col("T")).then(pl.lit("from above"))
        .when(pl.col("pre_elo") >= pl.col("T") - X).then(pl.lit("in band"))
        .otherwise(pl.lit("from below")),
        band=pl.col("T") // 100,
        dev=((pl.col("post_elo") - pl.col("own_mean")) / 10).round().clip(-15, 15).cast(pl.Int32),
        lm=pl.col("max_min").log(),
    ).with_columns(m_all=pl.col("lm") - pl.col("lm").mean(),
                   m_pool=pl.col("lm") - pl.col("lm").mean().over("pool"),
    ).select("player_id", "session_id", "pool", "T", "real", "g0", "gap", "entry", "band", "dev",
             "max_min", "m_all", "m_pool", "reached", "games_after")
    print(f"Episodes: {ep.height:,} ({(ep['real'] == 1).sum():,} real, "
          f"{(ep['real'] == 0).sum():,} placebo) in {ep['session_id'].n_unique():,} sessions")
    ep, n1 = drop_singletons(ep)
    print(f"  dropped {n1:,} episodes of players with one episode; kept {ep.height:,} from "
          f"{ep['player_id'].max() + 1:,} players")
    return ep
